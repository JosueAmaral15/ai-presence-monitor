# Task 074 - Session 11: Relay Device Credentials

## TL;DR

Provide the authentication prerequisite for the future relay HTTP adapter:
high-entropy, revocable device bearer credentials whose plaintext is returned
once and never stored by the relay.

## Flow

1. Generate a random 256-bit token with a versioned prefix.
2. Hash the complete token under a domain separator before persistence.
3. Store credential ID, device ID, label, hash and lifecycle timestamps.
4. Authenticate by exact active hash and constant-time comparison.
5. Rotate by revoking the old credential and inserting the replacement in one
   immediate transaction.
6. Reject concurrent issuance that would create two active credentials for one
   device.

## Scope

- Add a dedicated private SQLite credential registry.
- Support issue, authenticate, rotate, revoke and restart-safe reads.
- Validate device IDs, labels, token format, schema and path permissions.
- Prove plaintext tokens never reach persistent database bytes.

## Boundaries

- No token is added to `.env`, logs, command output, fixtures or source files.
- Tests use generated temporary tokens only.
- No HTTP listener, route, TLS endpoint or production credential is created.
- Credential possession authenticates a relay device ID only; it grants no
  local sync, chat or AI-input authorization.

## Validation

```bash
PYTHONPATH=src:tests python -m unittest tests.test_sync_relay_auth -v
```

Then run relay tests and the complete project quality gate.

## Rollback

Disable the future HTTP adapter and preserve the credential registry for
forensic review. Revoke credentials rather than deleting lifecycle evidence.
If a token may have been disclosed, rotate it and distribute the replacement
through an independently authenticated channel.

## Completion checklist

- [x] Issued tokens have at least 256 random bits and are shown only once.
- [x] Persistent storage contains only token hashes and metadata.
- [x] Authentication, revocation and rotation survive restart.
- [x] One active credential per device is enforced transactionally.
- [x] Unsafe paths, malformed tokens and schemas fail closed.
- [x] Complete quality gate passes.
- [x] Session ends with a separate commit on the COM branch.

## Evidence

On 2026-11-30, six focused credential tests and 18 combined credential/relay
tests passed. The complete quality gate passed 482 tests with 87% coverage,
Ruff, mypy across 67 source files, shell syntax checks, sdist/wheel builds and
`git diff --check`. All credential databases were temporary private fixtures;
no production token, listener or external resource was created.
