# Task 074 - Session 15: Operational Pairing CLI

## TL;DR

Expose the existing one-time pairing and recoverable commit primitives through
an offline, human-confirmed CLI. Artifact creation never grants trust; both
devices must display and compare the same safety code before each side commits
the remote public identity.

## Flow

1. Initialize one encrypted device identity per computer.
2. The inviter writes a short-lived private invitation artifact.
3. The receiver writes a private acceptance artifact and displays its code.
4. The inviter loads both artifacts, compares the code and approves the receiver.
5. The receiver loads both artifacts, compares the code and approves the inviter.
6. Either device can list sanitized peers or explicitly revoke one locally.

## Scope

- Add private bounded artifact read/write helpers.
- Extend runtime paths for replay, pending commit and pairing lock state.
- Add identity initialization and sanitized identity inspection.
- Add invitation, acceptance, mutual approval, recovery, peer listing and local
  revocation commands.
- Keep cryptography imports lazy so the base monitor remains usable without the
  optional `sync` extra.

## Boundaries

- No QR transport, Bluetooth, hosted exchange, socket or relay call.
- Invitation artifacts contain a bearer secret and must remain mode `0600`.
- Acceptance creation does not approve either device.
- Safety codes are entered interactively, never accepted as automation flags.
- Local peer revocation does not revoke relay credentials or erase history.
- Pairing grants synchronization trust only, never Codex input authorization.

## Validation

```bash
PYTHONPATH=src:tests python -m unittest \
  tests.test_sync_pairing_workflow tests.test_sync_pairing_cli -v
PYTHONPATH=src:tests python -m unittest \
  tests.test_sync_pairing tests.test_sync_pairing_coordinator \
  tests.test_sync_identity -v
```

Then run the complete project quality gate.

## Rollback

Disable synchronization, revoke the peer locally and revoke its relay
credential separately. Preserve the encrypted local identity unless the device
is being retired; deleting identity files makes existing trust relationships
unrecoverable and is not part of this session.

## Completion checklist

- [x] Identity secrets never appear in output or artifacts.
- [x] Pairing artifacts are bounded, private and fail closed on unsafe paths.
- [x] Acceptance alone grants no trust.
- [x] Both sides require interactive matching-code confirmation before commit.
- [x] Replay, interruption recovery and revocation remain durable.
- [x] Focused and complete quality gates pass.
- [x] Session ends with a separate commit on the COM branch.

## Evidence

On 2026-12-10, 30 focused identity/pairing/runtime tests passed. An isolated
CLI workflow created two encrypted identities, exchanged private invitation and
acceptance artifacts, rejected a wrong code without trust, committed both sides
after matching confirmations, listed sanitized peers and revoked one locally.
The complete quality gate passed 514 tests with 87% coverage, Ruff, mypy across
74 source files, shell syntax, sdist/wheel builds and `git diff --check`. All
paths and identities were temporary; no network or operational store was used.
