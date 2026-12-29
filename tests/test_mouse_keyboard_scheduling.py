from __future__ import annotations

import os
import tempfile
import threading
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock, patch

from ai_presence_monitor.control import ControlSettings, ControlStore
from ai_presence_monitor.gui_answer import GuiDispatchError
from ai_presence_monitor.mouse_keyboard import (
    MouseKeyboardSettings,
    MouseRuleClock,
    MouseRuleObservation,
    run_mouse_keyboard,
)
from ai_presence_monitor.mouse_keyboard_observer import MouseKeyboardObserver


class MouseKeyboardSchedulingTests(unittest.TestCase):
    def test_schedule_preferences_persist_without_execution_state(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            store = ControlStore(Path(root) / "control.json", ControlSettings())
            settings = MouseKeyboardSettings(enabled=True, window_title="Editor",
                                            trigger="yellow_inactivity", repeat_enabled=True,
                                            repeat_interval_minutes=10, max_sends=5, session_id="exact")
            store.save(replace(ControlSettings(), mouse_keyboard=settings), "project-a")
            restarted = ControlStore(store.path, ControlSettings())
            self.assertEqual(restarted.load("project-a").mouse_keyboard, settings)
            self.assertFalse(restarted.load("project-b").mouse_keyboard.repeat_enabled)
            self.assertNotIn("armed_at", restarted.load("project-a").mouse_keyboard.__dict__)

    def test_initial_delay_and_event_activity_rearm(self) -> None:
        settings = MouseKeyboardSettings(delay_minutes=2)
        clock = MouseRuleClock(settings, 100)
        self.assertEqual(clock.due_at(MouseRuleObservation(True)), 220)
        clock.settings = replace(settings, trigger="last_activity")
        self.assertIsNone(clock.due_at(MouseRuleObservation(True)))
        self.assertEqual(clock.due_at(MouseRuleObservation(True, event_at=10)), 220)
        self.assertEqual(clock.due_at(MouseRuleObservation(True, event_at=150)), 270)
        self.assertIsNone(clock.due_at(MouseRuleObservation(False, event_at=150)))

    def test_repeat_waits_for_later_exact_activity_then_interval(self) -> None:
        clock = MouseRuleClock(MouseKeyboardSettings(
            repeat_enabled=True, session_id="exact", repeat_interval_minutes=3, max_sends=2,
        ), 100)
        clock.dispatched(200)
        self.assertIsNone(clock.due_at(MouseRuleObservation(True, session_activity_at=200)))
        self.assertEqual(clock.due_at(MouseRuleObservation(True, session_activity_at=210)), 390)
        self.assertEqual(clock.due_at(MouseRuleObservation(True, session_activity_at=250)), 390)
        self.assertEqual(clock.sends, 1)
        self.assertEqual(clock.limit, 2)
        clock.dispatched(390)
        self.assertIsNone(clock.due_at(MouseRuleObservation(True, session_activity_at=250)))

    def test_invalid_repeat_settings_rejected(self) -> None:
        for change in (
            {"max_sends": 101}, {"max_sends": 0}, {"repeat_interval_minutes": 0},
            {"repeat_enabled": "yes"}, {"trigger": "anything"},
            {"enabled": True, "window_title": "Editor", "repeat_enabled": True},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                replace(MouseKeyboardSettings(), **change).validate()

    def test_observer_uses_protocol_clock_and_exact_profile_session(self) -> None:
        presence = Mock()
        worker = Mock(status="active", current_task="task", protocol="protocol2", last_activity_at=100)
        presence.get_worker.return_value = worker
        presence.list_codex_sessions.return_value = [Mock(session_id="exact", observed_at=150)]
        controls = Mock()
        controls.load.return_value = ControlSettings(gui_fallback_enabled=True, task_automation_enabled=True)
        for trigger, expected in (("last_activity", 100), ("yellow_inactivity", 400),
                                  ("orange_inactivity", 700), ("red_inactivity", 1000)):
            observer = MouseKeyboardObserver(presence, controls, "project-a", MouseKeyboardSettings(
                trigger=trigger, session_id="exact", repeat_enabled=True,
            ))
            self.assertEqual(observer(), MouseRuleObservation(True, expected, 150))
            presence.list_codex_sessions.assert_called_with(worker_id="project-a")
        worker.status = "idle"
        self.assertFalse(observer().eligible)
        worker.status = "active"
        worker.current_task = None
        self.assertFalse(observer().eligible)
        worker.current_task = "task"
        controls.load.return_value = ControlSettings(gui_fallback_enabled=False, task_automation_enabled=True)
        self.assertFalse(observer().eligible)
        controls.load.return_value = ControlSettings(gui_fallback_enabled=True, task_automation_enabled=True)
        presence.list_codex_sessions.return_value = [Mock(session_id="other", observed_at=900)]
        self.assertFalse(observer().eligible)

    @patch.dict(os.environ, {"DISPLAY": ":test", "XDG_SESSION_TYPE": "x11"})
    @patch("ai_presence_monitor.mouse_keyboard.sys.platform", "linux")
    @patch("ai_presence_monitor.mouse_keyboard.X11GuiAnswerDispatcher")
    def test_bounded_schedule_stops_at_limit_with_no_extra_send(self, factory: Mock) -> None:
        settings = MouseKeyboardSettings(enabled=True, window_title="Editor",
                                        trigger="last_activity", delay_minutes=0,
                                        repeat_enabled=True, session_id="exact", max_sends=2)
        observer = Mock(side_effect=[MouseRuleObservation(True, 0),
                                    MouseRuleObservation(True, 0, 61)])
        with patch("ai_presence_monitor.mouse_keyboard.time.time", side_effect=[0, 0, 1, 121, 122]):
            result = run_mouse_keyboard(settings, authorized=True, gui_allowed=True,
                                        cancel=threading.Event(), observer=observer)
        self.assertIn("2/2", result)
        self.assertEqual(factory.return_value.dispatch_actions.call_count, 2)
        targets = [call.kwargs["target"] for call in factory.return_value.dispatch_actions.call_args_list]
        self.assertIs(targets[0], targets[1])

    @patch.dict(os.environ, {"DISPLAY": ":test", "XDG_SESSION_TYPE": "x11"})
    @patch("ai_presence_monitor.mouse_keyboard.sys.platform", "linux")
    @patch("ai_presence_monitor.mouse_keyboard.X11GuiAnswerDispatcher")
    def test_finished_task_or_dispatch_failure_never_retries(self, factory: Mock) -> None:
        settings = MouseKeyboardSettings(enabled=True, window_title="Editor",
                                        trigger="last_activity", delay_minutes=0)
        result = run_mouse_keyboard(settings, authorized=True, gui_allowed=True,
                                    cancel=threading.Event(), observer=lambda: MouseRuleObservation(False))
        self.assertIn("Stopped", result)
        factory.return_value.dispatch_actions.assert_not_called()
        factory.return_value.dispatch_actions.side_effect = GuiDispatchError("uncertain")
        with self.assertRaises(GuiDispatchError):
            run_mouse_keyboard(settings, authorized=True, gui_allowed=True,
                               cancel=threading.Event(), observer=lambda: MouseRuleObservation(True, 0))
        factory.return_value.dispatch_actions.assert_called_once()
