from __future__ import annotations

import argparse
import sqlite3
import sys
import threading
from dataclasses import replace
from datetime import datetime
from importlib.resources import files
from pathlib import Path
from typing import Any

from .agent_chat import (
    AgentChatError,
    AgentChatPartialDeliveryError,
    project_remote_questions,
    send_human_message,
)
from .alarm import AlarmControlError, AlarmController
from .codex_input import (
    CodexInputError,
    CodexInputResult,
    CodexQueueClient,
    send_native_message,
)
from .config import AppConfig, load_config
from .control import (
    DEFAULT_AVAILABILITY_RECOVERY_TEXT,
    DEFAULT_PROMPT_RULE_OCCURRENCES,
    DEFAULT_SCHEDULED_PROMPT_DELAY_MINUTES,
    DEFAULT_SCHEDULED_PROMPT_TEXT,
    MAX_PROMPT_RULES,
    MAX_SCHEDULED_PROMPT_DELAY_MINUTES,
    MAX_SCHEDULED_PROMPT_TEXT_LENGTH,
    ControlError,
    ControlSettings,
    ControlStore,
    PromptRule,
    QuotaRecoveryRule,
)
from .desktop_notifications import DesktopNotification, DesktopNotificationObserver
from .documentation import (
    DOCUMENTATION_HOME,
    PUBLIC_DOCUMENTATION_URL,
    DocumentationError,
    find_documentation_root,
    read_document,
)
from .platform_integration import UnsupportedPlatformError, ensure_runtime_enabled
from .prompt_rules import (
    configure_prompt_rule,
    replace_prompt_rules,
)
from .quota_recovery import (
    configure_quota_recovery_rule,
    replace_quota_recovery_rules,
    unified_availability_rule,
)
from .remote_questions import RemoteQuestionError, build_discord_client
from .scheduled_prompt import (
    configure_scheduled_prompt,
    process_due_scheduled_prompt,
)
from .session_observer import (
    CodexSessionObservation,
    CodexSessionSubject,
    observe_local_codex_sessions,
)
from .store import PresenceStore
from .sync_errors import SyncConfigurationError
from .sync_gui import GuiSyncSummary, run_authorized_gui_sync


class TrayUnavailableError(RuntimeError):
    pass


CHAT_HUMAN_BACKGROUND = "#D9F4E8"
CHAT_HUMAN_FOREGROUND = "#143D2E"
CHAT_AGENT_BACKGROUND = "#E9ECEF"
CHAT_AGENT_FOREGROUND = "#202124"
CHAT_SELECTED_BACKGROUND = "#0B57D0"
CHAT_SELECTED_FOREGROUND = "#FFFFFF"


def chat_message_colors(role: str) -> tuple[str, str]:
    if role == "human":
        return CHAT_HUMAN_BACKGROUND, CHAT_HUMAN_FOREGROUND
    return CHAT_AGENT_BACKGROUND, CHAT_AGENT_FOREGROUND


def chat_transcript_stylesheet() -> str:
    return (
        "QListWidget::item:selected {"
        f"background-color: {CHAT_SELECTED_BACKGROUND};"
        f"color: {CHAT_SELECTED_FOREGROUND};"
        "}"
    )


def alarm_action_should_be_visible(controller: AlarmController) -> bool:
    try:
        return controller.is_running()
    except AlarmControlError:
        return False


def refresh_alarm_action_state(
    action: Any,
    controller: AlarmController,
    *,
    stop_in_progress: bool,
) -> bool:
    running = alarm_action_should_be_visible(controller)
    action.setVisible(running)
    action.setEnabled(running and not stop_in_progress)
    return running


def describe_prompt_rule_status(rule: PromptRule | None) -> str:
    if rule is None:
        return "New rule; save to persist it."
    if rule.awaiting_confirmation:
        return (
            f"Waiting for later activity from the exact session; "
            f"{rule.occurrence_count}/{rule.max_occurrences} sends used."
        )
    if rule.enabled and rule.last_state == "waiting_for_usage":
        return (
            _prompt_rule_dispatch_history(rule)
            + "Waiting for fresh Codex usage availability observed after "
            "the current repeat became due."
        )
    if rule.enabled and rule.last_state == "waiting_for_session":
        return (
            _prompt_rule_dispatch_history(rule)
            + "Waiting for the exact agent session to become readable."
        )
    if rule.enabled and rule.next_due_at is not None:
        due = datetime.fromtimestamp(rule.next_due_at).astimezone()
        return (
            f"Armed for {due:%Y-%m-%d %H:%M:%S %Z}; "
            f"{rule.occurrence_count}/{rule.max_occurrences} sends used."
        )
    event_labels = {
        "last_activity": "last activity",
        "yellow_inactivity": "protocol yellow inactivity",
        "orange_inactivity": "protocol orange inactivity",
        "red_inactivity": "protocol red inactivity",
    }
    if rule.enabled and rule.trigger in event_labels:
        return f"Waiting for {event_labels[rule.trigger]}, then the configured delay."
    labels = {
        "dispatching": "Dispatch was claimed; automatic retry is disabled.",
        "dispatch_started": "Dispatch started; await later session evidence.",
        "input_emitted": "Input was emitted; await later session evidence.",
        "failed_or_uncertain": (
            "Last attempt failed or was uncertain; the rule is disabled."
        ),
    }
    return labels.get(rule.last_state, "Rule is disabled.")


def _prompt_rule_dispatch_history(rule: PromptRule) -> str:
    if rule.occurrence_count <= 0 or rule.last_dispatch_at is None:
        return ""
    dispatched = datetime.fromtimestamp(rule.last_dispatch_at).astimezone()
    return (
        f"Last send was confirmed by later exact-session activity at "
        f"{dispatched:%Y-%m-%d %H:%M:%S %Z}; "
        f"{rule.occurrence_count}/{rule.max_occurrences} sends used. "
    )


def dispatch_tray_message(
    *,
    settings: ControlSettings,
    message: str,
    destination: str,
    thread_id: str | None,
    client: CodexQueueClient | None = None,
) -> CodexInputResult:
    return send_native_message(
        settings=settings,
        message=message,
        destination=destination,
        thread_id=thread_id,
        client=client,
        detached=True,
    )


