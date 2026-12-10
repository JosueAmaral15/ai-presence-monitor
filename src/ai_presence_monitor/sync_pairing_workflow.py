from __future__ import annotations

import os
import stat
import uuid
from pathlib import Path

from .sync_errors import SyncConfigurationError
from .sync_identity import PairingCommitStore, PairingReplayStore, TrustedPeerStore
from .sync_pairing_coordinator import PairingCommitCoordinator
from .sync_runtime import SyncRuntimePaths

MAX_PAIRING_ARTIFACT_BYTES = 64 * 1024


class PairingArtifactError(SyncConfigurationError):
    pass


def write_pairing_artifact(
    path: Path,
    content: str,
    *,
    replace_existing: bool = False,
) -> None:
    target = path.expanduser()
    if not isinstance(content, str) or not content or "\x00" in content:
        raise PairingArtifactError("Pairing artifact content is invalid.")
    encoded = (content.rstrip("\n") + "\n").encode("utf-8")
    if len(encoded) > MAX_PAIRING_ARTIFACT_BYTES:
        raise PairingArtifactError("Pairing artifact exceeds the size limit.")
    parent = target.parent
    parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if parent.is_symlink() or target.is_symlink():
        raise PairingArtifactError("Pairing artifact path is unsafe.")
    if target.exists() and not replace_existing:
        raise PairingArtifactError(
            "Pairing artifact already exists; use explicit replacement."
        )
    temporary = parent / f".{target.name}.{uuid.uuid4().hex}.tmp"
    descriptor: int | None = None
    try:
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as handle:
            descriptor = None
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        if replace_existing:
            os.replace(temporary, target)
        else:
            try:
                os.link(temporary, target)
            except FileExistsError as exc:
                raise PairingArtifactError(
                    "Pairing artifact already exists; use explicit replacement."
                ) from exc
            temporary.unlink()
        target.chmod(0o600)
        directory_descriptor = os.open(parent, os.O_RDONLY)
        try:
            os.fsync(directory_descriptor)
        finally:
            os.close(directory_descriptor)
    except OSError as exc:
        raise PairingArtifactError("Unable to write pairing artifact.") from exc
    finally:
        if descriptor is not None:
            os.close(descriptor)
        temporary.unlink(missing_ok=True)


def read_pairing_artifact(path: Path) -> str:
    target = path.expanduser()
    try:
        metadata = target.lstat()
    except FileNotFoundError as exc:
        raise PairingArtifactError("Pairing artifact does not exist.") from exc
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISREG(metadata.st_mode):
        raise PairingArtifactError("Pairing artifact path is unsafe.")
    if stat.S_IMODE(metadata.st_mode) & 0o077:
        raise PairingArtifactError(
            "Pairing artifact must not be accessible by group or others."
        )
    if metadata.st_size <= 0 or metadata.st_size > MAX_PAIRING_ARTIFACT_BYTES:
        raise PairingArtifactError("Pairing artifact has invalid size.")
    try:
        content = target.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise PairingArtifactError("Unable to read pairing artifact.") from exc
    if not content.strip() or "\x00" in content:
        raise PairingArtifactError("Pairing artifact content is invalid.")
    return content.strip()


def build_pairing_coordinator(paths: SyncRuntimePaths) -> PairingCommitCoordinator:
    return PairingCommitCoordinator(
        peers=TrustedPeerStore(paths.peers),
        replay=PairingReplayStore(paths.pairing_replay),
        pending=PairingCommitStore(paths.pairing_pending),
        lock_path=paths.pairing_lock,
    )
