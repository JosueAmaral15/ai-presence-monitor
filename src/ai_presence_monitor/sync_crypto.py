from __future__ import annotations

import base64
import binascii
import hashlib
import json
import os
import re
import time
import uuid
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from typing import Any

try:
    from cryptography.exceptions import InvalidSignature, InvalidTag
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ed25519, x25519
    from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
except ImportError:  # pragma: no cover - exercised by an isolated import test.
    InvalidSignature = InvalidTag = None  # type: ignore[assignment,misc]
    hashes = serialization = ed25519 = x25519 = None  # type: ignore[assignment]
    ChaCha20Poly1305 = HKDF = None  # type: ignore[assignment,misc]


SYNC_ENVELOPE_VERSION = 1
SYNC_KEY_INFO = b"ai-presence-monitor/sync-envelope/v1"
MAX_SYNC_PLAINTEXT_BYTES = 256 * 1024
DEVICE_ID_PATTERN = re.compile(r"^[0-9a-f]{32}$")
RECORD_ID_PATTERN = re.compile(r"^[0-9a-f]{64}$")


class SyncCryptoError(RuntimeError):
    pass


class SyncCryptoUnavailableError(SyncCryptoError):
    pass


class InvalidSyncEnvelopeError(SyncCryptoError):
    pass


class SyncAuthenticationError(SyncCryptoError):
    pass


class SyncReplayError(SyncCryptoError):
    pass


@dataclass(frozen=True)
class DevicePublicIdentity:
    device_id: str
    encryption_public_key: bytes
    signing_public_key: bytes

    def __post_init__(self) -> None:
        _require_device_id(self.device_id)
        _require_length(self.encryption_public_key, 32, "encryption public key")
        _require_length(self.signing_public_key, 32, "signing public key")

    def to_dict(self) -> dict[str, str | int]:
        return {
            "version": SYNC_ENVELOPE_VERSION,
            "device_id": self.device_id,
            "encryption_public_key": _encode(self.encryption_public_key),
            "signing_public_key": _encode(self.signing_public_key),
        }

    @classmethod
    def from_dict(cls, value: Mapping[str, object]) -> DevicePublicIdentity:
        _require_exact_keys(
            value,
            {
                "version",
                "device_id",
                "encryption_public_key",
                "signing_public_key",
            },
            "device identity",
        )
        _require_version(value.get("version"))
        return cls(
            device_id=_require_text(value.get("device_id"), "device ID"),
            encryption_public_key=_decode_key(
                value.get("encryption_public_key"),
                "encryption public key",
            ),
            signing_public_key=_decode_key(
                value.get("signing_public_key"),
                "signing public key",
            ),
        )


@dataclass(frozen=True)
class DevicePrivateIdentity:
    device_id: str
    encryption_private_key: bytes
    signing_private_key: bytes

    def __post_init__(self) -> None:
        _require_device_id(self.device_id)
        _require_length(self.encryption_private_key, 32, "encryption private key")
        _require_length(self.signing_private_key, 32, "signing private key")

    @classmethod
    def generate(cls) -> DevicePrivateIdentity:
        _require_crypto()
        encryption_key = x25519.X25519PrivateKey.generate()
        signing_key = ed25519.Ed25519PrivateKey.generate()
        return cls(
            device_id=uuid.uuid4().hex,
            encryption_private_key=encryption_key.private_bytes(
                serialization.Encoding.Raw,
                serialization.PrivateFormat.Raw,
                serialization.NoEncryption(),
            ),
            signing_private_key=signing_key.private_bytes(
                serialization.Encoding.Raw,
                serialization.PrivateFormat.Raw,
                serialization.NoEncryption(),
            ),
        )

    def public_identity(self) -> DevicePublicIdentity:
        _require_crypto()
        encryption_key = x25519.X25519PrivateKey.from_private_bytes(
            self.encryption_private_key
        )
        signing_key = ed25519.Ed25519PrivateKey.from_private_bytes(
            self.signing_private_key
        )
        return DevicePublicIdentity(
            device_id=self.device_id,
            encryption_public_key=encryption_key.public_key().public_bytes(
                serialization.Encoding.Raw,
                serialization.PublicFormat.Raw,
            ),
            signing_public_key=signing_key.public_key().public_bytes(
                serialization.Encoding.Raw,
                serialization.PublicFormat.Raw,
            ),
        )


