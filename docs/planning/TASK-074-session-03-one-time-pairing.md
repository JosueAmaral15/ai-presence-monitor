# Task 074 - Session 03: One-Time Mutual Pairing

## TL;DR

Pair two device identities through a short-lived bearer invitation, signed
acceptance, human-verifiable safety code and explicit approval on both devices.
Provide a persistent used-pairing ledger so the future coordinator can prevent
an invitation from being accepted twice.

## Flow

1. Device A creates a short-lived invitation containing its public identity and
   a random 256-bit one-time secret.
2. Device B verifies A's self-signature, explicitly accepts, and signs an
   HMAC-bound acceptance containing B's public identity.
3. Both humans compare the same safety code through an independent channel.
4. Device B signs an acceptance only after explicit local approval, then records
   A as trusted and marks the pairing ID used through the future coordinator.
5. Device A verifies B's signed acceptance, explicitly approves B, then records
   B as trusted and marks the same pairing ID used.

## Security boundary

- The invitation is a temporary bearer secret and must be transferred directly
  or displayed as a QR code. It is not a reusable password.
- Self-signature alone does not authenticate a previously unknown device; the
  human safety-code comparison and explicit approval are mandatory.
- Expired, mismatched, modified or already-used artifacts fail closed.
- Pairing does not enable synchronization, continuation or remote input.

## Files

- `src/ai_presence_monitor/sync_pairing.py`
- `tests/test_sync_pairing.py`
- documentation and security records

## Validation

```bash
PYTHONPATH=src:tests python -m unittest tests.test_sync_pairing -v
```

The tests use generated in-memory identities and temporary private files. They
do not create a real device identity, contact a relay or enable synchronization.

## Rollback

Revert the session commit. Do not delete trusted peers or used-pairing state
from a real installation automatically; an operator must revoke peers through
the supported workflow.

## Completion checklist

- [x] Mutual pairing round trip passes.
- [x] Expiry, tamper, mismatch and replay tests pass.
- [x] Existing synchronization tests remain green.
- [x] Complete quality gate passes.
- [x] Session ends with a separate commit on the COM branch.

## Validation record

- 38 focused synchronization, chat, CLI and Discord adapter tests passed.
- The complete gate passed 437 tests with 87% coverage.
- Ruff, mypy over 58 source files, shell syntax, sdist/wheel build and
  `git diff --check` passed.
- No real identity, peer registry, replay ledger or network endpoint was
  created by the test run.
