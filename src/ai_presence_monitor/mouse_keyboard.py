from __future__ import annotations

import os
import re
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from typing import Any

from .gui_answer import GuiDispatchError, X11GuiAnswerDispatcher

_INPUT_LOCK = threading.Lock()


@dataclass(frozen=True)
class MouseKeyboardSettings:
    enabled: bool = False
    window_title: str = ""
    window_id: str = ""
    x_percent: int = 50
    y_percent: int = 90
    delay_minutes: int = 1
    click: str = "left"
    type_text: bool = True
    text: str = "continue"
    press_enter: bool = True
    trigger: str = "after_delay"
    repeat_enabled: bool = False
    repeat_interval_minutes: int = 1
    max_sends: int = 3
    session_id: str = ""

    def validate(self) -> None:
        for switch in (self.enabled, self.type_text, self.press_enter, self.repeat_enabled):
            if type(switch) is not bool:
                raise ValueError("Mouse and keyboard switches must be boolean.")
        for number, maximum in (
            (self.x_percent, 100), (self.y_percent, 100),
            (self.delay_minutes, 10_080),
        ):
            if type(number) is not int or not 0 <= number <= maximum:
                raise ValueError("Invalid mouse position or delay.")
        for number, maximum in ((self.repeat_interval_minutes, 10_080), (self.max_sends, 100)):
            if type(number) is not int or not 1 <= number <= maximum:
                raise ValueError("Invalid repeat interval or maximum sends.")
        if self.trigger not in (
            "after_delay", "last_activity", "yellow_inactivity",
            "orange_inactivity", "red_inactivity",
        ):
            raise ValueError("Invalid mouse and keyboard trigger.")
        for value, maximum in (
            (self.window_title, 512), (self.window_id, 32), (self.text, 4000),
            (self.session_id, 128),
        ):
            if not isinstance(value, str) or len(value) > maximum or "\x00" in value:
                raise ValueError("Invalid mouse and keyboard text field.")
        if self.window_id and not re.fullmatch(r"[0-9]+", self.window_id):
            raise ValueError("Window ID must be a decimal X11 window ID.")
        if self.click not in ("none", "left", "right", "double_left"):
            raise ValueError("Invalid click action.")
        if self.enabled:
            if self.repeat_enabled and not self.session_id.strip():
                raise ValueError("Select an exact session for repeat confirmation.")
            if not self.window_title.strip():
                raise ValueError("Set a specific target window title pattern.")
            try:
                re.compile(self.window_title)
            except re.error as exc:
                raise ValueError("Invalid window title pattern.") from exc
            if self.type_text and not self.text.strip():
                raise ValueError("Enter a message or disable Type message.")

    @classmethod
    def from_values(cls, value: Any, default: MouseKeyboardSettings) -> MouseKeyboardSettings:
        if value is None:
            return default
        if not isinstance(value, dict) or set(value) - set(asdict(default)):
            raise ValueError("Invalid mouse and keyboard preferences.")
        result = cls(**(asdict(default) | value))
        result.validate()
        return result


@dataclass(frozen=True)
class MouseRuleObservation:
    eligible: bool
    event_at: float | None = None
    session_activity_at: float | None = None


@dataclass
class MouseRuleClock:
    settings: MouseKeyboardSettings
    armed_at: float
    sends: int = 0
    last_dispatch_at: float | None = None
    confirmed_at: float | None = None

    def due_at(self, observation: MouseRuleObservation) -> float | None:
        if not observation.eligible:
            return None
        if self.last_dispatch_at is not None:
            activity = observation.session_activity_at
            if self.confirmed_at is None and activity is not None and activity > self.last_dispatch_at:
                self.confirmed_at = activity
            if self.confirmed_at is None:
                return None
            return self.confirmed_at + self.settings.repeat_interval_minutes * 60
        if self.settings.trigger == "after_delay":
            return self.armed_at + self.settings.delay_minutes * 60
        if observation.event_at is None:
            return None
        return max(self.armed_at, observation.event_at) + self.settings.delay_minutes * 60

    def dispatched(self, now: float) -> None:
        self.sends += 1
        self.last_dispatch_at = now
        self.confirmed_at = None

    @property
    def limit(self) -> int:
        return self.settings.max_sends if self.settings.repeat_enabled else 1


def run_mouse_keyboard(
    settings: MouseKeyboardSettings,
    *,
    authorized: bool,
    gui_allowed: bool,
    cancel: threading.Event,
    observer: Callable[[], MouseRuleObservation] | None = None,
    progress: Callable[[str], None] | None = None,
) -> str:
    settings.validate()
    if not authorized or not gui_allowed or not settings.enabled:
        raise GuiDispatchError("Enable this action and GUI input, then confirm Run once.")
    if sys.platform != "linux" or os.environ.get("XDG_SESSION_TYPE") == "wayland":
        raise GuiDispatchError("Mouse and keyboard actions currently require Linux X11.")
    if not os.environ.get("DISPLAY"):
        raise GuiDispatchError("No X11 display is available.")
    scheduled = settings.trigger != "after_delay" or settings.repeat_enabled
    if scheduled and observer is None:
        raise GuiDispatchError("Select a project with an active accepted task for this schedule.")
    if cancel.is_set():
        return "Cancelled before input."
    if not _INPUT_LOCK.acquire(blocking=False):
        raise GuiDispatchError("Another mouse and keyboard action is pending in this tray.")
    try:
        dispatcher = X11GuiAnswerDispatcher(
            x_ratio=settings.x_percent / 100, y_ratio=settings.y_percent / 100,
        )
        target = dispatcher.capture_target(
            title_pattern=settings.window_title, window_id=settings.window_id or None,
        )
        if scheduled:
            assert observer is not None
            clock = MouseRuleClock(settings, time.time())
            while not cancel.is_set():
                observation = observer()
                if not observation.eligible:
                    return f"Stopped: task or permission inactive. Sends: {clock.sends}/{clock.limit}."
                due = clock.due_at(observation)
                now = time.time()
                if due is None or now < due:
                    if progress is not None:
                        reason = (
                            "Waiting for confirmed session activity" if clock.sends
                            else "Waiting for activity event"
                        ) if due is None else f"Pending: {max(0, int(due - now))} seconds"
                        progress(f"{reason}. Sends: {clock.sends}/{clock.limit}.")
                    cancel.wait(0.5)
                    continue
                # Freeze the original window for the whole approved schedule.
                dispatcher.dispatch_actions(
                    target=target, text=settings.text if settings.type_text else "",
                    click=settings.click, press_enter=settings.press_enter,
                    cancel=cancel, verify_foreground=True,
                )
                clock.dispatched(time.time())
                if clock.sends >= clock.limit:
                    return f"Schedule finished: {clock.sends}/{clock.limit} sends. Receipt unconfirmed."
            return f"Cancelled. Sends: {clock.sends}/{clock.limit}; emitted input cannot be undone."
        if cancel.wait(settings.delay_minutes * 60):
            return "Cancelled before input."
        dispatcher.dispatch_actions(
            target=target,
            text=settings.text if settings.type_text else "",
            click=settings.click,
            press_enter=settings.press_enter,
            cancel=cancel,
            verify_foreground=True,
        )
        return "Input emitted; agent receipt is not confirmed."
    finally:
        _INPUT_LOCK.release()
