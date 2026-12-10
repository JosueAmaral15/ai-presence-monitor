from __future__ import annotations

import base64
import binascii
import hashlib
import json
import os
import stat
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from .sync_crypto import (
    DevicePrivateIdentity,
    DevicePublicIdentity,
    InvalidSyncEnvelopeError,
)
from .sync_errors import SyncConfigurationError

KEYSTORE_VERSION = 1
PEER_REGISTRY_VERSION = 1
PAIRING_REPLAY_VERSION = 1
PAIRING_COMMIT_VERSION = 1
MIN_DEVICE_PASSPHRASE_LENGTH = 12
MAX_DEVICE_PASSPHRASE_BYTES = 1024
MAX_IDENTITY_FILE_BYTES = 64 * 1024
MAX_PEER_REGISTRY_BYTES = 1024 * 1024


class SyncIdentityError(SyncConfigurationError):
    pass


class IdentityAlreadyExistsError(SyncIdentityError):
    pass


class IdentityAuthenticationError(SyncIdentityError):
    pass


class UnsafeIdentityPathError(SyncIdentityError):
    pass


@dataclass(frozen=True)
class ScryptParameters:
    n: int = 2**15
    r: int = 8
    p: int = 3

    def __post_init__(self) -> None:
        if self.n < 2 or self.n & (self.n - 1):
            raise SyncIdentityError("scrypt N must be a power of two.")
        if self.r <= 0 or self.p <= 0:
            raise SyncIdentityError("scrypt r and p must be positive.")


@dataclass(frozen=True)
class TrustedPeer:
    identity: DevicePublicIdentity
    display_name: str
    approved_at_ms: int
    revoked_at_ms: int | None = None

    @property
    def active(self) -> bool:
        return self.revoked_at_ms is None

    def to_dict(self) -> dict[str, object]:
        return {
            "identity": self.identity.to_dict(),
            "display_name": self.display_name,
            "approved_at_ms": self.approved_at_ms,
            "revoked_at_ms": self.revoked_at_ms,
        }

    @classmethod
    def from_dict(cls, value: object) -> TrustedPeer:
        if not isinstance(value, dict) or set(value) != {
            "identity",
            "display_name",
            "approved_at_ms",
            "revoked_at_ms",
        }:
            raise SyncIdentityError("Invalid trusted peer record.")
        identity = value["identity"]
        if not isinstance(identity, dict):
            raise SyncIdentityError("Invalid trusted peer identity.")
        approved = _require_timestamp(value["approved_at_ms"], "approval")
        revoked_value = value["revoked_at_ms"]
        revoked = (
            None
            if revoked_value is None
            else _require_timestamp(revoked_value, "revocation")
        )
        if revoked is not None and revoked < approved:
            raise SyncIdentityError("Peer revocation predates approval.")
        return cls(
            identity=DevicePublicIdentity.from_dict(identity),
            display_name=_require_display_name(value["display_name"]),
            approved_at_ms=approved,
            revoked_at_ms=revoked,
        )


@dataclass(frozen=True)
class PendingPairingCommit:
    pairing_id: str
    role: str
    peer_identity: DevicePublicIdentity
    display_name: str
    approved_at_ms: int

    def __post_init__(self) -> None:
        _require_pairing_id(self.pairing_id)
        if self.role not in {"inviter", "receiver"}:
            raise SyncIdentityError("Invalid pending pairing role.")
        _require_display_name(self.display_name)
        _require_timestamp(self.approved_at_ms, "approval")

    def to_dict(self) -> dict[str, object]:
        return {
            "pairing_id": self.pairing_id,
            "role": self.role,
            "peer_identity": self.peer_identity.to_dict(),
            "display_name": self.display_name,
            "approved_at_ms": self.approved_at_ms,
        }

    @classmethod
    def from_dict(cls, value: object) -> PendingPairingCommit:
        if not isinstance(value, dict) or set(value) != {
            "pairing_id",
            "role",
            "peer_identity",
            "display_name",
            "approved_at_ms",
        }:
            raise SyncIdentityError("Invalid pending pairing commit fields.")
        identity = value["peer_identity"]
        if not isinstance(identity, dict):
            raise SyncIdentityError("Invalid pending pairing peer identity.")
        try:
            peer_identity = DevicePublicIdentity.from_dict(identity)
        except InvalidSyncEnvelopeError as exc:
            raise SyncIdentityError("Invalid pending pairing peer identity.") from exc
        return cls(
            pairing_id=_require_pairing_id(value["pairing_id"]),
            role=_require_string(value["role"], "pending pairing role"),
            peer_identity=peer_identity,
            display_name=_require_display_name(value["display_name"]),
            approved_at_ms=_require_timestamp(value["approved_at_ms"], "approval"),
        )


