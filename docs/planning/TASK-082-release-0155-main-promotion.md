# Task 082 - Private Linux 0.15.5 Main Promotion

## Goal

Promote the installed and validated Linux 0.15.5 history from `develop` to
`main` without weakening the product's authorization, verification or
publication boundaries.

## Candidate Scope

The candidate contains the additive schema-5 encrypted-sync foundation and
operations, desktop task workflow, packaged documentation, Agensi skill drafts
and the Availability Recovery completion fix. Hosted relay deployment,
automatic sync scheduling, mobile clients and physical two-device validation
remain disabled roadmap work and are not release claims.

## Action Plan

1. Align the standalone bundle documentation and dated changelog with 0.15.5.
2. Record a version-specific private-Linux exception for hosted Quality jobs
   that executed zero steps because of the GitHub account billing lock.
3. Commit the release record before building so every artifact identifies the
   exact candidate commit and a clean worktree.
4. Run the complete quality gate, supported Python matrix, clean bundle build
   and isolated verifier through `scripts/release-gate.sh`.
5. Validate the standalone Debian package with its verifier and `lintian`, then
   run the supported disposable distribution matrix when host capacity allows.
6. Confirm installed 0.15.5 runtime, schema integrity, controls, five Codex
   hooks, managed services, tray and the completed worker's `paused_idle` state.
7. Preserve the authenticated rollback wheel, database snapshot and completed
   upgrade manifest. Validate rollback read-only, but preserve the live 0.15.5
   database under the owner's explicit data-preservation decision rather than
   restoring the older snapshot solely for a rehearsal.
8. Fast-forward the exact candidate to `develop`, then `main`, push both and
   verify the remote refs. Do not create a tag, GitHub Release or public upload.
9. Record final evidence on a follow-up task commit and repeat the exact-commit
   documentation and quality checks before closing the release record.

## Stop Conditions

- Any source, matrix, packaging, checksum, lintian, container, schema, service,
  tray or fast-forward failure blocks promotion.
- Hosted CI remains failed external evidence; the exception cannot be described
  as a pass.
- No rollback, database restore, tag, release or external publication is
  inferred from this promotion request.
- A failed or uncertain state-changing operation is not retried automatically.

## Rollback

Before source promotion, discard only this task branch if its gates fail.
After promotion, use a new revert commit rather than rewriting shared history.
Runtime rollback uses the managed 0.15.4 wheel, snapshot and manifest only
after a dry-run and explicit one-operation authorization with database restore.

## Gate Evidence

- Commit `f417836` passed 561 direct tests, 561 coverage tests at 87%, Ruff,
  mypy across 80 source files, shell syntax, strict MkDocs, sdist/wheel build,
  `git diff --check` and the independent Python 3.10, 3.11 and 3.12 matrix.
- The clean 0.15.5 bundle identified commit `f417836`; its standalone Debian
  package passed the verifier and `lintian` with only the documented override.
- The standalone package passed install, schema-5 initialization and removal
  on Debian 12, Ubuntu 22.04 and Ubuntu 24.04. The Debian source package
  `0.15.5-2`, checksums and source-built package passed the same distribution
  matrix.
- The installed runtime reports 0.15.5, schema 5 current with integrity `ok`,
  strict doctor `ok`, five Codex hooks and Codex queue available. Monitor,
  reply observer, prompt-rule observer and the single tray process are active
  with zero restarts. The next-login tray entry now uses the canonical private
  environment path.
- The completed upgrade manifest retains authenticated 0.15.4 and 0.15.5
  wheels plus the pre-upgrade database snapshot. The non-mutating rollback
  preflight returned `would_rollback`. The owner rejected a destructive live
  rehearsal because its December 18 snapshot would discard newer records; no
  downgrade or database restoration was executed.
- Hosted Quality run `50278537179` remains a zero-step external failure caused
  by the GitHub account billing lock. The version-specific private exception
  records that missing evidence without calling it a pass.

## Promotion Result

On 2026-12-20, task branch `RELEASE-0.15.5-main-promotion`, `develop` and
`main` were pushed by fast-forward to `cd44f74`. A subsequent `ls-remote`
inspection confirmed that all three remote refs resolved to that exact commit.
No tag, GitHub Release, artifact publication, database restore or runtime
downgrade was performed. GitHub queued fresh Quality runs for the task branch,
`develop` and `main`; they remain external observations under the documented
billing-lock exception and are not counted as passing gates.

This closeout is documentation-only. It must pass strict documentation,
repository quality checks and fast-forward ancestry before it is propagated to
`develop` and `main` as the final release record.
