from __future__ import annotations

from dataclasses import asdict, replace
from typing import Any

from .control import ControlError, ControlSettings, PromptRule
from .mouse_keyboard import MouseKeyboardSettings
from .prompt_rules import configure_prompt_rule, replace_prompt_rules
from .quota_recovery import configure_quota_recovery_rule, unified_availability_rule

FEATURES = ("prompt-rules", "availability-recovery", "mouse-keyboard")
PROMPT_FIELDS = frozenset({
    "thread_id", "trigger", "delay_minutes", "text", "require_usage_available",
    "repeat_enabled", "repeat_interval_minutes", "max_occurrences",
})
RECOVERY_FIELDS = frozenset({"thread_id", "text", "provider"})
MOUSE_FIELDS = frozenset(MouseKeyboardSettings.__dataclass_fields__) - {"enabled"}


def configure_agent_feature(
    settings: ControlSettings, *, feature: str, action: str,
    changes: dict[str, Any], rule_id: str | None, session_ids: set[str],
) -> ControlSettings:
    """Edit only feature preferences, never grant transport or global permission."""
    fields = {"prompt-rules": PROMPT_FIELDS, "availability-recovery": RECOVERY_FIELDS,
              "mouse-keyboard": MOUSE_FIELDS}
    if feature not in fields or action not in {"enable", "disable", "configure"}:
        raise ControlError("Unknown agent feature or action.")
    if changes.keys() - fields[feature]:
        raise ControlError("Unsupported configuration fields; state and permissions are read-only.")
    if action != "configure" and changes:
        raise ControlError("Settings are accepted only for configure.")
    if rule_id is not None and feature != "prompt-rules":
        raise ControlError("--rule-id is only valid for prompt-rules.")

    if feature == "prompt-rules":
        if not rule_id:
            raise ControlError("Prompt rules require --rule-id.")
        existing = next((r for r in settings.prompt_rules if r.rule_id == rule_id), None)
        if existing is None and action != "configure":
            raise ControlError("Configure this rule before enabling or disabling it.")
        base = existing or PromptRule(rule_id)
        values = {key: asdict(base)[key] for key in PROMPT_FIELDS}
        values.update(changes)
        enabled = base.enabled if action == "configure" else action == "enable"
        _validate_types(values, asdict(base))
        _validate_session(values["thread_id"], session_ids, enabled or "thread_id" in changes)
        updated = configure_prompt_rule(existing, enabled=enabled, rule_id=rule_id, **values)
        rules = [r for r in settings.prompt_rules if r.rule_id != rule_id]
        rules.append(updated)
        return replace_prompt_rules(settings, rules)
    if feature == "availability-recovery":
        existing_recovery = unified_availability_rule(settings)
        values = {"thread_id": None, "text": "continue", "provider": "codex"}
        if existing_recovery is not None:
            values.update({key: asdict(existing_recovery)[key] for key in RECOVERY_FIELDS})
        values.update(changes)
        enabled = bool(existing_recovery and existing_recovery.enabled) if action == "configure" else action == "enable"
        _validate_types(values, {"thread_id": None, "text": "", "provider": ""})
        _validate_session(values["thread_id"], session_ids, enabled or "thread_id" in changes)
        recovery = configure_quota_recovery_rule(existing_recovery, window="availability",
                                                  enabled=enabled, **values)
        return replace(settings, quota_recovery_rules=(recovery,))
    mouse_values = asdict(settings.mouse_keyboard)
    _validate_types(changes, mouse_values)
    mouse_values.update(changes)
    if action != "configure":
        mouse_values["enabled"] = action == "enable"
    mouse = MouseKeyboardSettings(**mouse_values)
    mouse.validate()
    if mouse.session_id:
        _validate_session(mouse.session_id, session_ids, mouse.enabled or "session_id" in changes)
    return replace(settings, mouse_keyboard=mouse)


def _validate_session(value: Any, sessions: set[str], required: bool) -> None:
    if required and (not isinstance(value, str) or value not in sessions):
        raise ControlError("Target must be an observed Codex session of the current project worker.")


def _validate_types(values: dict[str, Any], defaults: dict[str, Any]) -> None:
    for key, value in values.items():
        expected = defaults[key]
        if expected is None:
            valid = value is None or isinstance(value, str)
        else:
            valid = type(value) is type(expected)
        if not valid:
            raise ControlError(f"Invalid type for {key}.")
