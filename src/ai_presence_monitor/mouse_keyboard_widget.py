from __future__ import annotations

import sqlite3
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
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from .control import ControlError
from .gui_answer import GuiDispatchError
from .mouse_keyboard import (
    MouseKeyboardSettings,
    MouseRuleObservation,
    run_mouse_keyboard,
)


class MouseKeyboardPanel(QWidget):
    def __init__(
        self, permission: Callable[[], bool],
        observer_factory: Callable[[MouseKeyboardSettings], Callable[[], MouseRuleObservation]] | None = None,
        sessions: Callable[[], list[tuple[str, str]]] | None = None,
    ):
        super().__init__()
        self.permission = permission
        self.observer_factory = observer_factory
        self.sessions = sessions or (lambda: [])
        self.progress: list[str] = []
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
        self.trigger = QComboBox()
        for label, value in (
            ("After delay", "after_delay"), ("After last activity", "last_activity"),
            ("After yellow inactivity", "yellow_inactivity"),
            ("After orange inactivity", "orange_inactivity"),
            ("After red inactivity", "red_inactivity"),
        ):
            self.trigger.addItem(label, value)
        self.repeat = QCheckBox("Repeat after confirmed session activity")
        self.interval = QSpinBox()
        self.interval.setRange(1, 10_080)
        self.interval.setSuffix(" min")
        self.maximum = QSpinBox()
        self.maximum.setRange(1, 100)
        self.session = QComboBox()
        self.session.setEditable(True)
        self.session.setMinimumContentsLength(12)
        self.session.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.session.setToolTip("Exact observed session whose later activity permits the next send.")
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
        form.addRow("Trigger", self.trigger)
        form.addRow("Delay", self.delay)
        form.addRow("Click", self.click)
        form.addRow(self.type_text)
        form.addRow("Message", self.text)
        form.addRow(self.enter)
        form.addRow(self.repeat)
        form.addRow("Confirmation session", self.session)
        form.addRow("Repeat interval", self.interval)
        form.addRow("Maximum sends", self.maximum)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.fields)
        layout.addWidget(scroll, 1)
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
        self.run_button.clicked.connect(self.start_once)
        self.repeat.toggled.connect(self.update_mode)
        self.trigger.currentIndexChanged.connect(self.update_mode)
        self.cancel_button.clicked.connect(self.cancel)
        self.timer = QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)
        self.load(MouseKeyboardSettings())

    def update_mode(self, *_args: object) -> None:
        scheduled = self.repeat.isChecked() or self.trigger.currentData() != "after_delay"
        self.run_button.setText("Start schedule..." if scheduled else "Run once...")
        self.run_button.setToolTip("Confirm one bounded invocation. Save does not start or resume it.")
        for field in (self.interval, self.maximum, self.session):
            field.setEnabled(self.repeat.isChecked())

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
        self.trigger.setCurrentIndex(self.trigger.findData(settings.trigger))
        self.repeat.setChecked(settings.repeat_enabled)
        self.interval.setValue(settings.repeat_interval_minutes)
        self.maximum.setValue(settings.max_sends)
        self.session.clear()
        self.session.addItem("", "")
        for label, session_id in self.sessions():
            self.session.addItem(label, session_id)
        index = self.session.findData(settings.session_id)
        if index >= 0:
            self.session.setCurrentIndex(index)
        else:
            self.session.setEditText(settings.session_id)
        self.update_mode()

    def settings(self) -> MouseKeyboardSettings:
        result = MouseKeyboardSettings(
            enabled=self.enabled.isChecked(), window_title=self.window_title.text().strip(),
            window_id=self.window_id.text().strip(), x_percent=self.x_position.value(),
            y_percent=self.y_position.value(), delay_minutes=self.delay.value(),
            click=str(self.click.currentData()), type_text=self.type_text.isChecked(),
            text=self.text.text(), press_enter=self.enter.isChecked(),
            trigger=str(self.trigger.currentData()), repeat_enabled=self.repeat.isChecked(),
            repeat_interval_minutes=self.interval.value(), max_sends=self.maximum.value(),
            session_id=(
                str(self.session.currentData() or "")
                if self.session.currentIndex() >= 0
                and self.session.currentText() == self.session.itemText(self.session.currentIndex())
                else self.session.currentText().strip()
            ),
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
                raise ValueError("Save this action as enabled and allow task automation and mouse/keyboard fallback before running.")
            scheduled = settings.repeat_enabled or settings.trigger != "after_delay"
            observer = None
            if scheduled:
                if self.observer_factory is None:
                    raise ValueError("Select a project with an active task for this schedule.")
                observer = self.observer_factory(settings)
                if not observer().eligible:
                    raise ValueError("Save task automation and GUI permissions, and start a project task first.")
        except (ValueError, ControlError, OSError, sqlite3.Error) as exc:
            QMessageBox.warning(self, "Cannot run action", str(exc))
            return
        answer = QMessageBox.question(
            self, "Confirm physical input",
            f"Window: {settings.window_title!r}. Trigger: {settings.trigger}; "
            f"delay: {settings.delay_minutes} minute(s).\n"
            f"Maximum sends: {settings.max_sends if settings.repeat_enabled else 1}; "
            f"repeat interval: {settings.repeat_interval_minutes} minute(s) after confirmed activity.\n"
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
        self.progress = []
        cancel, outcome = self.cancel_event, self.outcome
        progress = self.progress

        def report_progress(status: str) -> None:
            progress[:] = [status]

        def execute() -> None:
            try:
                if scheduled:
                    outcome.append(run_mouse_keyboard(
                        settings, authorized=True, gui_allowed=allowed, cancel=cancel,
                        observer=observer, progress=report_progress,
                    ))
                else:
                    outcome.append(run_mouse_keyboard(
                        settings, authorized=True, gui_allowed=allowed, cancel=cancel,
                    ))
            except (GuiDispatchError, ValueError, ControlError) as exc:
                outcome.append(f"{str(exc)[:400]} No automatic retry; input may be partial.")
            except (OSError, sqlite3.Error):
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
            try:
                allowed = self.permission()
            except (ControlError, OSError, ValueError):
                allowed = False
            if not allowed:
                self.cancel()
            if not self.cancel_event.is_set():
                remaining = max(0, int(self.due_at - time.monotonic()))
                self.status.setText(
                    self.progress[-1] if self.progress
                    else (f"Pending: {remaining} seconds." if remaining else "Executing...")
                )
            return
        self.timer.stop()
        self.fields.setEnabled(True)
        self.enabled.setEnabled(True)
        self.run_button.setEnabled(True)
        self.cancel_button.setEnabled(False)
        self.status.setText(self.outcome[0] if self.outcome else "Not scheduled.")
