from __future__ import annotations

import threading
import time
from collections.abc import Callable

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from .gui_answer import GuiDispatchError
from .mouse_keyboard import MouseKeyboardSettings, run_mouse_keyboard


class MouseKeyboardPanel(QWidget):
    def __init__(self, permission: Callable[[], bool]):
        super().__init__()
        self.permission = permission
        self.cancel_event = threading.Event()
        self.worker: threading.Thread | None = None
        self.outcome: list[str] = []
        self.due_at = 0.0
        layout = QVBoxLayout(self)
        self.enabled = QCheckBox("Enable mouse and keyboard action")
        layout.addWidget(self.enabled)
        self.fields = QWidget()
        form = QFormLayout(self.fields)
        self.window_title = QLineEdit()
        self.window_title.setMaxLength(512)
        self.window_title.setToolTip("Specific X11 window title pattern; ambiguous matches are rejected.")
        self.window_id = QLineEdit()
        self.window_id.setMaxLength(32)
        self.window_id.setToolTip("Optional decimal X11 window ID. The title must also match.")
        self.x_position = QSpinBox()
        self.y_position = QSpinBox()
        for field in (self.x_position, self.y_position):
            field.setRange(0, 100)
            field.setSuffix(" %")
            field.setToolTip("Position relative to the target window, not the screen.")
        self.delay = QSpinBox()
        self.delay.setRange(0, 10_080)
        self.delay.setSuffix(" min")
        self.click = QComboBox()
        for label, value in (
            ("No click", "none"), ("Left click", "left"),
            ("Right click", "right"), ("Double left click", "double_left"),
        ):
            self.click.addItem(label, value)
        self.type_text = QCheckBox("Type message")
        self.text = QLineEdit()
        self.text.setMaxLength(4000)
        self.text.setToolTip("Saved locally in private preferences. Do not enter secrets.")
        self.enter = QCheckBox("Press Enter")
        form.addRow("Window title pattern", self.window_title)
        form.addRow("Window ID", self.window_id)
        form.addRow("Horizontal position", self.x_position)
        form.addRow("Vertical position", self.y_position)
        form.addRow("Delay", self.delay)
        form.addRow("Click", self.click)
        form.addRow(self.type_text)
        form.addRow("Message", self.text)
        form.addRow(self.enter)
        layout.addWidget(self.fields)
        buttons = QHBoxLayout()
        self.run_button = QPushButton("Run once...")
        self.run_button.setToolTip("Confirm one execution using the current fields. Does not save or repeat.")
        self.cancel_button = QPushButton("Cancel pending action")
        self.cancel_button.setEnabled(False)
        buttons.addWidget(self.run_button)
        buttons.addWidget(self.cancel_button)
        layout.addLayout(buttons)
        self.status = QLabel("Not scheduled.")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        layout.addStretch()
        self.run_button.clicked.connect(self.start_once)
        self.cancel_button.clicked.connect(self.cancel)
        self.timer = QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)
        self.load(MouseKeyboardSettings())

    def load(self, settings: MouseKeyboardSettings) -> None:
        self.cancel()
        self.enabled.setChecked(settings.enabled)
        self.window_title.setText(settings.window_title)
        self.window_id.setText(settings.window_id)
        self.x_position.setValue(settings.x_percent)
        self.y_position.setValue(settings.y_percent)
        self.delay.setValue(settings.delay_minutes)
        self.click.setCurrentIndex(self.click.findData(settings.click))
        self.type_text.setChecked(settings.type_text)
        self.text.setText(settings.text)
        self.enter.setChecked(settings.press_enter)

    def settings(self) -> MouseKeyboardSettings:
        result = MouseKeyboardSettings(
            enabled=self.enabled.isChecked(), window_title=self.window_title.text().strip(),
            window_id=self.window_id.text().strip(), x_percent=self.x_position.value(),
            y_percent=self.y_position.value(), delay_minutes=self.delay.value(),
            click=str(self.click.currentData()), type_text=self.type_text.isChecked(),
            text=self.text.text(), press_enter=self.enter.isChecked(),
        )
        result.validate()
        return result

    def start_once(self) -> None:
        if self.worker is not None and self.worker.is_alive():
            return
        try:
            settings = self.settings()
            allowed = self.permission()
            if not settings.enabled or not allowed:
                raise ValueError("Enable this action and Allow mouse and keyboard fallback in Controls.")
        except ValueError as exc:
            QMessageBox.warning(self, "Cannot run action", str(exc))
            return
        answer = QMessageBox.question(
            self, "Confirm physical input",
            f"Run once in window matching {settings.window_title!r}, "
            f"after {settings.delay_minutes} minute(s)?\n"
            f"Click: {settings.click}; type message: {settings.type_text}; "
            f"press Enter: {settings.press_enter}.\n"
            "This takes control of your mouse and keyboard. Closing this dialog "
            "cancels pending input, but cannot undo input already emitted.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.cancel_event = threading.Event()
        self.outcome = []
        cancel, outcome = self.cancel_event, self.outcome

        def execute() -> None:
            try:
                outcome.append(run_mouse_keyboard(
                    settings, authorized=True, gui_allowed=allowed, cancel=cancel,
                ))
            except (GuiDispatchError, ValueError) as exc:
                outcome.append(f"{str(exc)[:400]} No automatic retry; input may be partial.")
            except OSError:
                outcome.append("Stopped or failed; input may be partial. No automatic retry.")

        self.due_at = time.monotonic() + settings.delay_minutes * 60
        self.worker = threading.Thread(target=execute, daemon=True)
        self.fields.setEnabled(False)
        self.enabled.setEnabled(False)
        self.run_button.setEnabled(False)
        self.cancel_button.setEnabled(True)
        self.worker.start()
        self.timer.start()
        self.poll()

    def cancel(self) -> None:
        self.cancel_event.set()
        if self.worker is not None and self.worker.is_alive():
            self.status.setText("Cancellation requested; emitted input cannot be undone.")

    def poll(self) -> None:
        if self.worker is not None and self.worker.is_alive():
            if not self.cancel_event.is_set():
                remaining = max(0, int(self.due_at - time.monotonic()))
                self.status.setText(f"Pending: {remaining} seconds." if remaining else "Executing once...")
            return
        self.timer.stop()
        self.fields.setEnabled(True)
        self.enabled.setEnabled(True)
        self.run_button.setEnabled(True)
        self.cancel_button.setEnabled(False)
        self.status.setText(self.outcome[0] if self.outcome else "Not scheduled.")
