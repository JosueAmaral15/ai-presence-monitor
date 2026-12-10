from __future__ import annotations

from dataclasses import dataclass
from typing import Collection

from .store import PresenceStore
from .sync_crypto import DevicePrivateIdentity
from .sync_errors import SyncConfigurationError
from .sync_identity import TrustedPeerStore
from .sync_journal import SyncJournal
from .sync_records import SyncChatRecord

MAX_SYNC_RECIPIENTS = 32


class SyncOperationError(SyncConfigurationError):
    pass


@dataclass(frozen=True)
class EnqueueSyncResult:
    record_id: str
    recipient_count: int
    pending_count: int
    uploaded_count: int


def enqueue_chat_message(
    store: PresenceStore,
    journal: SyncJournal,
    *,
    identity: DevicePrivateIdentity,
    peers: TrustedPeerStore,
    worker_id: str,
    agent_name: str,
    session_id: str,
    message_id: str,
    recipient_device_ids: Collection[str],
) -> EnqueueSyncResult:
    recipients = tuple(recipient_device_ids)
    if not 1 <= len(recipients) <= MAX_SYNC_RECIPIENTS:
        raise SyncOperationError(
            f"Synchronization requires 1..{MAX_SYNC_RECIPIENTS} recipients."
        )
    if len(set(recipients)) != len(recipients):
        raise SyncOperationError("Synchronization recipients contain duplicates.")

    message = store.get_agent_message(message_id)
    if message is None:
        raise SyncOperationError("Chat message was not found in the current scope.")
    conversation = store.get_conversation(message.conversation_id)
    if conversation is None or (
        conversation.worker_id != worker_id
        or conversation.agent_name != agent_name
        or conversation.session_id != session_id
    ):
        raise SyncOperationError("Chat message was not found in the current scope.")
    if message.correlation_kind == "sync_record":
        raise SyncOperationError(
            "A message imported from device synchronization cannot be re-enqueued."
        )

    try:
        record = SyncChatRecord.from_chat(
            conversation,
            message,
            origin_device_id=identity.device_id,
        )
        items = journal.enqueue(
            record,
            sender=identity,
            recipient_device_ids=recipients,
            peers=peers,
        )
    except RuntimeError as exc:
        raise SyncOperationError(str(exc)) from exc
    return EnqueueSyncResult(
        record_id=record.record_id,
        recipient_count=len(items),
        pending_count=sum(item.state == "pending" for item in items),
        uploaded_count=sum(item.state == "uploaded" for item in items),
    )
