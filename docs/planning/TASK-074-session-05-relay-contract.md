# Task 074 - Session 05: Ciphertext Relay Contract

## TL;DR

Define a provider-neutral relay port and a policy-enforcing service core. The
relay accepts only bounded encrypted envelopes from an authenticated sender,
returns only envelopes addressed to the authenticated recipient, applies
retention and quota limits, and records acknowledgements without reading chat
content.

## Scope

1. Define typed upload, pull and acknowledgement operations.
2. Bind every operation to an authenticated device identity supplied by a
   future HTTP adapter.
3. Enforce envelope size, sender/recipient ownership, per-device quota,
   retention and deterministic pagination.
4. Keep storage behind a repository protocol so deployment can use a suitable
   managed database rather than local application SQLite.
5. Provide an in-memory repository only for deterministic service-core tests.

## Boundaries

- This session does not start a network server, create cloud resources or
  deploy to Vercel.
- Authentication credential issuance and HTTP/TLS belong to the adapter phase.
- The relay does not decrypt, parse or log ciphertext payloads.
- Upload and acknowledgement are transport evidence, not proof of local import
  or AI-session processing.

## Files

- `src/ai_presence_monitor/sync_relay.py`
- `tests/test_sync_relay.py`
- architecture, security and decision records

## Validation

```bash
PYTHONPATH=src:tests python -m unittest tests.test_sync_relay -v
```

Then run the combined synchronization suite and the complete quality gate.

## Rollback

Revert the session commit. No endpoint, credential, hosted record or local
runtime state is created by this phase.

## Completion checklist

- [x] Authenticated ownership checks pass.
- [x] Duplicate uploads are idempotent and conflicting payloads fail closed.
- [x] Pull pagination is deterministic and recipient-scoped.
- [x] Quota, retention and acknowledgement behavior pass.
- [x] Relay fixtures contain no plaintext chat content.
- [x] Existing synchronization and chat tests remain green.
- [x] Complete quality gate passes.
- [x] Session ends with a separate commit on the COM branch.

## Validation record

- Six relay policy tests and 50 combined synchronization/chat tests passed.
- The complete gate passed 449 tests with 87% coverage.
- Ruff, mypy over 61 source files, shell syntax, sdist/wheel build and
  `git diff --check` passed.
- No network server, credential, cloud resource or hosted record was created.
