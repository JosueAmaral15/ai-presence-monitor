from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric import ed25519

from .sync_crypto import DevicePrivateIdentity, DevicePublicIdentity
from .sync_errors import SyncConfigurationError

PAIRING_VERSION = 1
DEFAULT_PAIRING_TTL_SECONDS = 10 * 60
MAX_PAIRING_TTL_SECONDS = 60 * 60
PAIRING_DOMAIN = b"ai-presence-monitor/pairing/v1"


class PairingError(SyncConfigurationError):
    pass


class PairingExpiredError(PairingError):
    pass


class PairingAuthenticationError(PairingError):
    pass


@dataclass(frozen=True)
class PairingInvitation:
    version: int
    pairing_id: str
    expires_at_ms: int
    inviter: DevicePublicIdentity
    secret: str
    signature: str

    def unsigned_dict(self) -> dict[str, object]:
        return {
            "version": self.version,
            "pairing_id": self.pairing_id,
            "expires_at_ms": self.expires_at_ms,
            "inviter": self.inviter.to_dict(),
            "secret": self.secret,
        }

    def to_dict(self) -> dict[str, object]:
        return {**self.unsigned_dict(), "signature": self.signature}

    def to_json(self) -> str:
        return _canonical_json(self.to_dict()).decode()

    @classmethod
    def from_json(cls, value: str) -> PairingInvitation:
        document = _parse_json_object(value, "pairing invitation")
        if set(document) != {
            "version",
            "pairing_id",
            "expires_at_ms",
            "inviter",
            "secret",
            "signature",
        }:
            raise PairingError("Invalid pairing invitation fields.")
        inviter = document["inviter"]
        if not isinstance(inviter, dict):
            raise PairingError("Invalid pairing inviter identity.")
        return cls(
            version=_require_version(document["version"]),
            pairing_id=_require_pairing_id(document["pairing_id"]),
            expires_at_ms=_require_timestamp(document["expires_at_ms"], "expiry"),
            inviter=DevicePublicIdentity.from_dict(inviter),
            secret=_require_encoded(document["secret"], "pairing secret", 32),
            signature=_require_encoded(document["signature"], "signature", 64),
        )


@dataclass(frozen=True)
class PairingAcceptance:
    version: int
    pairing_id: str
    inviter_device_id: str
    receiver: DevicePublicIdentity
    accepted_at_ms: int
    proof: str
    signature: str

    def proof_dict(self) -> dict[str, object]:
        return {
            "version": self.version,
            "pairing_id": self.pairing_id,
            "inviter_device_id": self.inviter_device_id,
            "receiver": self.receiver.to_dict(),
            "accepted_at_ms": self.accepted_at_ms,
        }

    def unsigned_dict(self) -> dict[str, object]:
        return {**self.proof_dict(), "proof": self.proof}

    def to_dict(self) -> dict[str, object]:
        return {**self.unsigned_dict(), "signature": self.signature}

    def to_json(self) -> str:
        return _canonical_json(self.to_dict()).decode()

    @classmethod
    def from_json(cls, value: str) -> PairingAcceptance:
        document = _parse_json_object(value, "pairing acceptance")
        if set(document) != {
            "version",
            "pairing_id",
            "inviter_device_id",
            "receiver",
            "accepted_at_ms",
            "proof",
            "signature",
        }:
            raise PairingError("Invalid pairing acceptance fields.")
        receiver = document["receiver"]
        if not isinstance(receiver, dict):
            raise PairingError("Invalid pairing receiver identity.")
        return cls(
            version=_require_version(document["version"]),
            pairing_id=_require_pairing_id(document["pairing_id"]),
            inviter_device_id=_require_device_id(document["inviter_device_id"]),
            receiver=DevicePublicIdentity.from_dict(receiver),
            accepted_at_ms=_require_timestamp(document["accepted_at_ms"], "acceptance"),
            proof=_require_encoded(document["proof"], "pairing proof", 32),
            signature=_require_encoded(document["signature"], "signature", 64),
        )


