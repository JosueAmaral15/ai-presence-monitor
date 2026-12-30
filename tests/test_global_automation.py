from __future__ import annotations

import argparse
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from unittest.mock import Mock, patch

from test_cli import make_config

from ai_presence_monitor.cli import _continue_task
from ai_presence_monitor.control import (
    ControlSettings,
    ControlStore,
    PromptRule,
    QuotaRecoveryRule,
)
from ai_presence_monitor.mouse_keyboard import MouseKeyboardSettings
from ai_presence_monitor.mouse_keyboard_observer import MouseKeyboardObserver
from ai_presence_monitor.prompt_rule_observer import due_usage_rule_targets
from ai_presence_monitor.prompt_rules import process_prompt_rules
from ai_presence_monitor.quota_recovery import process_quota_recovery_snapshot
from ai_presence_monitor.scheduled_prompt import process_due_scheduled_prompt
from ai_presence_monitor.store import PresenceStore


class GlobalAutomationTests(unittest.TestCase):
    def test_cli_one_shot_authorization_cannot_bypass_global_pause(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(Path(tmp))
            store = ControlStore.from_config(config)
            store.save(ControlSettings(task_automation_enabled=True), "project-a")
            args = argparse.Namespace(dry_run=False, authorize_once=True)
            with patch("ai_presence_monitor.cli._identity", return_value=("project-a", "test", "codex", "protocol2")), \
                    patch("ai_presence_monitor.cli.execute_continue_task") as execute, \
                    redirect_stderr(StringIO()):
                self.assertEqual(_continue_task(args, config), 2)
                execute.assert_not_called()

    def test_global_off_blocks_saved_profile_across_schedulers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = ControlStore(root / "control.json", ControlSettings())
            presence = PresenceStore(root / "presence.db")
            presence.record_event(worker_id="project-a", computer="test", ia_name="codex",
                                  protocol="protocol2", event_type="start", task="accepted")
            settings = ControlSettings(
                task_automation_enabled=True, gui_fallback_enabled=True,
                scheduled_prompt_enabled=True, scheduled_prompt_thread_id="exact",
                scheduled_prompt_due_at=1, scheduled_prompt_id="legacy",
                scheduled_prompt_last_state="armed",
                prompt_rules=(PromptRule("rule", enabled=True, thread_id="exact",
                                         armed_at=1, next_due_at=2, last_state="armed"),),
                quota_recovery_rules=(QuotaRecoveryRule("availability", enabled=True,
                                                       thread_id="exact", last_state="armed"),),
            )
            store.save(settings, "project-a")
            client = Mock()
            self.assertEqual(process_prompt_rules(store=store, profile_id="project-a",
                             presence_store=presence, now=100, client=client).state,
                             "automation_disabled")
            self.assertEqual(process_due_scheduled_prompt(store=store, profile_id="project-a",
                             presence_store=presence, now=100, client=client).state,
                             "automation_disabled")
            self.assertEqual(process_quota_recovery_snapshot(store=store, presence_store=presence,
                             profile_id="project-a", window_states={"availability": "available"},
                             checked_at=100, client=client)[0].state, "automation_disabled")
            self.assertEqual(due_usage_rule_targets(control_store=store,
                             presence_store=presence, now=100), ())
            observer = MouseKeyboardObserver(presence, store, "project-a", MouseKeyboardSettings())
            self.assertFalse(observer().eligible)
            client.send.assert_not_called()
            self.assertTrue(store.load("project-a").task_automation_enabled)
            self.assertTrue(store.load("project-a").prompt_rules[0].enabled)
            store.save(ControlSettings(task_automation_enabled=True))
            self.assertTrue(observer().eligible)
