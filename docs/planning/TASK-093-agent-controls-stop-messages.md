# Task 093 - Agent Controls and Stop Messages

## Session plan

1. Add project-scoped agent configuration for Prompt Rules, Availability Recovery
   and Mouse and Keyboard using the existing validated configuration functions.
2. Derive identity from the current working project, never an arbitrary profile.
   Keep global/task/native/GUI permissions human-controlled; configuring a mouse
   action does not execute it. Native rules target an observed session of this
   same worker. Enabling requires an active accepted task.
3. Require a nonblank `-m/--message` for explicit finish and automation-disable
   commands. Attempt Discord reporting before local mutation; stop locally even
   if notification fails, returning a failure status without automatic retry.
4. Add CLI examples, agent instructions and regression coverage, then validate
   and commit. Do not upgrade the live runtime or emit test input.

## Scope

The technical Codex Stop hook is not a task-finish command and must not publish
one notification per assistant turn. This change covers deliberate worker
finish and feature-disable tools, not killing processes or quitting the tray.
Delivery failure cannot safely prevent cancellation. No guaranteed-delivery
claim is made: failure is explicit and may require a human follow-up.

## Implementation

- `agent-control FEATURE ACTION` accepts a bounded settings JSON file and
  optional rule ID, but no identity override. Validated fields exclude counters,
  internal states and parent permissions. Same-worker observed native sessions
  and an active labeled task are required for configuration/enable operations.
- Prompt changes use the existing GUI-compatible rearm logic. Availability is
  unified. Mouse configuration is saved only; execution remains human-confirmed.
  Saved mouse enablement is now checked by the GUI's live permission poll.
- Finish and explicit automation-disable commands require a meaningful reason.
  Global task-automation disable likewise requires a reason. Notification is
  attempted before state changes; local stop proceeds on delivery failure with
  exit 2 and no retry. Dry-run finish does not write presence.
- Agent instructions and `docs/AGENT-AUTOMATION-TOOLS.md` cover commands, fields,
  isolation, parent gates and delivery limitations. Technical Stop hooks remain
  silent and cannot substitute for explicit task completion.

## Verification

Focused suite: 46 tests passed, covering CLI parsing, current-project isolation,
dry-run preservation, field/type rejection, same-worker targeting, notification
ordering and failure-safe stopping. CLI help for agent-control and finish was
checked. Final full quality gate passed: 614 tests in both runs, 87% coverage,
Ruff, mypy (86 files), strict MkDocs, shell syntax and package builds. Log:
`/tmp/ai-presence-093-final-quality.log`. No live notification E2E, physical
input, production setting edits or runtime deployment was performed.
