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
