from __future__ import annotations

import importlib.util
import os
import threading
import time
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@unittest.skipUnless(importlib.util.find_spec("PySide6"), "optional tray dependency absent")
class MouseKeyboardWidgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def setUp(self) -> None:
        from ai_presence_monitor.mouse_keyboard import MouseKeyboardSettings
        from ai_presence_monitor.mouse_keyboard_widget import MouseKeyboardPanel

        self.panel = MouseKeyboardPanel(lambda: True)
        self.panel.load(MouseKeyboardSettings(enabled=True, window_title="Editor"))

    def tearDown(self) -> None:
        self.panel.cancel()
        if self.panel.worker is not None:
            self.panel.worker.join(timeout=2)
        self.panel.close()
        self.panel.deleteLater()
        self.app.processEvents()

    def test_load_does_not_schedule_and_round_trip_preserves_fields(self) -> None:
        self.assertIsNone(self.panel.worker)
        self.assertEqual(self.panel.settings().window_title, "Editor")
        self.assertEqual(self.panel.settings().delay_minutes, 1)
        self.assertFalse(self.panel.timer.isActive())

    def test_declined_confirmation_does_not_run(self) -> None:
        from PySide6.QtWidgets import QMessageBox

        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No):
            self.panel.start_once()
        self.assertIsNone(self.panel.worker)

    def test_live_permission_revocation_cancels_pending_input(self) -> None:
        from PySide6.QtWidgets import QMessageBox

        entered = threading.Event()

        def run(_settings, *, authorized, gui_allowed, cancel):
            entered.set()
            cancel.wait(2)
            return "Cancelled before input."

        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes), \
                patch("ai_presence_monitor.mouse_keyboard_widget.run_mouse_keyboard", side_effect=run):
            self.panel.start_once()
            self.assertTrue(entered.wait(1))
            self.panel.permission = lambda: False
            self.panel.poll()
            self.assertTrue(self.panel.cancel_event.is_set())
            self.panel.worker.join(timeout=2)

    def test_schedule_fields_round_trip_without_arming(self) -> None:
        from ai_presence_monitor.mouse_keyboard import MouseKeyboardSettings

        settings = MouseKeyboardSettings(enabled=True, window_title="Editor",
                                        trigger="red_inactivity", repeat_enabled=True,
                                        repeat_interval_minutes=10, max_sends=7, session_id="exact")
        self.panel.load(settings)
        self.assertEqual(self.panel.settings(), settings)
        self.assertEqual(self.panel.run_button.text(), "Start schedule...")
        self.assertFalse(self.panel.timer.isActive())
        self.assertIsNone(self.panel.worker)

    def test_permission_denied_before_confirmation(self) -> None:
        from PySide6.QtWidgets import QMessageBox

        self.panel.permission = lambda: False
        with patch.object(QMessageBox, "warning"), patch.object(QMessageBox, "question") as question:
            self.panel.start_once()
            question.assert_not_called()
        self.assertIsNone(self.panel.worker)

    def test_confirmed_invocation_runs_once_and_cancels(self) -> None:
        from PySide6.QtWidgets import QMessageBox

        entered = threading.Event()

        def run(_settings, *, authorized, gui_allowed, cancel):
            self.assertTrue(authorized and gui_allowed)
            entered.set()
            cancel.wait(2)
            return "Cancelled before input."

        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes), \
                patch("ai_presence_monitor.mouse_keyboard_widget.run_mouse_keyboard", side_effect=run) as runner:
            self.panel.start_once()
            self.assertTrue(entered.wait(1))
            self.panel.start_once()
            self.panel.cancel()
            self.panel.worker.join(timeout=2)
            self.panel.poll()
            runner.assert_called_once()
        self.assertFalse(self.panel.timer.isActive())
        self.assertIn("Cancelled", self.panel.status.text())
        self.assertTrue(self.panel.run_button.isEnabled())

    def test_failure_does_not_retry(self) -> None:
        from PySide6.QtWidgets import QMessageBox

        from ai_presence_monitor.gui_answer import GuiDispatchError

        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes), \
                patch("ai_presence_monitor.mouse_keyboard_widget.run_mouse_keyboard",
                      side_effect=GuiDispatchError("uncertain")) as runner:
            self.panel.start_once()
            self.panel.worker.join(timeout=2)
            self.panel.poll()
            self.app.processEvents()
            time.sleep(0.01)
            runner.assert_called_once()
        self.assertIn("No automatic retry", self.panel.status.text())
