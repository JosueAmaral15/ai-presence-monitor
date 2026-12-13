from __future__ import annotations

import hashlib
import re
import sqlite3
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from .diagnostics import initialize_diagnostic_schema

CODEX_SESSION_PATTERN = re.compile(
    r"(?:^|[ |])session="
    r"([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
    r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12})(?=$|[ |])"
)


def automation_session_fingerprint(worker_id: str, session_id: str) -> str:
    payload = f"{worker_id}\0{session_id}".encode()
    return hashlib.sha256(payload).hexdigest()

SCHEMA_VERSION = 5
SQLITE_BUSY_TIMEOUT_SECONDS = 30.0
SQLITE_BUSY_TIMEOUT_MS = int(SQLITE_BUSY_TIMEOUT_SECONDS * 1000)
MAX_TASK_LABEL_LENGTH = 200
REQUIRED_TABLES = frozenset(
    {
        "workers",
        "events",
        "alerts",
        "remote_questions",
        "agent_conversations",
        "agent_messages",
        "agent_sync_imports",
        "observer_state",
        "automation_dispatch_audit",
        "diagnostic_evidence",
        "diagnostic_diagnoses",
        "diagnostic_diagnosis_evidence",
        "diagnostic_incidents",
        "diagnostic_notifications",
        "diagnostic_recoveries",
    }
)
REQUIRED_TABLES_BY_SCHEMA = {
    1: REQUIRED_TABLES
    - {"agent_conversations", "agent_messages", "agent_sync_imports"},
    2: REQUIRED_TABLES - {"agent_sync_imports"},
    3: REQUIRED_TABLES - {"automation_dispatch_audit", "agent_sync_imports"},
    4: REQUIRED_TABLES - {"agent_sync_imports"},
    5: REQUIRED_TABLES,
}


@dataclass(frozen=True)
class SchemaStatus:
    database_exists: bool
    current_version: int | None
    expected_version: int
    migration_status: str
    integrity: str
    missing_tables: tuple[str, ...]

    @property
    def healthy(self) -> bool:
        return (
            self.database_exists
            and self.current_version == self.expected_version
            and self.migration_status == "current"
            and self.integrity == "ok"
            and not self.missing_tables
        )


def inspect_schema(db_path: Path) -> SchemaStatus:
    path = db_path.expanduser()
    if not path.is_file():
        return SchemaStatus(
            database_exists=False,
            current_version=None,
            expected_version=SCHEMA_VERSION,
            migration_status="missing",
            integrity="not_checked",
            missing_tables=tuple(sorted(REQUIRED_TABLES)),
        )

    uri = f"file:{quote(str(path.resolve()), safe='/')}?mode=ro"
    try:
        with sqlite3.connect(uri, uri=True) as conn:
            current_version = int(conn.execute("PRAGMA user_version").fetchone()[0])
            integrity = str(conn.execute("PRAGMA quick_check").fetchone()[0])
            tables = {
                str(row[0])
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                ).fetchall()
            }
    except (OSError, sqlite3.Error, TypeError, ValueError):
        return SchemaStatus(
            database_exists=True,
            current_version=None,
            expected_version=SCHEMA_VERSION,
            migration_status="unreadable",
            integrity="unreadable",
            missing_tables=(),
        )

    if current_version < SCHEMA_VERSION:
        migration_status = "outdated"
    elif current_version > SCHEMA_VERSION:
        migration_status = "newer"
    else:
        migration_status = "current"
    return SchemaStatus(
        database_exists=True,
        current_version=current_version,
        expected_version=SCHEMA_VERSION,
        migration_status=migration_status,
        integrity=integrity,
        missing_tables=tuple(sorted(REQUIRED_TABLES - tables)),
    )


@dataclass
class WorkerState:
    worker_id: str
    computer: str
    ia_name: str
    protocol: str
    status: str
    current_task: str | None
    last_signal_at: float | None
    last_activity_at: float | None
    last_message: str | None
    last_alert_level: str | None
    last_alert_at: float | None
    updated_at: float


@dataclass(frozen=True)
class PresenceEvent:
    event_id: int
    worker_id: str
    event_type: str
    protocol: str
    occurred_at: float
    message: str | None
    task: str | None


@dataclass(frozen=True)
class PresenceAlert:
    alert_id: int
    worker_id: str
    protocol: str
    level: str
    triggered_at: float
    signal_age_seconds: float


@dataclass(frozen=True)
class RemoteQuestion:
    question_id: str
    worker_id: str
    prompt: str
    status: str
    channel_id: str | None
    external_message_id: str | None
    answer: str | None
    answered_by: str | None
    reply_message_id: str | None
    answer_transport: str | None
    target_session_id: str | None
    target_destination: str | None
    target_remote: str | None
    target_remote_auth_token_env: str | None
    target_window_id: str | None
    target_window_title: str | None
    target_window_pattern: str | None
    created_at: float
    expires_at: float
    answered_at: float | None
    input_emitted_at: float | None
    delivery_confirmed_at: float | None
    last_error: str | None
    updated_at: float


@dataclass(frozen=True)
class CodexSessionRef:
    session_id: str
    worker_id: str
    task: str | None
    observed_at: float


@dataclass(frozen=True)
class AutomationDispatchAudit:
    audit_id: str
    worker_id: str
    rule_id: str
    source: str
    trigger: str
    provider: str
    target_session_fingerprint: str
    occurrence_number: int
    transport_state: str
    confirmation_state: str
    attempted_at: float
    confirmed_at: float | None
    updated_at: float


@dataclass(frozen=True)
class AgentConversation:
    conversation_id: str
    worker_id: str
    agent_name: str
    session_id: str
    title: str | None
    created_at: float
    updated_at: float
    archived_at: float | None


@dataclass(frozen=True)
class AgentMessage:
    message_id: str
    conversation_id: str
    role: str
    direction: str
    transport: str
    content: str
    state: str
    correlation_kind: str | None
    correlation_id: str | None
    error_code: str | None
    discord_channel_id: str | None
    discord_message_id: str | None
    discord_state: str | None
    discord_error_code: str | None
    created_at: float
    updated_at: float


