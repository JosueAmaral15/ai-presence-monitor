# Task 079 - Desktop, Task Workflow and Runtime Alignment

## Goal

Make the desktop application identifiable and resizable, make task labels
explicit and verifiable for AI workers, and remove the current schema-5
checkout versus schema-4 installed-runtime split.

## Confirmed Problems

- The Preferences and Agent Chat windows are `QDialog` instances without an
  explicit maximize-button policy.
- The tray uses a theme icon or an in-memory fallback; no branded image asset
  is packaged or assigned as the application/window icon.
- Legacy `start` permits an omitted `--task`. The store then preserves the
  previous task label, so the Automation Controls profile can show stale work.
- The active monitor has a temporary `PYTHONPATH` override to schema-5 source,
  while the installed 0.15.2 CLI, Codex hooks, prompt observer and reply
  observer still import schema-4 code. The reply observer is failed because
  database schema 5 is newer than runtime schema 4.
- Source and installed runtime both claim version 0.15.2 despite incompatible
  schema expectations.

## Scope

1. Add one packaged application icon and use it for QApplication, tray,
   Preferences and Agent Chat windows, with the current generated icon only as
   a fallback.
2. Enable normal minimize, maximize and close controls on both desktop dialogs.
3. Add `start-task` with required `--task`, `set-task` for metadata-only label
   correction, and `task-status` for sanitized verification of project, worker,
   task, protocol, activity state and Automation Controls profile visibility.
4. Ensure `set-task` does not update presence clocks, clear alerts or claim AI
   activity. Preserve an audit event for the label change.
5. Update the AI-worker protocol so agents use `start-task`, verify with
   `task-status`, and use `set-task` when a label must be corrected.
6. Bump the candidate to 0.15.3 and build forward/rollback artifacts for the
   existing transactional upgrader.
7. Validate the installed runtime, hooks and all user services after one
   separately authorized real upgrade. Remove the temporary monitor-only
   source override only after all components report schema 5.

## Boundaries

- Do not read, print, copy or commit `.env` contents.
- Do not infer successful Codex receipt from `dispatch_started`.
- Do not alter another project's worker from `set-task`; project derivation and
  explicit worker ownership rules remain enforced.
- Do not convert a task-label correction into `touch`, heartbeat or start.
- Do not replace the installed runtime or restart real services without the
  transactional upgrade authorization required by the CLI.
- Do not promote to `main` until the GUI checks, complete quality gate and live
  runtime/service validation pass.

## Validation

1. Unit tests for required task input, project scoping, stale-label correction,
   clock preservation, status output and parser exposure.
2. Offscreen Qt checks for window maximize flags, non-null packaged icon and
   both Preferences and Agent Chat layouts.
3. Full tests, coverage, Ruff, mypy, shell syntax and package build.
4. Build and verify 0.15.3 forward artifact plus clean 0.15.2 rollback artifact.
5. After explicit authorization, run the transactional upgrade, remove the
   temporary override, restart monitor/prompt/reply services and validate CLI,
   hooks, tray and database schema from the same installed runtime.

## Rollback

Use the transactional upgrade manifest and the verified 0.15.2 rollback wheel.
Restore the temporary monitor-only `PYTHONPATH` override only if rollback leaves
schema 5 with a schema-4 installed runtime. Keep the database backup and do not
downgrade SQLite in place without the upgrader's explicit database-restore
option.

## Completion Checklist

- [x] Packaged icon is visible through application and dialog metadata.
- [x] Preferences and Agent Chat expose maximize controls.
- [x] `start-task`, `set-task` and `task-status` are implemented and tested.
- [x] AI-worker and human documentation is updated.
- [x] Version 0.15.3 artifacts and rollback are verified.
- [x] Installed CLI, hooks, services and tray use one schema-5 runtime.
- [x] Reply observer is active after alignment.
- [x] Complete source release gates pass and evidence is recorded.
- [x] Operational release gates pass after the authorized runtime upgrade.

## Source Validation Evidence

Validated on 2026-12-13 from task branch
`COM-6d4e07fd-ec91-4e70-80ef-b92d5511b166`:

- `python3 scripts/quality_check.py` passed with 548 tests, the configured
  coverage threshold, Ruff, mypy, shell syntax, package build and
  `git diff --check`.
- The built wheel contained
  `ai_presence_monitor/assets/ai-presence-monitor.png`.
- Focused Qt offscreen checks opened Preferences and Agent Chat maximized,
  found non-null application and window icons, and captured stable layouts.
- `task-status` found the current project worker with task
  `TASK-079 desktop task workflow and runtime alignment` and reported its
  Automation Controls profile as visible.

This evidence validates the source candidate only. It does not prove that the
currently installed schema-4 runtime, Codex hooks or user services have been
upgraded.

## Artifact Evidence

- Clean Linux bundle 0.15.3 verified from commit
  `aaa605bd174e965aa43e943ffe67098b06a060f1`; its manifest reports
  `source_dirty=false`, and its wheel contains schema 5 and the packaged icon.
- Forward wheel SHA-256:
  `223fa62a7b776e2e1786cfc14a23f2d5ac78880fdff6ec7f0732fef2e923acef`.
- Rollback wheel built from `origin/main` commit `44353a6`, inspected as version
  0.15.2 with schema 4. SHA-256:
  `0bbd11f6b1332719d175d8e225eaba5946e4f6ef43dd950aee4cba53491d271a`.
- Candidate-side transactional dry-run completed without mutation and returned
  `would_upgrade` from 0.15.2 to 0.15.3.

At that stage, the real upgrade still required one explicit
`--authorize-once` execution.

## Operational Upgrade Evidence

On 2026-12-17, the explicitly authorized transaction upgraded the dedicated
runtime from 0.15.2/schema 4 to 0.15.3/schema 5. Its manifest reports
`status=completed`. The temporary runtime override was already absent after a
host restart. Strict doctor reported every check as `ok`; monitor, Prompt Rule
observer, Discord reply observer and tray remained active with zero restarts.
Codex hooks reference the installed runtime, and the packaged icon is present.

Postflight activity then exposed a remaining label defect: an ordinary Codex
hook replaced the explicit task with the project directory name. Version
0.15.4 preserves an existing explicit label for derived hook tasks while
retaining an explicit `CODEX_TASK` override. The correction therefore received
its own source gates and separately authorized transaction before closure.

The 0.15.4 source gate passed on 2026-12-17 with 550 tests, the configured
coverage threshold, Ruff, mypy, shell checks, package build and
`git diff --check`. Focused regression tests cover both preservation and the
intentional configured-task override. At that stage this was source evidence
only; the live runtime remained 0.15.3 pending separate authorization.

The separately authorized 0.15.3 to 0.15.4 transaction then completed with
manifest status `completed`. The installed runtime reports version 0.15.4 and
schema 5. Strict doctor reports all checks as `ok`; monitor, Prompt Rule
observer, Discord reply observer and tray are active with zero restarts.

For the final behavioral gate, `set-task` restored
`TASK-079 desktop task workflow and runtime alignment` without recording
activity. A separate real Codex tool cycle advanced `last_activity_at` while
the exact label remained unchanged and visible in Automation Controls. This
closes the stale-label regression with installed-runtime evidence rather than
unit-test evidence alone.
