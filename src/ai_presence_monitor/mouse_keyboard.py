from __future__ import annotations

import os
import re
import sys
import threading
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

    def validate(self) -> None:
        for switch in (self.enabled, self.type_text, self.press_enter):
            if type(switch) is not bool:
                raise ValueError("Mouse and keyboard switches must be boolean.")
        for number, maximum in (
            (self.x_percent, 100), (self.y_percent, 100),
            (self.delay_minutes, 10_080),
        ):
            if type(number) is not int or not 0 <= number <= maximum:
                raise ValueError("Invalid mouse position or delay.")
        for value, maximum in (
            (self.window_title, 512), (self.window_id, 32), (self.text, 4000),
        ):
            if not isinstance(value, str) or len(value) > maximum or "\x00" in value:
                raise ValueError("Invalid mouse and keyboard text field.")
        if self.window_id and not re.fullmatch(r"[0-9]+", self.window_id):
            raise ValueError("Window ID must be a decimal X11 window ID.")
        if self.click not in ("none", "left", "right", "double_left"):
            raise ValueError("Invalid click action.")
        if self.enabled:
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


def run_mouse_keyboard(
    settings: MouseKeyboardSettings,
    *,
    authorized: bool,
    gui_allowed: bool,
    cancel: threading.Event,
) -> str:
    settings.validate()
    if not authorized or not gui_allowed or not settings.enabled:
        raise GuiDispatchError("Enable this action and GUI input, then confirm Run once.")
    if sys.platform != "linux" or os.environ.get("XDG_SESSION_TYPE") == "wayland":
        raise GuiDispatchError("Mouse and keyboard actions currently require Linux X11.")
    if not os.environ.get("DISPLAY"):
        raise GuiDispatchError("No X11 display is available.")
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