def create_pairing_invitation(
    inviter: DevicePrivateIdentity,
    *,
    ttl_seconds: int = DEFAULT_PAIRING_TTL_SECONDS,
    now_ms: int | None = None,
) -> PairingInvitation:
    if (
        isinstance(ttl_seconds, bool)
        or not isinstance(ttl_seconds, int)
        or ttl_seconds <= 0
        or ttl_seconds > MAX_PAIRING_TTL_SECONDS
    ):
        raise PairingError("Pairing TTL is out of range.")
    created_at = _now_ms(now_ms)
    pairing_id = uuid.uuid4().hex
    expires_at_ms = created_at + ttl_seconds * 1000
    inviter_public = inviter.public_identity()
    secret = _encode(os.urandom(32))
    unsigned: dict[str, object] = {
        "version": PAIRING_VERSION,
        "pairing_id": pairing_id,
        "expires_at_ms": expires_at_ms,
        "inviter": inviter_public.to_dict(),
        "secret": secret,
    }
    signature = _sign(inviter, unsigned)
    return PairingInvitation(
        version=PAIRING_VERSION,
        pairing_id=pairing_id,
        expires_at_ms=expires_at_ms,
        inviter=inviter_public,
        secret=secret,
        signature=signature,
    )


def verify_pairing_invitation(
    invitation: PairingInvitation,
    *,
    now_ms: int | None = None,
) -> None:
    _require_version(invitation.version)
    _require_pairing_id(invitation.pairing_id)
    _require_encoded(invitation.secret, "pairing secret", 32)
    _verify_signature(
        invitation.inviter,
        invitation.unsigned_dict(),
        invitation.signature,
    )
    if _now_ms(now_ms) > invitation.expires_at_ms:
        raise PairingExpiredError("Pairing invitation expired.")


def pairing_safety_code(
    invitation: PairingInvitation,
    receiver: DevicePublicIdentity,
) -> str:
    secret = _decode(invitation.secret, "pairing secret", expected_length=32)
    identities = sorted(
        (
            _canonical_json(invitation.inviter.to_dict()),
            _canonical_json(receiver.to_dict()),
        )
    )
    digest = hashlib.sha256(
        PAIRING_DOMAIN + b"/safety\0" + secret + b"\0".join(identities)
    ).digest()
    number = int.from_bytes(digest[:8], "big") % 10_000_000_000
    digits = f"{number:010d}"
    return f"{digits[:5]}-{digits[5:]}"


def create_pairing_acceptance(
    invitation: PairingInvitation,
    receiver: DevicePrivateIdentity,
    *,
    confirmed_safety_code: str,
    now_ms: int | None = None,
) -> PairingAcceptance:
    accepted_at = _now_ms(now_ms)
    verify_pairing_invitation(invitation, now_ms=accepted_at)
    expected_code = pairing_safety_code(invitation, receiver.public_identity())
    if not hmac.compare_digest(confirmed_safety_code, expected_code):
        raise PairingAuthenticationError("Pairing safety code was not confirmed.")
    proof_fields: dict[str, object] = {
        "version": PAIRING_VERSION,
        "pairing_id": invitation.pairing_id,
        "inviter_device_id": invitation.inviter.device_id,
        "receiver": receiver.public_identity().to_dict(),
        "accepted_at_ms": accepted_at,
    }
    secret = _decode(invitation.secret, "pairing secret", expected_length=32)
    proof = hmac.new(
        secret,
        PAIRING_DOMAIN + b"/accept\0" + _canonical_json(proof_fields),
        hashlib.sha256,
    ).digest()
    unsigned = {**proof_fields, "proof": _encode(proof)}
    return PairingAcceptance(
        version=PAIRING_VERSION,
        pairing_id=invitation.pairing_id,
        inviter_device_id=invitation.inviter.device_id,
        receiver=receiver.public_identity(),
        accepted_at_ms=accepted_at,
        proof=str(unsigned["proof"]),
        signature=_sign(receiver, unsigned),
    )


