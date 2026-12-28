# Task 084 - Conditional Tray Alarm Stop

## Goal

Allow the human operator to stop the controlled local inactivity alarm directly
from the AI Presence Monitor tray. The **Stop alarm** action must exist in the
context menu only while the managed alarm process is actually alive.

## Design

1. Add a read-only `AlarmController.is_running()` query. It validates the saved
   PID with the existing process start token and command fingerprint and never
   treats an unrelated process as the alarm.
2. Create the tray action hidden by default. Refresh it immediately before the
   context menu opens and once per tray cycle so natural alarm completion also
   removes it.
3. Reuse `AlarmController.stop()` in a worker thread. Disable the action while
   stop is in progress so repeated clicks cannot start concurrent stop calls.
4. On success, refresh visibility and optionally report a short desktop status.
   On failure, restore the action according to the current managed-process state
   and display the existing error dialog.

## Validation

- Unit-test the read-only controller query for missing, live, stopped and stale
  state.
- Unit-test the tray visibility projection independently of Qt rendering.
- Run the alarm and tray focused tests.
- Run Ruff, mypy, the full unit suite and an offscreen tray smoke check.
- Inspect the diff for unrelated alarm policy changes. The 15-minute protocol
  threshold and the configured maximum playback duration remain unchanged.

## Boundaries

- This action stops only the process already owned by the alarm controller.
- It does not disable future red alerts, change protocol thresholds or clear
  alert history.
- No alarm is started as part of implementation or automated validation unless
  it uses the isolated test state and bounded test command.

## Completion evidence

On 2026-12-28, 574 tests passed with 87% aggregate coverage. Focused alarm and tray tests covered live,
missing, naturally completed, stopped, stale and invalid managed-process state,
plus enabled, disabled and hidden action projection. Ruff, mypy, strict MkDocs
sdist, wheel and whitespace checks passed. Qt's offscreen backend correctly
reported that it does not provide a native system tray, so the panel-menu
rendering remains a desktop-session smoke check rather than a headless
assertion. No user alarm was started or stopped during validation.
