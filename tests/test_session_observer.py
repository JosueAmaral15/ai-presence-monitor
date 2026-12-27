from __future__ import annotations

import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from ai_presence_monitor.codex_app_server import (
    CodexAppServerError,
    CodexThreadListItem,
)
from ai_presence_monitor.session_observer import (
    CodexSessionObservation,
    CodexSessionSubject,
    observe_local_codex_sessions,
)
from ai_presence_monitor.store import CodexSessionRef


class CodexSessionSubjectTests(unittest.TestCase):
    def test_notifies_observers_only_when_sanitized_snapshot_changes(self) -> None:
        snapshots = iter(
            [
                (
                    CodexThreadListItem(
                        "thread-1",
                        "project",
                        "active",
                        (),
                        100,
                    ),
                ),
                (
                    CodexThreadListItem(
                        "thread-1",
                        "project",
                        "active",
                        (),
                        100,
                    ),
                ),
                (),
            ]
        )
        subject = CodexSessionSubject(lambda: next(snapshots))
        received: list[CodexSessionObservation] = []
        unsubscribe = subject.subscribe(received.append)

        subject.refresh()
        subject.refresh()
        subject.refresh()
        unsubscribe()

        self.assertEqual(len(received), 2)
        self.assertEqual(received[0].sessions[0].thread_id, "thread-1")
        self.assertEqual(received[1].sessions, ())

    def test_reports_bounded_observation_error_without_raising(self) -> None:
        subject = CodexSessionSubject(
            lambda: (_ for _ in ()).throw(CodexAppServerError("bounded failure"))
        )

        observation = subject.refresh()

        self.assertEqual(observation.sessions, ())
        self.assertEqual(observation.error, "bounded failure")

    def test_recent_verified_hook_overlays_standalone_not_loaded_state(self) -> None:
        store = Mock()
        store.list_workers.return_value = [
            SimpleNamespace(worker_id="worker", status="active")
        ]
        store.list_codex_sessions.return_value = [
            CodexSessionRef("thread-1", "worker", "Current task", 950.0)
        ]
        app_session = CodexThreadListItem(
            "thread-1",
            "project",
            "notLoaded",
            (),
            900,
        )

        sessions = observe_local_codex_sessions(
            store,
            now=1_000.0,
            active_window_seconds=100,
            app_reader=lambda: (app_session,),
        )

        self.assertEqual(sessions[0].status, "active")
        self.assertEqual(sessions[0].project_label, "Current task")
        self.assertEqual(sessions[0].updated_at, 950)

    def test_old_hook_does_not_create_false_active_session(self) -> None:
        store = Mock()
        store.list_workers.return_value = [
            SimpleNamespace(worker_id="worker", status="active")
        ]
        store.list_codex_sessions.return_value = [
            CodexSessionRef("thread-1", "worker", "Old task", 100.0)
        ]

        sessions = observe_local_codex_sessions(
            store,
            now=1_000.0,
            active_window_seconds=100,
            app_reader=lambda: (),
        )

        self.assertEqual(sessions[0].status, "idle")

    def test_active_window_follows_each_worker_protocol(self) -> None:
        store = Mock()
        store.list_workers.return_value = [
            SimpleNamespace(
                worker_id="protocol-1-worker",
                status="active",
                protocol="protocol1",
            ),
            SimpleNamespace(
                worker_id="protocol-2-worker",
                status="active",
                protocol="protocol2",
            ),
        ]
        store.list_codex_sessions.return_value = [
            CodexSessionRef(
                "protocol-1-session",
                "protocol-1-worker",
                "Protocol 1 task",
                500.0,
            ),
            CodexSessionRef(
                "protocol-2-session",
                "protocol-2-worker",
                "Protocol 2 task",
                500.0,
            ),
        ]

        sessions = observe_local_codex_sessions(
            store,
            now=2_000.0,
            app_reader=lambda: (),
        )
        states = {session.thread_id: session.status for session in sessions}

        self.assertEqual(states["protocol-1-session"], "active")
        self.assertEqual(states["protocol-2-session"], "idle")


if __name__ == "__main__":
    unittest.main()
