from __future__ import annotations

from dataclasses import dataclass

from .config import AppConfig
from .store import PresenceStore
from .sync_errors import SyncConfigurationError
from .sync_runtime import SyncRuntimeFactory, SyncRuntimePaths


@dataclass(frozen=True)
class GuiSyncSummary:
    uploaded_count: int
    imported_count: int
    acknowledged_count: int
    merged_count: int
    new_projection_count: int
    more_available: bool


def run_authorized_gui_sync(
    config: AppConfig,
    *,
    identity_passphrase: str,
    relay_profile_passphrase: str,
    authorized: bool,
    push_limit: int = 100,
    pull_limit: int = 100,
    merge_limit: int = 100,
) -> GuiSyncSummary:
    if not authorized:
        raise SyncConfigurationError(
            "A GUI synchronization cycle requires an explicit user action."
        )
    limits = (push_limit, pull_limit, merge_limit)
    if any(isinstance(value, bool) or not 1 <= value <= 1_000 for value in limits):
        raise SyncConfigurationError("Synchronization limits must be between 1 and 1000.")
    if not identity_passphrase or not relay_profile_passphrase:
        raise SyncConfigurationError("Enter both local synchronization passphrases.")
    try:
        service = SyncRuntimeFactory(SyncRuntimePaths.for_user()).build(
            chat_store=PresenceStore(config.db_path),
            identity_passphrase=identity_passphrase,
            relay_profile_passphrase=relay_profile_passphrase,
        )
        result = service.run_once(
            push_limit=push_limit,
            pull_limit=pull_limit,
            merge_limit=merge_limit,
        )
    except SyncConfigurationError:
        raise
    except RuntimeError as exc:
        raise SyncConfigurationError(str(exc)) from exc
    return GuiSyncSummary(
        uploaded_count=len(result.push.uploaded),
        imported_count=len(result.pull.imported),
        acknowledged_count=result.pull.acknowledged_count,
        merged_count=len(result.merged),
        new_projection_count=sum(item.imported for item in result.merged),
        more_available=result.pull.next_cursor is not None,
    )