@dataclass(frozen=True)
class EncryptedSyncEnvelope:
    version: int
    record_id: str
    sender_device_id: str
    recipient_device_id: str
    created_at_ms: int
    ephemeral_public_key: str
    nonce: str
    ciphertext: str
    signature: str

    def __post_init__(self) -> None:
        _validate_envelope_fields(self)

    def unsigned_dict(self) -> dict[str, str | int]:
        return {
            "version": self.version,
            "record_id": self.record_id,
            "sender_device_id": self.sender_device_id,
            "recipient_device_id": self.recipient_device_id,
            "created_at_ms": self.created_at_ms,
            "ephemeral_public_key": self.ephemeral_public_key,
            "nonce": self.nonce,
            "ciphertext": self.ciphertext,
        }

    def to_dict(self) -> dict[str, str | int]:
        return {**self.unsigned_dict(), "signature": self.signature}

    def to_json(self) -> str:
        return _canonical_json(self.to_dict()).decode("utf-8")

    @classmethod
    def from_dict(cls, value: Mapping[str, object]) -> EncryptedSyncEnvelope:
        expected = {
            "version",
            "record_id",
            "sender_device_id",
            "recipient_device_id",
            "created_at_ms",
            "ephemeral_public_key",
            "nonce",
            "ciphertext",
            "signature",
        }
        _require_exact_keys(value, expected, "sync envelope")
        created_at = value.get("created_at_ms")
        if isinstance(created_at, bool) or not isinstance(created_at, int):
            raise InvalidSyncEnvelopeError("Envelope timestamp must be an integer.")
        version = value.get("version")
        if isinstance(version, bool) or not isinstance(version, int):
            raise InvalidSyncEnvelopeError("Envelope version must be an integer.")
        return cls(
            version=version,
            record_id=_require_text(value.get("record_id"), "record ID"),
            sender_device_id=_require_text(
                value.get("sender_device_id"), "sender device ID"
            ),
            recipient_device_id=_require_text(
                value.get("recipient_device_id"), "recipient device ID"
            ),
            created_at_ms=created_at,
            ephemeral_public_key=_require_text(
                value.get("ephemeral_public_key"), "ephemeral public key"
            ),
            nonce=_require_text(value.get("nonce"), "nonce"),
            ciphertext=_require_text(value.get("ciphertext"), "ciphertext"),
            signature=_require_text(value.get("signature"), "signature"),
        )

    @classmethod
    def from_json(cls, value: str) -> EncryptedSyncEnvelope:
        try:
            parsed = json.loads(value)
        except (json.JSONDecodeError, TypeError) as exc:
            raise InvalidSyncEnvelopeError("Sync envelope is not valid JSON.") from exc
        if not isinstance(parsed, dict):
            raise InvalidSyncEnvelopeError("Sync envelope must be a JSON object.")
        return cls.from_dict(parsed)


def derive_sync_record_id(origin_device_id: str, local_message_id: str) -> str:
    _require_device_id(origin_device_id)
    clean_message_id = local_message_id.strip()
    if not clean_message_id or len(clean_message_id) > 128:
        raise InvalidSyncEnvelopeError("Local message ID is invalid.")
    material = (
        "ai-presence-monitor/sync-record/v1\0"
        f"{origin_device_id}\0{clean_message_id}"
    ).encode("utf-8")
    return hashlib.sha256(material).hexdigest()


def seal_sync_record(
    plaintext: bytes,
    *,
    record_id: str,
    sender: DevicePrivateIdentity,
    recipient: DevicePublicIdentity,
    created_at_ms: int | None = None,
) -> EncryptedSyncEnvelope:
    _require_crypto()
    if not plaintext or len(plaintext) > MAX_SYNC_PLAINTEXT_BYTES:
        raise InvalidSyncEnvelopeError(
            f"Sync plaintext must contain 1 to {MAX_SYNC_PLAINTEXT_BYTES} bytes."
        )
    _require_record_id(record_id)
    timestamp = int(time.time() * 1000) if created_at_ms is None else created_at_ms
    if isinstance(timestamp, bool) or timestamp < 0:
        raise InvalidSyncEnvelopeError("Envelope timestamp must be non-negative.")

    ephemeral_private = x25519.X25519PrivateKey.generate()
    ephemeral_public = ephemeral_private.public_key().public_bytes(
        serialization.Encoding.Raw,
        serialization.PublicFormat.Raw,
    )
    nonce = os.urandom(12)
    aad_fields: dict[str, str | int] = {
        "version": SYNC_ENVELOPE_VERSION,
        "record_id": record_id,
        "sender_device_id": sender.device_id,
        "recipient_device_id": recipient.device_id,
        "created_at_ms": timestamp,
        "ephemeral_public_key": _encode(ephemeral_public),
    }
    aad = _canonical_json(aad_fields)
    recipient_key = x25519.X25519PublicKey.from_public_bytes(
        recipient.encryption_public_key
    )
    shared_secret = ephemeral_private.exchange(recipient_key)
    encryption_key = _derive_encryption_key(shared_secret, aad)
    ciphertext = ChaCha20Poly1305(encryption_key).encrypt(nonce, plaintext, aad)

    unsigned = {
        **aad_fields,
        "nonce": _encode(nonce),
        "ciphertext": _encode(ciphertext),
    }
    signing_key = ed25519.Ed25519PrivateKey.from_private_bytes(
        sender.signing_private_key
    )
    signature = signing_key.sign(_canonical_json(unsigned))
    return EncryptedSyncEnvelope(
        version=SYNC_ENVELOPE_VERSION,
        record_id=record_id,
        sender_device_id=sender.device_id,
        recipient_device_id=recipient.device_id,
        created_at_ms=timestamp,
        ephemeral_public_key=str(unsigned["ephemeral_public_key"]),
        nonce=str(unsigned["nonce"]),
        ciphertext=str(unsigned["ciphertext"]),
        signature=_encode(signature),
    )


