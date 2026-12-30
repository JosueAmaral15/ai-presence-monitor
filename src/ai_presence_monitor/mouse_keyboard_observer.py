from __future__ import annotations

from dataclasses import dataclass

from .control import ControlStore
from .mouse_keyboard import MouseKeyboardSettings, MouseRuleObservation
from .prompt_rules import later_session_observation, prompt_rule_event_at
from .store import PresenceStore


@dataclass(frozen=True)
class MouseKeyboardObserver:
    presence: PresenceStore
    controls: ControlStore
    profile_id: str
    settings: MouseKeyboardSettings

    def __call__(self) -> MouseRuleObservation:
        worker = self.presence.get_worker(self.profile_id)
        controls = self.controls.load(self.profile_id)
        eligible = bool(
            worker and worker.status == "active" and worker.current_task
            and controls.gui_fallback_enabled and self.controls.automation_allowed(self.profile_id)
        )
        if not eligible:
            return MouseRuleObservation(False)
        activity = later_session_observation(
            self.presence, profile_id=self.profile_id,
            thread_id=self.settings.session_id or None, after=0,
        )
        if self.settings.repeat_enabled and activity is None:
            return MouseRuleObservation(False)
        return MouseRuleObservation(
            True,
            event_at=prompt_rule_event_at(
                self.presence, worker_id=self.profile_id, trigger=self.settings.trigger,
            ),
            session_activity_at=activity,
        )
