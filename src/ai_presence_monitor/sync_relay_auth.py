from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import stat
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from .sync_relay import DEVICE_ID

RELAY_CREDENTIAL_SCHEMA_VERSION = 1
TOKEN_PREFIX = "apm1_"
TOKEN_PATTERN = re.compile(r"^apm1_[A-Za-z0-9_-]{43}$")
CREDENTIAL_ID = re.compile(r"^[0-9a-f]{32}$")
TOKEN_HASH = re.compile(r"^[0-9a-f]{64}$")
TOKEN_HASH_DOMAIN = b"ai-presence-monitor/relay-device-token/v1\0"


class RelayCredentialError(RuntimeError):
    pass


class RelayCredentialConflictError(RelayCredentialError):
    pass


class RelayAuthenticationError(RelayCredentialError):
    pass


@dataclass(frozen=True)
class RelayDeviceCredential:
    credential_id: str
    device_id: str
    label: str
    token_hash: str
    created_at_ms: int
    revoked_at_ms: int | None = None

    @property
    def active(self) -> bool:
        return self.revoked_at_ms is None


@dataclass(frozen=True)
class IssuedRelayCredential:
    credential: RelayDeviceCredential
    token: str


class SQLiteRelayCredentialStore:
    def __init__(self, path: Path):
        self.path = path.expanduser()
        self._prepare_path()
        self._initialize()

    def issue(
        self,
        device_id: str,
        *,
        label: str,
        now_ms: int | None = None,
    ) -> IssuedRelayCredential:
        credential, token = _new_credential(device_id, label, now_ms)
        with self._write_transaction() as conn:
            self._insert(conn, credential)
        return IssuedRelayCredential(credential=credential, token=token)

    def authenticate(self, token: str) -> RelayDeviceCredential:
        digest = _token_digest(token)
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT * FROM relay_device_credentials
                WHERE token_hash = ? AND revoked_at_ms IS NULL
                """,
                (digest,),
            ).fetchone()
        if row is None:
            raise RelayAuthenticationError("Relay credential is invalid or revoked.")
        credential = self._row_to_credential(row)
        if not hmac.compare_digest(credential.token_hash, digest):
            raise RelayAuthenticationError("Relay credential is invalid or revoked.")
        return credential

    def rotate(
        self,
        device_id: str,
        *,
        label: str,
        now_ms: int | None = None,
    ) -> IssuedRelayCredential:
        clean_device = _identifier(device_id, "device", DEVICE_ID)
        timestamp = _timestamp(now_ms)
        credential, token = _new_credential(clean_device, label, timestamp)
        with self._write_transaction() as conn:
            active = conn.execute(
                """
                SELECT * FROM relay_device_credentials
                WHERE device_id = ? AND revoked_at_ms IS NULL
                """,
                (clean_device,),
            ).fetchone()
            if active is None:
                raise RelayCredentialError("Active relay credential was not found.")
            current = self._row_to_credential(active)
            conn.execute(
                """
                UPDATE relay_device_credentials SET revoked_at_ms = ?
                WHERE credential_id = ? AND revoked_at_ms IS NULL
                """,
                (max(timestamp, current.created_at_ms), current.credential_id),
            )
            self._insert(conn, credential)
        return IssuedRelayCredential(credential=credential, token=token)

    def revoke(
        self,
        credential_id: str,
        *,
        now_ms: int | None = None,
    ) -> RelayDeviceCredential:
        clean_id = _identifier(credential_id, "credential", CREDENTIAL_ID)
        timestamp = _timestamp(now_ms)
        with self._write_transaction() as conn:
            row = conn.execute(
                "SELECT * FROM relay_device_credentials WHERE credential_id = ?",
                (clean_id,),
            ).fetchone()
            if row is None:
                raise RelayCredentialError("Relay credential was not found.")
            credential = self._row_to_credential(row)
            if credential.revoked_at_ms is None:
                conn.execute(
                    """
                    UPDATE relay_device_credentials SET revoked_at_ms = ?
                    WHERE credential_id = ? AND revoked_at_ms IS NULL
                    """,
                    (max(timestamp, credential.created_at_ms), clean_id),
                )
                row = conn.execute(
                    "SELECT * FROM relay_device_credentials WHERE credential_id = ?",
                    (clean_id,),
                ).fetchone()
        assert row is not None
        return self._row_to_credential(row)

    def get_active(self, device_id: str) -> RelayDeviceCredential | None:
        clean_device = _identifier(device_id, "device", DEVICE_ID)
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT * FROM relay_device_credentials
                WHERE device_id = ? AND revoked_at_ms IS NULL
                """,
                (clean_device,),
            ).fetchone()
        return self._row_to_credential(row) if row is not None else None

    @staticmethod
    def _insert(conn: sqlite3.Connection, credential: RelayDeviceCredential) -> None:
        try:
            conn.execute(
                """
                INSERT INTO relay_device_credentials (
                    credential_id, device_id, label, token_hash,
                    created_at_ms, revoked_at_ms
                ) VALUES (?, ?, ?, ?, ?, NULL)
                """,
                (
                    credential.credential_id,
                    credential.device_id,
                    credential.label,
                    credential.token_hash,
                    credential.created_at_ms,
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise RelayCredentialConflictError(
                "Device already has an active relay credential."
            ) from exc

    def _prepare_path(self) -> None:
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        parent = self.path.parent.stat()
        if (
            self.path.parent.is_symlink()
            or not stat.S_ISDIR(parent.st_mode)
            or stat.S_IMODE(parent.st_mode) & 0o077
            or self.path.is_symlink()
        ):
            raise RelayCredentialError("Relay credential path is unsafe.")
        if self.path.exists():
            metadata = self.path.stat()
            if not stat.S_ISREG(metadata.st_mode) or stat.S_IMODE(metadata.st_mode) & 0o077:
                raise RelayCredentialError("Relay credential permissions are unsafe.")
            return
        try:
            descriptor = os.open(
                self.path,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                0o600,
            )
            os.close(descriptor)
        except OSError as exc:
            raise RelayCredentialError("Unable to create relay credential store.") from exc

    def _initialize(self) -> None:
        with self._connect() as conn:
            version = int(conn.execute("PRAGMA user_version").fetchone()[0])
            if version not in {0, RELAY_CREDENTIAL_SCHEMA_VERSION}:
                raise RelayCredentialError("Unsupported relay credential schema.")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS relay_device_credentials (
                    credential_id TEXT PRIMARY KEY,
                    device_id TEXT NOT NULL,
                    label TEXT NOT NULL,
                    token_hash TEXT NOT NULL UNIQUE,
                    created_at_ms INTEGER NOT NULL,
                    revoked_at_ms INTEGER
                )
                """
            )
            conn.execute(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS relay_one_active_device
                ON relay_device_credentials (device_id)
                WHERE revoked_at_ms IS NULL
                """
            )
            self._validate_schema(conn)
            conn.execute(f"PRAGMA user_version = {RELAY_CREDENTIAL_SCHEMA_VERSION}")
        self.path.chmod(0o600)

    @staticmethod
    def _validate_schema(conn: sqlite3.Connection) -> None:
        rows = conn.execute("PRAGMA table_info(relay_device_credentials)").fetchall()
        columns = {
            row["name"]: (str(row["type"]).upper(), row["notnull"], row["pk"])
            for row in rows
        }
        expected = {
            "credential_id": ("TEXT", 0, 1),
            "device_id": ("TEXT", 1, 0),
            "label": ("TEXT", 1, 0),
            "token_hash": ("TEXT", 1, 0),
            "created_at_ms": ("INTEGER", 1, 0),
            "revoked_at_ms": ("INTEGER", 0, 0),
        }
        if columns != expected:
            raise RelayCredentialError("Relay credential schema columns are invalid.")
        indexes = {}
        for row in conn.execute("PRAGMA index_list(relay_device_credentials)"):
            name = str(row["name"])
            escaped_name = name.replace('"', '""')
            indexed_columns = tuple(
                item["name"]
                for item in conn.execute(f'PRAGMA index_info("{escaped_name}")')
            )
            indexes[name] = (row["unique"], row["partial"], indexed_columns)
        if indexes.get("relay_one_active_device") != (1, 1, ("device_id",)):
            raise RelayCredentialError("Relay active-credential constraint is missing.")
        if not any(
            unique == 1 and columns == ("token_hash",)
            for unique, _, columns in indexes.values()
        ):
            raise RelayCredentialError("Relay token-hash constraint is missing.")
        index_sql_row = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'index' AND name = ?",
            ("relay_one_active_device",),
        ).fetchone()
        index_sql = "" if index_sql_row is None else str(index_sql_row["sql"]).upper()
        normalized_sql = " ".join(index_sql.split())
        if "WHERE REVOKED_AT_MS IS NULL" not in normalized_sql:
            raise RelayCredentialError("Relay active-credential predicate is invalid.")

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout = 30000")
        try:
            with conn:
                yield conn
        except sqlite3.Error as exc:
            raise RelayCredentialError("Relay credential operation failed.") from exc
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
            raise RelayCredentialError("Relay credential transaction failed.") from exc
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()

    @staticmethod
    def _row_to_credential(row: sqlite3.Row) -> RelayDeviceCredential:
        revoked_value = row["revoked_at_ms"]
        credential = RelayDeviceCredential(
            credential_id=_identifier(
                row["credential_id"],
                "credential",
                CREDENTIAL_ID,
            ),
            device_id=_identifier(row["device_id"], "device", DEVICE_ID),
            label=_label(row["label"]),
            token_hash=_identifier(row["token_hash"], "token hash", TOKEN_HASH),
            created_at_ms=_timestamp(row["created_at_ms"]),
            revoked_at_ms=(
                None if revoked_value is None else _timestamp(revoked_value)
            ),
        )
        if (
            credential.revoked_at_ms is not None
            and credential.revoked_at_ms < credential.created_at_ms
        ):
            raise RelayCredentialError("Relay credential revocation is invalid.")
        return credential


