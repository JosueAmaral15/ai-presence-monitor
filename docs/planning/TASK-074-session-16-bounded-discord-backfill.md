# Task 074 - Session 16: Bounded Discord Backfill

## Goal

Add an explicit recovery command that imports AI Presence Monitor chat records
from the configured Discord question channel into one exact local conversation.
The command must recover only messages produced by the configured monitor
webhook and allowlisted human replies to marked monitor questions.

## Scope

- Parse the existing monitor question and chat message formats strictly.
- Require an explicit project, exact Codex session and agent identity.
- Bind imported monitor messages to the configured Discord channel and webhook.
- Accept a human reply only when it is non-edited, non-bot, non-webhook,
  allowlisted and directly references a valid monitor question in the same
  bounded result set.
- Persist imported rows idempotently by Discord message ID.
- Expose counts and identifiers only; do not print imported message content.
- Require `--authorize-once` before a real Discord read or database import.

## Non-goals

- No server, account or unrestricted channel history import.
- No session inference from Discord activity.
- No automatic delivery of imported human replies to Codex.
- No acceptance of unknown bots, foreign webhooks, edited messages,
  attachments, embeds or malformed markers.
- No operational Discord request or production database change in this coding
  session.

## Design

1. Add a pure parser/projector module with bounded input and deterministic
   result counters.
2. Identify monitor-authored messages by the numeric webhook ID embedded in
   the configured webhook URL, exact channel ID and exact marker grammar.
3. Filter marked messages by the requested source worker and agent. Questions
   use the requested target agent because the legacy question marker has no
   agent field.
4. Create or reuse only the explicitly selected local conversation and append
   immutable `transport=discord` messages with a correlation key derived from
   the Discord message ID.
5. Add a CLI command whose dry run validates configuration and scope without
   network or database access. A real run requires `--authorize-once`, fetches
   at most the requested bounded number of recent messages, then projects them.

## Security invariants

- Discord is recovery input, never the canonical store.
- The webhook token, bot token and message content are never logged.
- Channel, webhook, source worker, agent and exact target session are all
  explicit trust boundaries.
- Any unsupported or ambiguous payload is ignored rather than guessed.
- A direct reply must have a Discord snowflake newer than its marked question.
- Duplicate imports converge on the existing row without rewriting content.

## Validation

1. Fixture tests for valid agent, mirrored-human, question and direct-reply
   records.
2. Rejection tests for wrong channel/webhook/worker/agent, edited content,
   unknown users, bots, indirect replies and malformed markers.
3. Idempotence tests across repeated projection and process restart.
4. CLI authorization and dry-run tests proving no Discord fetch or database
   initialization occurs without a real authorized invocation.
5. Focused tests, Ruff, mypy and the complete release gate.

## Rollback

The new command is opt-in and no observer invokes it automatically. Rolling
back the code removes the command but does not delete imported immutable chat
rows. A failed import leaves existing local messages intact and can be retried
because correlation is idempotent.

## Completion boundary

Fixture-backed implementation, quality gates and one explicitly authorized
real bounded Discord backfill complete this session. Task 074 still requires
the real two-device synchronization E2E before promotion.

## Real E2E evidence - 2026-12-10

The dry run resolved the exact current project, source worker, agent and Codex
session without network or database access. The single authorized read scanned
18 recent channel messages, imported one eligible monitor record and ignored
17. A separate SQLite read-only inspection confirmed database integrity, exact
conversation scope, Discord transport and correlation metadata, and received
state without displaying content or dispatching any recovered input to Codex.
