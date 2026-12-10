from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from pathlib import Path

from .sync_relay import RelayPolicy, RelayService
from .sync_relay_auth import SQLiteRelayCredentialStore
from .sync_relay_http import RelayHttpApplication, RelayHttpPolicy
from .sync_relay_rate_limit import SQLiteRelayRateLimitStore
from .sync_relay_sqlite import SQLiteRelayRepository

RELAY_STATE_DIR_ENV = "AI_PRESENCE_RELAY_STATE_DIR"


class RelayServerConfigurationError(RuntimeError):
    pass


@dataclass(frozen=True)
class RelayServerPaths:
    root: Path
    envelopes: Path
    credentials: Path
    rate_limits: Path

    @classmethod
    def for_root(cls, root: Path) -> RelayServerPaths:
        expanded = root.expanduser()
        if not expanded.is_absolute():
            raise RelayServerConfigurationError(
                "Relay server root must be an absolute path."
            )
        resolved = expanded.absolute()
        return cls(
            root=resolved,
            envelopes=resolved / "relay" / "envelopes.db",
            credentials=resolved / "auth" / "credentials.db",
            rate_limits=resolved / "rate" / "limits.db",
        )

    def sanitized(self) -> dict[str, str]:
        return {
            "root": str(self.root),
            "envelopes": str(self.envelopes),
            "credentials": str(self.credentials),
            "rate_limits": str(self.rate_limits),
        }


def initialize_relay_server(root: Path) -> RelayServerPaths:
    paths = RelayServerPaths.for_root(root)
    _prepare_private_root(paths.root)
    SQLiteRelayRepository(paths.envelopes)
    SQLiteRelayCredentialStore(paths.credentials)
    SQLiteRelayRateLimitStore(paths.rate_limits)
    return paths


def create_relay_application(
    root: Path,
    *,
    relay_policy: RelayPolicy | None = None,
    http_policy: RelayHttpPolicy | None = None,
) -> RelayHttpApplication:
    paths = initialize_relay_server(root)
    return RelayHttpApplication(
        relay=RelayService(
            SQLiteRelayRepository(paths.envelopes),
            policy=relay_policy,
        ),
        credentials=SQLiteRelayCredentialStore(paths.credentials),
        rate_limits=SQLiteRelayRateLimitStore(paths.rate_limits),
        policy=http_policy,
    )


def create_relay_application_from_environment() -> RelayHttpApplication:
    raw_root = os.environ.get(RELAY_STATE_DIR_ENV)
    if not raw_root:
        raise RelayServerConfigurationError(
            f"{RELAY_STATE_DIR_ENV} must contain an absolute private path."
        )
    return create_relay_application(Path(raw_root))


def _prepare_private_root(root: Path) -> None:
    if root.is_symlink():
        raise RelayServerConfigurationError("Relay server root is unsafe.")
    if root.exists():
        metadata = root.stat()
        if not stat.S_ISDIR(metadata.st_mode) or stat.S_IMODE(metadata.st_mode) & 0o077:
            raise RelayServerConfigurationError("Relay server root permissions are unsafe.")
        return
    try:
        root.mkdir(mode=0o700, parents=True)
        os.chmod(root, 0o700)
    except OSError as exc:
        raise RelayServerConfigurationError("Unable to create relay server root.") from exc
