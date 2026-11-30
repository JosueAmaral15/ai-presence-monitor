from __future__ import annotations

import os
import re
import sqlite3
import stat
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from .sync_relay import DEVICE_ID

RELAY_RATE_LIMIT_SCHEMA_VERSION = 1
BUCKET = re.compile(r"^[a-z][a-z0-9_-]{0,31}$")


class RelayRateLimitError(RuntimeError):
    pass


@dataclass(frozen=True)
class RelayRateLimitDecision:
    allowed: bool
    remaining: int
    retry_after_seconds: int


class SQLiteRelayRateLimitStore:
    def __init__(self, path: Path):
        self.path = path.expanduser()
        self._prepare_path()
        self._initialize()

    def consume(
        self,
        device_id: str,
        bucket: str,
        *,
        now_ms: int,
        limit: int,
        window_seconds: int,
    ) -> RelayRateLimitDecision:
        clean_device = _identifier(device_id, "device", DEVICE_ID)
        clean_bucket = _identifier(bucket, "bucket", BUCKET)
        timestamp = _non_negative(now_ms, "timestamp")
        maximum = _positive(limit, "limit")
        window_ms = _positive(window_seconds, "window") * 1000
        window_start = timestamp - (timestamp % window_ms)
        with self._write_transaction() as conn:
            conn.execute(
                "DELETE FROM relay_rate_limits WHERE window_start_ms < ?",
                (window_start - window_ms,),
            )
            row = conn.execute(
                """
                SELECT request_count FROM relay_rate_limits
                WHERE device_id = ? AND bucket = ? AND window_start_ms = ?
                """,
                (clean_device, clean_bucket, window_start),
            ).fetchone()
            count = 0 if row is None else int(row["request_count"])
            if count < 0:
                raise RelayRateLimitError("Relay rate-limit counter is invalid.")
            if count >= maximum:
                retry_ms = window_start + window_ms - timestamp
                return RelayRateLimitDecision(
                    allowed=False,
                    remaining=0,
                    retry_after_seconds=max(1, (retry_ms + 999) // 1000),
                )
            if row is None:
                conn.execute(
                    """
                    INSERT INTO relay_rate_limits (
                        device_id, bucket, window_start_ms, request_count
                    ) VALUES (?, ?, ?, 1)
                    """,
                    (clean_device, clean_bucket, window_start),
                )
            else:
                conn.execute(
                    """
                    UPDATE relay_rate_limits SET request_count = request_count + 1
                    WHERE device_id = ? AND bucket = ? AND window_start_ms = ?
                    """,
                    (clean_device, clean_bucket, window_start),
                )
            return RelayRateLimitDecision(
                allowed=True,
                remaining=maximum - count - 1,
                retry_after_seconds=0,
            )

    def _prepare_path(self) -> None:
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        parent = self.path.parent.stat()
        if (
            self.path.parent.is_symlink()
            or not stat.S_ISDIR(parent.st_mode)
            or stat.S_IMODE(parent.st_mode) & 0o077
            or self.path.is_symlink()
        ):
            raise RelayRateLimitError("Relay rate-limit path is unsafe.")
        if self.path.exists():
            metadata = self.path.stat()
            if not stat.S_ISREG(metadata.st_mode) or stat.S_IMODE(metadata.st_mode) & 0o077:
                raise RelayRateLimitError("Relay rate-limit permissions are unsafe.")
            return
        try:
            descriptor = os.open(
                self.path,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                0o600,
            )
            os.close(descriptor)
        except OSError as exc:
            raise RelayRateLimitError("Unable to create relay rate-limit store.") from exc

    def _initialize(self) -> None:
        with self._connect() as conn:
            version = int(conn.execute("PRAGMA user_version").fetchone()[0])
            if version not in {0, RELAY_RATE_LIMIT_SCHEMA_VERSION}:
                raise RelayRateLimitError("Unsupported relay rate-limit schema.")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS relay_rate_limits (
                    device_id TEXT NOT NULL,
                    bucket TEXT NOT NULL,
                    window_start_ms INTEGER NOT NULL,
                    request_count INTEGER NOT NULL,
                    PRIMARY KEY (device_id, bucket, window_start_ms)
                )
                """
            )
            self._validate_schema(conn)
            conn.execute(f"PRAGMA user_version = {RELAY_RATE_LIMIT_SCHEMA_VERSION}")
        self.path.chmod(0o600)

    @staticmethod
    def _validate_schema(conn: sqlite3.Connection) -> None:
        rows = conn.execute("PRAGMA table_info(relay_rate_limits)").fetchall()
        columns = {
            row["name"]: (str(row["type"]).upper(), row["notnull"], row["pk"])
            for row in rows
        }
        expected = {
            "device_id": ("TEXT", 1, 1),
            "bucket": ("TEXT", 1, 2),
            "window_start_ms": ("INTEGER", 1, 3),
            "request_count": ("INTEGER", 1, 0),
        }
        if columns != expected:
            raise RelayRateLimitError("Relay rate-limit schema is invalid.")

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout = 30000")
        try:
            with conn:
                yield conn
        except sqlite3.Error as exc:
            raise RelayRateLimitError("Relay rate-limit operation failed.") from exc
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
            raise RelayRateLimitError("Relay rate-limit transaction failed.") from exc
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()


def _identifier(value: object, label: str, pattern: re.Pattern[str]) -> str:
    if not isinstance(value, str) or pattern.fullmatch(value) is None:
        raise RelayRateLimitError(f"Relay rate-limit {label} is invalid.")
    return value


def _positive(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise RelayRateLimitError(f"Relay rate-limit {label} must be positive.")
    return value


def _non_negative(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise RelayRateLimitError(f"Relay rate-limit {label} is invalid.")
    return value
