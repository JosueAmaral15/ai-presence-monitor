# Task 095 - Discord Reply Observer Diagnosis

## Plan

1. Confirm runtime and failed-service state without restarting the observer.
2. Inspect sanitized failure evidence and the client request implementation.
3. Perform bounded read-only bot identity, channel metadata and message-read
   checks; report HTTP status and numeric Discord error codes only.
4. Identify the smallest repair or required human action. Do not change secrets,
   channel permissions, cursor state or deliver prompts as part of diagnosis.
5. Record evidence, validate any scoped code changes, commit and push develop.

## Initial Evidence

Installed runtime is 0.15.10 from Task 094. The reply observer is failed with
exit status 2 and ten recorded restarts. Journal entries on December 30 show
HTTP 403 from message reads followed by the systemd start-rate limit. A restart
alone is not a diagnosis. No new runtime upgrade or real dispatch is authorized
by this investigation. Main promotion remains gated.

## Read-only Results - 2026-12-31

Using the installed client's configured bot token and question-channel ID in
memory, three bounded GET requests returned HTTP 200:

- Bot identity: valid object and `bot=true`.
- Configured channel metadata: valid object.
- Recent messages with `limit=1`: valid list.

No credentials, raw channel IDs, message text or response payloads were printed
or persisted. No cursor was advanced, no message imported or delivered, and no
configuration changed. The bot credential is accepted and the configured
channel is readable now. The historical 403 cannot be reproduced at this time;
these checks do not establish why access failed earlier or guarantee full
message content, all posting permissions, or successful reply delivery.

## Required Authorization

The service remains failed. Authorize one `reset-failed` and `start` of the real
reply observer, followed by bounded health/journal inspection. Starting it can
process pending allowlisted replies and, according to the existing delivery
configuration, send them to their bound Codex sessions. This is not equivalent
to a read-only health check. No such restart occurred in this session.

After stable startup, a separately scoped unique-marker reply E2E is required
before declaring the full integration restored or promoting main. Do not alter
Discord permissions or rotate a currently accepted credential without new
evidence. No code change is needed based on the present diagnosis.

## Authorized Restart Session - 2026-12-31

The user authorized continuation directly after the explicit reset/start request
and disclosure that pending replies may be delivered. Plan: reset the failed
unit once, start it once, inspect sanitized service status and observe at least
one minute of operation. Check strict doctor afterward. Do not generate new
questions, change credentials or delivery settings, or infer E2E success from
an active process. Record the result before promotion to develop; main and a
new unique-marker reply E2E remain separately gated.

## Restart Results

- One authorized `reset-failed` and one `start` succeeded at
  2026-12-31 04:05:27 America/Sao_Paulo. No repeated start or configuration
  change was needed.
- Initially and again at approximately 08:55, strict doctor exited 0 with all
  checks healthy on installed 0.15.10, including all three managed services,
  schema 5 integrity and five hooks.
- After the session interruption, the observer remained active/running with
  `Result=success` and `NRestarts=0`, nearly five hours after startup.
- Sanitized journal aggregation observed 3,057 successful poll reports, zero
  accepted replies, zero deliveries, zero delivery/guidance failures, and eight
  transient polling retry notices. The service recovered without restarting.
  This is observed stability, not a guarantee against future network failures.
- No new test question, real prompt dispatch, credential change or permission
  change was performed. Normal polling remained enabled as authorized.

## Next Step

The service-recovery gate is complete. A fresh isolated Discord-to-current-Codex
reply E2E remains: explicitly authorize one uniquely marked question and one
correlated answer delivery; the human must use Discord Reply on that question.
Verify the returned marker in the exact session and its later hook before
claiming end-to-end delivery. Do not infer success from the healthy process or
these zero-delivery polling counters. Main promotion remains pending the E2E
and the remaining release gates.

## Authorized Reply E2E

The user explicitly approved one marked question and its correlated answer
delivery to the current Codex session. Publish exactly once, using local native
transport and a 30-minute expiry. Verify the exact Discord message with a
read-only GET, then await the human's Reply. No fallback input or uncertain
publication retry. Marker: `AI-PRESENCE-DISCORD-E2E:f9cb5ca6-49bb-494e-8d18-81a8e88b277c`.
Record transport and later session-hook evidence separately; do not mark the
E2E passed until the unique answer envelope arrives in the exact session.

Publication succeeded once: question `9485a3a4-d172-43d9-8c63-2cbbd43f2934`,
status `pending`, local native delivery to the explicitly bound current session.
A separate authenticated GET confirmed the exact Discord message exists and
contains the marker in `questions-and-answers`. The human was given the direct
message link and asked to Reply with `ACK_F9CB5CA6` within 30 minutes, without
typing the answer in Codex. Receipt/delivery/hook confirmation remain pending.
