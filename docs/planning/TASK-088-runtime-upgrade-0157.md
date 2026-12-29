# Task 088 - Runtime Upgrade 0.15.7

## Authorized plan

1. Verify installed health, storage and the preserved 0.15.6 wheel.
2. Version Task 087 as 0.15.7 and align the tray extra with its sync imports.
3. Run quality checks; commit and build a clean candidate bundle; verify it.
4. Dry-run and execute one authorized transactional upgrade, preserving data.
5. Restart the tray; verify services, hooks, schema and the installed new tab
   with isolated configuration. Do not emit real mouse or keyboard input.
6. Record evidence, commit and push validated work to develop.

## Boundaries

No manual rollback, public publication or real physical-input E2E is authorized
by this upgrade. Keep existing fields and history. Main promotion still depends
on the separately documented real integration gates.

## Progress

Installed preflight passed on 0.15.6, schema 5, with all three services active.
The retained wheel matches the preceding transaction's recorded SHA-256
`97dea4e3c312a4d102257d3083eacecc92df1ec90cae190a4a80ce3dfb63a000`.
About 815 MiB was available before building; avoid unnecessary large installs.

## Completion evidence

- Clean candidate commit: `f6b4db5582c889fb323bf4ab01713b63066755dc`.
- 593 tests passed, including coverage run; aggregate coverage 87%. Ruff,
  mypy (84 files), strict MkDocs, shell syntax and package builds passed.
- Bundle `dist/release-0.15.7` verified, including isolated installation and
  Debian checks. Wheel contains the new tab and declares cryptography for tray.
- Dry-run returned `would_upgrade`; one real authorized transaction returned
  `completed`, 0.15.6 to 0.15.7. No manual rollback or input dispatch occurred.
- Manifest:
  `~/.local/state/ai-presence-monitor/backups/upgrade-0.15.6-to-0.15.7-20261229-122725-4b0cfd73/manifest.json`.
- Restarted `ai-presence-tray-session.service`; active/running, zero restarts.
- Installed strict doctor: 0.15.7, healthy current schema 5, three services
  active, five hooks installed and Codex queue available.
- Installed Preferences smoke test confirmed all four tabs with isolated data.
  Screenshot `/tmp/ai-presence-088-installed-tab.png` was visually inspected;
  the new controls were visible without clipping. No production preferences
  were saved or enabled by this test.
- Project task label remained intact and visible after upgrade.
- Logs: `/tmp/ai-presence-088-quality.log`, `/tmp/ai-presence-088-build.log`,
  `/tmp/ai-presence-088-verify.log`.

Runtime upgrade is complete. Main/public promotion remains gated by the real
integration tests documented in the preceding task plans.
