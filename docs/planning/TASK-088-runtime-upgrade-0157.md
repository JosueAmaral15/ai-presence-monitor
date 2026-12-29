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
