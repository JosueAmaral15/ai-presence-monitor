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
- Bundle validation and authorized transaction are pending.
