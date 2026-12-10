from __future__ import annotations

import os
import stat
from pathlib import Path

from .sync_relay_auth import IssuedRelayCredential, SQLiteRelayCredentialStore
from .sync_relay_server import RelayServerPaths, initialize_relay_server


class RelayAdministrationError(RuntimeError):
    pass


def issue_relay_credential(
    *,
    root: Path,
    device_id: str,
    label: str,
    output: Path,
) -> IssuedRelayCredential:
    paths = initialize_relay_server(root)
    destination = output.expanduser().absolute()
    _prepare_private_parent(destination.parent)
    issued = SQLiteRelayCredentialStore(paths.credentials).issue(
        device_id,
        label=label,
    )
    try:
        _write_secret_exclusive(destination, issued.token)
    except Exception:
        SQLiteRelayCredentialStore(paths.credentials).revoke(
            issued.credential.credential_id
        )
        raise
    return issued


def revoke_relay_credential(*, root: Path, credential_id: str) -> str:
    paths = RelayServerPaths.for_root(root)
    if not paths.credentials.is_file():
        raise RelayAdministrationError("Relay credential store was not initialized.")
    revoked = SQLiteRelayCredentialStore(paths.credentials).revoke(credential_id)
    return revoked.credential_id


def _prepare_private_parent(parent: Path) -> None:
    if parent.is_symlink():
        raise RelayAdministrationError("Credential output directory is unsafe.")
    if not parent.exists():
        parent.mkdir(mode=0o700, parents=True)
        os.chmod(parent, 0o700)
    metadata = parent.stat()
    if not stat.S_ISDIR(metadata.st_mode) or stat.S_IMODE(metadata.st_mode) & 0o077:
        raise RelayAdministrationError("Credential output directory permissions are unsafe.")


def _write_secret_exclusive(path: Path, token: str) -> None:
    descriptor: int | None = None
    try:
        descriptor = os.open(
            path,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
            0o600,
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            descriptor = None
            stream.write(token + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(path, 0o600)
    except FileExistsError as exc:
        raise RelayAdministrationError("Credential output file already exists.") from exc
    except OSError as exc:
        raise RelayAdministrationError("Unable to write credential output file.") from exc
    finally:
        if descriptor is not None:
            os.close(descriptor)
