from __future__ import annotations

import sqlite3
import time
import uuid
from dataclasses import dataclass

from .store import AgentConversation, AgentMessage, PresenceStore
from .sync_records import SyncChatRecord


class SyncMergeError(RuntimeError):
    pass


class SyncMergeConflictError(SyncMergeError):
    pass


@dataclass(frozen=True)
class SyncImportProvenance:
    record_id: str
    origin_device_id: str
    source_conversation_id: str
    source_message_id: str
    source_transport: str
    source_correlation_kind: str | None
    source_correlation_id: str | None
    local_conversation_id: str
    local_message_id: str
    imported_at: float


@dataclass(frozen=True)
class SyncMergeResult:
    conversation: AgentConversation
    message: AgentMessage
    provenance: SyncImportProvenance
    imported: bool


def merge_sync_chat_record(
    store: PresenceStore,
    record: SyncChatRecord,
    *,
    now: float | None = None,
) -> SyncMergeResult:
    imported_at = time.time() if now is None else _timestamp(now)
    created_at = record.created_at_ms / 1000
    imported = False
    try:
        with store.session() as conn:
            existing = _find_import(conn, record.record_id)
            if existing is not None:
                _verify_existing(conn, existing, record)
                local_conversation_id = existing.local_conversation_id
                local_message_id = existing.local_message_id
                provenance = existing
            else:
                conversation_row = conn.execute(
                    """
                    SELECT conversation_id FROM agent_conversations
                    WHERE worker_id = ? AND agent_name = ? AND session_id = ?
                    """,
                    (record.worker_id, record.agent_name, record.session_id),
                ).fetchone()
                if conversation_row is None:
                    local_conversation_id = uuid.uuid4().hex
                    conn.execute(
                        """
                        INSERT INTO agent_conversations (
                            conversation_id, worker_id, agent_name, session_id,
                            title, created_at, updated_at, archived_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL)
                        """,
                        (
                            local_conversation_id,
                            record.worker_id,
                            record.agent_name,
                            record.session_id,
                            record.title,
                            created_at,
                            created_at,
                        ),
                    )
                else:
                    local_conversation_id = str(conversation_row["conversation_id"])

                local_message_id = uuid.uuid4().hex
                conn.execute(
                    """
                    INSERT INTO agent_messages (
                        message_id, conversation_id, role, direction, transport,
                        content, state, correlation_kind, correlation_id,
                        error_code, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, 'sync', ?, 'received',
                              'sync_record', ?, NULL, ?, ?)
                    """,
                    (
                        local_message_id,
                        local_conversation_id,
                        record.role,
                        record.direction,
                        record.content,
                        record.record_id,
                        created_at,
                        created_at,
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO agent_sync_imports (
                        record_id, origin_device_id, source_conversation_id,
                        source_message_id, source_transport,
                        source_correlation_kind, source_correlation_id,
                        local_conversation_id, local_message_id, imported_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        record.record_id,
                        record.origin_device_id,
                        record.conversation_id,
                        record.message_id,
                        record.transport,
                        record.correlation_kind,
                        record.correlation_id,
                        local_conversation_id,
                        local_message_id,
                        imported_at,
                    ),
                )
                conn.execute(
                    """
                    UPDATE agent_conversations
                    SET updated_at = MAX(updated_at, ?)
                    WHERE conversation_id = ?
                    """,
                    (created_at, local_conversation_id),
                )
                created_provenance = _find_import(conn, record.record_id)
                if created_provenance is None:
                    raise SyncMergeError(
                        "Synchronization import was not persisted."
                    )
                provenance = created_provenance
                imported = True
    except sqlite3.IntegrityError as exc:
        recovered = get_sync_import_provenance(store, record.record_id)
        if recovered is None:
            raise SyncMergeConflictError(
                "Synchronization record conflicts with local chat data."
            ) from exc
        provenance = recovered
        with store.session() as conn:
            _verify_existing(conn, provenance, record)
        local_conversation_id = provenance.local_conversation_id
        local_message_id = provenance.local_message_id

    conversation = store.get_conversation(local_conversation_id)
    message = store.get_agent_message(local_message_id)
    if conversation is None or message is None:
        raise SyncMergeError("Synchronization import points to missing local chat data.")
    return SyncMergeResult(
        conversation=conversation,
        message=message,
        provenance=provenance,
        imported=imported,
    )


def get_sync_import_provenance(
    store: PresenceStore,
    record_id: str,
) -> SyncImportProvenance | None:
    with store.session() as conn:
        return _find_import(conn, record_id)


def _find_import(
    conn: sqlite3.Connection,
    record_id: str,
) -> SyncImportProvenance | None:
    row = conn.execute(
        "SELECT * FROM agent_sync_imports WHERE record_id = ?",
        (record_id,),
    ).fetchone()
    if row is None:
        return None
    return SyncImportProvenance(
        record_id=row["record_id"],
        origin_device_id=row["origin_device_id"],
        source_conversation_id=row["source_conversation_id"],
        source_message_id=row["source_message_id"],
        source_transport=row["source_transport"],
        source_correlation_kind=row["source_correlation_kind"],
        source_correlation_id=row["source_correlation_id"],
        local_conversation_id=row["local_conversation_id"],
        local_message_id=row["local_message_id"],
        imported_at=row["imported_at"],
    )


def _verify_existing(
    conn: sqlite3.Connection,
    provenance: SyncImportProvenance,
    record: SyncChatRecord,
) -> None:
    row = conn.execute(
        """
        SELECT message.role, message.direction, message.transport,
               message.content, message.state, message.correlation_kind,
               message.correlation_id, message.created_at,
               conversation.worker_id, conversation.agent_name,
               conversation.session_id
        FROM agent_messages AS message
        JOIN agent_conversations AS conversation
          ON conversation.conversation_id = message.conversation_id
        WHERE message.message_id = ? AND conversation.conversation_id = ?
        """,
        (provenance.local_message_id, provenance.local_conversation_id),
    ).fetchone()
    expected_provenance = (
        record.record_id,
        record.origin_device_id,
        record.conversation_id,
        record.message_id,
        record.transport,
        record.correlation_kind,
        record.correlation_id,
    )
    actual_provenance = (
        provenance.record_id,
        provenance.origin_device_id,
        provenance.source_conversation_id,
        provenance.source_message_id,
        provenance.source_transport,
        provenance.source_correlation_kind,
        provenance.source_correlation_id,
    )
    expected_local = (
        record.role,
        record.direction,
        "sync",
        record.content,
        "received",
        "sync_record",
        record.record_id,
        record.created_at_ms / 1000,
        record.worker_id,
        record.agent_name,
        record.session_id,
    )
    actual_local = None if row is None else tuple(row)
    if actual_provenance != expected_provenance or actual_local != expected_local:
        raise SyncMergeConflictError(
            "Synchronization record conflicts with its existing local projection."
        )


def _timestamp(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        raise SyncMergeError("Synchronization import timestamp is invalid.")
    return float(value)