class PresenceStore:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(
            self.db_path,
            timeout=SQLITE_BUSY_TIMEOUT_SECONDS,
        )
        conn.execute(f"PRAGMA busy_timeout = {SQLITE_BUSY_TIMEOUT_MS}")
        conn.execute("PRAGMA foreign_keys = ON")
        conn.row_factory = sqlite3.Row
        return conn

    @contextmanager
    def session(self) -> Iterator[sqlite3.Connection]:
        conn = self.connect()
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self.session() as conn:
            current_version = int(conn.execute("PRAGMA user_version").fetchone()[0])
            if current_version > SCHEMA_VERSION:
                raise ValueError(
                    "Database schema is newer than this runtime: "
                    f"database={current_version} runtime={SCHEMA_VERSION}."
                )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS workers (
                    worker_id TEXT PRIMARY KEY,
                    computer TEXT NOT NULL,
                    ia_name TEXT NOT NULL,
                    protocol TEXT NOT NULL,
                    status TEXT NOT NULL,
                    current_task TEXT,
                    last_signal_at REAL,
                    last_activity_at REAL,
                    last_message TEXT,
                    last_alert_level TEXT,
                    last_alert_at REAL,
                    updated_at REAL NOT NULL
                )
                """
            )
            columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(workers)").fetchall()
            }
            if "last_alert_at" not in columns:
                conn.execute("ALTER TABLE workers ADD COLUMN last_alert_at REAL")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    worker_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    protocol TEXT NOT NULL,
                    occurred_at REAL NOT NULL,
                    message TEXT,
                    task TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    worker_id TEXT NOT NULL,
                    protocol TEXT NOT NULL,
                    level TEXT NOT NULL,
                    triggered_at REAL NOT NULL,
                    signal_age_seconds REAL NOT NULL
                )
                """
            )
            conn.execute(
                """
                UPDATE workers
                SET last_alert_at = (
                    SELECT MAX(alerts.triggered_at)
                    FROM alerts
                    WHERE alerts.worker_id = workers.worker_id
                )
                WHERE last_alert_at IS NULL
                  AND last_alert_level IS NOT NULL
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS remote_questions (
                    question_id TEXT PRIMARY KEY,
                    worker_id TEXT NOT NULL,
                    prompt TEXT NOT NULL,
                    status TEXT NOT NULL,
                    channel_id TEXT,
                    external_message_id TEXT UNIQUE,
                    answer TEXT,
                    answered_by TEXT,
                    reply_message_id TEXT UNIQUE,
                    answer_transport TEXT,
                    target_session_id TEXT,
                    target_destination TEXT,
                    target_remote TEXT,
                    target_remote_auth_token_env TEXT,
                    target_window_id TEXT,
                    target_window_title TEXT,
                    target_window_pattern TEXT,
                    created_at REAL NOT NULL,
                    expires_at REAL NOT NULL,
                    answered_at REAL,
                    input_emitted_at REAL,
                    delivery_confirmed_at REAL,
                    last_error TEXT,
                    updated_at REAL NOT NULL
                )
                """
            )
            question_columns = {
                row["name"]
                for row in conn.execute(
                    "PRAGMA table_info(remote_questions)"
                ).fetchall()
            }
            question_migrations = {
                "answer_transport": "TEXT",
                "target_session_id": "TEXT",
                "target_destination": "TEXT",
                "target_remote": "TEXT",
                "target_remote_auth_token_env": "TEXT",
            }
            for column, column_type in question_migrations.items():
                if column not in question_columns:
                    conn.execute(
                        f"ALTER TABLE remote_questions ADD COLUMN {column} {column_type}"
                    )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_remote_questions_status
                ON remote_questions(status, created_at)
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS agent_conversations (
                    conversation_id TEXT PRIMARY KEY,
                    worker_id TEXT NOT NULL,
                    agent_name TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    title TEXT,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    archived_at REAL,
                    UNIQUE (worker_id, agent_name, session_id)
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_agent_conversations_worker_time
                ON agent_conversations(worker_id, updated_at DESC)
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS agent_messages (
                    message_id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    transport TEXT NOT NULL,
                    content TEXT NOT NULL,
                    state TEXT NOT NULL,
                    correlation_kind TEXT,
                    correlation_id TEXT,
                    error_code TEXT,
                    discord_channel_id TEXT,
                    discord_message_id TEXT,
                    discord_state TEXT,
                    discord_error_code TEXT,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    FOREIGN KEY (conversation_id)
                        REFERENCES agent_conversations(conversation_id)
                        ON DELETE RESTRICT,
                    UNIQUE (correlation_kind, correlation_id)
                )
                """
            )
            message_columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(agent_messages)").fetchall()
            }
            message_migrations = {
                "discord_channel_id": "TEXT",
                "discord_message_id": "TEXT",
                "discord_state": "TEXT",
                "discord_error_code": "TEXT",
            }
            for column, column_type in message_migrations.items():
                if column not in message_columns:
                    conn.execute(
                        f"ALTER TABLE agent_messages ADD COLUMN {column} {column_type}"
                    )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_agent_messages_conversation_time
                ON agent_messages(conversation_id, created_at DESC, message_id DESC)
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS agent_sync_imports (
                    record_id TEXT PRIMARY KEY,
                    origin_device_id TEXT NOT NULL,
                    source_conversation_id TEXT NOT NULL,
                    source_message_id TEXT NOT NULL,
                    source_transport TEXT NOT NULL,
                    source_correlation_kind TEXT,
                    source_correlation_id TEXT,
                    local_conversation_id TEXT NOT NULL,
                    local_message_id TEXT NOT NULL UNIQUE,
                    imported_at REAL NOT NULL,
                    FOREIGN KEY (local_conversation_id)
                        REFERENCES agent_conversations(conversation_id)
                        ON DELETE RESTRICT,
                    FOREIGN KEY (local_message_id)
                        REFERENCES agent_messages(message_id)
                        ON DELETE RESTRICT
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_agent_sync_imports_origin
                ON agent_sync_imports(origin_device_id, imported_at DESC)
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS observer_state (
                    state_key TEXT PRIMARY KEY,
                    state_value TEXT NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS automation_dispatch_audit (
                    audit_id TEXT PRIMARY KEY,
                    worker_id TEXT NOT NULL,
                    rule_id TEXT NOT NULL,
                    source TEXT NOT NULL CHECK (
                        source IN ('prompt_rule', 'availability_recovery')
                    ),
                    trigger TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    target_session_fingerprint TEXT NOT NULL,
                    occurrence_number INTEGER NOT NULL CHECK (
                        occurrence_number > 0
                    ),
                    transport_state TEXT NOT NULL CHECK (
                        transport_state IN (
                            'dispatching',
                            'dispatch_started',
                            'input_emitted',
                            'failed_or_uncertain'
                        )
                    ),
                    confirmation_state TEXT NOT NULL CHECK (
                        confirmation_state IN (
                            'pending', 'confirmed', 'not_applicable'
                        )
                    ),
                    attempted_at REAL NOT NULL,
                    confirmed_at REAL,
                    updated_at REAL NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_dispatch_audit_worker_time
                ON automation_dispatch_audit(worker_id, attempted_at DESC)
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_dispatch_audit_pending
                ON automation_dispatch_audit(confirmation_state, worker_id)
                """
            )
            initialize_diagnostic_schema(conn)
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    def get_worker(self, worker_id: str) -> WorkerState | None:
        with self.session() as conn:
            row = conn.execute(
                "SELECT * FROM workers WHERE worker_id = ?",
                (worker_id,),
            ).fetchone()
        return self._row_to_worker(row) if row else None

    def list_workers(self, only_active: bool = False) -> list[WorkerState]:
        query = "SELECT * FROM workers"
        params: tuple[str, ...] = ()
        if only_active:
            query += " WHERE status = ?"
            params = ("active",)
        query += " ORDER BY computer, ia_name, worker_id"
        with self.session() as conn:
            rows = conn.execute(query, params).fetchall()
        return [self._row_to_worker(row) for row in rows]

    def latest_event_id(self) -> int:
        with self.session() as conn:
            row = conn.execute(
                "SELECT COALESCE(MAX(id), 0) AS id FROM events"
            ).fetchone()
        return int(row["id"])

    def list_events_after(
        self,
        event_id: int,
        *,
        limit: int = 100,
    ) -> list[PresenceEvent]:
        if event_id < 0:
            raise ValueError("Event cursor cannot be negative.")
        if limit <= 0:
            return []
        with self.session() as conn:
            rows = conn.execute(
                """
                SELECT id, worker_id, event_type, protocol, occurred_at, message, task
                FROM events
                WHERE id > ?
                ORDER BY id ASC
                LIMIT ?
                """,
                (event_id, limit),
            ).fetchall()
        return [self._row_to_event(row) for row in rows]

    def latest_alert_id(self) -> int:
        with self.session() as conn:
            row = conn.execute(
                "SELECT COALESCE(MAX(id), 0) AS id FROM alerts"
            ).fetchone()
        return int(row["id"])

    def list_alerts_after(
        self,
        alert_id: int,
        *,
        limit: int = 100,
    ) -> list[PresenceAlert]:
        if alert_id < 0:
            raise ValueError("Alert cursor cannot be negative.")
        if limit <= 0:
            return []
        with self.session() as conn:
            rows = conn.execute(
                """
                SELECT id, worker_id, protocol, level, triggered_at,
                       signal_age_seconds
                FROM alerts
                WHERE id > ?
                ORDER BY id ASC
                LIMIT ?
                """,
                (alert_id, limit),
            ).fetchall()
        return [self._row_to_alert(row) for row in rows]

    def latest_codex_session_id(self, worker_id: str) -> str | None:
        sessions = self.list_codex_sessions(worker_id=worker_id, limit=1)
        return sessions[0].session_id if sessions else None

    def list_codex_sessions(
        self,
        *,
        worker_id: str | None = None,
        limit: int = 50,
    ) -> list[CodexSessionRef]:
        if limit <= 0:
            return []
        where = "WHERE event_type LIKE 'observation:codex:%'"
        params: list[object] = []
        if worker_id is not None:
            where += " AND worker_id = ?"
            params.append(worker_id)
        where += " AND message LIKE '%session=%'"
        params.append(max(100, limit * 10))
        with self.session() as conn:
            rows = conn.execute(
                f"""
                SELECT worker_id, message, task, occurred_at
                FROM events
                {where}
                ORDER BY occurred_at DESC, id DESC
                LIMIT ?
                """,
                params,
            ).fetchall()
        sessions: list[CodexSessionRef] = []
        seen: set[str] = set()
        for row in rows:
            message = row["message"]
            if not isinstance(message, str):
                continue
            match = CODEX_SESSION_PATTERN.search(message)
            if not match or match.group(1) in seen:
                continue
            session_id = match.group(1)
            seen.add(session_id)
            sessions.append(
                CodexSessionRef(
                    session_id=session_id,
                    worker_id=row["worker_id"],
                    task=row["task"],
                    observed_at=row["occurred_at"],
                )
            )
            if len(sessions) >= limit:
                break
        return sessions

    def record_event(
        self,
        *,
        worker_id: str,
        computer: str,
        ia_name: str,
        protocol: str,
        event_type: str,
        message: str | None = None,
        task: str | None = None,
    ) -> WorkerState:
        now = time.time()
        previous = self.get_worker(worker_id)

        status = "idle" if event_type == "finish" else "active"
        current_task = task
        if current_task is None and previous is not None:
            current_task = previous.current_task
        if event_type == "finish":
            current_task = None

        if event_type == "touch" and previous is not None:
            last_signal_at = previous.last_signal_at
        else:
            last_signal_at = now

        worker = WorkerState(
            worker_id=worker_id,
            computer=computer,
            ia_name=ia_name,
            protocol=protocol,
            status=status,
            current_task=current_task,
            last_signal_at=last_signal_at,
            last_activity_at=now,
            last_message=message,
            last_alert_level=None,
            last_alert_at=None,
            updated_at=now,
        )

        with self.session() as conn:
            conn.execute(
                """
                INSERT INTO workers (
                    worker_id, computer, ia_name, protocol, status, current_task,
                    last_signal_at, last_activity_at, last_message,
                    last_alert_level, last_alert_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(worker_id) DO UPDATE SET
                    computer = excluded.computer,
                    ia_name = excluded.ia_name,
                    protocol = excluded.protocol,
                    status = excluded.status,
                    current_task = excluded.current_task,
                    last_signal_at = excluded.last_signal_at,
                    last_activity_at = excluded.last_activity_at,
                    last_message = excluded.last_message,
                    last_alert_level = excluded.last_alert_level,
                    last_alert_at = excluded.last_alert_at,
                    updated_at = excluded.updated_at
                """,
                (
                    worker.worker_id,
                    worker.computer,
                    worker.ia_name,
                    worker.protocol,
                    worker.status,
                    worker.current_task,
                    worker.last_signal_at,
                    worker.last_activity_at,
                    worker.last_message,
                    worker.last_alert_level,
                    worker.last_alert_at,
                    worker.updated_at,
                ),
            )
            conn.execute(
                """
                INSERT INTO events (
                    worker_id, event_type, protocol, occurred_at, message, task
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (worker_id, event_type, protocol, now, message, current_task),
            )
        return worker

    def update_task_label(
        self,
        *,
        worker_id: str,
        task: str,
        message: str | None = None,
        now: float | None = None,
    ) -> WorkerState:
        label = task.strip()
        if not label or len(label) > MAX_TASK_LABEL_LENGTH:
            raise ValueError(
                f"Task label must contain 1..{MAX_TASK_LABEL_LENGTH} characters."
            )
        worker = self.get_worker(worker_id)
        if worker is None:
            raise ValueError("Current project worker was not found. Run start-task first.")
        if worker.status != "active":
            raise ValueError("Current project worker is not active. Run start-task first.")
        changed_at = time.time() if now is None else now
        with self.session() as conn:
            conn.execute(
                """
                UPDATE workers
                SET current_task = ?, updated_at = ?
                WHERE worker_id = ?
                """,
                (label, changed_at, worker_id),
            )
            conn.execute(
                """
                INSERT INTO events (
                    worker_id, event_type, protocol, occurred_at, message, task
                ) VALUES (?, 'task_label_updated', ?, ?, ?, ?)
                """,
                (worker_id, worker.protocol, changed_at, message, label),
            )
        updated = self.get_worker(worker_id)
        assert updated is not None
        return updated

    def record_observation(
        self,
        *,
        worker_id: str,
        computer: str,
        ia_name: str,
        protocol: str,
        source: str,
        message: str | None = None,
        task: str | None = None,
        auto_start: bool = True,
        now: float | None = None,
    ) -> WorkerState | None:
        observed_at = time.time() if now is None else now
        previous = self.get_worker(worker_id)
        if previous is None and not auto_start:
            return None
        if previous is not None and previous.status != "active" and not auto_start:
            return None

        current_task = task
        if current_task is None and previous is not None:
            current_task = previous.current_task

        worker = WorkerState(
            worker_id=worker_id,
            computer=computer,
            ia_name=ia_name,
            protocol=protocol,
            status="active",
            current_task=current_task,
            last_signal_at=previous.last_signal_at if previous is not None else None,
            last_activity_at=observed_at,
            last_message=message,
            last_alert_level=None,
            last_alert_at=None,
            updated_at=observed_at,
        )

        with self.session() as conn:
            conn.execute(
                """
                INSERT INTO workers (
                    worker_id, computer, ia_name, protocol, status, current_task,
                    last_signal_at, last_activity_at, last_message,
                    last_alert_level, last_alert_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(worker_id) DO UPDATE SET
                    computer = excluded.computer,
                    ia_name = excluded.ia_name,
                    protocol = excluded.protocol,
                    status = excluded.status,
                    current_task = excluded.current_task,
                    last_activity_at = excluded.last_activity_at,
                    last_message = excluded.last_message,
                    last_alert_level = excluded.last_alert_level,
                    last_alert_at = excluded.last_alert_at,
                    updated_at = excluded.updated_at
                """,
                (
                    worker.worker_id,
                    worker.computer,
                    worker.ia_name,
                    worker.protocol,
                    worker.status,
                    worker.current_task,
                    worker.last_signal_at,
                    worker.last_activity_at,
                    worker.last_message,
                    worker.last_alert_level,
                    worker.last_alert_at,
                    worker.updated_at,
                ),
            )
            conn.execute(
                """
                INSERT INTO events (
                    worker_id, event_type, protocol, occurred_at, message, task
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    worker_id,
                    f"observation:{source}",
                    protocol,
                    observed_at,
                    message,
                    current_task,
                ),
            )
        return worker

    def record_alert(
        self,
        *,
        worker_id: str,
        protocol: str,
        level: str,
        signal_age_seconds: float,
        triggered_at: float | None = None,
    ) -> None:
        now = time.time() if triggered_at is None else triggered_at
        with self.session() as conn:
            conn.execute(
                """
                INSERT INTO alerts (
                    worker_id, protocol, level, triggered_at, signal_age_seconds
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (worker_id, protocol, level, now, signal_age_seconds),
            )
            conn.execute(
                """
                UPDATE workers
                SET last_alert_level = ?, last_alert_at = ?, updated_at = ?
                WHERE worker_id = ?
                """,
                (level, now, now, worker_id),
            )

    def create_question(
        self,
        *,
        worker_id: str,
        prompt: str,
        timeout_seconds: int,
        answer_transport: str | None = None,
        target_session_id: str | None = None,
        target_destination: str | None = None,
        target_remote: str | None = None,
        target_remote_auth_token_env: str | None = None,
        target_window_id: str | None = None,
        target_window_title: str | None = None,
        target_window_pattern: str | None = None,
        now: float | None = None,
    ) -> RemoteQuestion:
        created_at = time.time() if now is None else now
        question = RemoteQuestion(
            question_id=str(uuid.uuid4()),
            worker_id=worker_id,
            prompt=prompt,
            status="pending",
            channel_id=None,
            external_message_id=None,
            answer=None,
            answered_by=None,
            reply_message_id=None,
            answer_transport=answer_transport,
            target_session_id=target_session_id,
            target_destination=target_destination,
            target_remote=target_remote,
            target_remote_auth_token_env=target_remote_auth_token_env,
            target_window_id=target_window_id,
            target_window_title=target_window_title,
            target_window_pattern=target_window_pattern,
            created_at=created_at,
            expires_at=created_at + timeout_seconds,
            answered_at=None,
            input_emitted_at=None,
            delivery_confirmed_at=None,
            last_error=None,
            updated_at=created_at,
        )
        with self.session() as conn:
            conn.execute(
                """
                INSERT INTO remote_questions (
                    question_id, worker_id, prompt, status, channel_id,
                    external_message_id, answer, answered_by, reply_message_id,
                    answer_transport, target_session_id, target_destination,
                    target_remote, target_remote_auth_token_env,
                    target_window_id, target_window_title, target_window_pattern,
                    created_at, expires_at, answered_at, input_emitted_at,
                    delivery_confirmed_at, last_error, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    question.question_id,
                    question.worker_id,
                    question.prompt,
                    question.status,
                    question.channel_id,
                    question.external_message_id,
                    question.answer,
                    question.answered_by,
                    question.reply_message_id,
                    question.answer_transport,
                    question.target_session_id,
                    question.target_destination,
                    question.target_remote,
                    question.target_remote_auth_token_env,
                    question.target_window_id,
                    question.target_window_title,
                    question.target_window_pattern,
                    question.created_at,
                    question.expires_at,
                    question.answered_at,
                    question.input_emitted_at,
                    question.delivery_confirmed_at,
                    question.last_error,
                    question.updated_at,
                ),
            )
        return question

    def mark_question_published(
        self,
        question_id: str,
        *,
        channel_id: str,
        external_message_id: str,
        now: float | None = None,
    ) -> RemoteQuestion:
        updated_at = time.time() if now is None else now
        with self.session() as conn:
            cursor = conn.execute(
                """
                UPDATE remote_questions
                SET channel_id = ?, external_message_id = ?, updated_at = ?
                WHERE question_id = ? AND status = 'pending'
                """,
                (channel_id, external_message_id, updated_at, question_id),
            )
        if cursor.rowcount != 1:
            raise ValueError(f"Pergunta nao esta pendente: {question_id}")
        return self.require_question(question_id)

    def mark_question_error(
        self,
        question_id: str,
        *,
        status: str,
        error: str,
        allowed_statuses: tuple[str, ...],
        now: float | None = None,
    ) -> RemoteQuestion:
        updated_at = time.time() if now is None else now
        placeholders = ", ".join("?" for _ in allowed_statuses)
        params = (status, error, updated_at, question_id, *allowed_statuses)
        with self.session() as conn:
            cursor = conn.execute(
                f"""
                UPDATE remote_questions
                SET status = ?, last_error = ?, updated_at = ?
                WHERE question_id = ? AND status IN ({placeholders})
                """,
                params,
            )
        if cursor.rowcount != 1:
            raise ValueError(
                f"Estado da pergunta nao permite a operacao: {question_id}"
            )
        return self.require_question(question_id)

    def record_question_answer(
        self,
        *,
        external_message_id: str,
        channel_id: str,
        reply_message_id: str,
        answered_by: str,
        answer: str,
        now: float | None = None,
    ) -> RemoteQuestion | None:
        answered_at = time.time() if now is None else now
        with self.session() as conn:
            row = conn.execute(
                """
                SELECT * FROM remote_questions
                WHERE external_message_id = ? AND channel_id = ?
                """,
                (external_message_id, channel_id),
            ).fetchone()
            if row is None:
                return None
            question = self._row_to_question(row)
            if question.status != "pending":
                return None
            if question.expires_at <= answered_at:
                conn.execute(
                    """
                    UPDATE remote_questions
                    SET status = 'expired', updated_at = ?
                    WHERE question_id = ? AND status = 'pending'
                    """,
                    (answered_at, question.question_id),
                )
                return None
            try:
                cursor = conn.execute(
                    """
                    UPDATE remote_questions
                    SET status = 'answered', answer = ?, answered_by = ?,
                        reply_message_id = ?, answered_at = ?, last_error = NULL,
                        updated_at = ?
                    WHERE question_id = ? AND status = 'pending'
                    """,
                    (
                        answer,
                        answered_by,
                        reply_message_id,
                        answered_at,
                        answered_at,
                        question.question_id,
                    ),
                )
            except sqlite3.IntegrityError:
                return None
        if cursor.rowcount != 1:
            return None
        return self.require_question(question.question_id)

    def mark_input_emitted(
        self,
        question_id: str,
        *,
        now: float | None = None,
        allow_retry: bool = False,
    ) -> RemoteQuestion:
        emitted_at = time.time() if now is None else now
        allowed = ("answered", "dispatch_failed") if allow_retry else ("answered",)
        placeholders = ", ".join("?" for _ in allowed)
        with self.session() as conn:
            cursor = conn.execute(
                f"""
                UPDATE remote_questions
                SET status = 'input_emitted', input_emitted_at = ?,
                    last_error = NULL, updated_at = ?
                WHERE question_id = ? AND status IN ({placeholders})
                """,
                (emitted_at, emitted_at, question_id, *allowed),
            )
        if cursor.rowcount != 1:
            raise ValueError(f"Resposta nao esta pronta para entrega: {question_id}")
        return self.require_question(question_id)

    def confirm_deliveries(
        self,
        *,
        worker_id: str,
        observed_at: float,
        timeout_seconds: int,
        session_id: str | None = None,
    ) -> int:
        with self.session() as conn:
            cursor = conn.execute(
                """
                UPDATE remote_questions
                SET status = 'delivery_confirmed',
                    delivery_confirmed_at = ?,
                    updated_at = ?
                WHERE worker_id = ?
                  AND status = 'input_emitted'
                  AND input_emitted_at <= ?
                  AND input_emitted_at >= ?
                  AND (
                      answer_transport IS NULL
                      OR answer_transport != 'native'
                      OR target_session_id = ?
                  )
                """,
                (
                    observed_at,
                    observed_at,
                    worker_id,
                    observed_at,
                    observed_at - timeout_seconds,
                    session_id,
                ),
            )
            message_cursor = conn.execute(
                """
                UPDATE agent_messages
                SET state = 'delivery_confirmed', updated_at = ?
                WHERE message_id IN (
                    SELECT message.message_id
                    FROM agent_messages AS message
                    JOIN agent_conversations AS conversation
                      ON conversation.conversation_id = message.conversation_id
                    WHERE conversation.worker_id = ?
                      AND conversation.session_id = ?
                      AND message.state IN ('dispatch_started', 'input_emitted')
                      AND message.updated_at <= ?
                      AND message.updated_at >= ?
                )
                """,
                (
                    observed_at,
                    worker_id,
                    session_id,
                    observed_at,
                    observed_at - timeout_seconds,
                ),
            )
        return cursor.rowcount + message_cursor.rowcount

    def expire_questions(self, now: float | None = None) -> int:
        checked_at = time.time() if now is None else now
        with self.session() as conn:
            cursor = conn.execute(
                """
                UPDATE remote_questions
                SET status = 'expired', updated_at = ?
                WHERE status = 'pending' AND expires_at <= ?
                """,
                (checked_at, checked_at),
            )
        return cursor.rowcount

    def get_question(self, question_id: str) -> RemoteQuestion | None:
        with self.session() as conn:
            row = conn.execute(
                "SELECT * FROM remote_questions WHERE question_id = ?",
                (question_id,),
            ).fetchone()
        return self._row_to_question(row) if row else None

    def require_question(self, question_id: str) -> RemoteQuestion:
        question = self.get_question(question_id)
        if question is None:
            raise ValueError(f"Pergunta nao encontrada: {question_id}")
        return question

    def list_questions(
        self,
        *,
        status: str | None = None,
        worker_id: str | None = None,
        limit: int = 50,
    ) -> list[RemoteQuestion]:
        query = "SELECT * FROM remote_questions"
        filters: list[str] = []
        params: list[object] = []
        if status:
            filters.append("status = ?")
            params.append(status)
        if worker_id:
            filters.append("worker_id = ?")
            params.append(worker_id)
        if filters:
            query += " WHERE " + " AND ".join(filters)
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        with self.session() as conn:
            rows = conn.execute(query, tuple(params)).fetchall()
        return [self._row_to_question(row) for row in rows]

    def get_or_create_conversation(
        self,
        *,
        worker_id: str,
        agent_name: str,
        session_id: str,
        title: str | None = None,
        now: float | None = None,
    ) -> AgentConversation:
        timestamp = time.time() if now is None else now
        conversation_id = uuid.uuid4().hex
        with self.session() as conn:
            conn.execute(
                """
                INSERT INTO agent_conversations (
                    conversation_id, worker_id, agent_name, session_id, title,
                    created_at, updated_at, archived_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL)
                ON CONFLICT(worker_id, agent_name, session_id) DO UPDATE SET
                    title = COALESCE(agent_conversations.title, excluded.title)
                """,
                (
                    conversation_id,
                    worker_id,
                    agent_name,
                    session_id,
                    title,
                    timestamp,
                    timestamp,
                ),
            )
            row = conn.execute(
                """
                SELECT * FROM agent_conversations
                WHERE worker_id = ? AND agent_name = ? AND session_id = ?
                """,
                (worker_id, agent_name, session_id),
            ).fetchone()
        assert row is not None
        return self._row_to_conversation(row)

    def get_conversation(self, conversation_id: str) -> AgentConversation | None:
        with self.session() as conn:
            row = conn.execute(
                "SELECT * FROM agent_conversations WHERE conversation_id = ?",
                (conversation_id,),
            ).fetchone()
        return self._row_to_conversation(row) if row else None

    def list_conversations(
        self,
        *,
        worker_id: str,
        limit: int = 50,
        offset: int = 0,
    ) -> list[AgentConversation]:
        with self.session() as conn:
            rows = conn.execute(
                """
                SELECT * FROM agent_conversations
                WHERE worker_id = ? AND archived_at IS NULL
                ORDER BY updated_at DESC, conversation_id DESC
                LIMIT ? OFFSET ?
                """,
                (worker_id, limit, offset),
            ).fetchall()
        return [self._row_to_conversation(row) for row in rows]

    def archive_conversation(
        self,
        conversation_id: str,
        *,
        now: float | None = None,
    ) -> AgentConversation:
        timestamp = time.time() if now is None else now
        with self.session() as conn:
            cursor = conn.execute(
                """
                UPDATE agent_conversations
                SET archived_at = ?, updated_at = ?
                WHERE conversation_id = ? AND archived_at IS NULL
                """,
                (timestamp, timestamp, conversation_id),
            )
        if cursor.rowcount != 1:
            raise ValueError(
                f"Conversa nao encontrada ou ja arquivada: {conversation_id}"
            )
        conversation = self.get_conversation(conversation_id)
        assert conversation is not None
        return conversation

    def append_agent_message(
        self,
        *,
        conversation_id: str,
        role: str,
        direction: str,
        transport: str,
        content: str,
        state: str,
        correlation_kind: str | None = None,
        correlation_id: str | None = None,
        error_code: str | None = None,
        now: float | None = None,
    ) -> AgentMessage:
        timestamp = time.time() if now is None else now
        message_id = uuid.uuid4().hex
        with self.session() as conn:
            conn.execute(
                """
                INSERT INTO agent_messages (
                    message_id, conversation_id, role, direction, transport,
                    content, state, correlation_kind, correlation_id,
                    error_code, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(correlation_kind, correlation_id) DO NOTHING
                """,
                (
                    message_id,
                    conversation_id,
                    role,
                    direction,
                    transport,
                    content,
                    state,
                    correlation_kind,
                    correlation_id,
                    error_code,
                    timestamp,
                    timestamp,
                ),
            )
            if correlation_kind is not None and correlation_id is not None:
                row = conn.execute(
                    """
                    SELECT * FROM agent_messages
                    WHERE correlation_kind = ? AND correlation_id = ?
                    """,
                    (correlation_kind, correlation_id),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT * FROM agent_messages WHERE message_id = ?",
                    (message_id,),
                ).fetchone()
            conn.execute(
                """
                UPDATE agent_conversations SET updated_at = ?
                WHERE conversation_id = ?
                """,
                (timestamp, conversation_id),
            )
        assert row is not None
        return self._row_to_agent_message(row)

    def update_agent_message_state(
        self,
        message_id: str,
        *,
        state: str,
        error_code: str | None = None,
        now: float | None = None,
    ) -> AgentMessage:
        timestamp = time.time() if now is None else now
        with self.session() as conn:
            cursor = conn.execute(
                """
                UPDATE agent_messages
                SET state = ?, error_code = ?, updated_at = ?
                WHERE message_id = ?
                """,
                (state, error_code, timestamp, message_id),
            )
        if cursor.rowcount != 1:
            raise ValueError(f"Mensagem nao encontrada: {message_id}")
        message = self.get_agent_message(message_id)
        assert message is not None
        return message

    def update_agent_message_discord(
        self,
        message_id: str,
        *,
        state: str,
        channel_id: str | None = None,
        external_message_id: str | None = None,
        error_code: str | None = None,
        now: float | None = None,
    ) -> AgentMessage:
        timestamp = time.time() if now is None else now
        with self.session() as conn:
            cursor = conn.execute(
                """
                UPDATE agent_messages
                SET discord_state = ?, discord_channel_id = ?,
                    discord_message_id = ?, discord_error_code = ?, updated_at = ?
                WHERE message_id = ?
                """,
                (
                    state,
                    channel_id,
                    external_message_id,
                    error_code,
                    timestamp,
                    message_id,
                ),
            )
        if cursor.rowcount != 1:
            raise ValueError(f"Mensagem nao encontrada: {message_id}")
        message = self.get_agent_message(message_id)
        assert message is not None
        return message

    def get_agent_message(self, message_id: str) -> AgentMessage | None:
        with self.session() as conn:
            row = conn.execute(
                "SELECT * FROM agent_messages WHERE message_id = ?",
                (message_id,),
            ).fetchone()
        return self._row_to_agent_message(row) if row else None

    def get_agent_message_by_correlation(
        self,
        correlation_kind: str,
        correlation_id: str,
    ) -> AgentMessage | None:
        with self.session() as conn:
            row = conn.execute(
                """
                SELECT * FROM agent_messages
                WHERE correlation_kind = ? AND correlation_id = ?
                """,
                (correlation_kind, correlation_id),
            ).fetchone()
        return self._row_to_agent_message(row) if row else None

    def list_agent_messages(
        self,
        *,
        conversation_id: str,
        limit: int = 50,
        before: tuple[float, str] | None = None,
    ) -> list[AgentMessage]:
        query = "SELECT * FROM agent_messages WHERE conversation_id = ?"
        params: list[object] = [conversation_id]
        if before is not None:
            query += " AND (created_at < ? OR (created_at = ? AND message_id < ?))"
            params.extend((before[0], before[0], before[1]))
        query += " ORDER BY created_at DESC, message_id DESC LIMIT ?"
        params.append(limit)
        with self.session() as conn:
            rows = conn.execute(query, tuple(params)).fetchall()
        return [self._row_to_agent_message(row) for row in reversed(rows)]

    def get_observer_state(self, key: str) -> str | None:
        with self.session() as conn:
            row = conn.execute(
                "SELECT state_value FROM observer_state WHERE state_key = ?",
                (key,),
            ).fetchone()
        return row["state_value"] if row else None

    def set_observer_state(
        self,
        key: str,
        value: str,
        *,
        now: float | None = None,
    ) -> None:
        updated_at = time.time() if now is None else now
        with self.session() as conn:
            conn.execute(
                """
                INSERT INTO observer_state (state_key, state_value, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(state_key) DO UPDATE SET
                    state_value = excluded.state_value,
                    updated_at = excluded.updated_at
                """,
                (key, value, updated_at),
            )

    def claim_automation_dispatch(
        self,
        *,
        worker_id: str,
        rule_id: str,
        source: str,
        trigger: str,
        provider: str,
        session_id: str,
        attempted_at: float | None = None,
    ) -> AutomationDispatchAudit:
        if source not in {"prompt_rule", "availability_recovery"}:
            raise ValueError(f"Unsupported automation source: {source}")
        values = (worker_id, rule_id, trigger, provider, session_id)
        if any(not value.strip() for value in values):
            raise ValueError("Automation audit fields cannot be empty.")
        timestamp = time.time() if attempted_at is None else attempted_at
        audit_id = uuid.uuid4().hex
        fingerprint = automation_session_fingerprint(worker_id, session_id)
        with self.session() as conn:
            row = conn.execute(
                """
                SELECT COUNT(*) AS count
                FROM automation_dispatch_audit
                WHERE worker_id = ? AND rule_id = ? AND source = ?
                """,
                (worker_id, rule_id, source),
            ).fetchone()
            occurrence_number = int(row["count"]) + 1
            conn.execute(
                """
                INSERT INTO automation_dispatch_audit (
                    audit_id, worker_id, rule_id, source, trigger, provider,
                    target_session_fingerprint, occurrence_number,
                    transport_state, confirmation_state, attempted_at,
                    confirmed_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'dispatching', 'pending', ?, NULL, ?)
                """,
                (
                    audit_id,
                    worker_id,
                    rule_id,
                    source,
                    trigger,
                    provider,
                    fingerprint,
                    occurrence_number,
                    timestamp,
                    timestamp,
                ),
            )
        audit = self.get_automation_dispatch_audit(audit_id)
        assert audit is not None
        return audit

    def complete_automation_dispatch(
        self,
        audit_id: str,
        *,
        transport_state: str,
        updated_at: float | None = None,
    ) -> AutomationDispatchAudit:
        if transport_state not in {
            "dispatch_started",
            "input_emitted",
            "failed_or_uncertain",
        }:
            raise ValueError(f"Unsupported transport state: {transport_state}")
        timestamp = time.time() if updated_at is None else updated_at
        confirmation = (
            "not_applicable"
            if transport_state == "failed_or_uncertain"
            else "pending"
        )
        with self.session() as conn:
            cursor = conn.execute(
                """
                UPDATE automation_dispatch_audit
                SET transport_state = ?, confirmation_state = ?, updated_at = ?
                WHERE audit_id = ? AND transport_state = 'dispatching'
                """,
                (transport_state, confirmation, timestamp, audit_id),
            )
        if cursor.rowcount != 1:
            raise ValueError(f"Automation audit is not dispatching: {audit_id}")
        audit = self.get_automation_dispatch_audit(audit_id)
        assert audit is not None
        return audit

    def confirm_pending_automation_dispatches(self) -> int:
        pending = self.list_automation_dispatch_audits(
            confirmation_state="pending",
            limit=1000,
        )
        confirmed = 0
        sessions_by_worker: dict[str, list[CodexSessionRef]] = {}
        for audit in pending:
            sessions = sessions_by_worker.get(audit.worker_id)
            if sessions is None:
                sessions = self.list_codex_sessions(
                    worker_id=audit.worker_id,
                    limit=100,
                )
                sessions_by_worker[audit.worker_id] = sessions
            observed_at = max(
                (
                    session.observed_at
                    for session in sessions
                    if session.observed_at > audit.attempted_at
                    and automation_session_fingerprint(
                        audit.worker_id,
                        session.session_id,
                    )
                    == audit.target_session_fingerprint
                ),
                default=None,
            )
            if observed_at is None:
                continue
            with self.session() as conn:
                cursor = conn.execute(
                    """
                    UPDATE automation_dispatch_audit
                    SET confirmation_state = 'confirmed', confirmed_at = ?,
                        updated_at = ?
                    WHERE audit_id = ? AND confirmation_state = 'pending'
                    """,
                    (observed_at, observed_at, audit.audit_id),
                )
            confirmed += cursor.rowcount
        return confirmed

    def get_automation_dispatch_audit(
        self,
        audit_id: str,
    ) -> AutomationDispatchAudit | None:
        with self.session() as conn:
            row = conn.execute(
                "SELECT * FROM automation_dispatch_audit WHERE audit_id = ?",
                (audit_id,),
            ).fetchone()
        return self._row_to_automation_dispatch_audit(row) if row else None

    def list_automation_dispatch_audits(
        self,
        *,
        worker_id: str | None = None,
        confirmation_state: str | None = None,
        limit: int = 20,
    ) -> list[AutomationDispatchAudit]:
        if limit <= 0:
            return []
        if limit > 1000:
            raise ValueError("Automation audit limit cannot exceed 1000.")
        where: list[str] = []
        params: list[object] = []
        if worker_id is not None:
            where.append("worker_id = ?")
            params.append(worker_id)
        if confirmation_state is not None:
            if confirmation_state not in {"pending", "confirmed", "not_applicable"}:
                raise ValueError(
                    f"Unsupported confirmation state: {confirmation_state}"
                )
            where.append("confirmation_state = ?")
            params.append(confirmation_state)
        clause = f"WHERE {' AND '.join(where)}" if where else ""
        params.append(limit)
        with self.session() as conn:
            rows = conn.execute(
                f"""
                SELECT * FROM automation_dispatch_audit
                {clause}
                ORDER BY attempted_at DESC, audit_id DESC
                LIMIT ?
                """,
                tuple(params),
            ).fetchall()
        return [self._row_to_automation_dispatch_audit(row) for row in rows]

    @staticmethod
    def _row_to_worker(row: sqlite3.Row) -> WorkerState:
        return WorkerState(
            worker_id=row["worker_id"],
            computer=row["computer"],
            ia_name=row["ia_name"],
            protocol=row["protocol"],
            status=row["status"],
            current_task=row["current_task"],
            last_signal_at=row["last_signal_at"],
            last_activity_at=row["last_activity_at"],
            last_message=row["last_message"],
            last_alert_level=row["last_alert_level"],
            last_alert_at=row["last_alert_at"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def _row_to_event(row: sqlite3.Row) -> PresenceEvent:
        return PresenceEvent(
            event_id=row["id"],
            worker_id=row["worker_id"],
            event_type=row["event_type"],
            protocol=row["protocol"],
            occurred_at=row["occurred_at"],
            message=row["message"],
            task=row["task"],
        )

    @staticmethod
    def _row_to_alert(row: sqlite3.Row) -> PresenceAlert:
        return PresenceAlert(
            alert_id=row["id"],
            worker_id=row["worker_id"],
            protocol=row["protocol"],
            level=row["level"],
            triggered_at=row["triggered_at"],
            signal_age_seconds=row["signal_age_seconds"],
        )

    @staticmethod
    def _row_to_automation_dispatch_audit(
        row: sqlite3.Row,
    ) -> AutomationDispatchAudit:
        return AutomationDispatchAudit(
            audit_id=row["audit_id"],
            worker_id=row["worker_id"],
            rule_id=row["rule_id"],
            source=row["source"],
            trigger=row["trigger"],
            provider=row["provider"],
            target_session_fingerprint=row["target_session_fingerprint"],
            occurrence_number=row["occurrence_number"],
            transport_state=row["transport_state"],
            confirmation_state=row["confirmation_state"],
            attempted_at=row["attempted_at"],
            confirmed_at=row["confirmed_at"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def _row_to_question(row: sqlite3.Row) -> RemoteQuestion:
        return RemoteQuestion(
            question_id=row["question_id"],
            worker_id=row["worker_id"],
            prompt=row["prompt"],
            status=row["status"],
            channel_id=row["channel_id"],
            external_message_id=row["external_message_id"],
            answer=row["answer"],
            answered_by=row["answered_by"],
            reply_message_id=row["reply_message_id"],
            answer_transport=row["answer_transport"],
            target_session_id=row["target_session_id"],
            target_destination=row["target_destination"],
            target_remote=row["target_remote"],
            target_remote_auth_token_env=row["target_remote_auth_token_env"],
            target_window_id=row["target_window_id"],
            target_window_title=row["target_window_title"],
            target_window_pattern=row["target_window_pattern"],
            created_at=row["created_at"],
            expires_at=row["expires_at"],
            answered_at=row["answered_at"],
            input_emitted_at=row["input_emitted_at"],
            delivery_confirmed_at=row["delivery_confirmed_at"],
            last_error=row["last_error"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def _row_to_conversation(row: sqlite3.Row) -> AgentConversation:
        return AgentConversation(
            conversation_id=row["conversation_id"],
            worker_id=row["worker_id"],
            agent_name=row["agent_name"],
            session_id=row["session_id"],
            title=row["title"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            archived_at=row["archived_at"],
        )

    @staticmethod
    def _row_to_agent_message(row: sqlite3.Row) -> AgentMessage:
        return AgentMessage(
            message_id=row["message_id"],
            conversation_id=row["conversation_id"],
            role=row["role"],
            direction=row["direction"],
            transport=row["transport"],
            content=row["content"],
            state=row["state"],
            correlation_kind=row["correlation_kind"],
            correlation_id=row["correlation_id"],
            error_code=row["error_code"],
            discord_channel_id=row["discord_channel_id"],
            discord_message_id=row["discord_message_id"],
            discord_state=row["discord_state"],
            discord_error_code=row["discord_error_code"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
