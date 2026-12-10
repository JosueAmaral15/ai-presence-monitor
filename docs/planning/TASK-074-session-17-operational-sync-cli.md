# Task 074 - Session 17: Operational Synchronization CLI

## Goal

Expose the existing encrypted synchronization runtime through two bounded,
human-authorized commands so the real two-computer E2E can be executed without
ad hoc Python or direct database access.

## Scope

- Add `enqueue-sync-message` for one exact chat message, exact current
  project/session and one or more explicit active trusted recipients.
- Add `sync-once` for one bounded push, pull and merge cycle.
- Read identity and relay-profile passphrases through non-echoing prompts.
- Require `--authorize-once` for queueing plaintext into encrypted outbox
  envelopes and for every network synchronization cycle.
- Print identifiers and counts only; never print message content, bearer
  credentials, private keys, passphrases or encrypted envelopes.
- Preserve idempotence when the same message is queued or a cycle is retried.

## Boundaries

- No timer, daemon, login startup or automatic synchronization is enabled.
- Dry-run performs no network request and does not create journal/outbox state.
- A relay acknowledgement is transfer evidence, not proof that an AI processed
  a message.
- Pairing trust and relay credentials remain separate and revocable.
- The real physical-device E2E remains pending until a second Linux computer
  and a TLS relay endpoint are available.

## Validation

1. CLI parser, authorization, exact-scope and sanitized-output tests.
2. Queue idempotence and inactive/revoked-recipient rejection.
3. One-cycle push/pull/merge tests through simulated relay components.
4. Full quality gate and clean-tree release verification.
5. Real two-device test with a unique marker, interruption, duplicate retry and
   revocation after the second device and relay are ready.

## Rollback

Do not run `sync-once` again and revoke the peer locally plus its relay
credential. Pending encrypted journal entries remain local evidence; rollback
must not delete chat messages, identities or journals. Removing a relay profile
does not revoke its server-side credential.

## Completion boundary

This session is complete when both commands and local validation gates pass.
Task 074 remains incomplete until the real two-computer E2E passes.

## Completion checklist

- [x] Exact-message queueing requires explicit active recipients.
- [x] Synchronized imports cannot be forwarded again.
- [x] Repeated queueing converges on one encrypted outbox item per recipient.
- [x] Dry-run avoids prompts, journal creation and network access.
- [x] Real operations require `--authorize-once` and non-echoing passphrases.
- [x] Output is limited to identifiers, state booleans and counts.
- [x] Focused and complete quality gates pass.
- [ ] A second physical Linux device and TLS relay are provisioned.
- [ ] Real interruption, duplicate retry and revocation E2E passes.

## Evidence

On 2026-12-10, 23 focused synchronization and CLI tests passed before the final
documentation update, followed by 15 focused tests after the last code changes.
The complete quality gate passed 529 tests with 87% coverage, Ruff, mypy across
76 source files, shell syntax, sdist/wheel builds and `git diff --check`. A real
runtime dry run performed no network or state mutation and reported that this
computer has not yet provisioned its synchronization identity, peers, relay
profile or journal.

After functional commit `da862a3`, the canonical `0.15.2` release bundle was
built from a clean tree and verified against the same commit. It remained in a
temporary local directory and was not installed or published.