def open_sync_record(
    envelope: EncryptedSyncEnvelope,
    *,
    recipient: DevicePrivateIdentity,
    trusted_sender: DevicePublicIdentity,
    known_record_ids: Collection[str] = (),
) -> bytes:
    _require_crypto()
    if envelope.recipient_device_id != recipient.device_id:
        raise SyncAuthenticationError("Envelope targets another device.")
    if envelope.sender_device_id != trusted_sender.device_id:
        raise SyncAuthenticationError("Envelope sender is not the approved device.")
    if envelope.record_id in known_record_ids:
        raise SyncReplayError("Sync record was already imported.")

    signing_key = ed25519.Ed25519PublicKey.from_public_bytes(
        trusted_sender.signing_public_key
    )
    try:
        signing_key.verify(
            _decode(envelope.signature, "signature", expected_length=64),
            _canonical_json(envelope.unsigned_dict()),
        )
    except InvalidSignature as exc:
        raise SyncAuthenticationError("Envelope signature is invalid.") from exc

    aad_fields = {
        key: value
        for key, value in envelope.unsigned_dict().items()
        if key not in {"nonce", "ciphertext"}
    }
    aad = _canonical_json(aad_fields)
    ephemeral_key = x25519.X25519PublicKey.from_public_bytes(
        _decode(
            envelope.ephemeral_public_key,
            "ephemeral public key",
            expected_length=32,
        )
    )
    recipient_key = x25519.X25519PrivateKey.from_private_bytes(
        recipient.encryption_private_key
    )
    shared_secret = recipient_key.exchange(ephemeral_key)
    encryption_key = _derive_encryption_key(shared_secret, aad)
    try:
        return ChaCha20Poly1305(encryption_key).decrypt(
            _decode(envelope.nonce, "nonce", expected_length=12),
            _decode(envelope.ciphertext, "ciphertext"),
            aad,
        )
    except InvalidTag as exc:
        raise SyncAuthenticationError("Envelope ciphertext is invalid.") from exc


def _derive_encryption_key(shared_secret: bytes, aad: bytes) -> bytes:
    return HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=hashlib.sha256(aad).digest(),
        info=SYNC_KEY_INFO,
    ).derive(shared_secret)


def _validate_envelope_fields(envelope: EncryptedSyncEnvelope) -> None:
    _require_version(envelope.version)
    _require_record_id(envelope.record_id)
    _require_device_id(envelope.sender_device_id)
    _require_device_id(envelope.recipient_device_id)
    if isinstance(envelope.created_at_ms, bool) or envelope.created_at_ms < 0:
        raise InvalidSyncEnvelopeError("Envelope timestamp must be non-negative.")
    _decode(envelope.ephemeral_public_key, "ephemeral public key", expected_length=32)
    _decode(envelope.nonce, "nonce", expected_length=12)
    _decode(envelope.ciphertext, "ciphertext")
    _decode(envelope.signature, "signature", expected_length=64)


def _canonical_json(value: Mapping[str, Any]) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")


def _encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _decode(value: object, label: str, expected_length: int | None = None) -> bytes:
    text = _require_text(value, label)
    padding = "=" * (-len(text) % 4)
    try:
        decoded = base64.b64decode(
            text + padding,
            altchars=b"-_",
            validate=True,
        )
    except (binascii.Error, ValueError) as exc:
        raise InvalidSyncEnvelopeError(f"Invalid {label} encoding.") from exc
    if expected_length is not None:
        _require_length(decoded, expected_length, label)
    return decoded


def _decode_key(value: object, label: str) -> bytes:
    return _decode(value, label, expected_length=32)


def _require_crypto() -> None:
    if any(
        item is None
        for item in (
            InvalidSignature,
            InvalidTag,
            hashes,
            serialization,
            ed25519,
            x25519,
            ChaCha20Poly1305,
            HKDF,
        )
    ):
        raise SyncCryptoUnavailableError(
            "Encrypted synchronization requires ai-presence-monitor[sync]."
        )


def _require_device_id(value: str) -> None:
    if not DEVICE_ID_PATTERN.fullmatch(value):
        raise InvalidSyncEnvelopeError("Device ID must be a lowercase UUID hex value.")


def _require_record_id(value: str) -> None:
    if not RECORD_ID_PATTERN.fullmatch(value):
        raise InvalidSyncEnvelopeError("Record ID must be a lowercase SHA-256 value.")


def _require_version(value: object) -> None:
    if value != SYNC_ENVELOPE_VERSION:
        raise InvalidSyncEnvelopeError(f"Unsupported sync version: {value!r}.")


def _require_length(value: bytes, expected: int, label: str) -> None:
    if len(value) != expected:
        raise InvalidSyncEnvelopeError(f"Invalid {label} length.")


def _require_text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value or "\x00" in value:
        raise InvalidSyncEnvelopeError(f"Invalid {label}.")
    return value


def _require_exact_keys(
    value: Mapping[str, object],
    expected: set[str],
    label: str,
) -> None:
    if set(value) != expected:
        raise InvalidSyncEnvelopeError(f"Invalid {label} fields.")