def run_tray(  # pragma: no cover - optional Qt presentation; smoke-tested.
    config: AppConfig,
    *,
    check_only: bool = False,
    chat_check_only: bool = False,
    preferences_check_only: bool = False,
    documentation_check_only: bool = False,
    sync_check_only: bool = False,
    screenshot_path: Path | None = None,
) -> int:
    ensure_runtime_enabled(
        experimental_windows_enabled=config.experimental_windows_enabled,
    )
    try:
        from PySide6.QtCore import QObject, Qt, QTimer, QUrl, Signal
        from PySide6.QtGui import (
            QAction,
            QColor,
            QDesktopServices,
            QIcon,
            QPainter,
            QPixmap,
            QTextCursor,
        )
        from PySide6.QtWidgets import (
            QApplication,
            QCheckBox,
            QComboBox,
            QDialog,
            QDialogButtonBox,
            QFormLayout,
            QGridLayout,
            QHBoxLayout,
            QLabel,
            QLineEdit,
            QListWidget,
            QListWidgetItem,
            QMenu,
            QMessageBox,
            QPlainTextEdit,
            QPushButton,
            QScrollArea,
            QSpinBox,
            QSystemTrayIcon,
            QTabWidget,
            QTextBrowser,
            QToolButton,
            QVBoxLayout,
            QWidget,
        )
    except ImportError as exc:
        raise TrayUnavailableError(
            "PySide6 nao esta instalado. Instale ai-presence-monitor[tray]."
        ) from exc

    def application_icon() -> QIcon:
        try:
            payload = files("ai_presence_monitor").joinpath(
                "assets/ai-presence-monitor.png"
            ).read_bytes()
            pixmap = QPixmap()
            if pixmap.loadFromData(payload):
                return QIcon(pixmap)
        except (FileNotFoundError, OSError, TypeError):
            pass
        themed = QIcon.fromTheme("system-run")
        if not themed.isNull():
            return themed
        pixmap = QPixmap(32, 32)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor("white"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(2, 2, 28, 28)
        painter.setPen(QColor("#202124"))
        font = painter.font()
        font.setBold(True)
        font.setPixelSize(17)
        painter.setFont(font)
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "AI")
        painter.end()
        return QIcon(pixmap)

    existing_app = QApplication.instance()
    owned_app = existing_app is None
    app: Any = QApplication(sys.argv[:1]) if owned_app else existing_app
    app.setApplicationName("AI Presence Monitor")
    app_icon = application_icon()
    app.setWindowIcon(app_icon)

    def configure_dialog_window(dialog: QDialog) -> None:
        dialog.setWindowFlag(Qt.WindowType.WindowMinimizeButtonHint, True)
        dialog.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        dialog.setWindowFlag(Qt.WindowType.WindowCloseButtonHint, True)
        dialog.setWindowIcon(app_icon)
    app.setQuitOnLastWindowClosed(False)
    if (
        not QSystemTrayIcon.isSystemTrayAvailable()
        and not chat_check_only
        and not preferences_check_only
        and not documentation_check_only
        and not sync_check_only
    ):
        if owned_app:
            app.quit()
        raise TrayUnavailableError(
            "o ambiente grafico atual nao anunciou uma bandeja do sistema."
        )
    if check_only:
        print("Bandeja do sistema disponivel; nenhum icone persistente foi iniciado.")
        if owned_app:
            app.quit()
        return 0

    control_store = ControlStore.from_config(config)
    presence_store = PresenceStore(config.db_path)
    desktop_observer = DesktopNotificationObserver(presence_store)

    def load_settings(profile_id: str | None = None) -> ControlSettings:
        return control_store.load(profile_id)

    def known_profile_ids() -> tuple[str, ...]:
        profile_ids = set(control_store.list_profile_ids())
        profile_ids.update(worker.worker_id for worker in presence_store.list_workers())
        profile_ids.update(
            session.worker_id for session in presence_store.list_codex_sessions()
        )
        return tuple(sorted(profile_ids))

    def profile_combo(configured: str | None = None) -> QComboBox:
        combo = QComboBox()
        combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        combo.setMinimumContentsLength(24)
        combo.addItem("Global defaults", None)
        configured_index = 0
        workers = {worker.worker_id: worker for worker in presence_store.list_workers()}
        for profile_id in known_profile_ids():
            worker = workers.get(profile_id)
            task = worker.current_task if worker and worker.current_task else "no task"
            combo.addItem(f"{task} | {profile_id}", profile_id)
            if profile_id == configured:
                configured_index = combo.count() - 1
        combo.setCurrentIndex(configured_index)
        return combo

    def selected_profile(combo: QComboBox) -> str | None:
        data = combo.currentData()
        return data if isinstance(data, str) and data.strip() else None

    def populate_session_combo(
        combo: QComboBox,
        configured: str | None,
        profile_id: str | None,
    ) -> None:
        combo.blockSignals(True)
        combo.clear()
        combo.setEditable(profile_id is None)
        configured_index = -1
        sessions = presence_store.list_codex_sessions(worker_id=profile_id)
        if profile_id is None:
            sessions = presence_store.list_codex_sessions()
        for session in sessions:
            task = session.task or "no task"
            label = f"{task} | {session.worker_id} | {session.session_id}"
            combo.addItem(label, session.session_id)
            if session.session_id == configured:
                configured_index = combo.count() - 1
        if configured and configured_index < 0:
            label = (
                configured if profile_id is None else f"saved session | {configured}"
            )
            combo.insertItem(0, label, configured)
            configured_index = 0
        if configured_index >= 0:
            combo.setCurrentIndex(configured_index)
        else:
            combo.setCurrentIndex(-1)
            if combo.isEditable():
                combo.setEditText("")
        combo.setPlaceholderText("Codex session UUID or exact name")
        combo.blockSignals(False)

    def session_combo(
        configured: str | None,
        profile_id: str | None = None,
    ) -> QComboBox:
        combo = QComboBox()
        combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        combo.setMinimumContentsLength(24)
        populate_session_combo(combo, configured, profile_id)
        return combo

    def selected_session(combo: QComboBox) -> str | None:
        index = combo.currentIndex()
        if index >= 0 and combo.currentText() == combo.itemText(index):
            data = combo.itemData(index)
            if isinstance(data, str) and data.strip():
                return data.strip()
        return combo.currentText().strip() or None

    class PromptRuleEditor(QWidget):
        def __init__(
            self,
            *,
            rule: PromptRule | None,
            profile_id: str | None,
            remove_callback: Any,
        ):
            super().__init__()
            self.original = rule
            layout = QGridLayout(self)
            layout.setContentsMargins(0, 8, 0, 8)

            self.enabled = QCheckBox("Enabled")
            self.enabled.setChecked(rule.enabled if rule else False)
            layout.addWidget(self.enabled, 0, 0)

            self.trigger = QComboBox()
            self.trigger.addItem("After arming", "after_delay")
            if profile_id is not None:
                self.trigger.addItem("After last activity", "last_activity")
                self.trigger.addItem(
                    "After yellow inactivity",
                    "yellow_inactivity",
                )
                self.trigger.addItem(
                    "After orange inactivity",
                    "orange_inactivity",
                )
                self.trigger.addItem("After red inactivity", "red_inactivity")
            trigger = rule.trigger if rule else "after_delay"
            trigger_index = self.trigger.findData(trigger)
            self.trigger.setCurrentIndex(max(0, trigger_index))
            layout.addWidget(self.trigger, 0, 1)

            self.remove = QToolButton()
            self.remove.setText("-")
            self.remove.setToolTip("Remove prompt rule")
            self.remove.setFixedSize(28, 28)
            self.remove.clicked.connect(lambda: remove_callback(self))
            layout.addWidget(self.remove, 0, 2)

            self.session = session_combo(
                rule.thread_id if rule else None,
                profile_id,
            )
            layout.addWidget(QLabel("Session"), 1, 0)
            layout.addWidget(self.session, 1, 1, 1, 2)

            self.delay = QSpinBox()
            self.delay.setRange(0, MAX_SCHEDULED_PROMPT_DELAY_MINUTES)
            self.delay.setSuffix(" min")
            self.delay.setValue(
                rule.delay_minutes if rule else DEFAULT_SCHEDULED_PROMPT_DELAY_MINUTES
            )
            layout.addWidget(QLabel("Delay"), 2, 0)
            layout.addWidget(self.delay, 2, 1, 1, 2)

            self.text = QLineEdit(rule.text if rule else DEFAULT_SCHEDULED_PROMPT_TEXT)
            self.text.setMaxLength(MAX_SCHEDULED_PROMPT_TEXT_LENGTH)
            self.text.setPlaceholderText(DEFAULT_SCHEDULED_PROMPT_TEXT)
            layout.addWidget(QLabel("Prompt"), 3, 0)
            layout.addWidget(self.text, 3, 1, 1, 2)

            self.require_usage = QCheckBox("Require available Codex usage")
            self.require_usage.setChecked(
                rule.require_usage_available if rule else False
            )
            self.require_usage.setToolTip(
                "Dispatch only after fresh sanitized Codex account evidence "
                "confirms that ordinary usage is available."
            )
            self._usage_gate_supported = profile_id is not None
            layout.addWidget(self.require_usage, 4, 0, 1, 3)

            self.repeat = QCheckBox("Repeat after confirmed session activity")
            self.repeat.setChecked(rule.repeat_enabled if rule else False)
            layout.addWidget(self.repeat, 5, 0, 1, 3)

            self.repeat_interval = QSpinBox()
            self.repeat_interval.setRange(1, MAX_SCHEDULED_PROMPT_DELAY_MINUTES)
            self.repeat_interval.setSuffix(" min")
            self.repeat_interval.setValue(
                rule.repeat_interval_minutes
                if rule
                else DEFAULT_SCHEDULED_PROMPT_DELAY_MINUTES
            )
            layout.addWidget(QLabel("Repeat interval"), 6, 0)
            layout.addWidget(self.repeat_interval, 6, 1, 1, 2)

            self.max_occurrences = QSpinBox()
            self.max_occurrences.setRange(1, 100)
            self.max_occurrences.setValue(
                rule.max_occurrences if rule else DEFAULT_PROMPT_RULE_OCCURRENCES
            )
            layout.addWidget(QLabel("Maximum sends"), 7, 0)
            layout.addWidget(self.max_occurrences, 7, 1, 1, 2)

            self.status = QLabel(describe_prompt_rule_status(rule))
            self.status.setWordWrap(True)
            layout.addWidget(self.status, 8, 0, 1, 3)
            self.repeat.toggled.connect(self._update_repeat_fields)
            self.enabled.toggled.connect(self._update_enabled_fields)
            self._update_enabled_fields(self.enabled.isChecked())

        def _update_repeat_fields(self, _checked: bool) -> None:
            active = self.enabled.isChecked() and self.repeat.isChecked()
            self.repeat_interval.setEnabled(active)
            self.max_occurrences.setEnabled(active)

        def _update_enabled_fields(self, checked: bool) -> None:
            for widget in (
                self.trigger,
                self.session,
                self.delay,
                self.text,
                self.repeat,
            ):
                widget.setEnabled(checked)
            self.require_usage.setEnabled(checked and self._usage_gate_supported)
            self._update_repeat_fields(self.repeat.isChecked())

        def result_rule(self) -> PromptRule:
            return configure_prompt_rule(
                self.original,
                enabled=self.enabled.isChecked(),
                thread_id=selected_session(self.session),
                trigger=str(self.trigger.currentData()),
                delay_minutes=self.delay.value(),
                text=self.text.text(),
                require_usage_available=self.require_usage.isChecked(),
                repeat_enabled=self.repeat.isChecked(),
                repeat_interval_minutes=self.repeat_interval.value(),
                max_occurrences=self.max_occurrences.value(),
            )

    class PreferencesDialog(QDialog):
        def __init__(self):
            super().__init__()
            recent_sessions = presence_store.list_codex_sessions(limit=1)
            initial_profile = recent_sessions[0].worker_id if recent_sessions else None
            self.profile = profile_combo(initial_profile)
            settings = load_settings(selected_profile(self.profile))
            self._original = settings
            self.setWindowTitle("AI Presence Monitor")
            configure_dialog_window(self)
            self.setMinimumSize(560, 620)
            layout = QVBoxLayout(self)
            title = QLabel("Automation controls")
            title.setStyleSheet("font-size: 16px; font-weight: 600;")
            layout.addWidget(title)

            profile_form = QFormLayout()
            profile_form.addRow("Project or agent", self.profile)
            layout.addLayout(profile_form)

            self.automation_status = QLabel()
            layout.addWidget(self.automation_status)
            self.automation_status_timer = QTimer(self)
            self.automation_status_timer.timeout.connect(self._refresh_automation_status)
            self.automation_status_timer.start(1000)
            self._refresh_automation_status()

            self.tabs = QTabWidget()
            layout.addWidget(self.tabs)
            controls_tab = QWidget()
            controls_layout = QVBoxLayout(controls_tab)
            self.tabs.addTab(controls_tab, "Controls")

            self.automation = QCheckBox("Enable task automation")
            self.automation.setChecked(settings.task_automation_enabled)
            self.native = QCheckBox("Enable native Codex input")
            self.native.setChecked(settings.native_input_enabled)
            self.gui = QCheckBox("Allow mouse and keyboard fallback")
            self.gui.setChecked(settings.gui_fallback_enabled)
            self.remote = QCheckBox("Allow input on a client computer")
            self.remote.setChecked(settings.remote_input_enabled)
            self.sync = QCheckBox("Synchronize successful continue as activity")
            self.sync.setChecked(settings.sync_activity_enabled)
            for checkbox in (
                self.automation,
                self.native,
                self.gui,
                self.remote,
                self.sync,
            ):
                controls_layout.addWidget(checkbox)

            form = QFormLayout()
            self.thread_field = session_combo(
                settings.codex_thread_id,
                selected_profile(self.profile),
            )
            form.addRow("Default Codex session", self.thread_field)
            self.endpoint = QLineEdit(settings.codex_remote or "")
            self.endpoint.setPlaceholderText("wss://client.example/app-server")
            form.addRow("Client endpoint", self.endpoint)
            self.auth_env = QLineEdit(settings.remote_auth_token_env or "")
            self.auth_env.setPlaceholderText("CODEX_REMOTE_AUTH_TOKEN")
            form.addRow("Token variable", self.auth_env)
            controls_layout.addLayout(form)
            controls_layout.addStretch()

            prompt_tab = QWidget()
            prompt_layout = QVBoxLayout(prompt_tab)
            self.tabs.addTab(prompt_tab, "Prompt rules")

            scheduled_title = QLabel("Prompt rules")
            scheduled_title.setStyleSheet("font-size: 14px; font-weight: 600;")
            prompt_layout.addWidget(scheduled_title)
            self.rule_editors: list[PromptRuleEditor] = []
            self.rules_widget = QWidget()
            self.rules_layout = QVBoxLayout(self.rules_widget)
            self.rules_layout.setContentsMargins(0, 0, 0, 0)
            rules_scroll = QScrollArea()
            rules_scroll.setWidgetResizable(True)
            rules_scroll.setMaximumHeight(420)
            rules_scroll.setWidget(self.rules_widget)
            prompt_layout.addWidget(rules_scroll)
            add_row = QHBoxLayout()
            self.add_rule_button = QToolButton()
            self.add_rule_button.setText("+")
            self.add_rule_button.setToolTip("Add prompt rule")
            self.add_rule_button.setFixedSize(28, 28)
            self.add_rule_button.clicked.connect(lambda: self._add_rule())
            add_row.addWidget(self.add_rule_button)
            add_row.addStretch()
            prompt_layout.addLayout(add_row)

            note = QLabel(
                "The usage gate stores only sanitized availability evidence, "
                "never balances, account identifiers or raw rate-limit payloads."
            )
            note.setWordWrap(True)
            prompt_layout.addWidget(note)

            recovery_tab = QWidget()
            recovery_layout = QVBoxLayout(recovery_tab)
            self.tabs.addTab(recovery_tab, "Availability recovery")
            recovery_title = QLabel("Agent capacity availability observer")
            recovery_title.setStyleSheet("font-size: 14px; font-weight: 600;")
            recovery_layout.addWidget(recovery_title)

            recovery_rule = self._availability_rule(settings)
            self.availability_recovery = QCheckBox(
                "Send a message when agent capacity becomes available"
            )
            self.availability_recovery.setChecked(
                recovery_rule.enabled if recovery_rule else False
            )
            recovery_layout.addWidget(self.availability_recovery)
            recovery_form = QFormLayout()
            self.availability_provider = QComboBox()
            self.availability_provider.addItem("Codex", "codex")
            if recovery_rule is not None:
                provider_index = self.availability_provider.findData(
                    recovery_rule.provider
                )
                if provider_index >= 0:
                    self.availability_provider.setCurrentIndex(provider_index)
            recovery_form.addRow("Provider", self.availability_provider)
            self.availability_session = session_combo(
                recovery_rule.thread_id if recovery_rule else settings.codex_thread_id,
                selected_profile(self.profile),
            )
            recovery_form.addRow("Exact agent session", self.availability_session)
            self.availability_text = QLineEdit(
                recovery_rule.text
                if recovery_rule
                else DEFAULT_AVAILABILITY_RECOVERY_TEXT
            )
            self.availability_text.setMaxLength(MAX_SCHEDULED_PROMPT_TEXT_LENGTH)
            recovery_form.addRow("Recovery message", self.availability_text)
            recovery_layout.addLayout(recovery_form)
            recovery_note = QLabel(
                "This is independent from Prompt rules. A message is sent only "
                "after the provider reports capacity unavailable and later "
                "available, and the exact session is validated again. Initial "
                "availability and unknown evidence do not trigger it. Recovery "
                "is paused when this project has no active accepted task."
            )
            recovery_note.setWordWrap(True)
            recovery_layout.addWidget(recovery_note)
            self.availability_status = QLabel(
                self._availability_status(recovery_rule)
            )
            self.availability_status.setWordWrap(True)
            recovery_layout.addWidget(self.availability_status)
            recovery_layout.addStretch()

            from .mouse_keyboard_widget import MouseKeyboardPanel

            self.mouse_keyboard = MouseKeyboardPanel(
                lambda: (
                    self.gui.isChecked()
                    and control_store.automation_allowed(self.profile_id())
                    and load_settings(self.profile_id()).mouse_keyboard.enabled
                ),
                self._mouse_observer,
                lambda: [
                    (f"{session.task or 'no task'} | {session.session_id}", session.session_id)
                    for session in presence_store.list_codex_sessions(worker_id=self.profile_id())
                ],
            )
            self.mouse_keyboard.load(settings.mouse_keyboard)
            self.tabs.addTab(self.mouse_keyboard, "Mouse and keyboard")
            self.finished.connect(lambda _result: self.mouse_keyboard.cancel())
            self.gui.toggled.connect(
                lambda allowed: None if allowed else self.mouse_keyboard.cancel()
            )

            self.profile.currentIndexChanged.connect(self._load_selected_profile)
            self._rebuild_rules(settings)
            buttons = QDialogButtonBox(
                QDialogButtonBox.StandardButton.Save
                | QDialogButtonBox.StandardButton.Cancel
            )
            buttons.accepted.connect(self._accept_validated)
            buttons.rejected.connect(self.reject)
            layout.addWidget(buttons)

        def _accept_validated(self) -> None:
            try:
                self.result_settings()
            except (ControlError, ValueError) as exc:
                QMessageBox.warning(self, "Invalid preferences", str(exc))
                return
            self.accept()

        def _refresh_automation_status(self) -> None:
            try:
                allowed = control_store.automation_allowed(self.profile_id())
                global_enabled = load_settings().task_automation_enabled
                text = (
                    "Automation globally paused"
                    if not global_enabled else
                    "Automation enabled" if allowed else "Automation paused for this project"
                )
            except (ControlError, OSError):
                text = "Automation status unavailable"
            self.automation_status.setText(text)

        def _mouse_observer(self, settings: Any) -> Any:
            from .mouse_keyboard_observer import MouseKeyboardObserver

            profile_id = self.profile_id()
            if profile_id is None:
                raise ValueError("Choose a project or agent, not Global defaults, for event/repeat schedules.")
            return MouseKeyboardObserver(presence_store, control_store, profile_id, settings)

        def _load_selected_profile(self, _index: int = -1) -> None:
            profile_id = selected_profile(self.profile)
            settings = load_settings(profile_id)
            self._original = settings
            self.automation.setChecked(settings.task_automation_enabled)
            self.native.setChecked(settings.native_input_enabled)
            self.gui.setChecked(settings.gui_fallback_enabled)
            self.mouse_keyboard.load(settings.mouse_keyboard)
            self.remote.setChecked(settings.remote_input_enabled)
            self.sync.setChecked(settings.sync_activity_enabled)
            populate_session_combo(
                self.thread_field,
                settings.codex_thread_id,
                profile_id,
            )
            self.endpoint.setText(settings.codex_remote or "")
            self.auth_env.setText(settings.remote_auth_token_env or "")
            self._rebuild_rules(settings)
            recovery_rule = self._availability_rule(settings)
            provider_index = self.availability_provider.findData(
                recovery_rule.provider if recovery_rule else "codex"
            )
            if provider_index >= 0:
                self.availability_provider.setCurrentIndex(provider_index)
            self.availability_recovery.setChecked(
                recovery_rule.enabled if recovery_rule else False
            )
            populate_session_combo(
                self.availability_session,
                recovery_rule.thread_id
                if recovery_rule
                else settings.codex_thread_id,
                profile_id,
            )
            self.availability_text.setText(
                recovery_rule.text
                if recovery_rule
                else DEFAULT_AVAILABILITY_RECOVERY_TEXT
            )
            self.availability_status.setText(
                self._availability_status(recovery_rule)
            )

        @staticmethod
        def _availability_rule(
            settings: ControlSettings,
        ) -> QuotaRecoveryRule | None:
            return unified_availability_rule(settings)

        @staticmethod
        def _availability_status(rule: QuotaRecoveryRule | None) -> str:
            if rule is None or not rule.enabled:
                return "Status: disabled."
            labels = {
                "paused_idle": "paused until a new accepted task starts",
                "armed": "armed for a new unavailable-to-available cycle",
                "waiting_for_availability": "waiting for capacity to return",
                "waiting_for_session": "waiting for the exact session",
                "dispatching": "dispatch claimed",
                "dispatch_started": "transport started; awaiting later evidence",
                "input_emitted": "input emitted; awaiting later evidence",
                "failed_or_uncertain": "last attempt failed or was uncertain",
            }
            return f"Status: {labels.get(rule.last_state, rule.last_state)}."

        def _rules_for_settings(
            self,
            settings: ControlSettings,
        ) -> tuple[PromptRule, ...]:
            if settings.prompt_rules:
                return settings.prompt_rules
            if not (
                settings.scheduled_prompt_enabled
                or settings.scheduled_prompt_thread_id
                or settings.scheduled_prompt_last_state != "disabled"
            ):
                return ()
            require_red = settings.scheduled_prompt_require_red_inactivity
            return (
                PromptRule(
                    rule_id=settings.scheduled_prompt_id or "legacy-scheduled-prompt",
                    enabled=settings.scheduled_prompt_enabled,
                    thread_id=settings.scheduled_prompt_thread_id,
                    trigger="red_inactivity" if require_red else "after_delay",
                    delay_minutes=settings.scheduled_prompt_delay_minutes,
                    text=settings.scheduled_prompt_text,
                    next_due_at=(
                        None if require_red else settings.scheduled_prompt_due_at
                    ),
                    last_state=(
                        "waiting_for_event"
                        if settings.scheduled_prompt_enabled and require_red
                        else settings.scheduled_prompt_last_state
                    ),
                    last_attempt_at=settings.scheduled_prompt_last_attempt_at,
                ),
            )

        def _rebuild_rules(self, settings: ControlSettings) -> None:
            for editor in self.rule_editors:
                self.rules_layout.removeWidget(editor)
                editor.deleteLater()
            self.rule_editors.clear()
            for rule in self._rules_for_settings(settings):
                self._add_rule(rule)
            self.add_rule_button.setEnabled(len(self.rule_editors) < MAX_PROMPT_RULES)

        def _add_rule(self, rule: PromptRule | None = None) -> None:
            if len(self.rule_editors) >= MAX_PROMPT_RULES:
                return
            editor = PromptRuleEditor(
                rule=rule,
                profile_id=self.profile_id(),
                remove_callback=self._remove_rule,
            )
            self.rule_editors.append(editor)
            self.rules_layout.addWidget(editor)
            self.add_rule_button.setEnabled(len(self.rule_editors) < MAX_PROMPT_RULES)

        def _remove_rule(self, editor: PromptRuleEditor) -> None:
            if editor not in self.rule_editors:
                return
            self.rule_editors.remove(editor)
            self.rules_layout.removeWidget(editor)
            editor.deleteLater()
            self.add_rule_button.setEnabled(True)

        def profile_id(self) -> str | None:
            return selected_profile(self.profile)

        def result_settings(self) -> ControlSettings:
            try:
                mouse_keyboard = self.mouse_keyboard.settings()
            except ValueError as exc:
                raise ControlError(str(exc)) from exc
            settings = replace(
                self._original,
                mouse_keyboard=mouse_keyboard,
                task_automation_enabled=self.automation.isChecked(),
                native_input_enabled=self.native.isChecked(),
                gui_fallback_enabled=self.gui.isChecked(),
                remote_input_enabled=self.remote.isChecked(),
                sync_activity_enabled=self.sync.isChecked(),
                codex_thread_id=selected_session(self.thread_field),
                codex_remote=self.endpoint.text().strip() or None,
                remote_auth_token_env=self.auth_env.text().strip() or None,
            )
            settings = configure_scheduled_prompt(
                settings,
                enabled=False,
                delay_minutes=settings.scheduled_prompt_delay_minutes,
                text=settings.scheduled_prompt_text,
                thread_id=None,
                require_red_inactivity=False,
            )
            settings = replace_prompt_rules(
                settings,
                [editor.result_rule() for editor in self.rule_editors],
            )
            return replace_quota_recovery_rules(
                settings,
                [
                    configure_quota_recovery_rule(
                        self._availability_rule(self._original),
                        window="availability",
                        provider=str(self.availability_provider.currentData()),
                        enabled=self.availability_recovery.isChecked(),
                        thread_id=selected_session(self.availability_session),
                        text=self.availability_text.text(),
                    ),
                ],
            )

    class MessageDialog(QDialog):
        def __init__(self):
            super().__init__()
            recent_sessions = presence_store.list_codex_sessions(limit=1)
            initial_profile = recent_sessions[0].worker_id if recent_sessions else None
            self.profile = profile_combo(initial_profile)
            settings = load_settings(selected_profile(self.profile))
            self.settings = settings
            self.setWindowTitle("Agent chat")
            configure_dialog_window(self)
            self.setMinimumSize(620, 620)
            layout = QVBoxLayout(self)
            form = QFormLayout()
            self.destination = QComboBox()
            self.destination.addItem("This computer", "local")
            self.destination.addItem("Client computer", "remote")
            form.addRow("Destination", self.destination)
            form.addRow("Project or agent", self.profile)
            self.thread_field = session_combo(
                settings.codex_thread_id,
                selected_profile(self.profile),
            )
            form.addRow("Codex session", self.thread_field)
            layout.addLayout(form)

            history_bar = QHBoxLayout()
            self.history_status = QLabel("Select a project and exact session.")
            history_bar.addWidget(self.history_status, 1)
            self.load_older = QToolButton()
            self.load_older.setText("Load older")
            self.load_older.setToolTip("Load older messages")
            history_bar.addWidget(self.load_older)
            layout.addLayout(history_bar)

            self.transcript = QListWidget()
            self.transcript.setWordWrap(True)
            self.transcript.setSpacing(6)
            self.transcript.setMinimumHeight(340)
            self.transcript.setStyleSheet(chat_transcript_stylesheet())
            layout.addWidget(self.transcript, 1)

            self.message = QPlainTextEdit()
            self.message.setPlaceholderText("Message to send to the Codex session")
            self.message.setMinimumHeight(90)
            self.message.setMaximumHeight(150)
            layout.addWidget(self.message)
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
            self.send_button = QPushButton("Send")
            buttons.addButton(
                self.send_button,
                QDialogButtonBox.ButtonRole.AcceptRole,
            )
            buttons.rejected.connect(self.reject)
            buttons.button(QDialogButtonBox.StandardButton.Close).clicked.connect(
                self.reject
            )
            layout.addWidget(buttons)
            self.profile.currentIndexChanged.connect(self._load_selected_profile)
            self.thread_field.currentIndexChanged.connect(self._reset_conversation)
            self.thread_field.editTextChanged.connect(self._reset_conversation)
            self.load_older.clicked.connect(self._load_more)
            self.send_button.clicked.connect(self._send)
            self.page_size = 50
            self.loaded_limit = self.page_size
            self.refresh_timer = QTimer(self)
            self.refresh_timer.setInterval(2000)
            self.refresh_timer.timeout.connect(self._refresh)
            self.refresh_timer.start()
            self._refresh()

        def _load_selected_profile(self, _index: int = -1) -> None:
            profile_id = selected_profile(self.profile)
            self.settings = load_settings(profile_id)
            populate_session_combo(
                self.thread_field,
                self.settings.codex_thread_id,
                profile_id,
            )

            self._reset_conversation()

        def destination_name(self) -> str:
            return str(self.destination.currentData())

        def _identity(self) -> tuple[str, str, str] | None:
            profile_id = selected_profile(self.profile)
            session_id = selected_session(self.thread_field)
            if profile_id is None or session_id is None:
                return None
            worker = presence_store.get_worker(profile_id)
            agent_name = worker.ia_name if worker is not None else config.codex_ai_name
            return profile_id, agent_name, session_id

        def _reset_conversation(self, _value: Any = None) -> None:
            self.loaded_limit = self.page_size
            self._refresh()

        def _load_more(self) -> None:
            self.loaded_limit += self.page_size
            self._refresh()

        def _refresh(self) -> None:
            identity = self._identity()
            if identity is None:
                self.transcript.clear()
                self.history_status.setText("Select a project and exact session.")
                self.send_button.setEnabled(False)
                self.load_older.setEnabled(False)
                return
            worker_id, agent_name, session_id = identity
            project_remote_questions(
                presence_store,
                worker_id=worker_id,
                agent_name=agent_name,
            )
            conversation = presence_store.get_or_create_conversation(
                worker_id=worker_id,
                agent_name=agent_name,
                session_id=session_id,
            )
            messages = presence_store.list_agent_messages(
                conversation_id=conversation.conversation_id,
                limit=self.loaded_limit,
            )
            scrollbar = self.transcript.verticalScrollBar()
            was_at_bottom = scrollbar.value() >= scrollbar.maximum() - 4
            selected_message = (
                self.transcript.currentItem().data(Qt.ItemDataRole.UserRole)
                if self.transcript.currentItem() is not None
                else None
            )
            self.transcript.clear()
            for message in messages:
                timestamp = datetime.fromtimestamp(message.created_at).astimezone()
                author = "You" if message.role == "human" else agent_name
                item = QListWidgetItem(
                    f"{author}  {timestamp:%Y-%m-%d %H:%M}\n"
                    f"{message.content}\n{message.state.replace('_', ' ')}"
                    + (
                        f" · Discord {message.discord_state.replace('_', ' ')}"
                        if message.discord_state
                        else ""
                    )
                )
                item.setData(Qt.ItemDataRole.UserRole, message.message_id)
                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignRight
                    if message.role == "human"
                    else Qt.AlignmentFlag.AlignLeft
                )
                background, foreground = chat_message_colors(message.role)
                item.setBackground(QColor(background))
                item.setForeground(QColor(foreground))
                self.transcript.addItem(item)
                if message.message_id == selected_message:
                    self.transcript.setCurrentItem(item)
            self.history_status.setText(
                f"{agent_name} · {len(messages)} message"
                f"{'s' if len(messages) != 1 else ''}"
            )
            self.send_button.setEnabled(True)
            self.load_older.setEnabled(len(messages) >= self.loaded_limit)
            if was_at_bottom or not messages:
                self.transcript.scrollToBottom()

        def _send(self) -> None:
            identity = self._identity()
            if identity is None:
                return
            worker_id, agent_name, session_id = identity
            try:
                send_human_message(
                    presence_store,
                    settings=self.settings,
                    worker_id=worker_id,
                    agent_name=agent_name,
                    session_id=session_id,
                    content=self.message.toPlainText(),
                    destination=self.destination_name(),
                    discord_client=(
                        build_discord_client(config)
                        if config.remote_questions_enabled
                        else None
                    ),
                )
            except AgentChatPartialDeliveryError as exc:
                show_error("Message partially delivered", exc)
                self.message.clear()
                self._refresh()
                return
            except (
                AgentChatError,
                CodexInputError,
                RemoteQuestionError,
                ValueError,
                sqlite3.Error,
            ) as exc:
                show_error("Message was not sent", exc)
                self._refresh()
                return
            self.message.clear()
            self._refresh()

    class SyncSignals(QObject):
        completed = Signal(object)
        failed = Signal(str)
        sessions_changed = Signal(object)
        session_refresh_finished = Signal()

    class AlarmSignals(QObject):
        completed = Signal(object)
        failed = Signal(str)

    class SynchronizationDialog(QDialog):
        def __init__(self, *, observe_sessions: bool = True):
            super().__init__()
            self.setWindowTitle("Device synchronization")
            configure_dialog_window(self)
            self.setMinimumSize(660, 620)
            self._sync_thread: threading.Thread | None = None
            self._session_thread: threading.Thread | None = None
            self._subject = CodexSessionSubject(
                lambda: observe_local_codex_sessions(presence_store)
            )
            self._signals = SyncSignals(self)
            self._signals.completed.connect(self._sync_completed)
            self._signals.failed.connect(self._sync_failed)
            self._signals.sessions_changed.connect(self._show_sessions)
            self._signals.session_refresh_finished.connect(
                self._session_refresh_finished
            )
            self._unsubscribe = self._subject.subscribe(
                self._signals.sessions_changed.emit
            )

            layout = QVBoxLayout(self)
            title = QLabel("Current Codex sessions")
            title.setStyleSheet("font-size: 16px; font-weight: 600;")
            layout.addWidget(title)
            self.session_status = QLabel("Read-only observation has not run yet.")
            self.session_status.setWordWrap(True)
            layout.addWidget(self.session_status)
            self.sessions = QListWidget()
            self.sessions.setMinimumHeight(220)
            layout.addWidget(self.sessions, 1)
            session_actions = QHBoxLayout()
            self.refresh_button = QPushButton("Refresh sessions")
            self.refresh_button.clicked.connect(self._refresh_sessions)
            session_actions.addWidget(self.refresh_button)
            session_actions.addStretch()
            layout.addLayout(session_actions)

            sync_title = QLabel("Run one bounded synchronization cycle")
            sync_title.setStyleSheet("font-size: 14px; font-weight: 600;")
            layout.addWidget(sync_title)
            form = QFormLayout()
            self.identity_passphrase = QLineEdit()
            self.identity_passphrase.setEchoMode(QLineEdit.EchoMode.Password)
            self.identity_passphrase.setPlaceholderText("Not stored")
            form.addRow("Device identity passphrase", self.identity_passphrase)
            self.relay_passphrase = QLineEdit()
            self.relay_passphrase.setEchoMode(QLineEdit.EchoMode.Password)
            self.relay_passphrase.setPlaceholderText("Not stored")
            form.addRow("Relay profile passphrase", self.relay_passphrase)
            self.sync_limit = QSpinBox()
            self.sync_limit.setRange(1, 1000)
            self.sync_limit.setValue(100)
            form.addRow("Per-stage record limit", self.sync_limit)
            layout.addLayout(form)
            note = QLabel(
                "The session list is observational. Synchronize now runs one "
                "device-wide push, pull and merge cycle for already queued "
                "encrypted chat records. It does not send prompts or enable "
                "background synchronization."
            )
            note.setWordWrap(True)
            layout.addWidget(note)
            self.sync_status = QLabel("No synchronization cycle has run.")
            self.sync_status.setWordWrap(True)
            layout.addWidget(self.sync_status)

            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
            self.sync_button = QPushButton("Synchronize now")
            buttons.addButton(self.sync_button, QDialogButtonBox.ButtonRole.ActionRole)
            self.sync_button.clicked.connect(self._start_sync)
            buttons.rejected.connect(self.reject)
            buttons.button(QDialogButtonBox.StandardButton.Close).clicked.connect(
                self.reject
            )
            layout.addWidget(buttons)

            self.refresh_timer = QTimer(self)
            self.refresh_timer.setInterval(5000)
            self.refresh_timer.timeout.connect(self._refresh_sessions)
            if observe_sessions:
                self.refresh_timer.start()
                QTimer.singleShot(0, self._refresh_sessions)

        def closeEvent(self, event: Any) -> None:
            if self._sync_thread is not None and self._sync_thread.is_alive():
                self.sync_status.setText(
                    "Synchronization is still running; wait for this bounded "
                    "cycle to finish before closing."
                )
                event.ignore()
                return
            if self._session_thread is not None and self._session_thread.is_alive():
                self.sync_status.setText(
                    "Session observation is still running; wait for this "
                    "read-only refresh to finish before closing."
                )
                event.ignore()
                return
            self.refresh_timer.stop()
            self._unsubscribe()
            super().closeEvent(event)

        def _refresh_sessions(self) -> None:
            if self._session_thread is not None and self._session_thread.is_alive():
                return
            self.refresh_button.setEnabled(False)

            def refresh() -> None:
                try:
                    self._subject.refresh()
                finally:
                    self._signals.session_refresh_finished.emit()

            self._session_thread = threading.Thread(target=refresh, daemon=True)
            self._session_thread.start()

        def _session_refresh_finished(self) -> None:
            self._session_thread = None
            self.refresh_button.setEnabled(True)

        def _show_sessions(self, observation: CodexSessionObservation) -> None:
            self.sessions.clear()
            if observation.error is not None:
                self.session_status.setText(observation.error)
                return
            active_count = sum(
                session.status == "active" for session in observation.sessions
            )
            self.session_status.setText(
                f"Observed {len(observation.sessions)} current-account sessions; "
                f"{active_count} active by verified hooks within each worker's "
                "red-inactivity window."
            )
            for session in observation.sessions:
                state = session.status or "unknown"
                flags = (
                    f" ({', '.join(session.active_flags)})"
                    if session.active_flags
                    else ""
                )
                updated = (
                    datetime.fromtimestamp(session.updated_at).astimezone().strftime(
                        "%Y-%m-%d %H:%M:%S %Z"
                    )
                    if session.updated_at is not None
                    else "unknown update time"
                )
                item = QListWidgetItem(
                    f"{session.project_label} | {state}{flags}\n"
                    f"{session.thread_id} | {updated}"
                )
                if session.status == "active":
                    item.setBackground(QColor("#d9f4e8"))
                self.sessions.addItem(item)

        def _start_sync(self) -> None:
            if self._sync_thread is not None and self._sync_thread.is_alive():
                return
            identity_passphrase = self.identity_passphrase.text()
            relay_passphrase = self.relay_passphrase.text()
            self.identity_passphrase.clear()
            self.relay_passphrase.clear()
            limit = self.sync_limit.value()
            self.sync_button.setEnabled(False)
            self.sync_status.setText("Synchronization is running...")

            def run_cycle() -> None:
                try:
                    summary = run_authorized_gui_sync(
                        config,
                        identity_passphrase=identity_passphrase,
                        relay_profile_passphrase=relay_passphrase,
                        authorized=True,
                        push_limit=limit,
                        pull_limit=limit,
                        merge_limit=limit,
                    )
                except (SyncConfigurationError, OSError, sqlite3.Error) as exc:
                    self._signals.failed.emit(str(exc))
                    return
                self._signals.completed.emit(summary)

            self._sync_thread = threading.Thread(target=run_cycle, daemon=True)
            self._sync_thread.start()

        def _sync_completed(self, value: object) -> None:
            self._sync_thread = None
            self.sync_button.setEnabled(True)
            if not isinstance(value, GuiSyncSummary):
                self.sync_status.setText("Synchronization returned an invalid result.")
                return
            more = (
                " More records remain for a later authorized cycle."
                if value.more_available
                else ""
            )
            self.sync_status.setText(
                f"Completed: {value.uploaded_count} uploaded, "
                f"{value.imported_count} imported, "
                f"{value.acknowledged_count} acknowledged, "
                f"{value.merged_count} merged, and "
                f"{value.new_projection_count} new local projections.{more}"
            )

        def _sync_failed(self, message: str) -> None:
            self._sync_thread = None
            self.sync_button.setEnabled(True)
            self.sync_status.setText(f"Synchronization failed: {message}")

    class DocumentationDialog(QDialog):
        def __init__(self) -> None:
            super().__init__()
            configure_dialog_window(self)
            self.setWindowTitle("AI Presence Monitor documentation")
            self.resize(980, 720)
            self.setMinimumSize(680, 480)
            self.root = find_documentation_root()
            self.current_document = self.root / DOCUMENTATION_HOME

            self.title = QLabel("Offline documentation")
            title_font = self.title.font()
            title_font.setBold(True)
            title_font.setPointSize(max(title_font.pointSize() + 3, 13))
            self.title.setFont(title_font)
            self.logo = QLabel()
            self.logo.setPixmap(app_icon.pixmap(48, 48))
            self.logo.setFixedSize(48, 48)

            heading = QHBoxLayout()
            heading.addWidget(self.logo)
            heading.addWidget(self.title)
            heading.addStretch(1)

            self.browser = QTextBrowser()
            self.browser.setOpenLinks(False)
            self.browser.setOpenExternalLinks(False)
            self.browser.anchorClicked.connect(self._open_link)

            home_button = QPushButton("Home")
            online_button = QPushButton("Open online documentation")
            close_button = QPushButton("Close")
            home_button.clicked.connect(lambda: self._load(DOCUMENTATION_HOME))
            online_button.clicked.connect(
                lambda: QDesktopServices.openUrl(QUrl(PUBLIC_DOCUMENTATION_URL))
            )
            close_button.clicked.connect(self.accept)

            controls = QHBoxLayout()
            controls.addWidget(home_button)
            controls.addWidget(online_button)
            controls.addStretch(1)
            controls.addWidget(close_button)

            layout = QVBoxLayout(self)
            layout.addLayout(heading)
            layout.addWidget(self.browser, 1)
            layout.addLayout(controls)
            self._load(DOCUMENTATION_HOME)

        def _load(self, link: str) -> None:
            base = self.current_document.parent.relative_to(self.root)
            relative = (base / link).as_posix() if base.parts else link
            if link == DOCUMENTATION_HOME:
                relative = DOCUMENTATION_HOME
            target, markdown = read_document(self.root, relative)
            self.current_document = target
            if target.name == DOCUMENTATION_HOME:
                markdown = "\n".join(
                    line
                    for line in markdown.splitlines()
                    if not line.startswith("<img src=\"assets/ai-presence-monitor.png\"")
                )
            self.browser.document().setBaseUrl(
                QUrl.fromLocalFile(f"{target.parent.resolve()}/")
            )
            self.browser.setMarkdown(markdown)
            self.browser.moveCursor(QTextCursor.MoveOperation.Start)

        def _open_link(self, url: QUrl) -> None:
            if url.scheme() in {"http", "https"}:
                QDesktopServices.openUrl(url)
                return
            if url.scheme() or url.host():
                return
            if not url.path() and url.fragment():
                self.browser.scrollToAnchor(url.fragment())
                return
            try:
                self._load(url.path())
                if url.fragment():
                    self.browser.scrollToAnchor(url.fragment())
            except DocumentationError as exc:
                show_error("Documentation unavailable", exc)

    def _scheduled_status(settings: ControlSettings) -> str:
        if settings.scheduled_prompt_enabled and settings.scheduled_prompt_due_at:
            due = datetime.fromtimestamp(settings.scheduled_prompt_due_at).astimezone()
            red_gate = (
                " It will then wait for red inactivity."
                if settings.scheduled_prompt_require_red_inactivity
                else ""
            )
            return f"Armed for {due:%Y-%m-%d %H:%M:%S %Z}; one attempt only.{red_gate}"
        labels = {
            "dispatching": "Dispatch was claimed; automatic retry is disabled.",
            "dispatch_started": (
                "Dispatch process started; await later session evidence."
            ),
            "input_emitted": "Input was emitted; await later session evidence.",
            "failed_or_uncertain": (
                "Last attempt failed or was uncertain; automatic retry is disabled."
            ),
        }
        return labels.get(settings.scheduled_prompt_last_state, "No prompt is armed.")

    if preferences_check_only:
        preferences_dialog = PreferencesDialog()
        rule_editor = PromptRuleEditor(
            rule=None,
            profile_id="preferences-check",
            remove_callback=lambda _editor: None,
        )
        preferences_dialog.showMaximized()
        app.processEvents()
        labels = tuple(
            preferences_dialog.tabs.tabText(index)
            for index in range(preferences_dialog.tabs.count())
        )
        trigger_values = tuple(
            rule_editor.trigger.itemData(index)
            for index in range(rule_editor.trigger.count())
        )
        if (
            not preferences_dialog.isVisible()
            or not preferences_dialog.isMaximized()
            or preferences_dialog.windowIcon().isNull()
            or not (
                preferences_dialog.windowFlags()
                & Qt.WindowType.WindowMaximizeButtonHint
            )
            or labels != (
                "Controls", "Prompt rules", "Availability recovery", "Mouse and keyboard",
            )
            or preferences_dialog.availability_text.maxLength()
            != MAX_SCHEDULED_PROMPT_TEXT_LENGTH
            or trigger_values
            != (
                "after_delay",
                "last_activity",
                "yellow_inactivity",
                "orange_inactivity",
                "red_inactivity",
            )
            or rule_editor.delay.minimum() != 0
        ):
            rule_editor.close()
            preferences_dialog.close()
            if owned_app:
                app.quit()
            raise TrayUnavailableError(
                "a janela de preferencias nao passou na verificacao visual."
            )
        if screenshot_path is not None:
            screenshot_path.parent.mkdir(parents=True, exist_ok=True)
            preferences_dialog.tabs.setCurrentWidget(preferences_dialog.mouse_keyboard)
            app.processEvents()
            if not preferences_dialog.grab().save(str(screenshot_path)):
                raise TrayUnavailableError(
                    "nao foi possivel salvar a captura de preferencias."
                )
        print(
            "Preferencias construidas com Controls, Prompt rules e "
            "Availability recovery, Mouse and keyboard."
        )
        rule_editor.close()
        preferences_dialog.close()
        if owned_app:
            app.quit()
        return 0

    if documentation_check_only:
        try:
            documentation_dialog = DocumentationDialog()
        except DocumentationError as exc:
            if owned_app:
                app.quit()
            raise TrayUnavailableError(str(exc)) from exc
        documentation_dialog.showMaximized()
        app.processEvents()
        if (
            not documentation_dialog.isVisible()
            or not documentation_dialog.isMaximized()
            or documentation_dialog.windowIcon().isNull()
            or not (
                documentation_dialog.windowFlags()
                & Qt.WindowType.WindowMaximizeButtonHint
            )
            or documentation_dialog.browser.toPlainText().strip() == ""
        ):
            documentation_dialog.close()
            if owned_app:
                app.quit()
            raise TrayUnavailableError(
                "the documentation window did not pass its visual check."
            )
        if screenshot_path is not None:
            screenshot_path.parent.mkdir(parents=True, exist_ok=True)
            if not documentation_dialog.grab().save(str(screenshot_path)):
                raise TrayUnavailableError(
                    "unable to save the documentation screenshot."
                )
        print("Offline documentation opened from the installed documentation set.")
        documentation_dialog.close()
        if owned_app:
            app.quit()
        return 0

    if chat_check_only:
        dialog = MessageDialog()
        dialog.showMaximized()
        app.processEvents()
        if (
            not dialog.isVisible()
            or not dialog.isMaximized()
            or dialog.windowIcon().isNull()
            or not (dialog.windowFlags() & Qt.WindowType.WindowMaximizeButtonHint)
            or dialog.transcript.minimumHeight() < 300
        ):
            dialog.close()
            if owned_app:
                app.quit()
            raise TrayUnavailableError(
                "a janela de chat nao passou na verificacao visual."
            )
        if screenshot_path is not None:
            screenshot_path.parent.mkdir(parents=True, exist_ok=True)
            if not dialog.grab().save(str(screenshot_path)):
                raise TrayUnavailableError("nao foi possivel salvar a captura do chat.")
        print(
            "Chat da bandeja construido com seletores, historico, compositor e envio."
        )
        dialog.close()
        if owned_app:
            app.quit()
        return 0

    if sync_check_only:
        sync_dialog = SynchronizationDialog(observe_sessions=False)
        sync_dialog.showMaximized()
        app.processEvents()
        if (
            not sync_dialog.isVisible()
            or not sync_dialog.isMaximized()
            or sync_dialog.windowIcon().isNull()
            or not (
                sync_dialog.windowFlags() & Qt.WindowType.WindowMaximizeButtonHint
            )
            or sync_dialog.sessions.minimumHeight() < 200
            or sync_dialog.identity_passphrase.echoMode()
            != QLineEdit.EchoMode.Password
            or sync_dialog.relay_passphrase.echoMode()
            != QLineEdit.EchoMode.Password
        ):
            sync_dialog.close()
            if owned_app:
                app.quit()
            raise TrayUnavailableError(
                "the synchronization window did not pass its visual check."
            )
        if screenshot_path is not None:
            screenshot_path.parent.mkdir(parents=True, exist_ok=True)
            if not sync_dialog.grab().save(str(screenshot_path)):
                raise TrayUnavailableError(
                    "unable to save the synchronization screenshot."
                )
        print("Synchronization GUI built with session observer and manual cycle.")
        sync_dialog.close()
        if owned_app:
            app.quit()
        return 0

    tray = QSystemTrayIcon(app_icon, app)
    tray.setToolTip("AI Presence Monitor")
    menu = QMenu()
    alarm_controller = AlarmController(
        experimental_windows_enabled=config.experimental_windows_enabled,
    )
    alarm_signals = AlarmSignals(app)
    alarm_thread: list[threading.Thread | None] = [None]
    automation_action = QAction("Enable task automation (all projects)", menu)
    automation_action.setCheckable(True)
    automation_action.setChecked(load_settings().task_automation_enabled)
    notifications_action = QAction("Enable desktop notifications", menu)
    notifications_action.setCheckable(True)
    notifications_action.setChecked(load_settings().desktop_notifications_enabled)
    respond_action = QAction("Respond to message...", menu)
    synchronization_action = QAction("Synchronize devices...", menu)
    documentation_action = QAction("Open documentation...", menu)
    stop_alarm_action = QAction("Stop alarm", menu)
    stop_alarm_action.setIcon(QIcon.fromTheme("media-playback-stop"))
    stop_alarm_action.setVisible(False)
    exit_action = QAction("Exit", menu)
    menu.addAction(automation_action)
    menu.addAction(documentation_action)
    menu.addAction(notifications_action)
    menu.addAction(synchronization_action)
    menu.addAction(respond_action)
    menu.addAction(stop_alarm_action)
    menu.addSeparator()
    menu.addAction(exit_action)
    tray.setContextMenu(menu)

    def show_error(title: str, error: Exception) -> None:
        QMessageBox.critical(None, title, str(error))

    def refresh_alarm_action() -> None:
        refresh_alarm_action_state(
            stop_alarm_action,
            alarm_controller,
            stop_in_progress=alarm_thread[0] is not None,
        )

    def alarm_stopped(result: object) -> None:
        alarm_thread[0] = None
        refresh_alarm_action()
        if getattr(result, "status", "not_running") == "stopped":
            show_desktop_notification(
                DesktopNotification(
                    key="alarm:stopped",
                    title="AI Presence Monitor",
                    message="Local inactivity alarm stopped.",
                )
            )

    def alarm_stop_failed(message: str) -> None:
        alarm_thread[0] = None
        refresh_alarm_action()
        show_error("Unable to stop alarm", AlarmControlError(message))

    def stop_alarm() -> None:
        if alarm_thread[0] is not None:
            return
        stop_alarm_action.setEnabled(False)

        def stop() -> None:
            try:
                alarm_signals.completed.emit(alarm_controller.stop())
            except AlarmControlError as exc:
                alarm_signals.failed.emit(str(exc))

        worker = threading.Thread(
            target=stop,
            name="ai-presence-tray-stop-alarm",
            daemon=True,
        )
        alarm_thread[0] = worker
        worker.start()

    def show_desktop_notification(notice: DesktopNotification) -> None:
        if not notifications_action.isChecked():
            return
        icons = {
            "information": QSystemTrayIcon.MessageIcon.Information,
            "warning": QSystemTrayIcon.MessageIcon.Warning,
            "critical": QSystemTrayIcon.MessageIcon.Critical,
        }
        timeout = 6000 if notice.severity == "critical" else 4000
        tray.showMessage(notice.title, notice.message, icons[notice.severity], timeout)

    def toggle_notifications(enabled: bool) -> None:
        try:
            settings = replace(
                load_settings(),
                desktop_notifications_enabled=enabled,
            )
            control_store.save(settings)
            pending = desktop_observer.acknowledge_current()
            detail = ""
            if enabled and pending:
                noun = "question" if pending == 1 else "questions"
                detail = f" {pending} pending Discord {noun} currently exist."
            tray.showMessage(
                "AI Presence Monitor",
                (
                    "Desktop notifications enabled."
                    if enabled
                    else "Desktop notifications disabled."
                )
                + detail,
                QSystemTrayIcon.MessageIcon.Information,
                3500,
            )
        except (ControlError, OSError, ValueError, sqlite3.Error) as exc:
            notifications_action.blockSignals(True)
            notifications_action.setChecked(not enabled)
            notifications_action.blockSignals(False)
            show_error("Unable to update desktop notifications", exc)

    def toggle_automation(enabled: bool) -> None:
        try:
            settings = load_settings().with_control("task-automation", enabled)
            control_store.save(settings)
            show_desktop_notification(
                DesktopNotification(
                    key="control:task-automation",
                    title="AI Presence Monitor",
                    message=(
                        "Task automation enabled."
                        if enabled
                        else "Task automation disabled."
                    ),
                )
            )
        except (ControlError, OSError) as exc:
            automation_action.blockSignals(True)
            automation_action.setChecked(not enabled)
            automation_action.blockSignals(False)
            show_error("Unable to update controls", exc)

    def show_preferences() -> None:
        try:
            dialog = PreferencesDialog()
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return
            settings = dialog.result_settings()
            control_store.save(settings, dialog.profile_id())
            if dialog.profile_id() is None:
                automation_action.blockSignals(True)
                automation_action.setChecked(settings.task_automation_enabled)
                automation_action.blockSignals(False)
            check_scheduled_prompt()
        except (ControlError, OSError) as exc:
            show_error("Unable to save preferences", exc)

    def respond() -> None:
        try:
            dialog = MessageDialog()
            dialog.exec()
        except (AgentChatError, ControlError, OSError, sqlite3.Error) as exc:
            show_error("Agent chat unavailable", exc)

    def synchronize_devices() -> None:
        try:
            dialog = SynchronizationDialog()
            dialog.exec()
        except (SyncConfigurationError, OSError, sqlite3.Error) as exc:
            show_error("Synchronization unavailable", exc)

    def show_documentation() -> None:
        try:
            dialog = DocumentationDialog()
            dialog.exec()
        except DocumentationError as exc:
            show_error("Documentation unavailable", exc)

    def activated(reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            show_preferences()

    last_schedule_notice: dict[str, str | None] = {}

    def check_scheduled_prompt() -> None:
        try:
            profile_ids = control_store.list_profile_ids()
        except (ControlError, OSError) as exc:
            notice_key = f"profiles:{type(exc).__name__}:{exc}"
            if last_schedule_notice.get("profiles") != notice_key:
                last_schedule_notice["profiles"] = notice_key
                show_desktop_notification(
                    DesktopNotification(
                        key=notice_key,
                        title="Scheduled prompt unavailable",
                        message=str(exc),
                        severity="critical",
                    )
                )
            return
        last_schedule_notice["profiles"] = None
        for profile_id in (None, *profile_ids):
            notice_profile = profile_id or "global"
            result_state: str
            result_rule_id: str | None
            try:
                legacy_result = process_due_scheduled_prompt(
                    store=control_store,
                    profile_id=profile_id,
                    presence_store=presence_store,
                )
                result_state = legacy_result.state
                result_rule_id = "legacy"
            except (ControlError, OSError) as exc:
                notice_key = f"error:{type(exc).__name__}:{exc}"
                if last_schedule_notice.get(notice_profile) != notice_key:
                    last_schedule_notice[notice_profile] = notice_key
                    show_desktop_notification(
                        DesktopNotification(
                            key=notice_key,
                            title="Scheduled prompt unavailable",
                            message=f"{notice_profile}: {exc}",
                            severity="critical",
                        )
                    )
                continue
            if result_state in {
                "disabled",
                "automation_disabled",
                "waiting",
                "waiting_for_event",
                "waiting_for_usage",
                "waiting_for_confirmation",
            }:
                last_schedule_notice[notice_profile] = None
                continue
            notice_state = f"{result_rule_id}:{result_state}"
            if last_schedule_notice.get(notice_profile) == notice_state:
                continue
            last_schedule_notice[notice_profile] = notice_state
            if result_state == "failed_or_uncertain":
                show_desktop_notification(
                    DesktopNotification(
                        key=f"prompt:{notice_profile}:{notice_state}",
                        title="Scheduled prompt not confirmed",
                        message=(
                            f"{notice_profile} / {result_rule_id}: the attempt failed "
                            "or was uncertain and the rule was disabled."
                        ),
                        severity="warning",
                    )
                )
                continue
            show_desktop_notification(
                DesktopNotification(
                    key=f"prompt:{notice_profile}:{notice_state}",
                    title="Scheduled prompt dispatched",
                    message=(
                        f"{notice_profile} / {result_rule_id}: transport started. "
                        "Await later session evidence."
                    ),
                )
            )

    def check_desktop_events() -> None:
        if not notifications_action.isChecked():
            return
        try:
            notices = desktop_observer.poll()
        except (ControlError, OSError, ValueError, sqlite3.Error) as exc:
            notice_key = f"desktop-observer:{type(exc).__name__}:{exc}"
            if last_schedule_notice.get("desktop-observer") == notice_key:
                return
            last_schedule_notice["desktop-observer"] = notice_key
            show_desktop_notification(
                DesktopNotification(
                    key=notice_key,
                    title="Desktop notifications unavailable",
                    message=str(exc),
                    severity="critical",
                )
            )
            return
        last_schedule_notice["desktop-observer"] = None
        visible = notices[:5]
        for notice in visible:
            show_desktop_notification(notice)
        hidden = len(notices) - len(visible)
        if hidden > 0:
            show_desktop_notification(
                DesktopNotification(
                    key="desktop:summary",
                    title="Additional AI Presence events",
                    message=f"{hidden} more events were recorded in this update.",
                )
            )

    def check_cycle() -> None:
        check_scheduled_prompt()
        check_desktop_events()
        refresh_alarm_action()

    alarm_signals.completed.connect(alarm_stopped)
    alarm_signals.failed.connect(alarm_stop_failed)
    automation_action.toggled.connect(toggle_automation)
    documentation_action.triggered.connect(show_documentation)
    notifications_action.toggled.connect(toggle_notifications)
    synchronization_action.triggered.connect(synchronize_devices)
    respond_action.triggered.connect(respond)
    stop_alarm_action.triggered.connect(stop_alarm)
    exit_action.triggered.connect(app.quit)
    menu.aboutToShow.connect(refresh_alarm_action)
    tray.activated.connect(activated)
    schedule_timer = QTimer(app)
    schedule_timer.setInterval(1000)
    schedule_timer.timeout.connect(check_cycle)
    schedule_timer.start()
    tray.show()
    QTimer.singleShot(0, check_cycle)
    return app.exec()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AI Presence Monitor system tray.")
    parser.add_argument("--env-file")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--check-chat", action="store_true")
    parser.add_argument("--check-preferences", action="store_true")
    parser.add_argument("--check-documentation", action="store_true")
    parser.add_argument("--check-sync", action="store_true")
    parser.add_argument("--screenshot", type=Path)
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    try:
        result = run_tray(
            load_config(args.env_file),
            check_only=args.check,
            chat_check_only=args.check_chat,
            preferences_check_only=args.check_preferences,
            documentation_check_only=args.check_documentation,
            sync_check_only=args.check_sync,
            screenshot_path=args.screenshot,
        )
    except (
        ControlError,
        TrayUnavailableError,
        UnsupportedPlatformError,
        ValueError,
    ) as exc:
        print(str(exc), file=sys.stderr)
        result = 2
    raise SystemExit(result)


if __name__ == "__main__":
    main()
