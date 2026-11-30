# Task 074 - Session 09: Restart-Safe Pairing Coordinator

## TL;DR

Turn a cryptographically verified invitation and acceptance into one local
trusted-peer decision without leaving an unrecoverable gap between peer
approval and replay consumption.

## Flow

1. Serialize pairing mutations with a private local file lock.
2. Verify invitation, acceptance, safety code, identities and expiry before
   writing local state.
3. Persist a minimal private pending intent containing no bearer secret.
4. Approve the exact verified public identity in the peer registry.
5. Mark the pairing ID used only after peer approval is durable.
6. Clear the pending intent; after interruption, replay steps 4-6
   idempotently.

## Scope

- Coordinate both local roles: approving the inviter on the receiving device
  and approving the receiver on the inviting device.
- Reject completed replay, identity mismatch, unsafe files and conflicting
  pending work.
- Recover an interrupted verified commit without storing the invitation secret
  or private keys.
- Keep the existing pairing primitives and registries backward compatible.

## Boundaries

- No invitation transport, QR code, CLI, tray UI or remote endpoint is added.
- The coordinator does not authorize synchronization or AI-session input.
- Recovery trusts a mode-`0600` local intent under the same OS-account threat
  model as the peer and replay registries.
- The current production target is Linux; the lock adapter must fail clearly
  on an unsupported platform rather than silently run without serialization.

## Validation

```bash
PYTHONPATH=src:tests python -m unittest tests.test_sync_pairing_coordinator -v
```

Then run pairing/identity tests and the complete project quality gate.

## Rollback

Disable coordinator entry points but preserve peer, replay and pending files.
Run recovery with the same verified local state before removing any pending
intent. Never reactivate a revoked identity or delete historical peer records.

## Completion checklist

- [x] Both local pairing roles commit the exact verified peer.
- [x] Replay consumption occurs only after peer approval.
- [x] Interrupted commit recovers after process restart.
- [x] Completed pairing cannot be replayed.
- [x] Conflicting or unsafe local state fails closed.
- [x] Complete quality gate passes.
- [x] Session ends with a separate commit on the COM branch.

## Evidence

- Twenty-one focused coordinator, pairing and identity tests pass.
- Injected failures prove recovery both before replay evidence and after replay
  evidence but before pending-intent cleanup.
- The complete quality gate passes 470 tests with 87% coverage, Ruff, mypy
  over 65 source files, shell syntax, sdist/wheel build and diff checks.
- Tests use temporary identities and registries only; no real device was paired
  and no runtime, endpoint or operational configuration was changed.
