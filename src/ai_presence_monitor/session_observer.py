from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass

from .codex_app_server import (
    CodexAppServerError,
    CodexThreadListItem,
    list_codex_threads,
)
from .protocols import get_protocol
from .store import PresenceStore

DEFAULT_ACTIVE_SESSION_WINDOW_SECONDS = 15 * 60


@dataclass(frozen=True)
class CodexSessionObservation:
    sessions: tuple[CodexThreadListItem, ...]
    error: str | None = None


SessionSubscriber = Callable[[CodexSessionObservation], None]
SessionReader = Callable[[], tuple[CodexThreadListItem, ...]]


class CodexSessionSubject:
    """Polls sanitized Codex metadata and notifies GUI observers on change."""

    def __init__(self, reader: SessionReader | None = None) -> None:
        self._reader = reader or list_codex_threads
        self._subscribers: list[SessionSubscriber] = []
        self._last: CodexSessionObservation | None = None

    def subscribe(self, subscriber: SessionSubscriber) -> Callable[[], None]:
        if subscriber not in self._subscribers:
            self._subscribers.append(subscriber)

        def unsubscribe() -> None:
            if subscriber in self._subscribers:
                self._subscribers.remove(subscriber)

        return unsubscribe

    def refresh(self) -> CodexSessionObservation:
        try:
            observation = CodexSessionObservation(self._reader())
        except (CodexAppServerError, OSError, ValueError) as exc:
            observation = CodexSessionObservation((), _safe_observer_error(exc))
        if observation != self._last:
            self._last = observation
            for subscriber in tuple(self._subscribers):
                subscriber(observation)
        return observation


def _safe_observer_error(error: Exception) -> str:
    if isinstance(error, CodexAppServerError):
        return str(error)
    return f"Codex session observation failed ({type(error).__name__})."


def observe_local_codex_sessions(
    store: PresenceStore,
    *,
    now: float | None = None,
    active_window_seconds: int | None = None,
    app_reader: SessionReader = list_codex_threads,
) -> tuple[CodexThreadListItem, ...]:
    if active_window_seconds is not None and active_window_seconds <= 0:
        raise ValueError("active_window_seconds must be greater than zero.")
    checked_at = time.time() if now is None else now
    try:
        app_sessions = app_reader()
    except (CodexAppServerError, OSError):
        app_sessions = ()
    sessions = {session.thread_id: session for session in app_sessions}
    workers = {worker.worker_id: worker for worker in store.list_workers()}
    for reference in store.list_codex_sessions(limit=100):
        worker = workers.get(reference.worker_id)
        activity_window = active_window_seconds or _red_inactivity_seconds(worker)
        recently_observed = (
            checked_at - activity_window
            <= reference.observed_at
            <= checked_at + 300
        )
        active = worker is not None and worker.status == "active" and recently_observed
        current = sessions.get(reference.session_id)
        project_label = _safe_project_label(
            reference.task,
            fallback=current.project_label if current is not None else "observed session",
        )
        current_updated_at = (
            current.updated_at
            if current is not None and current.updated_at is not None
            else 0
        )
        sessions[reference.session_id] = CodexThreadListItem(
            thread_id=reference.session_id,
            project_label=project_label,
            status="active" if active else (current.status if current else "idle"),
            active_flags=current.active_flags if current else (),
            updated_at=max(
                int(reference.observed_at),
                current_updated_at,
            ),
        )
    return tuple(
        sorted(
            sessions.values(),
            key=lambda session: (
                session.status != "active",
                -(session.updated_at or 0),
                session.thread_id,
            ),
        )
    )


def _safe_project_label(value: str | None, *, fallback: str) -> str:
    clean = (value or "").strip()
    if not clean or len(clean) > 128 or any(ord(character) < 32 for character in clean):
        return fallback
    return clean


def _red_inactivity_seconds(worker: object) -> int:
    protocol_id = getattr(worker, "protocol", None)
    if not isinstance(protocol_id, str):
        return DEFAULT_ACTIVE_SESSION_WINDOW_SECONDS
    try:
        protocol = get_protocol(protocol_id)
    except ValueError:
        return DEFAULT_ACTIVE_SESSION_WINDOW_SECONDS
    red = next(
        (threshold.after_seconds for threshold in protocol.thresholds if threshold.level == "red"),
        None,
    )
    return red or DEFAULT_ACTIVE_SESSION_WINDOW_SECONDS