def verify_pairing_acceptance(
    invitation: PairingInvitation,
    acceptance: PairingAcceptance,
    *,
    confirmed_safety_code: str,
    now_ms: int | None = None,
) -> DevicePublicIdentity:
    checked_at = _now_ms(now_ms)
    verify_pairing_invitation(invitation, now_ms=checked_at)
    if acceptance.pairing_id != invitation.pairing_id:
        raise PairingAuthenticationError("Pairing acceptance has another ID.")
    if acceptance.inviter_device_id != invitation.inviter.device_id:
        raise PairingAuthenticationError("Pairing acceptance targets another device.")
    if acceptance.accepted_at_ms > invitation.expires_at_ms:
        raise PairingExpiredError("Pairing acceptance was created after expiry.")
    expected_code = pairing_safety_code(invitation, acceptance.receiver)
    if not hmac.compare_digest(confirmed_safety_code, expected_code):
        raise PairingAuthenticationError("Pairing safety code was not confirmed.")
    secret = _decode(invitation.secret, "pairing secret", expected_length=32)
    expected_proof = hmac.new(
        secret,
        PAIRING_DOMAIN + b"/accept\0" + _canonical_json(acceptance.proof_dict()),
        hashlib.sha256,
    ).digest()
    if not hmac.compare_digest(
        _decode(acceptance.proof, "pairing proof", expected_length=32),
        expected_proof,
    ):
        raise PairingAuthenticationError("Pairing acceptance proof is invalid.")
    _verify_signature(
        acceptance.receiver,
        acceptance.unsigned_dict(),
        acceptance.signature,
    )
    return acceptance.receiver


def _sign(identity: DevicePrivateIdentity, value: dict[str, object]) -> str:
    key = ed25519.Ed25519PrivateKey.from_private_bytes(identity.signing_private_key)
    return _encode(key.sign(_canonical_json(value)))


def _verify_signature(
    identity: DevicePublicIdentity,
    value: dict[str, object],
    signature: str,
) -> None:
    key = ed25519.Ed25519PublicKey.from_public_bytes(identity.signing_public_key)
    try:
        key.verify(
            _decode(signature, "signature", expected_length=64),
            _canonical_json(value),
        )
    except InvalidSignature as exc:
        raise PairingAuthenticationError("Pairing signature is invalid.") from exc


def _parse_json_object(value: str, label: str) -> dict[str, Any]:
    try:
        document = json.loads(value)
    except (json.JSONDecodeError, TypeError) as exc:
        raise PairingError(f"Invalid {label} JSON.") from exc
    if not isinstance(document, dict):
        raise PairingError(f"Invalid {label} object.")
    return document


def _canonical_json(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode()


def _encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _decode(value: object, label: str, *, expected_length: int) -> bytes:
    text = _require_text(value, label)
    try:
        decoded = base64.b64decode(
            text + "=" * (-len(text) % 4),
            altchars=b"-_",
            validate=True,
        )
    except (binascii.Error, ValueError) as exc:
        raise PairingError(f"Invalid {label} encoding.") from exc
    if len(decoded) != expected_length:
        raise PairingError(f"Invalid {label} length.")
    return decoded


def _require_encoded(value: object, label: str, length: int) -> str:
    text = _require_text(value, label)
    _decode(text, label, expected_length=length)
    return text


def _require_text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value or "\x00" in value:
        raise PairingError(f"Invalid {label}.")
    return value


def _require_version(value: object) -> int:
    if value != PAIRING_VERSION:
        raise PairingError(f"Unsupported pairing version: {value!r}.")
    return PAIRING_VERSION


def _require_pairing_id(value: object) -> str:
    text = _require_text(value, "pairing ID")
    if len(text) != 32 or any(character not in "0123456789abcdef" for character in text):
        raise PairingError("Invalid pairing ID.")
    return text


def _require_device_id(value: object) -> str:
    text = _require_text(value, "device ID")
    if len(text) != 32 or any(character not in "0123456789abcdef" for character in text):
        raise PairingError("Invalid device ID.")
    return text


def _require_timestamp(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise PairingError(f"Invalid pairing {label} timestamp.")
    return value


def _now_ms(value: int | None) -> int:
    return _require_timestamp(
        int(time.time() * 1000) if value is None else value,
        "event",
    )