class EncryptedDeviceIdentityStore:
    def __init__(
        self,
        path: Path,
        *,
        parameters: ScryptParameters | None = None,
    ):
        self.path = path.expanduser()
        self.parameters = parameters or ScryptParameters()

    def create(
        self,
        passphrase: str,
        *,
        identity: DevicePrivateIdentity | None = None,
    ) -> DevicePrivateIdentity:
        if self.path.exists() or self.path.is_symlink():
            raise IdentityAlreadyExistsError(
                "Device identity already exists; refusing to replace it."
            )
        password = _passphrase_bytes(passphrase)
        device = identity or DevicePrivateIdentity.generate()
        salt = os.urandom(16)
        nonce = os.urandom(12)
        kdf = {
            "name": "scrypt",
            "n": self.parameters.n,
            "r": self.parameters.r,
            "p": self.parameters.p,
            "salt": _encode(salt),
        }
        header: dict[str, object] = {
            "version": KEYSTORE_VERSION,
            "device_id": device.device_id,
            "kdf": kdf,
            "cipher": {"name": "aes-256-gcm", "nonce": _encode(nonce)},
        }
        plaintext = _canonical_json(
            {
                "device_id": device.device_id,
                "encryption_private_key": _encode(device.encryption_private_key),
                "signing_private_key": _encode(device.signing_private_key),
            }
        )
        key = _derive_key(password, salt, self.parameters)
        ciphertext = AESGCM(key).encrypt(nonce, plaintext, _canonical_json(header))
        document = {**header, "ciphertext": _encode(ciphertext)}
        _atomic_private_write(
            self.path,
            _canonical_json(document) + b"\n",
            replace_existing=False,
        )
        return device

    def load(self, passphrase: str) -> DevicePrivateIdentity:
        document = _read_private_json(self.path, MAX_IDENTITY_FILE_BYTES)
        if set(document) != {
            "version",
            "device_id",
            "kdf",
            "cipher",
            "ciphertext",
        }:
            raise SyncIdentityError("Invalid device identity fields.")
        if document["version"] != KEYSTORE_VERSION:
            raise SyncIdentityError("Unsupported device identity version.")
        device_id = _require_string(document["device_id"], "device ID")
        kdf = _parse_kdf(document["kdf"])
        cipher = _parse_cipher(document["cipher"])
        header: dict[str, object] = {
            "version": KEYSTORE_VERSION,
            "device_id": device_id,
            "kdf": document["kdf"],
            "cipher": document["cipher"],
        }
        password = _passphrase_bytes(passphrase)
        key = _derive_key(password, kdf[0], kdf[1])
        try:
            plaintext = AESGCM(key).decrypt(
                cipher,
                _decode(document["ciphertext"], "ciphertext"),
                _canonical_json(header),
            )
        except InvalidTag as exc:
            raise IdentityAuthenticationError(
                "Device identity passphrase or ciphertext is invalid."
            ) from exc
        private = _parse_private_identity(plaintext)
        if private.device_id != device_id:
            raise IdentityAuthenticationError("Device identity metadata mismatch.")
        return private


