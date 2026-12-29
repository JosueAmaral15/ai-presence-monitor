from __future__ import annotations

import argparse
import os
import subprocess
import tempfile
import threading
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from io import StringIO
from pathlib import Path
from unittest.mock import Mock, patch

from ai_presence_monitor.control import ControlError, ControlSettings, ControlStore
from ai_presence_monitor.gui_answer import (
    GuiDispatchError,
    WindowTarget,
    X11GuiAnswerDispatcher,
)
from ai_presence_monitor.mouse_keyboard import MouseKeyboardSettings, run_mouse_keyboard


class MouseKeyboardTests(unittest.TestCase):
    def test_subprocess_timeout_is_bounded_and_not_retried(self) -> None:
        with patch("ai_presence_monitor.gui_answer.subprocess.run",
                   side_effect=subprocess.TimeoutExpired("xdotool", 5)) as run:
            with self.assertRaises(GuiDispatchError):
                X11GuiAnswerDispatcher._run(["xdotool", "getactivewindow"])
            run.assert_called_once()
            self.assertEqual(run.call_args.kwargs["timeout"], 5)

    def test_cli_status_redacts_message_and_window(self) -> None:
        from test_cli import make_config

        from ai_presence_monitor.cli import _control

        with tempfile.TemporaryDirectory() as root:
            config = make_config(Path(root))
            store = ControlStore.from_config(config)
            store.save(replace(store.load(), mouse_keyboard=MouseKeyboardSettings(
                enabled=True, window_title="private window", text="private message",
            )))
            args = argparse.Namespace(action="show", json=True, profile=None)
            with redirect_stdout(StringIO()) as output:
                self.assertEqual(_control(args, config), 0)
            self.assertNotIn("private window", output.getvalue())
            self.assertNotIn("private message", output.getvalue())
            self.assertIn('"mouse_keyboard_enabled": true', output.getvalue())

    def test_defaults_and_legacy_profiles_are_disabled(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            store = ControlStore(Path(root) / "control.json", ControlSettings())
            self.assertEqual(store.load().mouse_keyboard, MouseKeyboardSettings())
            store.save(replace(ControlSettings(), mouse_keyboard=MouseKeyboardSettings(
                enabled=True, window_title="Exact title",
            )))
            self.assertFalse(store.load("new-project").mouse_keyboard.enabled)

    def test_saved_settings_survive_reload_and_are_isolated(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "control.json"
            store = ControlStore(path, ControlSettings())
            settings = replace(ControlSettings(), mouse_keyboard=MouseKeyboardSettings(
                enabled=True, window_title="Editor", window_id="123", x_percent=32,
                y_percent=80, delay_minutes=5, click="double_left", text="hello",
                type_text=False, press_enter=False,
            ))
            store.save(settings, "project-a")
            store.save(ControlSettings(), "project-b")
            restarted = ControlStore(path, ControlSettings())
            self.assertEqual(restarted.load("project-a"), settings)
            self.assertFalse(restarted.load("project-b").mouse_keyboard.enabled)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_invalid_values_fail_closed(self) -> None:
        for change in (
            {"x_percent": -1}, {"y_percent": 101}, {"delay_minutes": True},
            {"delay_minutes": 10081}, {"enabled": "yes"}, {"click": "middle"},
            {"window_id": "123; command"}, {"text": "\x00"},
            {"enabled": True, "window_title": "["},
            {"enabled": True, "window_title": ""},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                replace(MouseKeyboardSettings(), **change).validate()
        with tempfile.TemporaryDirectory() as root:
            store = ControlStore(Path(root) / "control.json", ControlSettings())
            with self.assertRaises(ControlError):
                store.save(replace(ControlSettings(), mouse_keyboard=MouseKeyboardSettings(
                    delay_minutes=-1,
                )))

    @patch.dict(os.environ, {"DISPLAY": ":test", "XDG_SESSION_TYPE": "x11"})
    @patch("ai_presence_monitor.mouse_keyboard.sys.platform", "linux")
    @patch("ai_presence_monitor.mouse_keyboard.X11GuiAnswerDispatcher")
    def test_authorization_cancel_and_delay_capture(self, factory: Mock) -> None:
        settings = MouseKeyboardSettings(enabled=True, window_title="Editor", delay_minutes=0)
        for authorized, allowed in ((False, True), (True, False)):
            with self.assertRaises(GuiDispatchError):
                run_mouse_keyboard(settings, authorized=authorized, gui_allowed=allowed,
                                   cancel=threading.Event())
        factory.assert_not_called()
        cancel = threading.Event()
        cancel.set()
        self.assertIn("Cancelled", run_mouse_keyboard(
            settings, authorized=True, gui_allowed=True, cancel=cancel,
        ))
        factory.assert_not_called()
        cancel.clear()
        dispatcher = factory.return_value
        dispatcher.capture_target.side_effect = lambda **_kwargs: cancel.set()
        self.assertIn("Cancelled", run_mouse_keyboard(
            settings, authorized=True, gui_allowed=True, cancel=cancel,
        ))
        dispatcher.dispatch_actions.assert_not_called()
        cancel.clear()
        dispatcher.capture_target.side_effect = None
        result = run_mouse_keyboard(settings, authorized=True, gui_allowed=True, cancel=cancel)
        self.assertIn("not confirmed", result)
        dispatcher.dispatch_actions.assert_called_once()
        self.assertTrue(dispatcher.dispatch_actions.call_args.kwargs["verify_foreground"])

    @patch.dict(os.environ, {"DISPLAY": ":test", "XDG_SESSION_TYPE": "wayland"})
    def test_wayland_rejected(self) -> None:
        with self.assertRaises(GuiDispatchError):
            run_mouse_keyboard(MouseKeyboardSettings(enabled=True, window_title="Editor"),
                               authorized=True, gui_allowed=True, cancel=threading.Event())

    @patch.dict(os.environ, {"DISPLAY": ":test", "XDG_SESSION_TYPE": "x11"})
    @patch("ai_presence_monitor.mouse_keyboard.sys.platform", "linux")
    def test_second_dialog_cannot_dispatch_concurrently(self) -> None:
        from ai_presence_monitor.mouse_keyboard import _INPUT_LOCK

        with _INPUT_LOCK, self.assertRaisesRegex(GuiDispatchError, "Another"):
            run_mouse_keyboard(MouseKeyboardSettings(enabled=True, window_title="Editor"),
                               authorized=True, gui_allowed=True, cancel=threading.Event())

    def dispatcher(self) -> X11GuiAnswerDispatcher:
        dispatcher = X11GuiAnswerDispatcher(x_ratio=1, y_ratio=1)
        dispatcher.capture_target = Mock(return_value=WindowTarget("123", "Editor", "Editor"))
        dispatcher._require_tool = Mock()
        dispatcher._window_geometry = Mock(return_value={"WIDTH": 100, "HEIGHT": 200})
        dispatcher._read_clipboard = Mock(return_value=b"previous")
        dispatcher._write_clipboard = Mock()
        dispatcher._run = Mock(return_value=subprocess.CompletedProcess([], 0, b"123\n", b""))
        return dispatcher

    def test_move_only_does_not_touch_clipboard_or_keyboard(self) -> None:
        dispatcher = self.dispatcher()
        dispatcher.dispatch_actions(target=WindowTarget("123", "Editor", "Editor"),
                                    text="", click="none", press_enter=False)
        dispatcher._write_clipboard.assert_not_called()
        commands = [call.args[0] for call in dispatcher._run.call_args_list]
        self.assertEqual(len(commands), 2)
        self.assertEqual(commands[-1][-2:], ["99", "199"])

    def test_click_options_and_optional_enter(self) -> None:
        for click in ("left", "right", "double_left"):
            dispatcher = self.dispatcher()
            dispatcher.dispatch_actions(target=WindowTarget("123", "Editor", "Editor"),
                                        text="", click=click, press_enter=True,
                                        verify_foreground=True)
            commands = [call.args[0] for call in dispatcher._run.call_args_list]
            clicks = [command for command in commands if command[1] == "click"]
            self.assertEqual(clicks[0][-1], "3" if click == "right" else "1")
            self.assertEqual("--repeat" in clicks[0], click == "double_left")
            self.assertEqual(commands[-1][-1], "Return")

    def test_focus_loss_prevents_keyboard_and_restores_clipboard(self) -> None:
        dispatcher = self.dispatcher()
        dispatcher._run.return_value = subprocess.CompletedProcess([], 0, b"999\n", b"")
        with self.assertRaises(GuiDispatchError):
            dispatcher.dispatch_actions(target=WindowTarget("123", "Editor", "Editor"),
                                        text="hello", verify_foreground=True)
        commands = [call.args[0] for call in dispatcher._run.call_args_list]
        self.assertFalse(any(command[1] == "key" for command in commands))
        dispatcher._write_clipboard.assert_called_with(b"previous")

    def test_cancel_before_dispatch_emits_nothing(self) -> None:
        dispatcher = self.dispatcher()
        cancel = threading.Event()
        cancel.set()
        with self.assertRaises(GuiDispatchError):
            dispatcher.dispatch_actions(target=WindowTarget("123", "Editor", "Editor"),
                                        text="hello", cancel=cancel)
        dispatcher._run.assert_not_called()
