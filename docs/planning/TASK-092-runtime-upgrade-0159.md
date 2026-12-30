# Task 092 - Runtime Upgrade 0.15.9

## Plan

1. Review storage, installed runtime, schema and managed services.
2. Version the validated global automation gate as 0.15.9, run quality checks,
   commit a clean candidate and verify its release bundle.
3. Validate the retained 0.15.8 wheel and run upgrade dry-run.
4. Execute one authorized transaction; restart the tray and validate installed
   permissions with isolated settings, without input or production changes.
5. Record service state, task preservation and evidence; commit and push develop.

## Preflight exception

Initial full-disk preflight prevented mutation. On retry, 760 MiB is available.
Installed 0.15.8 has healthy schema 5, five hooks, active monitor and active
prompt-rule observer. The Discord reply observer previously failed after HTTP
403 and reached its systemd restart limit. This is an external access failure,
not a package/schema failure. Preserve that stopped service state during the
upgrade; do not reset/restart it or change permissions to conceal the failure.
Strict doctor will remain nonzero until Discord access is independently fixed.
Core checks and the installed features must pass. No main/public promotion.

## Boundaries

Preserve saved controls and live data. No physical input, real prompt dispatch,
manual database restoration or automatic retry of an uncertain transaction.
The existing updater snapshots data and restores only previously active services.

## Evidence

- Quality gate: 606 tests in both normal and coverage runs, 87% coverage;
  Ruff, mypy (85 files), strict MkDocs, shell syntax and package builds passed.
  Log: `/tmp/ai-presence-092-quality.log`.
- Clean candidate: `89a0befd005d22d57792cda4c65df22e3a0a37aa`.
  Bundle `dist/release-0.15.9` passed isolated installation verification;
  logs `/tmp/ai-presence-092-build.log` and `/tmp/ai-presence-092-verify.log`.
- Retained 0.15.8 wheel SHA-256 matches the preceding transaction:
  `91a7645b11fe02c1c3fd2bcba0108ccc667b74e7040447e438308c12a68e8ee3`.
- Dry-run passed, then one authorized transaction returned `completed`:
  `~/.local/state/ai-presence-monitor/backups/upgrade-0.15.8-to-0.15.9-20261230-193806-04e62fb2/manifest.json`.
- Installed 0.15.9, schema 5 integrity OK, five hooks; pip check passed.
- Prompt observer was found failed after the transaction. Its journal showed
  an earlier disk-full failure at 11:59, not an upgrade-code failure. With disk
  space available, one reset-failed/start restored it. Monitor, prompt observer
  and restarted tray are active/running with zero restarts.
- Installed-package isolated settings verified global pause dominates a saved
  enabled project without erasing it, and re-enable restores eligibility.
  GUI smoke passed; `/tmp/ai-presence-092-installed-gate.png` inspected with
  readable global status and controls. No real input or production edits.
- Explicit task label survived upgrade. Existing Discord reply observer failure
  remains unchanged; strict doctor therefore still reports an error.

## Remaining issue

Investigate Discord channel/bot access for the observed HTTP 403 before a
separately controlled restart. Do not report all integrations healthy or promote
main on the basis of this runtime deployment. Disk remains low (258 MiB after
the transaction); further builds/upgrades require another capacity check.