class TrustedPeerStore:
    def __init__(self, path: Path):
        self.path = path.expanduser()

    def list_peers(
        self,
        *,
        include_revoked: bool = True,
    ) -> tuple[TrustedPeer, ...]:
        peers = self._load()
        if not include_revoked:
            peers = [peer for peer in peers if peer.active]
        return tuple(sorted(peers, key=lambda peer: peer.identity.device_id))

    def get(self, device_id: str) -> TrustedPeer | None:
        return next(
            (
                peer
                for peer in self._load()
                if peer.identity.device_id == device_id
            ),
            None,
        )

    def approve(
        self,
        identity: DevicePublicIdentity,
        *,
        display_name: str,
        now_ms: int | None = None,
    ) -> TrustedPeer:
        name = _require_display_name(display_name)
        timestamp = _now_ms(now_ms)
        peers = self._load()
        existing = next(
            (peer for peer in peers if peer.identity.device_id == identity.device_id),
            None,
        )
        if existing is not None:
            if existing.identity != identity:
                raise SyncIdentityError(
                    "Device ID is already associated with different public keys."
                )
            if not existing.active:
                raise SyncIdentityError(
                    "Revoked device requires a new device identity before approval."
                )
            return existing
        peer = TrustedPeer(
            identity=identity,
            display_name=name,
            approved_at_ms=timestamp,
        )
        self._save([*peers, peer])
        return peer

    def revoke(self, device_id: str, *, now_ms: int | None = None) -> TrustedPeer:
        timestamp = _now_ms(now_ms)
        peers = self._load()
        updated: list[TrustedPeer] = []
        revoked: TrustedPeer | None = None
        for peer in peers:
            if peer.identity.device_id != device_id:
                updated.append(peer)
                continue
            if peer.revoked_at_ms is not None:
                revoked = peer
            else:
                revoked = TrustedPeer(
                    identity=peer.identity,
                    display_name=peer.display_name,
                    approved_at_ms=peer.approved_at_ms,
                    revoked_at_ms=max(timestamp, peer.approved_at_ms),
                )
            updated.append(revoked)
        if revoked is None:
            raise SyncIdentityError("Trusted device was not found.")
        self._save(updated)
        return revoked

    def _load(self) -> list[TrustedPeer]:
        if not self.path.exists() and not self.path.is_symlink():
            return []
        document = _read_private_json(self.path, MAX_PEER_REGISTRY_BYTES)
        if set(document) != {"version", "peers"}:
            raise SyncIdentityError("Invalid trusted peer registry fields.")
        if document["version"] != PEER_REGISTRY_VERSION:
            raise SyncIdentityError("Unsupported trusted peer registry version.")
        raw_peers = document["peers"]
        if not isinstance(raw_peers, list):
            raise SyncIdentityError("Trusted peer registry must contain a list.")
        peers = [TrustedPeer.from_dict(value) for value in raw_peers]
        device_ids = [peer.identity.device_id for peer in peers]
        if len(device_ids) != len(set(device_ids)):
            raise SyncIdentityError("Trusted peer registry contains duplicates.")
        return peers

    def _save(self, peers: list[TrustedPeer]) -> None:
        document = {
            "version": PEER_REGISTRY_VERSION,
            "peers": [peer.to_dict() for peer in peers],
        }
        _atomic_private_write(
            self.path,
            _canonical_json(document) + b"\n",
            replace_existing=True,
        )


class PairingReplayStore:
    def __init__(self, path: Path):
        self.path = path.expanduser()

    def is_used(self, pairing_id: str) -> bool:
        return pairing_id in self._load()

    def mark_used(self, pairing_id: str) -> None:
        clean_id = _require_pairing_id(pairing_id)
        used = self._load()
        if clean_id in used:
            raise SyncIdentityError("Pairing invitation was already used.")
        used.add(clean_id)
        _atomic_private_write(
            self.path,
            _canonical_json(
                {"version": PAIRING_REPLAY_VERSION, "used_pairing_ids": sorted(used)}
            )
            + b"\n",
            replace_existing=True,
        )

    def _load(self) -> set[str]:
        if not self.path.exists() and not self.path.is_symlink():
            return set()
        document = _read_private_json(self.path, MAX_PEER_REGISTRY_BYTES)
        if set(document) != {"version", "used_pairing_ids"}:
            raise SyncIdentityError("Invalid pairing replay registry fields.")
        if document["version"] != PAIRING_REPLAY_VERSION:
            raise SyncIdentityError("Unsupported pairing replay registry version.")
        values = document["used_pairing_ids"]
        if not isinstance(values, list):
            raise SyncIdentityError("Pairing replay registry must contain a list.")
        result = {_require_pairing_id(value) for value in values}
        if len(result) != len(values):
            raise SyncIdentityError("Pairing replay registry contains duplicates.")
        return result