def _new_credential(
    device_id: str,
    label: str,
    now_ms: int | None,
) -> tuple[RelayDeviceCredential, str]:
    token = TOKEN_PREFIX + secrets.token_urlsafe(32)
    credential = RelayDeviceCredential(
        credential_id=uuid.uuid4().hex,
        device_id=_identifier(device_id, "device", DEVICE_ID),
        label=_label(label),
        token_hash=_token_digest(token),
        created_at_ms=_timestamp(now_ms),
    )
    return credential, token


def _token_digest(token: object) -> str:
    if not isinstance(token, str) or TOKEN_PATTERN.fullmatch(token) is None:
        raise RelayAuthenticationError("Relay credential is invalid or revoked.")
    return hashlib.sha256(TOKEN_HASH_DOMAIN + token.encode("ascii")).hexdigest()


def _identifier(value: object, label: str, pattern: re.Pattern[str]) -> str:
    if not isinstance(value, str) or pattern.fullmatch(value) is None:
        raise RelayCredentialError(f"Relay credential {label} is invalid.")
    return value


def _label(value: object) -> str:
    if not isinstance(value, str):
        raise RelayCredentialError("Relay credential label is invalid.")
    label = value.strip()
    if not label or len(label) > 100 or any(char in label for char in "\r\n\x00"):
        raise RelayCredentialError("Relay credential label is invalid.")
    return label


def _timestamp(value: int | None) -> int:
    timestamp = int(time.time() * 1000) if value is None else value
    if isinstance(timestamp, bool) or not isinstance(timestamp, int) or timestamp < 0:
        raise RelayCredentialError("Relay credential timestamp is invalid.")
    return timestamp
