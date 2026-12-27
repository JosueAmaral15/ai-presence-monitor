# Task 083 - Auditable Prompt Rules and Manual GUI Synchronization

## Problem statement

The Prompt Rules UI can show `waiting_for_usage` after a repeated dispatch was
already confirmed. Without the previous confirmed timestamp and send count,
that valid repeat state looks like the original threshold never fired.

The synchronization runtime is available only through an explicitly authorized
CLI cycle. The tray does not expose current Codex session metadata or a manual
way for the human operator to start the same bounded cycle.

## Evidence and diagnosis

For the affected project on 2026-12-27, the prompt-rule audit contains three
`dispatch_started` records and all three are `confirmed` by later activity from
the exact target session. The screenshot captured the rule after the first
confirmation, while its next repeat was due and waiting for fresh usage
availability. This is a presentation defect, not a missed initial threshold.

The prompt observer also encountered `database or disk is full` twice. It was
restarted by systemd and later processed the rule, but storage exhaustion is an
independent reliability risk and must remain visible in the final report.

## Design

1. Extend the read-only Codex app-server adapter with a strict `thread/list`
   request. Sanitize each response to an exact ID, runtime status, active flags,
   working-directory label and update time. Never retain previews or turns.
2. Add a small Subject/Observer component. It polls only while the user-facing
   synchronization dialog is open and notifies subscribers when the sanitized
   snapshot changes or observation fails.
3. Add **Synchronize devices** to the tray. The dialog lists observed sessions,
   explains that the sync cycle is device-wide, and offers a manual bounded
   cycle equivalent to `sync-once --authorize-once`.
4. Accept the identity and relay-profile passphrases only through password-mode
   GUI fields. Clear them before network work starts and never persist or log
   them. A user click authorizes exactly one cycle.
5. Keep synchronization disabled in the background. Session observation is
   read-only and does not authorize input, pairing, upload or synchronization.
6. Improve the Prompt Rule status to show the latest confirmed dispatch time
   and occurrence count while a repeat waits for usage or session availability.

## Validation plan

- Unit-test the app-server request allowlist, strict parameters and response
  sanitization.
- Unit-test observer change/error notifications without a real Codex process.
- Unit-test one-cycle authorization, bounded limits and sanitized result counts.
- Exercise the Qt preferences and synchronization dialogs offscreen.
- Run focused tests, then the repository quality gate if disk capacity permits.
- Inspect the diff for secrets, raw Codex content and accidental background
  synchronization.

## Operational boundaries

- No `.env`, passphrase, relay token, private key, transcript preview or raw
  app-server payload may appear in output, logs, screenshots or commits.
- No destructive cleanup, rollback, pairing, upload or real synchronization is
  part of this task.
- A real synchronization E2E remains a separate, explicitly authorized action.
- The current local database and installed runtime are not replaced by source
  tests.

## Completion evidence

On 2026-12-27, the combined observer found 48 local sessions and identified
exactly two as active through recent exact-session hooks. The Qt synchronization
dialog passed its maximized offscreen smoke check. Session refresh and the sync
cycle run on separate worker threads and return to Qt through signals.

The complete 571-test suite passed with 87% aggregate coverage. Ruff, mypy,
shell syntax, strict MkDocs, sdist, wheel and whitespace checks also passed.
No real relay cycle, runtime upgrade, pairing operation or publication was
performed.
