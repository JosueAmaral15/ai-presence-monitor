from __future__ import annotations

import os
import re
import sqlite3
import stat
import time
from collections.abc import Collection
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from .sync_crypto import (
    DevicePrivateIdentity,
    EncryptedSyncEnvelope,
    SyncReplayError,
    open_sync_record,
    seal_sync_record,
)
from .sync_identity import TrustedPeerStore
from .sync_records import SyncChatRecord

SYNC_JOURNAL_SCHEMA_VERSION = 2
DEVICE_ID = re.compile(r"^[0-9a-f]{32}$")
RECORD_ID = re.compile(r"^[0-9a-f]{64}$")


class SyncJournalError(RuntimeError):
    pass


class UntrustedSyncSenderError(SyncJournalError):
    pass


@dataclass(frozen=True)
class OutboxItem:
    record_id: str
    recipient_device_id: str
    envelope: EncryptedSyncEnvelope
    state: str
    receipt_id: str | None
    created_at_ms: int
    updated_at_ms: int


class SyncJournal:
    def __init__(self, path: Path):
        self.path = path.expanduser()
        self._prepare_path()
        self._initialize()

    def enqueue(
        self,
        record: SyncChatRecord,
        *,
        sender: DevicePrivateIdentity,
        recipient_device_ids: Collection[str],
        peers: TrustedPeerStore,
        now_ms: int | None = None,
    ) -> tuple[OutboxItem, ...]:
        if record.origin_device_id != sender.device_id:
            raise SyncJournalError("Record origin does not match the sender device.")
        timestamp = _timestamp(now_ms)
        clean_ids = [
            _identifier(value, "recipient device", DEVICE_ID)
            for value in recipient_device_ids
        ]
        unique_ids = set(clean_ids)
        if len(unique_ids) != len(recipient_device_ids):
            raise SyncJournalError("Outbox recipients contain duplicates.")
        if sender.device_id in unique_ids:
            raise SyncJournalError("A synchronization record cannot target its sender.")
        recipients = []
        for device_id in sorted(unique_ids):
            peer = peers.get(device_id)
            if peer is None or not peer.active:
                raise SyncJournalError("Outbox recipient is not an active trusted peer.")
            recipients.append(peer.identity)
        items: list[OutboxItem] = []
        with self._connect() as conn:
            for recipient in recipients:
                existing = self._get_outbox(
                    conn,
                    record.record_id,
                    recipient.device_id,
                )
                if existing is not None:
                    items.append(existing)
                    continue
                envelope = seal_sync_record(
                    record.to_bytes(),
                    record_id=record.record_id,
                    sender=sender,
                    recipient=recipient,
                    created_at_ms=timestamp,
                )
                conn.execute(
                    """
                    INSERT OR IGNORE INTO sync_outbox (
                        record_id, recipient_device_id, envelope_json, state,
                        receipt_id, created_at_ms, updated_at_ms
                    ) VALUES (?, ?, ?, 'pending', NULL, ?, ?)
                    """,
                    (
                        record.record_id,
                        recipient.device_id,
                        envelope.to_json(),
                        timestamp,
                        timestamp,
                    ),
                )
                item = self._get_outbox(conn, record.record_id, recipient.device_id)
                assert item is not None
                items.append(item)
        return tuple(items)

    def list_pending(
        self,
        *,
        peers: TrustedPeerStore,
        limit: int = 100,
    ) -> tuple[OutboxItem, ...]:
        if isinstance(limit, bool) or not 1 <= limit <= 1_000:
            raise SyncJournalError("Outbox limit must be between 1 and 1000.")
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM sync_outbox
                WHERE state = 'pending'
                ORDER BY created_at_ms, record_id, recipient_device_id
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        pending = []
        for row in rows:
            item = self._row_to_outbox(row)
            peer = peers.get(item.recipient_device_id)
            if peer is not None and peer.active:
                pending.append(item)
        return tuple(pending)

    def mark_uploaded(
        self,
        record_id: str,
        recipient_device_id: str,
        *,
        receipt_id: str,
        now_ms: int | None = None,
    ) -> OutboxItem:
        clean_receipt = receipt_id.strip()
        if not clean_receipt or len(clean_receipt) > 512 or "\x00" in clean_receipt:
            raise SyncJournalError("Relay receipt ID is invalid.")
        timestamp = _timestamp(now_ms)
        clean_record_id = _identifier(record_id, "record", RECORD_ID)
        clean_recipient_id = _identifier(
            recipient_device_id,
            "recipient device",
            DEVICE_ID,
        )
        with self._connect() as conn:
            cursor = conn.execute(
                """
                UPDATE sync_outbox
                SET state = 'uploaded', receipt_id = ?, updated_at_ms = ?
                WHERE record_id = ? AND recipient_device_id = ?
                  AND state = 'pending'
                """,
                (clean_receipt, timestamp, clean_record_id, clean_recipient_id),
            )
            item = self._get_outbox(conn, clean_record_id, clean_recipient_id)
        if item is None:
            raise SyncJournalError("Outbox envelope was not found.")
        if cursor.rowcount == 0 and (
            item.state != "uploaded" or item.receipt_id != clean_receipt
        ):
            raise SyncJournalError("Outbox envelope has conflicting relay evidence.")
        return item

    def import_envelope(
        self,
        envelope: EncryptedSyncEnvelope,
        *,
        recipient: DevicePrivateIdentity,
        peers: TrustedPeerStore,
        now_ms: int | None = None,
    ) -> SyncChatRecord:
        peer = peers.get(envelope.sender_device_id)
        if peer is None or not peer.active:
            raise UntrustedSyncSenderError("Envelope sender is not an active trusted peer.")
        with self._connect() as conn:
            known = conn.execute(
                "SELECT 1 FROM sync_inbox WHERE record_id = ?",
                (envelope.record_id,),
            ).fetchone()
            plaintext = open_sync_record(
                envelope,
                recipient=recipient,
                trusted_sender=peer.identity,
                known_record_ids={envelope.record_id} if known is not None else (),
            )
            record = SyncChatRecord.from_bytes(plaintext)
            if record.record_id != envelope.record_id:
                raise SyncJournalError("Envelope and plaintext record IDs differ.")
            if record.origin_device_id != envelope.sender_device_id:
                raise SyncJournalError("Record origin is not the envelope sender.")
            imported_at = _timestamp(now_ms)
            try:
                conn.execute(
                    """
                    INSERT INTO sync_inbox (
                        record_id, sender_device_id, envelope_json, imported_at_ms
                    ) VALUES (?, ?, ?, ?)
                    """,
                    (
                        record.record_id,
                        envelope.sender_device_id,
                        envelope.to_json(),
                        imported_at,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise SyncReplayError("Sync record was already imported.") from exc
        return record

    def list_imported(
        self,
        *,
        recipient: DevicePrivateIdentity,
        peers: TrustedPeerStore,
        limit: int = 100,
    ) -> tuple[SyncChatRecord, ...]:
        if isinstance(limit, bool) or not 1 <= limit <= 1_000:
            raise SyncJournalError("Inbox limit must be between 1 and 1000.")
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT envelope_json FROM sync_inbox
                ORDER BY imported_at_ms, record_id LIMIT ?
                """,
                (limit,),
            ).fetchall()
        records: list[SyncChatRecord] = []
        for row in rows:
            envelope = EncryptedSyncEnvelope.from_json(row["envelope_json"])
            peer = peers.get(envelope.sender_device_id)
            if peer is None:
                raise UntrustedSyncSenderError("Imported sender is no longer registered.")
            plaintext = open_sync_record(
                envelope,
                recipient=recipient,
                trusted_sender=peer.identity,
            )
            records.append(SyncChatRecord.from_bytes(plaintext))
        return tuple(records)

    def list_unmerged(
        self,
        *,
        recipient: DevicePrivateIdentity,
        peers: TrustedPeerStore,
        limit: int = 100,
    ) -> tuple[SyncChatRecord, ...]:
        if isinstance(limit, bool) or not 1 <= limit <= 1_000:
            raise SyncJournalError("Unmerged inbox limit must be between 1 and 1000.")
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT envelope_json FROM sync_inbox
                WHERE merged_at_ms IS NULL
                ORDER BY imported_at_ms, record_id LIMIT ?
                """,
                (limit,),
            ).fetchall()
        records = []
        for row in rows:
            envelope = EncryptedSyncEnvelope.from_json(row["envelope_json"])
            peer = peers.get(envelope.sender_device_id)
            if peer is None:
                raise UntrustedSyncSenderError("Imported sender is no longer registered.")
            plaintext = open_sync_record(
                envelope,
                recipient=recipient,
                trusted_sender=peer.identity,
            )
            records.append(SyncChatRecord.from_bytes(plaintext))
        return tuple(records)

    def mark_merged(
        self,
        record_id: str,
        *,
        now_ms: int | None = None,
    ) -> int:
        clean_record = _identifier(record_id, "record", RECORD_ID)
        timestamp = _timestamp(now_ms)
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE sync_inbox SET merged_at_ms = ?
                WHERE record_id = ? AND merged_at_ms IS NULL
                """,
                (timestamp, clean_record),
            )
            row = conn.execute(
                "SELECT merged_at_ms FROM sync_inbox WHERE record_id = ?",
                (clean_record,),
            ).fetchone()
        if row is None:
            raise SyncJournalError("Imported synchronization record was not found.")
        return int(row["merged_at_ms"])

    def _prepare_path(self) -> None:
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.path.parent.is_symlink() or self.path.is_symlink():
            raise SyncJournalError("Synchronization journal path is unsafe.")
        if self.path.exists():
            metadata = self.path.stat()
            if (
                not stat.S_ISREG(metadata.st_mode)
                or stat.S_IMODE(metadata.st_mode) & 0o077
            ):
                raise SyncJournalError("Synchronization journal permissions are unsafe.")
        else:
            descriptor = os.open(
                self.path,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                0o600,
            )
            os.close(descriptor)

    def _initialize(self) -> None:
        with self._connect() as conn:
            version = int(conn.execute("PRAGMA user_version").fetchone()[0])
            if version not in {0, 1, SYNC_JOURNAL_SCHEMA_VERSION}:
                raise SyncJournalError("Unsupported synchronization journal schema.")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sync_outbox (
                    record_id TEXT NOT NULL,
                    recipient_device_id TEXT NOT NULL,
                    envelope_json TEXT NOT NULL,
                    state TEXT NOT NULL CHECK (state IN ('pending', 'uploaded')),
                    receipt_id TEXT,
                    created_at_ms INTEGER NOT NULL,
                    updated_at_ms INTEGER NOT NULL,
                    PRIMARY KEY (record_id, recipient_device_id)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sync_inbox (
                    record_id TEXT PRIMARY KEY,
                    sender_device_id TEXT NOT NULL,
                    envelope_json TEXT NOT NULL,
                    imported_at_ms INTEGER NOT NULL,
                    merged_at_ms INTEGER
                )
                """
            )
            inbox_columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(sync_inbox)").fetchall()
            }
            if "merged_at_ms" not in inbox_columns:
                conn.execute("ALTER TABLE sync_inbox ADD COLUMN merged_at_ms INTEGER")
            conn.execute(f"PRAGMA user_version = {SYNC_JOURNAL_SCHEMA_VERSION}")
        self.path.chmod(0o600)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path, timeout=30)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        except sqlite3.Error as exc:
            raise SyncJournalError("Synchronization journal operation failed.") from exc
        finally:
            conn.close()

    @staticmethod
    def _get_outbox(
        conn: sqlite3.Connection,
        record_id: str,
        recipient_device_id: str,
    ) -> OutboxItem | None:
        row = conn.execute(
            """
            SELECT * FROM sync_outbox
            WHERE record_id = ? AND recipient_device_id = ?
            """,
            (record_id, recipient_device_id),
        ).fetchone()
        return SyncJournal._row_to_outbox(row) if row is not None else None

    @staticmethod
    def _row_to_outbox(row: sqlite3.Row) -> OutboxItem:
        return OutboxItem(
            record_id=row["record_id"],
            recipient_device_id=row["recipient_device_id"],
            envelope=EncryptedSyncEnvelope.from_json(row["envelope_json"]),
            state=row["state"],
            receipt_id=row["receipt_id"],
            created_at_ms=row["created_at_ms"],
            updated_at_ms=row["updated_at_ms"],
        )


def _timestamp(value: int | None) -> int:
    timestamp = int(time.time() * 1000) if value is None else value
    if isinstance(timestamp, bool) or not isinstance(timestamp, int) or timestamp < 0:
        raise SyncJournalError("Synchronization journal timestamp is invalid.")
    return timestamp


def _identifier(value: object, label: str, pattern: re.Pattern[str]) -> str:
    if not isinstance(value, str) or pattern.fullmatch(value) is None:
        raise SyncJournalError(f"Synchronization journal {label} ID is invalid.")
    return value
