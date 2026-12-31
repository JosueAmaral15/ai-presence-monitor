from __future__ import annotations

import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from test_cli import event_args, make_config

from ai_presence_monitor.cli import _identity, _record_event, build_parser
from ai_presence_monitor.control import ControlError
from ai_presence_monitor.notify import NotificationError
from ai_presence_monitor.store import PresenceStore


class StopReportTests(unittest.TestCase):
    def test_finish_reports_before_mutation_and_failure_still_stops(self):
        for fail in (False, True):
            with self.subTest(fail=fail), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                config = replace(make_config(root), discord_point_webhook_url="https://example.invalid/webhook")
                args = event_args(root, dry_run=False, message="Completed tests; waiting for review")
                worker_id, computer, ai, protocol = _identity(args, config)
                store = PresenceStore(config.db_path)
                store.record_event(worker_id=worker_id, computer=computer, ia_name=ai,
                                   protocol=protocol, event_type="start", task="accepted")

                def notify(event, worker, message):
                    self.assertEqual(event, "finish")
                    self.assertEqual(store.get_worker(worker_id).status, "active")
                    self.assertEqual(worker.current_task, "accepted")
                    self.assertEqual(message, args.message)
                    if fail:
                        raise NotificationError("delivery uncertain")

                with patch("ai_presence_monitor.cli.Notifier.send_point", side_effect=notify) as sender, \
                        redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                    self.assertEqual(_record_event(args, config, "finish"), 2 if fail else 0)
                    sender.assert_called_once()
                self.assertEqual(store.get_worker(worker_id).status, "idle")

    def test_missing_reason_rejected_before_local_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config(root)
            with self.assertRaises(ControlError):
                _record_event(event_args(root, message="   ", dry_run=False), config, "finish")
            self.assertFalse(config.db_path.exists())

    def test_stop_parsers_require_message_and_agent_scope_cannot_be_overridden(self):
        parser = build_parser()
        for command in ("finish", "disable-current-automation", "disable-current-prompt-rules"):
            with self.subTest(command=command), redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                parser.parse_args([command])
            self.assertEqual(parser.parse_args([command, "-m", "Stopping"]).message, "Stopping")
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            parser.parse_args(["agent-control", "prompt-rules", "enable", "--profile", "other"])