class PairingCommitStore:
    def __init__(self, path: Path):
        self.path = path.expanduser()

    def load(self) -> PendingPairingCommit | None:
        if not self.path.exists() and not self.path.is_symlink():
            return None
        document = _read_private_json(self.path, MAX_PEER_REGISTRY_BYTES)
        if set(document) != {"version", "pending"}:
            raise SyncIdentityError("Invalid pending pairing commit document.")
        if document["version"] != PAIRING_COMMIT_VERSION:
            raise SyncIdentityError("Unsupported pending pairing commit version.")
        return PendingPairingCommit.from_dict(document["pending"])

    def stage(self, pending: PendingPairingCommit) -> PendingPairingCommit:
        existing = self.load()
        if existing is not None:
            if existing != pending:
                raise SyncIdentityError("Another pairing commit requires recovery.")
            return existing
        _atomic_private_write(
            self.path,
            _canonical_json(
                {"version": PAIRING_COMMIT_VERSION, "pending": pending.to_dict()}
            )
            + b"\n",
            replace_existing=False,
        )
        return pending

    def clear(self, pairing_id: str) -> None:
        clean_id = _require_pairing_id(pairing_id)
        pending = self.load()
        if pending is None:
            return
        if pending.pairing_id != clean_id:
            raise SyncIdentityError("Pending pairing commit ID does not match.")
        _validate_private_path(self.path)
        try:
            self.path.unlink()
            directory_descriptor = os.open(self.path.parent, os.O_RDONLY)
            try:
                os.fsync(directory_descriptor)
            finally:
                os.close(directory_descriptor)
        except OSError as exc:
            raise SyncIdentityError("Unable to clear pending pairing commit.") from exc


def device_safety_fingerprint(identity: DevicePublicIdentity) -> str:
    digest = hashlib.sha256(_canonical_json(identity.to_dict())).hexdigest()
    return "-".join(digest[index : index + 4] for index in range(0, 20, 4))


def _parse_kdf(value: object) -> tuple[bytes, ScryptParameters]:
    if not isinstance(value, dict) or set(value) != {"name", "n", "r", "p", "salt"}:
        raise SyncIdentityError("Invalid device identity KDF.")
    if value["name"] != "scrypt":
        raise SyncIdentityError("Unsupported device identity KDF.")
    for key in ("n", "r", "p"):
        if isinstance(value[key], bool) or not isinstance(value[key], int):
            raise SyncIdentityError("Invalid scrypt parameter.")
    parameters = ScryptParameters(n=value["n"], r=value["r"], p=value["p"])
    estimated_memory = parameters.n * parameters.r * 128
    if estimated_memory > 128 * 1024 * 1024 or parameters.p > 10:
        raise SyncIdentityError("Device identity KDF exceeds supported limits.")
    return _decode(value["salt"], "salt", expected_length=16), parameters


def _parse_cipher(value: object) -> bytes:
    if not isinstance(value, dict) or set(value) != {"name", "nonce"}:
        raise SyncIdentityError("Invalid device identity cipher.")
    if value["name"] != "aes-256-gcm":
        raise SyncIdentityError("Unsupported device identity cipher.")
    return _decode(value["nonce"], "nonce", expected_length=12)


def _parse_private_identity(plaintext: bytes) -> DevicePrivateIdentity:
    try:
        value = json.loads(plaintext)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise IdentityAuthenticationError("Invalid decrypted device identity.") from exc
    if not isinstance(value, dict) or set(value) != {
        "device_id",
        "encryption_private_key",
        "signing_private_key",
    }:
        raise IdentityAuthenticationError("Invalid decrypted device identity fields.")
    try:
        return DevicePrivateIdentity(
            device_id=_require_string(value["device_id"], "device ID"),
            encryption_private_key=_decode(
                value["encryption_private_key"],
                "encryption private key",
                expected_length=32,
            ),
            signing_private_key=_decode(
                value["signing_private_key"],
                "signing private key",
                expected_length=32,
            ),
        )
    except (InvalidSyncEnvelopeError, SyncIdentityError) as exc:
        raise IdentityAuthenticationError("Invalid decrypted device identity.") from exc


def _derive_key(
    passphrase: bytes,
    salt: bytes,
    parameters: ScryptParameters,
) -> bytes:
    return Scrypt(
        salt=salt,
        length=32,
        n=parameters.n,
        r=parameters.r,
        p=parameters.p,
    ).derive(passphrase)


