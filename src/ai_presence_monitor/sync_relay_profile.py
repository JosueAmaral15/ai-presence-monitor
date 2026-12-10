from __future__ import annotations

import base64
import binascii
import json
import os
import stat
import uuid
from dataclasses import dataclass
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from .sync_errors import SyncConfigurationError
from .sync_relay import DEVICE_ID
from .sync_relay_auth import TOKEN_PATTERN
from .sync_relay_http_client import RelayHttpTransport

RELAY_PROFILE_VERSION = 1
MIN_PROFILE_PASSPHRASE_LENGTH = 12
MAX_PROFILE_PASSPHRASE_BYTES = 1024
MAX_RELAY_PROFILE_BYTES = 64 * 1024


class SyncRelayProfileError(SyncConfigurationError):
    pass


class RelayProfileAlreadyExistsError(SyncRelayProfileError):
    pass


class RelayProfileAuthenticationError(SyncRelayProfileError):
    pass


class UnsafeRelayProfilePathError(SyncRelayProfileError):
    pass


@dataclass(frozen=True)
class RelayProfileKdf:
    n: int = 2**15
    r: int = 8
    p: int = 3

    def __post_init__(self) -> None:
        if self.n < 2 or self.n & (self.n - 1):
            raise SyncRelayProfileError("Relay profile scrypt N is invalid.")
        if self.r <= 0 or self.p <= 0:
            raise SyncRelayProfileError("Relay profile scrypt parameters are invalid.")


@dataclass(frozen=True)
class SyncRelayProfile:
    origin: str
    device_id: str
    token: str

    def __post_init__(self) -> None:
        if not isinstance(self.device_id, str) or DEVICE_ID.fullmatch(self.device_id) is None:
            raise SyncRelayProfileError("Relay profile device ID is invalid.")
        if not isinstance(self.token, str) or TOKEN_PATTERN.fullmatch(self.token) is None:
            raise SyncRelayProfileError("Relay profile credential is invalid.")
        try:
            RelayHttpTransport(
                self.origin,
                self.token,
                device_id=self.device_id,
            )
        except (TypeError, ValueError, RuntimeError) as exc:
            raise SyncRelayProfileError("Relay profile HTTPS origin is invalid.") from exc

    def sanitized(self) -> dict[str, object]:
        return {
            "version": RELAY_PROFILE_VERSION,
            "origin": self.origin,
            "device_id": self.device_id,
            "credential_present": True,
        }


