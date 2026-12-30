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

Pending packaging and execution.