def _passphrase_bytes(value: str) -> bytes:
    if not isinstance(value, str) or len(value) < MIN_DEVICE_PASSPHRASE_LENGTH:
        raise SyncIdentityError(
            f"Device passphrase must contain at least {MIN_DEVICE_PASSPHRASE_LENGTH} "
            "characters."
        )
    encoded = value.encode("utf-8")
    if len(encoded) > MAX_DEVICE_PASSPHRASE_BYTES:
        raise SyncIdentityError("Device passphrase is too long.")
    return encoded


def _read_private_json(path: Path, maximum: int) -> dict[str, object]:
    _validate_private_path(path)
    try:
        content = path.read_bytes()
    except OSError as exc:
        raise SyncIdentityError("Unable to read synchronization identity file.") from exc
    if not content or len(content) > maximum:
        raise SyncIdentityError("Synchronization identity file has invalid size.")
    try:
        value = json.loads(content)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise SyncIdentityError("Synchronization identity file is invalid JSON.") from exc
    if not isinstance(value, dict):
        raise SyncIdentityError("Synchronization identity file must be an object.")
    return value


def _validate_private_path(path: Path) -> None:
    try:
        metadata = path.lstat()
    except FileNotFoundError as exc:
        raise SyncIdentityError("Synchronization identity file does not exist.") from exc
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISREG(metadata.st_mode):
        raise UnsafeIdentityPathError("Synchronization identity path is unsafe.")
    if stat.S_IMODE(metadata.st_mode) & 0o077:
        raise UnsafeIdentityPathError(
            "Synchronization identity file must not be accessible by group or others."
        )


def _atomic_private_write(path: Path, content: bytes, *, replace_existing: bool) -> None:
    parent = path.parent
    parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if parent.is_symlink():
        raise UnsafeIdentityPathError("Synchronization identity directory is unsafe.")
    if path.is_symlink():
        raise UnsafeIdentityPathError("Synchronization identity path is unsafe.")
    if not replace_existing and path.exists():
        raise IdentityAlreadyExistsError("Synchronization identity file already exists.")
    temporary = parent / f".{path.name}.{uuid.uuid4().hex}.tmp"
    descriptor: int | None = None
    try:
        descriptor = os.open(
            temporary,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600,
        )
        with os.fdopen(descriptor, "wb") as handle:
            descriptor = None
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        if replace_existing:
            os.replace(temporary, path)
        else:
            try:
                os.link(temporary, path)
            except FileExistsError as exc:
                raise IdentityAlreadyExistsError(
                    "Synchronization identity file already exists."
                ) from exc
            temporary.unlink()
        path.chmod(0o600)
        directory_descriptor = os.open(parent, os.O_RDONLY)
        try:
            os.fsync(directory_descriptor)
        finally:
            os.close(directory_descriptor)
    except OSError as exc:
        raise SyncIdentityError("Unable to write synchronization identity file.") from exc
    finally:
        if descriptor is not None:
            os.close(descriptor)
        temporary.unlink(missing_ok=True)


def _canonical_json(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")


def _encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _decode(value: object, label: str, *, expected_length: int | None = None) -> bytes:
    text = _require_string(value, label)
    try:
        decoded = base64.b64decode(
            text + "=" * (-len(text) % 4),
            altchars=b"-_",
            validate=True,
        )
    except (binascii.Error, ValueError) as exc:
        raise SyncIdentityError(f"Invalid {label} encoding.") from exc
    if expected_length is not None and len(decoded) != expected_length:
        raise SyncIdentityError(f"Invalid {label} length.")
    return decoded


def _require_string(value: object, label: str) -> str:
    if not isinstance(value, str) or not value or "\x00" in value:
        raise SyncIdentityError(f"Invalid {label}.")
    return value


def _require_display_name(value: object) -> str:
    name = _require_string(value, "device display name").strip()
    if not name or len(name) > 100 or any(character in name for character in "\r\n"):
        raise SyncIdentityError("Invalid device display name.")
    return name


def _require_pairing_id(value: object) -> str:
    text = _require_string(value, "pairing ID")
    if len(text) != 32 or any(character not in "0123456789abcdef" for character in text):
        raise SyncIdentityError("Invalid pairing ID.")
    return text


def _require_timestamp(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise SyncIdentityError(f"Invalid {label} timestamp.")
    return value


def _now_ms(value: int | None) -> int:
    timestamp = int(time.time() * 1000) if value is None else value
    return _require_timestamp(timestamp, "event")
