# Task 074 - Session 07: Chat Read-Model Merge

## TL;DR

Project each validated remote `SyncChatRecord` into the existing local agent
chat exactly once. Preserve source provenance in an additive mapping table,
never overwrite local messages, and keep operational delivery evidence local.

## Scope

1. Add a schema-5 mapping table from immutable sync record IDs to local chat
   conversation/message IDs and source provenance.
2. Reuse the local logical conversation identified by worker, agent and session.
3. Insert remote content as a local `sync` transport in `received` state.
4. Preserve origin device, source conversation/message/transport and source
   correlation in the mapping table.
5. Make repeated or concurrent merge attempts idempotent.
6. Validate schema-4-to-5 migration and fresh schema creation.

## Boundaries

- Remote records never update existing message content or local delivery state.
- Imported source correlation is provenance only; it does not become a native
  dispatch authorization or replay a message into an AI session.
- This phase does not automatically run the sync engine or expose GUI controls.

## Files

- additive changes in `src/ai_presence_monitor/store.py`
- `src/ai_presence_monitor/sync_merge.py`
- focused migration and merge tests

## Validation

```bash
PYTHONPATH=src:tests python -m unittest tests.test_sync_merge -v
```

Then run existing schema/chat/synchronization tests and the complete quality
gate.

## Rollback

Code rollback must not downgrade or delete a schema-5 user database. Disable
the new synchronization feature and keep the data until a forward-compatible
release is restored. Destructive schema downgrade is prohibited.

## Completion checklist

- [x] Fresh schema 5 and schema-4 migration pass integrity checks.
- [x] One remote record appears once in the expected local conversation.
- [x] Duplicate merge returns the same local message without mutation.
- [x] Source provenance remains queryable and local delivery state stays local.
- [x] Existing schema, chat and synchronization tests remain green.
- [x] Complete quality gate passes.
- [x] Session ends with a separate commit on the COM branch.

## Validation record

- Four merge tests and 69 migration/chat/synchronization tests passed.
- The complete gate passed 457 tests with 87% coverage.
- Ruff, mypy over 63 source files, shell syntax, sdist/wheel build and
  `git diff --check` passed.
- No operational database or installed runtime was migrated in this session;
  all migration evidence used temporary test databases.
