# Task 074 - Session 13: Bounded HTTPS Relay Client

## TL;DR

Implement the local `RelayTransport` adapter for the authenticated WSGI relay,
with verified HTTPS, no redirects or automatic retries, bounded responses and
strict response-schema validation.

## Flow

1. Validate an HTTPS origin and a versioned device bearer token at startup.
2. Build upload, pull and acknowledgement requests with explicit timeouts.
3. Reject redirects so credentials cannot move to another origin.
4. Read at most the configured response bound and parse strict JSON schemas.
5. Return existing relay domain objects to `SyncEngine`.
6. Classify remote failures without exposing credentials or response details.

## Scope

- Add a standard-library HTTPS relay transport.
- Cap HTTP pull pages at ten envelopes to bound server and client responses.
- Validate stored-envelope, page and acknowledgement response shapes.
- Expose retryability evidence without implementing automatic retries.
- Prove the client and WSGI adapter interoperate through an in-process bridge.

## Boundaries

- No DNS lookup, socket, credential issuance or external request is performed.
- The default transport uses platform CA verification and rejects redirects.
- Upload failures are not retried automatically because delivery may be
  uncertain; the existing outbox/idempotency flow owns later retries.
- Proxy policy, certificate pinning and hosted service deployment remain
  operator and later-phase concerns.

## Validation

```bash
PYTHONPATH=src:tests python -m unittest tests.test_sync_relay_http_client -v
PYTHONPATH=src:tests python -m unittest \
  tests.test_sync_relay_http_client tests.test_sync_relay_http \
  tests.test_sync_engine tests.test_sync_service -v
```

Then run the complete project quality gate.

## Rollback

Disable the HTTP transport configuration and retain the encrypted outbox for a
later retry through a known-good adapter. Revoke a credential if redirect,
proxy or log exposure is suspected. Do not mark uncertain uploads as delivered.

## Completion checklist

- [x] Base URLs require HTTPS and credentials never enter error text.
- [x] Redirects and oversized or malformed responses fail closed.
- [x] Upload, pull and acknowledgement implement `RelayTransport` semantics.
- [x] HTTP pull page size is bounded independently of core relay defaults.
- [x] In-process client-to-WSGI E2E passes without network access.
- [x] Focused and complete quality gates pass.
- [x] Session ends with a separate commit on the COM branch.

## Evidence

On 2026-11-30, six focused client tests and 20 combined HTTP/engine/service
tests passed. The complete quality gate passed 494 tests with 87% coverage,
Ruff, mypy across 70 source files, shell syntax checks, sdist/wheel builds and
`git diff --check`. The client-to-WSGI E2E used an in-process bridge and
temporary private databases; it performed no DNS lookup or network request.
