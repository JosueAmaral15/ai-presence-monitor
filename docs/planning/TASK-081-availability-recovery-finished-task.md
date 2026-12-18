# Task 081 - Pause Availability Recovery After Task Completion

## Problem

Availability Recovery can preserve an exhausted-to-available transition after
the tracked worker has received `finish`. When provider capacity later returns,
the observer can send the configured continuation even though the user
explicitly ended the task and requested no further work.

The previous design intentionally allowed automation timers to continue after
`finish`. That behavior remains valid for independently configured Prompt
Rules, but it is unsafe for Availability Recovery because its message means
that an accepted task should resume.

## Required Invariant

Availability Recovery may observe capacity and dispatch only when the exact
project worker is active **and** has a non-empty accepted task label. A
completed or unlabeled worker must never consume a previous recovery transition.

## Action Plan

1. Add a persisted `paused_idle` recovery state for enabled rules whose worker
   has no active accepted task.
2. On `finish`, clear the pending exhaustion, attempt and dispatch timestamps
   while preserving the user's checkbox, provider, session and message.
3. Rearm the rule when a later `start` or `start-task` creates a new active task.
4. Exclude idle or unlabeled workers before account-capacity polling.
5. Recheck worker eligibility inside snapshot processing and immediately before
   transport so stale target lists fail closed.
6. Keep Prompt Rule semantics unchanged.
7. Add deterministic tests for finish-before-recovery, late post-finish hooks,
   new-task rearming, polling suppression and existing one-shot behavior.
8. Update operator, AI-worker and security documentation, then run the complete
   quality and packaging gates.

## Acceptance Criteria

- [x] `finish` changes enabled Availability Recovery to `paused_idle` and clears
      its pending recovery cycle.
- [x] Capacity returning after `finish` emits no prompt and performs no provider
      account read when no other usage observer needs it.
- [x] A late hook cannot reactivate recovery without a task label.
- [x] A later explicitly started task rearms recovery without dispatching on
      initial availability.
- [x] A new unavailable-to-available transition can dispatch once for the new
      task.
- [x] Prompt Rules retain their documented independent behavior.
- [x] Full tests, coverage, Ruff, mypy, strict docs and package builds pass.

## Validation Evidence

Validated on 2026-12-17:

- 561 tests passed, including deterministic finish, late-hook, rearm and
  pre-dispatch race coverage;
- global coverage was 87%;
- Ruff, mypy, shell syntax, strict MkDocs, sdist, wheel and `git diff --check`
  passed;
- the isolated dirty-source `0.15.5-1` standalone Debian candidate passed
  checksum, metadata, layout, command and schema smoke verification;
- the Qt preferences dialog rendered successfully with the Availability
  Recovery status integration present.

The source candidate was subsequently installed on 2026-12-18 through one
explicitly authorized transaction. The dry-run returned `would_upgrade`; the
real transaction completed from `0.15.4` to `0.15.5` and preserved a verified
rollback wheel, database snapshot and manifest in the managed backup root.
Postflight confirmed schema 5 integrity, five Codex hooks, Codex queue, all
three managed services and the restarted tray on `0.15.5`.

## Rollback

Revert the task commit. The change does not alter the database schema or remove
user configuration. Existing recovery rules remain compatible because
`paused_idle` is stored in the control JSON state vocabulary only.
