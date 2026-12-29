# Task 089 - Mouse and Keyboard Scheduling

## Session plan

1. Extend persisted per-project preferences with trigger, repeat interval,
   maximum sends and exact confirmation session.
2. Reuse canonical protocol clocks for last activity and yellow/orange/red.
3. Implement a bounded schedule, explicitly confirmed by the human, that
   requires later exact-session activity before repetitions. Stop on cancellation,
   task completion, permission revocation or any uncertain transport result.
4. Expose these fields and live progress in the existing tab. Preserve the
   default one-shot behavior and old settings. Save does not start a schedule.
5. Test timing, rearming, limits, completion and GUI persistence using isolated
   stores/mocked input; run quality checks and commit to develop.

## Boundaries

The human authorizes a single bounded schedule when pressing Start schedule.
Closing the dialog or changing project cancels it; restarting never resumes
physical input automatically. Preferences persist, execution state does not.
No live input, runtime upgrade or public promotion in this implementation task.

## Status

Implemented and locally validated on `codex/mouse-keyboard-scheduling`.

## Evidence

- 601 tests passed, including the coverage run; aggregate coverage 87%.
- Focused mouse/keyboard suite: 25 tests, including clock rearming, exact-session
  repeats, limits, stopped tasks, revoked permissions, persistence and Qt state.
- Ruff, mypy across 85 files, shell syntax, strict MkDocs and sdist/wheel passed.
- The 796x796 offscreen screenshot `/tmp/ai-presence-089-schedule.png` was
  inspected: all scheduling fields were visible without clipping. A scrollable
  form accommodates smaller windows without hiding the cancel action.
- Quality log: `/tmp/ai-presence-089-quality.log`.
- No production input, live preference edits, runtime upgrade or public release
  was performed. The installed 0.15.7 does not contain these new scheduling fields.
