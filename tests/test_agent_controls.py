from __future__ import annotations

import argparse
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from test_cli import make_config

from ai_presence_monitor.agent_controls import configure_agent_feature
from ai_presence_monitor.cli import _agent_control, _current_worker_id
from ai_presence_monitor.control import ControlError, ControlSettings, ControlStore
from ai_presence_monitor.store import PresenceStore


class AgentControlTests(unittest.TestCase):
    def test_cli_current_project_isolation_and_dry_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = replace(make_config(root), codex_worker_scope="project")
            with patch("pathlib.Path.cwd", return_value=root):
                worker = _current_worker_id(config)
                PresenceStore(config.db_path).record_event(
                    worker_id=worker, computer="test", ia_name="codex", protocol="protocol2",
                    event_type="start", task="accepted",
                )
                store = ControlStore.from_config(config)
                other = ControlSettings(task_automation_enabled=True)
                store.save(other, "other-project")
                file = root / "settings.json"
                file.write_text(json.dumps({"delay_minutes": 7}), encoding="utf-8")
                args = argparse.Namespace(feature="mouse-keyboard", action="configure",
                                          settings=file, rule_id=None, dry_run=True, message=None)
                with redirect_stdout(StringIO()):
                    self.assertEqual(_agent_control(args, config), 0)
                self.assertNotIn(worker, store.list_profile_ids())
                args.dry_run = False
                with redirect_stdout(StringIO()):
                    self.assertEqual(_agent_control(args, config), 0)
                self.assertEqual(store.load(worker).mouse_keyboard.delay_minutes, 7)
                self.assertEqual(store.load("other-project"), other)
                self.assertFalse(store.load().task_automation_enabled)

    def edit(self, settings, feature, action, changes=None, rule_id=None):
        return configure_agent_feature(settings, feature=feature, action=action,
                                       changes=changes or {}, rule_id=rule_id, session_ids={"own"})

    def test_prompt_configuration_and_rearm_preserve_parent_permissions(self):
        base = ControlSettings()
        saved = self.edit(base, "prompt-rules", "configure",
                          {"thread_id": "own", "delay_minutes": 2}, "rule-a")
        self.assertFalse(saved.prompt_rules[0].enabled)
        enabled = self.edit(saved, "prompt-rules", "enable", rule_id="rule-a")
        self.assertTrue(enabled.prompt_rules[0].enabled)
        self.assertEqual(enabled.prompt_rules[0].last_state, "armed")
        self.assertFalse(enabled.task_automation_enabled)
        self.assertFalse(enabled.gui_fallback_enabled)
        disabled = self.edit(enabled, "prompt-rules", "disable", rule_id="rule-a")
        self.assertFalse(disabled.prompt_rules[0].enabled)
        self.assertEqual(disabled.prompt_rules[0].delay_minutes, 2)

    def test_availability_and_mouse_configuration_do_not_grant_transport(self):
        base = self.edit(ControlSettings(), "availability-recovery", "configure", {"thread_id": "own"})
        base = self.edit(base, "availability-recovery", "enable")
        self.assertTrue(base.quota_recovery_rules[0].enabled)
        base = self.edit(base, "mouse-keyboard", "configure", {"window_title": "Editor", "delay_minutes": 3})
        base = self.edit(base, "mouse-keyboard", "enable")
        self.assertTrue(base.mouse_keyboard.enabled)
        self.assertFalse(base.gui_fallback_enabled)
        self.assertFalse(self.edit(base, "mouse-keyboard", "disable").mouse_keyboard.enabled)

    def test_foreign_session_state_injection_and_wrong_types_rejected(self):
        for changes in ({"thread_id": "foreign"}, {"occurrence_count": 99},
                        {"delay_minutes": True}, {"enabled": True}, {"task_automation_enabled": True}):
            with self.subTest(changes=changes), self.assertRaises(ControlError):
                self.edit(ControlSettings(), "prompt-rules", "configure", changes, "r")

    def test_disabling_needs_no_new_session_authorization(self):
        saved = self.edit(ControlSettings(), "prompt-rules", "configure", {"thread_id": "own"}, "r")
        saved = replace(saved, prompt_rules=(replace(saved.prompt_rules[0], thread_id="old"),))
        self.assertFalse(self.edit(saved, "prompt-rules", "disable", rule_id="r").prompt_rules[0].enabled)
