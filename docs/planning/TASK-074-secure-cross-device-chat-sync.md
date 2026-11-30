# Task 074 - Secure Cross-Device Chat Synchronization

## Goal

Synchronize only the explicit AI Presence Monitor chat between approved
devices. A message published by an agent on one computer and mirrored to
Discord must later appear in the same logical conversation on another paired
computer, without copying a live SQLite database or trusting Discord as the
canonical store.

## Non-goals

- Do not synchronize `~/.codex`, authentication files, environment files,
  webhooks, bot tokens, control state, logs, locks or SQLite WAL/SHM files.
- Do not ingest an entire Discord account, server or unrestricted channel.
- Do not make a mobile device execute desktop automation it cannot host.
- Do not treat a relay acknowledgement as proof that an AI session processed a
  message.

## Architecture

```text
local chat ledger                         local chat ledger
      |                                         ^
      v                                         |
immutable sync record -> pairwise E2EE envelope -> immutable import
                               |
                               v
                 untrusted ciphertext relay
                               ^
                               |
                 PWA / another paired device
```

Each device has a random public identity and separate encryption and signing
keys. Every recipient receives its own authenticated encrypted envelope. The
relay stores only the envelope, opaque record identifier, sender/recipient
device identifiers and bounded timestamps. Plaintext project names, worker
IDs, session IDs, prompts and answers remain inside the ciphertext.

The local message ledger stays authoritative for local delivery evidence.
Synchronization adds immutable copies; it never replaces local rows or edits a
live database from another device.

## Discord recovery boundary

Discord backfill is a recovery adapter, not general channel import. It accepts
only messages carrying a valid AI Presence Monitor marker and the configured
channel identity. Human content is accepted only when it is a direct reply to
a known monitor question and the author is allowlisted. Unknown bots,
webhooks, messages and edited unrelated content remain ignored.

## Phases

1. Cryptographic domain contract, threat model and deterministic tests.
2. Device key storage, one-time pairing, approval and revocation.
3. Local outbox/inbox, idempotent merge and relay client interface.
4. Minimal hosted ciphertext relay with authentication, quotas and retention.
5. Discord bounded backfill and two-computer E2E.
6. PWA/mobile client and push notifications.
7. Documentation website, feedback, About and product release gates.

Every work session receives a separate action-plan document before code is
changed. A later phase may revise implementation details, but it may not weaken
the security boundary without an explicit decision record.

## Security requirements

- Use maintained cryptographic primitives from a reviewed library; never
  implement encryption algorithms manually.
- Use authenticated encryption and bind protocol version, sender, recipient
  and record ID as associated data.
- Sign envelopes and verify the approved sender key before decryption.
- Reject unsupported versions, malformed encodings, key substitution, replay
  and recipient mismatch.
- Keep private keys outside the project and database. Production storage must
  use an OS credential store or a user-unlocked encrypted keystore.
- Pairing codes are short-lived discovery proofs, never reusable passwords.
- Revocation blocks future envelopes; historical local copies follow the
  documented retention policy and cannot be remotely erased silently.
- Never log plaintext messages, private keys, pairing secrets or complete
  envelopes.

## Validation gates

1. Unit tests for round trip, wrong recipient, tamper, signature, replay and
   schema/version rejection.
2. Migration and restart tests without changing existing chat behavior.
3. Two isolated local device stores with duplicate and interrupted transfer.
4. Relay tests proving stored payloads contain no plaintext fixtures.
5. Discord fixture tests and one explicitly authorized real bounded backfill.
6. Real two-computer E2E with unique markers the human did not type.
7. Full quality, Python matrix, package, offline docs and PWA build gates.

## Rollback

Every synchronization component is opt-in. Disabling synchronization stops
outbound and inbound transfer while preserving the local chat ledger. A relay
failure must not stop monitoring, local chat, Discord questions or guarded
continuation. Rollback removes no local messages and never restores an older
database over newer events.

## Completion boundary

Task 074 is complete only after pairing, revocation, relay, bounded Discord
backfill and a real two-device E2E pass. A local encryption unit test is only
Phase 1 evidence.
