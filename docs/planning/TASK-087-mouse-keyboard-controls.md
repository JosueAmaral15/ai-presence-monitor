# Task 087 - Mouse and Keyboard Controls

## Plan

1. Reuse the bounded X11 dispatcher and private per-worker control store.
2. Add validated, disabled-by-default settings for window ID/title, relative
   position, delay, click type, optional text and optional Enter.
3. Add a separate Automation Controls tab with explicit one-shot confirmation,
   cancellable countdown, responsive execution and no automatic restart/retry.
4. Test settings isolation, legacy loading, bounds, cancellation and transport.
5. Render the dialog with isolated data; run quality checks and record evidence.
6. Commit validated work on its task branch and promote to develop. Do not
   perform real desktop input or replace the installed runtime during tests.

## Safety and behavior

- Linux X11 only for this first GUI workflow; no implicit Wayland/Windows fallback.
- Save persists preferences, not an armed job. Closing the dialog or changing
  project cancels the pending invocation. Cancellation cannot undo input already
  emitted, and there is no automatic retry after failure or uncertainty.
- Require the GUI-input permission and explicit human Run once confirmation.
- Freeze and revalidate the exact visible window across the delay. Recheck
  foreground before keyboard input. Restore clipboard and never invoke a shell.
- Do not update worker activity or claim agent receipt from physical input.
- Avoid secrets in the saved message; preferences live in private control.json.

## Status

Implemented and validated on `codex/mouse-keyboard-controls`.
Real mouse/keyboard E2E requires separate approval.

## Verification

The offscreen preferences dialog rendered at 796x796 with all four tabs and
the new controls visible without clipping. Evidence:
`/tmp/ai-presence-087-preferences.png`. The Qt interaction tests exercise load
without scheduling, declined confirmation, permission denial, a single
confirmed mocked invocation, cancellation and no retry on failure.

Backend tests cover private persistence and project isolation, legacy defaults,
input bounds, sanitized CLI status, denied authorization, cancelled waits,
Wayland rejection, click variants, optional text/Enter, focus loss, clipboard
restoration, command timeouts and concurrent dialog exclusion. Existing CLI
GUI-dispatch tests continue to pass.

Pending jobs are intentionally not persisted. A restart preserves fields only.
The process lock prevents concurrent actions within one tray; independent
applications and CLI input remain outside that lock. Do not run another input
automation at the same time.

No production input, native Codex dispatch, runtime upgrade or public release
was performed. The installed 0.15.6 tray does not yet contain this new tab.

Final gate: 593 tests passed (also under coverage), 87% aggregate coverage;
Ruff, mypy across 84 files, shell syntax, strict MkDocs, sdist/wheel builds and
whitespace checks passed. Logs: `/tmp/ai-presence-087-final-quality.log`.
The optional Qt interaction suite also passed with the installed environment's
PySide6 while importing the candidate source. No live configuration was edited.
