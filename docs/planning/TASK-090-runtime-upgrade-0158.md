# Task 090 - Runtime Upgrade 0.15.8

## Authorized plan

1. Verify installed 0.15.7 health, storage and retained recovery wheel hash.
2. Version the scheduling changes as 0.15.8; run the complete quality gate.
3. Commit the candidate, build its release bundle and verify installation.
4. Dry-run, then execute one authorized transactional runtime upgrade.
5. Restart the tray and validate services, hooks, schema, explicit task label
   and installed scheduling fields using isolated GUI data.
6. Record evidence, commit and push validated work to develop.

## Boundaries

Preserve live data, settings and existing improvements. Do not start a physical
input schedule, enable permissions, perform manual rollback or publish a release.
Main promotion remains subject to separately documented real integration gates.

## Preflight

Installed strict doctor passed on 0.15.7 with healthy schema 5, five hooks and
three active services. Approximately 853 MiB was free before packaging.
The preceding transaction retains the authentic installed-version wheel.

## Evidence

- Full quality gate passed: 601 tests in both normal and coverage runs, 87%
  aggregate coverage, Ruff, mypy (85 files), strict MkDocs, shell syntax and
  wheel/source builds. Log: `/tmp/ai-presence-090-quality.log`.
- Retained 0.15.7 wheel matches the previous manifest SHA-256:
  `c1c15d9e3b14202ce2ce10484787c5f215f86f3c0402211c9fe256ea52bcb838`.
- Candidate `b7bf7b3872333b73386ab979eaaff5122278d7df` produced the clean bundle
  `dist/release-0.15.8`. Verification including isolated installation passed.
  Log: `/tmp/ai-presence-090-verify.log`.

## Interrupted transaction and bounded recovery

The initial verification was interrupted by a full filesystem before any upgrade
was attempted. After space recovered to 725 MiB, verification and upgrade
dry-run both passed. One authorized transaction was executed, with manifest:

`~/.local/state/ai-presence-monitor/backups/upgrade-0.15.7-to-0.15.8-20261229-191455-c7e51cec/manifest.json`

The transaction reached service restart, where the Discord reply observer hit
systemd's start limit (three starts per five minutes). The built-in rollback
reinstalled 0.15.7 and restored the pre-upgrade database snapshot, then failed
at the same service restart. The manifest truthfully remains `rollback_failed`;
it was not rewritten to claim a successful upgrade. No manual database restore
or second transaction was performed.

After diagnosing the journal and unit limits, a single `reset-failed` for the
reply observer and a start of the reply/prompt observers restored service
availability. Installed strict doctor passes on 0.15.7 with healthy schema 5,
five hooks and all three services active. The tray remains active/running with
zero restarts. The explicit Task 090 label is preserved. Source improvements
and the verified 0.15.8 candidate remain intact.

## Authorized retry completion

The user explicitly authorized one new attempt after the diagnosed failure.
Preflight found 668 MiB free, healthy installed 0.15.7/schema 5, all services
active and zero reply-observer restarts. The candidate wheel still matched
SHA-256 `91a7645b11fe02c1c3fd2bcba0108ccc667b74e7040447e438308c12a68e8ee3`.
Dry-run returned `would_upgrade`; the new real transaction returned `completed`.

Successful manifest:
`~/.local/state/ai-presence-monitor/backups/upgrade-0.15.7-to-0.15.8-20261229-191920-677912a6/manifest.json`

- Installed runtime: 0.15.8, schema 5 with integrity OK.
- Strict doctor: all checks OK, three services active, five hooks installed.
- Installed `pip check`: no broken requirements.
- Restarted tray: active/running, zero restarts.
- Explicit task label survived the transaction unchanged.
- Installed-package isolated GUI smoke passed; screenshot
  `/tmp/ai-presence-090-installed-tab.png` was visually inspected. Trigger,
  delay, repeat interval, exact confirmation session and maximum sends are
  visible without clipping. Test imported site-packages, not checkout source.
- No physical input or production preference changes were performed.

## Remaining follow-up

Investigate phase-aware updater recovery: service restart failures
should not unnecessarily trigger database restoration. Keep the historical
failed manifest unchanged. Main/publication and real physical-input E2E remain
separate gates; successful runtime upgrade does not satisfy those gates.
