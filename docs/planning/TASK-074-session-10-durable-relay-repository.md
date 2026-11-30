# Task 074 - Session 10: Durable Relay Repository

## TL;DR

Replace the in-memory relay repository with an optional durable SQLite adapter
without changing the relay service policy or introducing a network server.

## Flow

1. Store only recipient-specific encrypted envelope JSON and routing metadata.
2. Use an immediate write transaction for duplicate detection, active-recipient
   quota and insertion.
3. Preserve monotonic sequence pagination across process restart.
4. Acknowledge idempotently and purge expired ciphertext transactionally.
5. Parse every stored envelope and fail closed if columns disagree with signed
   envelope metadata.

## Scope

- Add a dedicated schema-versioned SQLite repository implementing the existing
  `RelayRepository` port.
- Enforce private path permissions and reject symlinks or unsupported schemas.
- Prove restart persistence, concurrent quota enforcement, acknowledgement,
  retention and tamper rejection.
- Keep the deterministic in-memory repository for unit tests.

## Boundaries

- No HTTP listener, TLS termination, device credential or deployment is added.
- The database contains ciphertext plus sender, recipient, record, size and
  timing metadata; it must never receive decrypted chat text.
- This is relay-side storage, not the local chat or sync journal database.
- No production path or service is configured by this session.

## Validation

```bash
PYTHONPATH=src:tests python -m unittest tests.test_sync_relay_sqlite -v
```

Then run relay/engine/service tests and the complete project quality gate.

## Rollback

Stop using the durable adapter and preserve its database for forward recovery.
Do not replace it with an older schema or copy it into the local chat database.
Expired or acknowledged rows may be purged only through the documented policy.

## Completion checklist

- [x] Relay ciphertext and metadata survive process restart.
- [x] Duplicate insertion is idempotent and conflict remains detectable.
- [x] Recipient quota is atomic across concurrent repository instances.
- [x] Acknowledgement, pagination and retention preserve service semantics.
- [x] Unsafe paths, unsupported schemas and tampered rows fail closed.
- [x] Complete quality gate passes.
- [x] Session ends with a separate commit on the COM branch.

## Evidence

- Six durable-repository tests pass, including two concurrent repository
  instances racing against a quota of one.
- The combined relay, engine and application-service suite passes 20 tests.
- The complete quality gate passes 476 tests with 87% coverage, Ruff, mypy
  over 66 source files, shell syntax, sdist/wheel build and diff checks.
- Tests use temporary private databases only; no listener, credential,
  production path or installed runtime was created or changed.
