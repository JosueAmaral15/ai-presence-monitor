from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable

from .availability import (
    DefaultAvailabilityProviderFactory,
    SessionTargetState,
)
from .codex_app_server import (
    CodexAppServerError,
    RateLimitSnapshot,
    read_codex_rate_limits,
)
from .codex_evidence import codex_limit_observation_from_snapshot
from .codex_input import CodexQueueClient
from .control import ControlStore
from .prompt_rule_observer import (
    PromptRuleObserverResult,
    due_usage_rule_targets,
    observe_prompt_rules_once,
)
from .prompt_rules import PromptRuleRunResult, process_prompt_rules
from .quota_recovery import (
    QuotaRecoveryObserverResult,
    enabled_quota_recovery_targets,
    observe_quota_recovery_once,
)
from .store import PresenceStore


@dataclass(frozen=True)
class AutomationObserverResult:
    prompt_rules: PromptRuleObserverResult
    quota_recovery: QuotaRecoveryObserverResult


def observe_automations_once(
    *,
    control_store: ControlStore,
    presence_store: PresenceStore,
    evidence_ttl_seconds: int,
    request_timeout: float = 10.0,
    codex_executable: str = "codex",
    now: float | None = None,
    reader: Callable[..., RateLimitSnapshot] = read_codex_rate_limits,
    client: CodexQueueClient | None = None,
    observe_usage: bool = True,
    session_validator: Callable[[str], SessionTargetState] | None = None,
) -> AutomationObserverResult:
    checked_at = time.time() if now is None else now
    presence_store.confirm_pending_automation_dispatches()
    queue_client = client or CodexQueueClient(executable=codex_executable)
    validator = session_validator or DefaultAvailabilityProviderFactory(
        codex_executable=codex_executable,
        request_timeout=request_timeout,
    ).create("codex").validate_session
    preliminary_results = _process_prompt_rules_before_usage(
        control_store=control_store,
        presence_store=presence_store,
        checked_at=checked_at,
        client=queue_client,
        session_validator=validator,
    )
    prompt_targets = due_usage_rule_targets(
        control_store=control_store,
        presence_store=presence_store,
        now=checked_at,
    )
    quota_targets = enabled_quota_recovery_targets(
        control_store=control_store,
        presence_store=presence_store,
    )
    if not observe_usage or (not prompt_targets and not quota_targets):
        return AutomationObserverResult(
            PromptRuleObserverResult(
                (),
                None,
                tuple(result for _, _, result in preliminary_results),
            ),
            QuotaRecoveryObserverResult((), (), ()),
        )

    try:
        snapshot = reader(
            codex_executable=codex_executable,
            request_timeout=request_timeout,
        )
    except CodexAppServerError:
        return AutomationObserverResult(
            PromptRuleObserverResult(
                prompt_targets,
                "unknown",
                tuple(result for _, _, result in preliminary_results),
            ),
            QuotaRecoveryObserverResult(
                quota_targets,
                (("availability", "unknown"),),
                (),
            ),
        )
    observation = codex_limit_observation_from_snapshot(
        snapshot,
        ttl_seconds=evidence_ttl_seconds,
        observed_at=checked_at,
    )
    prompt_result = observe_prompt_rules_once(
        control_store=control_store,
        presence_store=presence_store,
        evidence_ttl_seconds=evidence_ttl_seconds,
        request_timeout=request_timeout,
        codex_executable=codex_executable,
        now=checked_at,
        collector=lambda **_: observation,
        client=queue_client,
        session_validator=validator,
    )
    target_profiles = {target.profile_id for target in prompt_targets}
    preliminary_visible = tuple(
        result
        for profile_id, requires_usage, result in preliminary_results
        if not requires_usage or profile_id not in target_profiles
    )
    prompt_result = PromptRuleObserverResult(
        prompt_result.targets,
        prompt_result.observation_state,
        preliminary_visible + prompt_result.rule_results,
    )
    quota_result = observe_quota_recovery_once(
        control_store=control_store,
        presence_store=presence_store,
        request_timeout=request_timeout,
        codex_executable=codex_executable,
        now=checked_at,
        reader=lambda **_: snapshot,
        client=queue_client,
        session_validator=validator,
    )
    return AutomationObserverResult(prompt_result, quota_result)


def _process_prompt_rules_before_usage(
    *,
    control_store: ControlStore,
    presence_store: PresenceStore,
    checked_at: float,
    client: CodexQueueClient,
    session_validator: Callable[[str], SessionTargetState],
) -> tuple[tuple[str, bool, PromptRuleRunResult], ...]:
    results: list[tuple[str, bool, PromptRuleRunResult]] = []
    for profile_id in control_store.list_profile_ids():
        settings = control_store.load(profile_id)
        if not control_store.automation_allowed(profile_id):
            continue
        for requires_usage in (False, True):
            if not any(
                rule.enabled and rule.require_usage_available is requires_usage
                for rule in settings.prompt_rules
            ):
                continue
            result = process_prompt_rules(
                store=control_store,
                profile_id=profile_id,
                presence_store=presence_store,
                now=checked_at,
                client=client,
                usage_gated_only=requires_usage,
                session_validator=session_validator,
            )
            results.append((profile_id, requires_usage, result))
    return tuple(results)
