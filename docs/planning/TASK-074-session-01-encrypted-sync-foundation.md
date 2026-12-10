# Task 074 - Session 01: Encrypted Synchronization Foundation

## TL;DR

This session defines and tests the wire-level point-to-point encryption
contract. It does not deploy a relay, pair real devices or modify production
data.

## Deliverables

1. Add a dedicated optional synchronization dependency using the maintained
   `cryptography` package.
2. Define immutable, versioned device public identities and encrypted message
   envelopes.
3. Encrypt separately for one approved recipient using ephemeral key agreement,
   authenticated encryption and a sender signature.
4. Bind routing metadata as authenticated associated data.
5. Reject wrong recipient, unapproved sender, tampering, replay and unsupported
   versions before importing plaintext.
6. Add focused unit tests and update architecture, decisions and security docs.

## Implementation boundary

- Module: `src/ai_presence_monitor/sync_crypto.py`
- Tests: `tests/test_sync_crypto.py`
- Dependency: optional `sync` extra; ordinary local monitoring remains free of
  cryptographic imports unless synchronization is used.
- Private key persistence, pairing UI, relay and schema changes are deferred to
  later session plans.

## Cryptographic construction

- X25519 ephemeral-static key agreement per recipient.
- HKDF-SHA256 domain-separated key derivation.
- ChaCha20-Poly1305 authenticated encryption.
- Ed25519 signature over the canonical envelope without its signature field.
- JSON canonicalization with sorted keys and compact separators.
- Random 96-bit nonce and fresh ephemeral encryption key for every envelope.

The implementation composes reviewed primitives. It does not create custom
ciphers, padding, hashes or random generators.

## Tests

Run the focused gate:

```bash
python -m unittest tests.test_sync_crypto -v
```

Then run Ruff, mypy and the complete suite through the existing quality script.

## Risks

- A copied private key can impersonate that device. Persistent storage is not
  enabled in this session.
- Metadata needed for relay routing remains visible. Message content and
  logical session metadata must stay encrypted.
- Encryption does not validate that a human intended a Codex action; existing
  authorization and exact-session gates still apply after synchronization.

## Rollback

Revert the session commit. Because this phase creates no database migration,
keys, relay records or control state, rollback has no runtime data conversion.

## Completion checklist

- [x] Focused cryptographic tests pass.
- [x] Existing agent-chat tests pass unchanged.
- [x] Ruff and mypy pass.
- [x] Full quality gate passes.
- [x] Security and decision records describe residual risk honestly.
- [x] Session ends with one commit on the COM branch.

## Validation record

The focused synchronization suite passed six tests, and the existing agent chat
suite passed twelve tests unchanged. The complete quality gate passed 424 tests
both directly and under coverage, with 87% total coverage. Ruff, mypy, shell
syntax, sdist/wheel construction and `git diff --check` passed. No endpoint,
key file, database migration or external request was created by this session.
