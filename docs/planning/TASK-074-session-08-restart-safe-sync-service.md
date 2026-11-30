# Task 074 - Session 08: Restart-Safe Sync Application Service

## TL;DR

Track whether each encrypted inbox record has been projected into local chat.
Coordinate push, pull, merge and projection evidence so a crash after relay
acknowledgement cannot leave a message permanently absent from the chat UI.

## Flow

1. Read and merge the bounded unmerged inbox backlog from earlier interrupted
   runs before a network operation can fail.
2. Push pending outbound envelopes through the at-least-once engine.
3. Pull, verify and durably store inbound encrypted envelopes.
4. Read and merge the bounded backlog again for newly imported records.
5. Mark projection evidence only after each chat transaction succeeds.
6. On retry, an existing chat projection is accepted and only the local
   projection marker is repaired.

## Scope

- Migrate the dedicated sync journal from schema 1 to schema 2 by adding
  nullable `merged_at_ms` evidence.
- Add bounded `list_unmerged` and idempotent `mark_merged` operations.
- Add an application coordinator with explicit result counts.
- Prove restart recovery around merge and projection-marker failures.

## Boundaries

- No background service, timer, HTTP endpoint or runtime configuration is
  enabled in this session.
- A merge into chat is not permission to send input to an AI session.
- The operational presence database uses its existing schema-5 merge boundary;
  the sync journal remains a separate database.

## Validation

```bash
PYTHONPATH=src:tests python -m unittest tests.test_sync_service -v
```

Then run journal, engine, merge and complete project gates.

## Rollback

Do not downgrade a schema-2 sync journal destructively. Disable the application
service and restore forward-compatible code; queued and imported envelopes must
remain preserved.

## Completion checklist

- [x] Sync journal schema 1 migrates additively to schema 2.
- [x] Unmerged backlog survives restart after relay acknowledgement.
- [x] Merge succeeds before local projection evidence is marked.
- [x] Retry repairs uncertain projection evidence without duplicate chat rows.
- [x] Existing journal, engine, merge and chat tests remain green.
- [x] Complete quality gate passes.
- [x] Session ends with a separate commit on the COM branch.

## Evidence

- Eight focused journal/service tests pass, including schema migration, restart
  recovery, uncertain marker repair and relay-failure recovery.
- The combined synchronization and chat suite passes 53 tests.
- The complete quality gate passes 462 tests with 87% coverage, Ruff, mypy
  over 64 source files, shell syntax, sdist/wheel build and diff checks.
- All databases, identities, peers and relay data used by tests are temporary;
  the installed runtime and operational databases remain unchanged.
