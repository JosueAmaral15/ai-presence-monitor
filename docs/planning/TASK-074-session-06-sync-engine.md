# Task 074 - Session 06: At-Least-Once Sync Engine

## TL;DR

Coordinate the local encrypted journal and relay port so uploads are
idempotent, inbound records are durably imported before acknowledgement, and a
retry after an uncertain response cannot lose or duplicate a chat record.

## Flow

1. Read only pending envelopes whose recipient remains an active trusted peer.
2. Upload each envelope through a relay transport port.
3. Mark local upload evidence only after the relay returns a stable receipt.
4. Pull envelopes addressed to the local device.
5. Verify sender trust, signature, recipient and plaintext record invariants.
6. Persist the encrypted inbox row before acknowledging the relay.
7. If acknowledgement was uncertain, treat a duplicate local import as durable
   evidence and retry only the acknowledgement.

## Boundaries

- This session uses the in-memory relay reference in tests; it is not a hosted
  or cross-network E2E.
- Import returns immutable records to a future read-model merge coordinator.
  It does not write remote content into `presence.db` yet.
- Relay upload/acknowledgement remain transport evidence and do not prove that
  an AI agent processed a message.

## Files

- `src/ai_presence_monitor/sync_engine.py`
- `tests/test_sync_engine.py`
- focused architecture and security records

## Validation

```bash
PYTHONPATH=src:tests python -m unittest tests.test_sync_engine -v
```

Then run the combined synchronization suite and complete quality gate.

## Rollback

Revert the session commit. No service, network endpoint or production state is
enabled by this phase.

## Completion checklist

- [x] Two isolated devices exchange and decrypt one immutable chat record.
- [x] Upload retries remain idempotent after uncertain local evidence.
- [x] Import-before-ack and duplicate-after-uncertain-ack behavior pass.
- [x] Revoked peers cannot upload or import through the engine.
- [x] Existing synchronization and chat tests remain green.
- [x] Complete quality gate passes.
- [x] Session ends with a separate commit on the COM branch.

## Validation record

- Four engine tests and 54 combined synchronization/chat tests passed.
- The complete gate passed 453 tests with 87% coverage.
- Ruff, mypy over 62 source files, shell syntax, sdist/wheel build and
  `git diff --check` passed.
- The E2E used two isolated temporary journals and an in-memory relay; it did
  not use a network or two physical computers.