class EncryptedRelayProfileStore:
    def __init__(
        self,
        path: Path,
        *,
        parameters: RelayProfileKdf | None = None,
    ):
        self.path = path.expanduser()
        self.parameters = parameters or RelayProfileKdf()

    def save(
        self,
        profile: SyncRelayProfile,
        passphrase: str,
        *,
        replace_existing: bool = False,
    ) -> None:
        if not isinstance(profile, SyncRelayProfile):
            raise SyncRelayProfileError("Relay profile is invalid.")
        password = _passphrase_bytes(passphrase)
        salt = os.urandom(16)
        nonce = os.urandom(12)
        header: dict[str, object] = {
            "version": RELAY_PROFILE_VERSION,
            "kdf": {
                "name": "scrypt",
                "n": self.parameters.n,
                "r": self.parameters.r,
                "p": self.parameters.p,
                "salt": _encode(salt),
            },
            "cipher": {"name": "aes-256-gcm", "nonce": _encode(nonce)},
        }
        plaintext = _canonical_json(
            {
                "origin": profile.origin,
                "device_id": profile.device_id,
                "token": profile.token,
            }
        )
        key = _derive_key(password, salt, self.parameters)
        ciphertext = AESGCM(key).encrypt(nonce, plaintext, _canonical_json(header))
        document = {**header, "ciphertext": _encode(ciphertext)}
        _atomic_private_write(
            self.path,
            _canonical_json(document) + b"\n",
            replace_existing=replace_existing,
        )

    def load(self, passphrase: str) -> SyncRelayProfile:
        document = _read_private_json(self.path)
        if set(document) != {"version", "kdf", "cipher", "ciphertext"}:
            raise SyncRelayProfileError("Invalid relay profile fields.")
        if document["version"] != RELAY_PROFILE_VERSION:
            raise SyncRelayProfileError("Unsupported relay profile version.")
        parameters, salt = _parse_kdf(document["kdf"])
        nonce = _parse_cipher(document["cipher"])
        header: dict[str, object] = {
            "version": RELAY_PROFILE_VERSION,
            "kdf": document["kdf"],
            "cipher": document["cipher"],
        }
        key = _derive_key(_passphrase_bytes(passphrase), salt, parameters)
        try:
            plaintext = AESGCM(key).decrypt(
                nonce,
                _decode(document["ciphertext"], "ciphertext"),
                _canonical_json(header),
            )
        except InvalidTag as exc:
            raise RelayProfileAuthenticationError(
                "Relay profile passphrase or ciphertext is invalid."
            ) from exc
        try:
            payload = json.loads(plaintext)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RelayProfileAuthenticationError("Relay profile is invalid.") from exc
        if not isinstance(payload, dict) or set(payload) != {
            "origin",
            "device_id",
            "token",
        }:
            raise RelayProfileAuthenticationError("Relay profile is invalid.")
        try:
            return SyncRelayProfile(
                origin=payload["origin"],
                device_id=payload["device_id"],
                token=payload["token"],
            )
        except (TypeError, SyncRelayProfileError) as exc:
            raise RelayProfileAuthenticationError("Relay profile is invalid.") from exc

    def remove(self) -> None:
        _validate_private_path(self.path)
        parent = self.path.parent
        try:
            self.path.unlink()
            descriptor = os.open(parent, os.O_RDONLY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
        except OSError as exc:
            raise SyncRelayProfileError("Unable to remove relay profile.") from exc


def _passphrase_bytes(value: str) -> bytes:
    if not isinstance(value, str) or len(value) < MIN_PROFILE_PASSPHRASE_LENGTH:
        raise SyncRelayProfileError(
            "Relay profile passphrase must contain at least "
            f"{MIN_PROFILE_PASSPHRASE_LENGTH} characters."
        )
    encoded = value.encode("utf-8")
    if len(encoded) > MAX_PROFILE_PASSPHRASE_BYTES:
        raise SyncRelayProfileError("Relay profile passphrase is too long.")
    return encoded


def _derive_key(password: bytes, salt: bytes, parameters: RelayProfileKdf) -> bytes:
    return Scrypt(
        salt=salt,
        length=32,
        n=parameters.n,
        r=parameters.r,
        p=parameters.p,
    ).derive(password)


def _parse_kdf(value: object) -> tuple[RelayProfileKdf, bytes]:
    if not isinstance(value, dict) or set(value) != {"name", "n", "r", "p", "salt"}:
        raise SyncRelayProfileError("Invalid relay profile KDF.")
    if value["name"] != "scrypt":
        raise SyncRelayProfileError("Unsupported relay profile KDF.")
    for field in ("n", "r", "p"):
        if isinstance(value[field], bool) or not isinstance(value[field], int):
            raise SyncRelayProfileError("Invalid relay profile KDF.")
    parameters = RelayProfileKdf(n=value["n"], r=value["r"], p=value["p"])
    return parameters, _decode(value["salt"], "salt", expected_length=16)


def _parse_cipher(value: object) -> bytes:
    if not isinstance(value, dict) or set(value) != {"name", "nonce"}:
        raise SyncRelayProfileError("Invalid relay profile cipher.")
    if value["name"] != "aes-256-gcm":
        raise SyncRelayProfileError("Unsupported relay profile cipher.")
    return _decode(value["nonce"], "nonce", expected_length=12)


def _read_private_json(path: Path) -> dict[str, object]:
    _validate_private_path(path)
    try:
        content = path.read_bytes()
    except OSError as exc:
        raise SyncRelayProfileError("Unable to read relay profile.") from exc
    if not content or len(content) > MAX_RELAY_PROFILE_BYTES:
        raise SyncRelayProfileError("Relay profile has invalid size.")
    try:
        value = json.loads(content)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SyncRelayProfileError("Relay profile is invalid JSON.") from exc
    if not isinstance(value, dict):
        raise SyncRelayProfileError("Relay profile must be a JSON object.")
    return value


def _validate_private_path(path: Path) -> None:
    try:
        metadata = path.lstat()
    except FileNotFoundError as exc:
        raise SyncRelayProfileError("Relay profile does not exist.") from exc
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISREG(metadata.st_mode):
        raise UnsafeRelayProfilePathError("Relay profile path is unsafe.")
    if stat.S_IMODE(metadata.st_mode) & 0o077:
        raise UnsafeRelayProfilePathError(
            "Relay profile must not be accessible by group or others."
        )


def _atomic_private_write(path: Path, content: bytes, *, replace_existing: bool) -> None:
    parent = path.parent
    parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if parent.is_symlink() or path.is_symlink():
        raise UnsafeRelayProfilePathError("Relay profile path is unsafe.")
    if path.exists() and not replace_existing:
        raise RelayProfileAlreadyExistsError(
            "Relay profile already exists; use explicit replacement."
        )
    temporary = parent / f".{path.name}.{uuid.uuid4().hex}.tmp"
    descriptor: int | None = None
    try:
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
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
                raise RelayProfileAlreadyExistsError(
                    "Relay profile already exists; use explicit replacement."
                ) from exc
            temporary.unlink()
        path.chmod(0o600)
        directory_descriptor = os.open(parent, os.O_RDONLY)
        try:
            os.fsync(directory_descriptor)
        finally:
            os.close(directory_descriptor)
    except OSError as exc:
        raise SyncRelayProfileError("Unable to write relay profile.") from exc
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
    if not isinstance(value, str) or not value:
        raise SyncRelayProfileError(f"Invalid relay profile {label}.")
    try:
        decoded = base64.b64decode(
            value + "=" * (-len(value) % 4),
            altchars=b"-_",
            validate=True,
        )
    except (binascii.Error, ValueError) as exc:
        raise SyncRelayProfileError(f"Invalid relay profile {label}.") from exc
    if expected_length is not None and len(decoded) != expected_length:
        raise SyncRelayProfileError(f"Invalid relay profile {label}.")
    return decoded
