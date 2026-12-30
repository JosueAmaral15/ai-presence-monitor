# Task 091 - Global Automation Gate

## Plan

1. Trace global defaults, persisted profiles and every automation entry point.
2. Add a shared effective gate: global enabled AND profile enabled. Keep saved
   profile settings separate from effective permissions to avoid losing choices.
3. Apply the gate to prompt timers, availability recovery, CLI continue and
   physical-input schedules; cancel pending GUI input when the gate is revoked.
4. Clarify the tray label and document that monitoring, manual chat and
   notifications remain independent. Pausing does not erase checkboxes or timers.
5. Add regression tests and run the quality gate; commit validated changes.

## Diagnosis

ControlStore.load(profile) deliberately restores complete saved profile values.
The tray action only writes the global default, while schedulers inspect the
profile value. Thus disabling the default does not revoke existing profiles.
The standalone GUI delay also snapshots its permission when started.

## Boundaries

No real input, production preference changes or runtime upgrade during tests.
Already emitted input cannot be recalled. Global re-enable must not enable a
profile that the user disabled; saved per-project settings remain intact.

## Implementation and verification

- Shared `ControlStore.automation_allowed` combines global and profile flags
  without modifying saved settings. Runtime checks use it; editors retain raw
  profile values. CLI status includes the effective boolean.
- Prompt and capacity observers avoid dispatch while paused; dispatch paths
  recheck after session validation. Legacy timers share the same gate.
- CLI continue checks the global pause even with one-shot authorization and
  rechecks permission after delays for both native and GUI transport.
- The physical-input panel checks live permission on its timer and requests
  cancellation when revoked; event/repeat observers also enforce the gate.
- Tray action renamed to all projects; Preferences shows effective pause state.
- Isolated GUI render `/tmp/ai-presence-091-global-pause.png` visually checked:
  status and scheduling fields remain readable without clipping.
- Focused CLI/continuation regressions: 17 passed. Full quality gate passed,
  including the final 606-test coverage run (87%), Ruff, mypy (85 files), strict
  MkDocs, shell syntax and package builds. The initial normal run had 605 tests;
  the last delayed-permission regression was added before the coverage run and
  also passed separately. Log: `/tmp/ai-presence-091-quality.log`.

Installed runtime remains 0.15.8; deployment is a separate authorized upgrade.
