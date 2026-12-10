from __future__ import annotations

import os
import re
import sqlite3
import stat
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from .sync_crypto import EncryptedSyncEnvelope, InvalidSyncEnvelopeError
from .sync_relay import (
    DEVICE_ID,
    RECORD_ID,
    RelayRepository,
    RelayStoredEnvelope,
)

RELAY_STORAGE_SCHEMA_VERSION = 1


class RelayStorageError(RuntimeError):
    pass


class SQLiteRelayRepository(RelayRepository):
    def __init__(self, path: Path):
        self.path = path.expanduser()
        self._prepare_path()
        self._initialize()

    def get(
        self,
        record_id: str,
        recipient_device_id: str,
    ) -> RelayStoredEnvelope | None:
        clean_record = _identifier(record_id, "record", RECORD_ID)
        clean_recipient = _identifier(
            recipient_device_id,
            "recipient device",
            DEVICE_ID,
        )
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT * FROM relay_envelopes
                WHERE record_id = ? AND recipient_device_id = ?
                """,
                (clean_record, clean_recipient),
            ).fetchone()
        return self._row_to_stored(row) if row is not None else None

    def add_if_capacity(
        self,
        envelope: EncryptedSyncEnvelope,
        *,
        uploaded_at_ms: int,
        expires_at_ms: int,
        max_active: int,
    ) -> RelayStoredEnvelope | None:
        uploaded = _timestamp(uploaded_at_ms, "upload")
        expires = _timestamp(expires_at_ms, "expiry")
        if expires <= uploaded:
            raise RelayStorageError("Relay storage expiry must follow upload time.")
        if isinstance(max_active, bool) or not isinstance(max_active, int) or max_active <= 0:
            raise RelayStorageError("Relay storage quota must be positive.")
        with self._write_transaction() as conn:
            existing = conn.execute(
                """
                SELECT * FROM relay_envelopes
                WHERE record_id = ? AND recipient_device_id = ?
                """,
                (envelope.record_id, envelope.recipient_device_id),
            ).fetchone()
            if existing is not None:
                return self._row_to_stored(existing)
            active_count = conn.execute(
                """
                SELECT COUNT(*) FROM relay_envelopes
                WHERE recipient_device_id = ?
                  AND acknowledged_at_ms IS NULL
                  AND expires_at_ms > ?
                """,
                (envelope.recipient_device_id, uploaded),
            ).fetchone()[0]
            if active_count >= max_active:
                return None
            cursor = conn.execute(
                """
                INSERT INTO relay_envelopes (
                    record_id, recipient_device_id, sender_device_id,
                    envelope_json, uploaded_at_ms, expires_at_ms,
                    acknowledged_at_ms
                ) VALUES (?, ?, ?, ?, ?, ?, NULL)
                """,
                (
                    envelope.record_id,
                    envelope.recipient_device_id,
                    envelope.sender_device_id,
                    envelope.to_json(),
                    uploaded,
                    expires,
                ),
            )
            row = conn.execute(
                "SELECT * FROM relay_envelopes WHERE sequence = ?",
                (cursor.lastrowid,),
            ).fetchone()
        assert row is not None
        return self._row_to_stored(row)

    def list_active(
        self,
        recipient_device_id: str,
        *,
        after_sequence: int,
        limit: int,
        now_ms: int,
    ) -> tuple[RelayStoredEnvelope, ...]:
        recipient = _identifier(
            recipient_device_id,
            "recipient device",
            DEVICE_ID,
        )
        sequence = _non_negative(after_sequence, "cursor")
        bounded_limit = _positive(limit, "page limit")
        timestamp = _timestamp(now_ms, "query")
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM relay_envelopes
                WHERE recipient_device_id = ?
                  AND sequence > ?
                  AND acknowledged_at_ms IS NULL
                  AND expires_at_ms > ?
                ORDER BY sequence
                LIMIT ?
                """,
                (recipient, sequence, timestamp, bounded_limit),
            ).fetchall()
        return tuple(self._row_to_stored(row) for row in rows)

    def acknowledge(
        self,
        record_id: str,
        recipient_device_id: str,
        *,
        acknowledged_at_ms: int,
    ) -> RelayStoredEnvelope | None:
        record = _identifier(record_id, "record", RECORD_ID)
        recipient = _identifier(
            recipient_device_id,
            "recipient device",
            DEVICE_ID,
        )
        timestamp = _timestamp(acknowledged_at_ms, "acknowledgement")
        with self._write_transaction() as conn:
            conn.execute(
                """
                UPDATE relay_envelopes SET acknowledged_at_ms = ?
                WHERE record_id = ? AND recipient_device_id = ?
                  AND acknowledged_at_ms IS NULL
                """,
                (timestamp, record, recipient),
            )
            row = conn.execute(
                """
                SELECT * FROM relay_envelopes
                WHERE record_id = ? AND recipient_device_id = ?
                """,
                (record, recipient),
            ).fetchone()
        return self._row_to_stored(row) if row is not None else None

    def purge_expired(self, *, now_ms: int) -> int:
        timestamp = _timestamp(now_ms, "purge")
        with self._write_transaction() as conn:
            cursor = conn.execute(
                "DELETE FROM relay_envelopes WHERE expires_at_ms <= ?",
                (timestamp,),
            )
        return cursor.rowcount

    def _prepare_path(self) -> None:
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        parent_metadata = self.path.parent.stat()
        if (
            self.path.parent.is_symlink()
            or not stat.S_ISDIR(parent_metadata.st_mode)
            or stat.S_IMODE(parent_metadata.st_mode) & 0o077
            or self.path.is_symlink()
        ):
            raise RelayStorageError("Relay storage path is unsafe.")
        if self.path.exists():
            metadata = self.path.stat()
            if not stat.S_ISREG(metadata.st_mode) or stat.S_IMODE(metadata.st_mode) & 0o077:
                raise RelayStorageError("Relay storage permissions are unsafe.")
            return
        try:
            descriptor = os.open(
                self.path,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                0o600,
            )
            os.close(descriptor)
        except OSError as exc:
            raise RelayStorageError("Unable to create relay storage.") from exc

    def _initialize(self) -> None:
        with self._connect() as conn:
            version = int(conn.execute("PRAGMA user_version").fetchone()[0])
            if version not in {0, RELAY_STORAGE_SCHEMA_VERSION}:
                raise RelayStorageError("Unsupported relay storage schema.")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS relay_envelopes (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    record_id TEXT NOT NULL,
                    recipient_device_id TEXT NOT NULL,
                    sender_device_id TEXT NOT NULL,
                    envelope_json TEXT NOT NULL,
                    uploaded_at_ms INTEGER NOT NULL,
                    expires_at_ms INTEGER NOT NULL,
                    acknowledged_at_ms INTEGER,
                    UNIQUE (record_id, recipient_device_id)
                )
                """
            )
            self._validate_schema(conn)
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS relay_recipient_active
                ON relay_envelopes (
                    recipient_device_id, acknowledged_at_ms,
                    expires_at_ms, sequence
                )
                """
            )
            conn.execute(f"PRAGMA user_version = {RELAY_STORAGE_SCHEMA_VERSION}")
        self.path.chmod(0o600)

    @staticmethod
    def _validate_schema(conn: sqlite3.Connection) -> None:
        rows = conn.execute("PRAGMA table_info(relay_envelopes)").fetchall()
        columns = {
            row["name"]: (str(row["type"]).upper(), row["notnull"], row["pk"])
            for row in rows
        }
        expected = {
            "sequence": ("INTEGER", 0, 1),
            "record_id": ("TEXT", 1, 0),
            "recipient_device_id": ("TEXT", 1, 0),
            "sender_device_id": ("TEXT", 1, 0),
            "envelope_json": ("TEXT", 1, 0),
            "uploaded_at_ms": ("INTEGER", 1, 0),
            "expires_at_ms": ("INTEGER", 1, 0),
            "acknowledged_at_ms": ("INTEGER", 0, 0),
        }
        if columns != expected:
            raise RelayStorageError("Relay storage schema columns are invalid.")
        unique_indexes = []
        for index in conn.execute("PRAGMA index_list(relay_envelopes)"):
            if index["unique"] != 1:
                continue
            index_name = str(index["name"]).replace('"', '""')
            unique_indexes.append(
                tuple(
                    row["name"]
                    for row in conn.execute(f'PRAGMA index_info("{index_name}")')
                )
            )
        if ("record_id", "recipient_device_id") not in unique_indexes:
            raise RelayStorageError("Relay storage uniqueness constraint is missing.")
        table_row = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?",
            ("relay_envelopes",),
        ).fetchone()
        table_sql = "" if table_row is None else str(table_row["sql"]).upper()
        if "AUTOINCREMENT" not in table_sql:
            raise RelayStorageError("Relay storage sequence constraint is missing.")

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout = 30000")
        try:
            with conn:
                yield conn
        except sqlite3.Error as exc:
            raise RelayStorageError("Relay storage operation failed.") from exc
        finally:
            conn.close()

    @contextmanager
    def _write_transaction(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout = 30000")
        try:
            conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.execute("COMMIT")
        except sqlite3.Error as exc:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise RelayStorageError("Relay storage transaction failed.") from exc
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()

    @staticmethod
    def _row_to_stored(row: sqlite3.Row) -> RelayStoredEnvelope:
        try:
            envelope = EncryptedSyncEnvelope.from_json(row["envelope_json"])
        except (InvalidSyncEnvelopeError, TypeError) as exc:
            raise RelayStorageError("Stored relay envelope is invalid.") from exc
        if (
            row["record_id"] != envelope.record_id
            or row["recipient_device_id"] != envelope.recipient_device_id
            or row["sender_device_id"] != envelope.sender_device_id
        ):
            raise RelayStorageError("Stored relay routing metadata is inconsistent.")
        sequence = _positive(row["sequence"], "sequence")
        uploaded = _timestamp(row["uploaded_at_ms"], "stored upload")
        expires = _timestamp(row["expires_at_ms"], "stored expiry")
        if expires <= uploaded:
            raise RelayStorageError("Stored relay expiry is invalid.")
        acknowledged_value = row["acknowledged_at_ms"]
        acknowledged = (
            None
            if acknowledged_value is None
            else _timestamp(acknowledged_value, "stored acknowledgement")
        )
        return RelayStoredEnvelope(
            sequence=sequence,
            envelope=envelope,
            uploaded_at_ms=uploaded,
            expires_at_ms=expires,
            acknowledged_at_ms=acknowledged,
        )


def _identifier(value: object, label: str, pattern: re.Pattern[str]) -> str:
    if not isinstance(value, str) or pattern.fullmatch(value) is None:
        raise RelayStorageError(f"Relay storage {label} ID is invalid.")
    return value


def _timestamp(value: object, label: str) -> int:
    return _non_negative(value, f"{label} timestamp")


def _non_negative(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise RelayStorageError(f"Relay storage {label} is invalid.")
    return value


def _positive(value: object, label: str) -> int:
    clean = _non_negative(value, label)
    if clean == 0:
        raise RelayStorageError(f"Relay storage {label} must be positive.")
    return clean
