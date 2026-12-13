from __future__ import annotations

import argparse
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

from ai_presence_monitor.cli import _set_task, _start_task, _task_status, build_parser
from ai_presence_monitor.store import PresenceStore
from tests.test_cli import make_config


class TaskCommandTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.project = self.root / "project"
        self.project.mkdir()
        self.config = make_config(self.root)
        self.previous_cwd = Path.cwd()
        os.chdir(self.project)
        self.addCleanup(os.chdir, self.previous_cwd)

    def args(self, **overrides: object) -> argparse.Namespace:
        values: dict[str, object] = {
            "project": self.project,
            "computer": None,
            "ai": "codex",
            "protocol": "protocol2",
            "task": "APP-TOOLS-SHORTCUTS-01",
            "message": None,
            "json": False,
            "dry_run": True,
        }
        values.update(overrides)
        return argparse.Namespace(**values)

    def test_parser_requires_task_for_explicit_task_commands(self) -> None:
        parser = build_parser()
        with redirect_stdout(StringIO()):
            parsed = parser.parse_args(
                ["start-task", "--task", "APP-TOOLS-SHORTCUTS-01"]
            )
        self.assertEqual(parsed.command, "start-task")
        self.assertEqual(
            parser.parse_args(["set-task", "--task", "CORRECTED"]).command,
            "set-task",
        )
        self.assertEqual(
            parser.parse_args(["task-status", "--json"]).command,
            "task-status",
        )
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            parser.parse_args(["start-task"])
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            parser.parse_args(["set-task"])

    def test_start_task_registers_label_and_status_reports_profile(self) -> None:
        with redirect_stdout(StringIO()):
            self.assertEqual(_start_task(self.args(), self.config), 0)
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(_task_status(self.args(json=True), self.config), 0)

        payload = json.loads(output.getvalue())
        self.assertTrue(payload["registered"])
        self.assertTrue(payload["automation_profile_visible"])
        self.assertEqual(payload["task"], "APP-TOOLS-SHORTCUTS-01")
        self.assertEqual(payload["status"], "active")

    def test_set_task_preserves_presence_clocks_alert_and_message(self) -> None:
        with redirect_stdout(StringIO()):
            _start_task(self.args(), self.config)
        store = PresenceStore(self.config.db_path)
        worker_id = store.list_workers()[0].worker_id
        store.record_alert(
            worker_id=worker_id,
            protocol="protocol2",
            level="yellow",
            signal_age_seconds=301,
        )
        before = store.get_worker(worker_id)
        assert before is not None
        event_cursor = store.latest_event_id()

        with redirect_stdout(StringIO()):
            self.assertEqual(
                _set_task(
                    self.args(task="APP-TOOLS-SHORTCUTS-02"),
                    self.config,
                ),
                0,
            )

        after = store.get_worker(worker_id)
        assert after is not None
        self.assertEqual(after.current_task, "APP-TOOLS-SHORTCUTS-02")
        self.assertEqual(after.status, before.status)
        self.assertEqual(after.last_signal_at, before.last_signal_at)
        self.assertEqual(after.last_activity_at, before.last_activity_at)
        self.assertEqual(after.last_alert_level, before.last_alert_level)
        self.assertEqual(after.last_alert_at, before.last_alert_at)
        self.assertEqual(after.last_message, before.last_message)
        events = store.list_events_after(event_cursor)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].event_type, "task_label_updated")

    def test_set_task_rejects_missing_inactive_and_other_project_workers(self) -> None:
        with self.assertRaisesRegex(ValueError, "start-task first"):
            _set_task(self.args(), self.config)

        with redirect_stdout(StringIO()):
            _start_task(self.args(), self.config)
        worker = PresenceStore(self.config.db_path).list_workers()[0]
        PresenceStore(self.config.db_path).record_event(
            worker_id=worker.worker_id,
            computer=worker.computer,
            ia_name=worker.ia_name,
            protocol=worker.protocol,
            event_type="finish",
        )
        with self.assertRaisesRegex(ValueError, "not active"):
            _set_task(self.args(), self.config)

        other = self.root / "other"
        other.mkdir()
        with self.assertRaisesRegex(ValueError, "current project"):
            _task_status(self.args(project=other), self.config)


if __name__ == "__main__":
    unittest.main()
