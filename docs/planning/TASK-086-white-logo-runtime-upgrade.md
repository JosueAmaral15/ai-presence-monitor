# Task 086 - White Logo and Runtime Upgrade 0.15.6

## Authorized scope

Replace the logo's green marks with white, preserving its dark background and
yellow accent. Upgrade the installed runtime with the validated desktop changes
from Tasks 083-085 and restart the tray so they become available to the user.

## Action plan

1. Inspect the current icon, installed version, services and available storage.
2. Edit the packaged and documentation icons and update the fallback icon.
3. Set version 0.15.6 and document the included desktop improvements.
4. Run the quality checks and build a clean, identifiable candidate package.
5. Verify the retained 0.15.5 recovery artifact and perform upgrade dry-run.
6. Execute one authorized transactional upgrade and restart the tray.
7. Validate schema, hooks, services, tray and installed image/code; commit and
   push the session evidence. Record any remaining publication gates separately.

## Data preservation

Keep the current database and user configuration. Retain the updater's required
recovery artifact and snapshot. Do not execute a manual database rollback.

## Status

The authorized runtime upgrade completed successfully on 2026-12-28.

The generated white-mark icon was inspected at its packaged 256x256 size and
copied identically to the application and documentation assets. Its dark
background and yellow accent remain. The fallback uses white with dark text.
The first test run caught stale Debian version metadata; this was corrected
before building or installing anything.

## Validation and installation evidence

- Candidate commit: `7419692023f18b02d7761aea489fbb7181e04418`.
- Clean bundle: `dist/release-0.15.6`; wheel, sdist and Debian package passed
  `scripts/verify_release.py`, including isolated installation checks.
- Full quality gate: 576 tests, 87% coverage; Ruff, mypy (82 source files),
  strict documentation, shell syntax and package builds passed.
- Python 3.10 passed 576 tests. The global Python 3.11 lacked cryptography;
  validation was moved to an isolated environment instead of modifying it.
  With cryptography 47.0.0, Python 3.11 passed all 576 tests. Python 3.12
  passed the complete quality gate above.
- The installed environment also lacked the sync extra. Installed the declared
  compatible cryptography 47.0.0 before restarting the new tray. `pip check`
  passed. This dependency preparation is separate from the no-network updater.
- Verified the retained 0.15.5 wheel against its original upgrade manifest.
- Dry-run returned `would_upgrade`; the single authorized transaction returned
  `completed`, from 0.15.5 to 0.15.6. No manual rollback was executed.
- Transaction manifest:
  `~/.local/state/ai-presence-monitor/backups/upgrade-0.15.5-to-0.15.6-20261228-183335-c3402fd4/manifest.json`.
- Installed wheel SHA-256:
  `97dea4e3c312a4d102257d3083eacecc92df1ec90cae190a4a80ce3dfb63a000`.
- Strict installed doctor passed: runtime 0.15.6, schema 5 integrity, three
  active services, five hooks, queue availability and tray autostart.
- Restarted the transient tray unit; active/running with zero restarts.
- Installed Chat, Preferences and Sync dialogs passed isolated offscreen Qt
  checks. Chat screenshot: `/tmp/ai-presence-086-chat.png`; this empty synthetic
  fixture checks construction, not real conversation delivery.
- Installed logo bytes match the source asset, SHA-256:
  `e1604cc52c4d8d2dae4bb9fd54cac6c750d9b973bf119d784e2184ecff426ea7`.
- Explicit project task label remained active and visible after upgrade.

## Remaining publication gates

The separately authorized real encrypted GUI synchronization E2E remains open.
Fresh tray-only installs also need dependency reconciliation: current tray
imports synchronization modules, while cryptography is declared under the sync
extra. This host now has that extra, but the package dependency boundary must
be corrected before wider publication. Do not treat this local upgrade as
completion of those publication gates or a main/public release promotion.

During final documentation writing, storage temporarily reached zero available
bytes. The task-owned temporary Python 3.11 environment was removed after tests.
The truncated tail of TASKS.md was restored exactly from the committed content;
no historical task entries were intentionally removed. Storage remained tight.
