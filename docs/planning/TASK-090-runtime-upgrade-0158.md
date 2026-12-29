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

## Next step

Obtain confirmation for a new upgrade attempt after verifying service start
limits and available storage. Do not automatically retry the failed transaction.
Separately investigate phase-aware updater recovery: service restart failures
should not unnecessarily trigger database restoration. Keep the historical
failed manifest unchanged and record any new transaction independently.
