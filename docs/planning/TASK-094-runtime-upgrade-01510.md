# Task 094 - Authorized Runtime Upgrade 0.15.10

## Session Plan

1. Check current source, installed runtime, disk capacity and service health.
2. Prepare version 0.15.10 from validated Task 093 and run the quality gate.
3. Commit a clean candidate, build and verify its Linux release bundle.
4. Verify the retained installed 0.15.9 wheel against its transaction manifest.
5. Run upgrade dry-run, then one authorized transaction if preflight passes.
6. Restart and validate the tray, services, hooks and preserved task label.
7. Validate installed agent tools using isolated settings; document external
   integration failures separately. Commit and push validated work to develop.

## Authorization and Boundaries

The user authorized continuation in direct response to the request for one
transactional 0.15.10 upgrade with service and tray restart. No real transaction
has been attempted, so that authorization has not been consumed. Recheck state
before execution; do not automatically retry an uncertain transaction.

Preserve live data, settings, backups and existing improvements. No cleanup,
manual database restoration, physical input or new real dispatch E2E is included.
Keep the failed Discord reply observer stopped until its access issue is
diagnosed. Do not promote main while required integration gates remain unresolved.

## Preflight Evidence - 2026-12-30

- Source: clean develop at `2e0f241`, including completed Task 093.
- Installed runtime: 0.15.9; Task 093 is not installed.
- Strict doctor exits 2 solely for the failed Discord reply observer. Runtime,
  schema 5 integrity, private environment, controls, five hooks, Codex queue,
  monitor and prompt-rule observer checks pass.
- Tray: active/running, zero restarts.
- System and temporary storage share the root filesystem: 246 MiB available,
  100% reported usage. Earlier Task 092 records a disk-full service failure.

## Current Blocker and Next Step

Do not build release bundles or start the transaction at this capacity. The
upgrade needs room for a consistent database snapshot, retained wheels,
installation and concurrent live writes. Use at least 1 GiB free as this
session's conservative operational target, not a hard-coded product minimum.
Ask the user to free space or explicitly authorize scoped cleanup; do not delete
user files or historical upgrade backups without approval.

After capacity is restored, repeat preflight and continue at step 2. Version
metadata remains unchanged until release preparation. No service restart,
installation, migration, rollback or runtime mutation was performed this session.
The historical 614-test Task 093 result is not a new 0.15.10 release gate.

## Resumed Session - 2026-12-31

The user approved scoped cache cleanup. Cleared pip, Yarn, Poetry download
caches/artifacts, thumbnails and pre-commit caches; preserved Poetry virtual
environments, application data and upgrade backups. The rejected `rm -rf`
attempt made no changes; package-manager cleanup and bounded `rm -r` succeeded.
Free space rose to 905 MiB. The earlier 1 GiB target is relaxed for this bounded
operation after measuring the 55 MiB database directory, 2.6 MiB installed
package and 1.6 MiB prior bundle. Recheck before installation; do not proceed if
space falls below 500 MiB. No extra dependency downloads are planned.

Installed 0.15.9 and schema 5 remain healthy. Monitor and prompt observer are
active; strict doctor still exits 2 solely for the existing Discord observer.
Proceed with fresh quality checks and a clean 0.15.10 candidate.

### Verification Repair

The first quality gate passed 614 tests with 87% coverage. Bundle installation
verification then correctly stopped promotion: its offline project-isolation
smoke expected exit 0 from `finish`, but Task 093 deliberately returns exit 2
when no Discord transport is configured. Updated the verifier to require exit
2, the specific delivery warning and both workers idle with cleared task labels.
Regression coverage rejects unrelated failures and incomplete local stops.
Re-run the complete gate and build a new clean candidate; do not install the
first bundle or weaken production notification behavior.
