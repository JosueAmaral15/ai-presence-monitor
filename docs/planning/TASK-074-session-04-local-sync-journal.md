# Task 074 - Session 04: Local Sync Journal

## TL;DR

Project explicit chat messages into immutable, versioned synchronization
records. Seal one envelope per approved recipient and persist outbound and
inbound synchronization state in a dedicated local journal without copying or
mutating the operational `presence.db`.

## Scope

1. Define a strict canonical chat-record schema with stable record IDs.
2. Preserve the logical conversation, agent, worker, session, message, source
   transport and correlation inside encrypted plaintext.
3. Store immutable recipient-specific envelopes in an outbox journal.
4. Decrypt and validate inbound envelopes only from an approved sender.
5. Record imports idempotently so duplicate relay delivery is harmless.
6. Prove interrupted transfer and restart behavior with two isolated local
   device journals.

## Boundaries

- This session has no relay client, network listener, service or background
  synchronization.
- The journal contains ciphertext and delivery metadata; imported plaintext is
  returned to a future merge coordinator and is not written into `presence.db`.
- Mutable delivery state and Discord external IDs are not embedded in the base
  message record. They require separate immutable provenance events so one
  record ID can never identify two payloads.
- A relay acknowledgement is transport evidence only. It does not confirm a
  local chat import or AI-session processing.
- Pairing and trusted-peer approval remain prerequisites supplied by the prior
  phases; this session does not bypass revocation.

## Files

- `src/ai_presence_monitor/sync_records.py`
- `src/ai_presence_monitor/sync_journal.py`
- focused tests and architecture/security documentation

## Validation

```bash
PYTHONPATH=src:tests python -m unittest tests.test_sync_records tests.test_sync_journal -v
```

Then run the existing synchronization/chat suite and
`bash scripts/quality-check.sh`.

## Rollback

Revert the session commit. Because no runtime service or migration consumes the
journal yet, rollback does not alter existing chat data. A future production
rollback must preserve journal files for operator-directed recovery rather than
deleting queued ciphertext.

## Completion checklist

- [x] Strict immutable chat-record round trip passes.
- [x] Record identifiers are deterministic and tamper-evident.
- [x] Outbox enqueue is idempotent per record and recipient.
- [x] Inbox import rejects unapproved, revoked, malformed and duplicate input.
- [x] Two isolated local journals survive interruption and restart.
- [x] Existing synchronization and chat tests remain green.
- [x] Complete quality gate passes.
- [x] Session ends with a separate commit on the COM branch.

## Validation record

- Six journal/record tests and 44 combined synchronization/chat tests passed.
- The complete gate passed 443 tests with 87% coverage.
- Ruff, mypy over 60 source files, shell syntax, sdist/wheel build and
  `git diff --check` passed.
- Tests used temporary isolated databases and generated identities; no relay,
  runtime service, real identity or operational database was changed.
