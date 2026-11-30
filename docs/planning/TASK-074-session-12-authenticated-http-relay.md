# Task 074 - Session 12: Authenticated HTTP Relay Boundary

## TL;DR

Expose the existing ciphertext relay service through a small WSGI application
that authenticates one device per bearer token, accepts only bounded JSON over
HTTPS and applies durable per-device request limits.

## Flow

1. Reject non-HTTPS requests before reading credentials or request bodies.
2. Parse one strict `Authorization: Bearer` credential and resolve its device.
3. Charge a durable fixed-window limit for the authenticated device and route.
4. Parse a bounded JSON body or bounded query parameters.
5. Delegate upload, pull or acknowledgement to the existing relay service.
6. Return only ciphertext envelopes, routing evidence and sanitized errors.

## Scope

- Add a framework-neutral WSGI application with versioned relay routes.
- Add a private SQLite fixed-window rate-limit store.
- Cover upload, pull, acknowledgement, authentication and method handling.
- Bound headers, content length, JSON shape, pagination and response metadata.
- Keep relay ciphertext and credential registries as separate dependencies.

## Boundaries

- No listener, socket, DNS name, TLS certificate or hosted resource is created.
- No real credential, identity, envelope or external request is used.
- TLS termination remains an operator/deployment responsibility; the adapter
  trusts only the WSGI URL scheme and does not consume forwarded headers.
- Authentication grants relay routing only, never local chat access or AI input.
- This server adapter does not yet add the remote HTTP client transport.

## Validation

```bash
PYTHONPATH=src:tests python -m unittest tests.test_sync_relay_http -v
PYTHONPATH=src:tests python -m unittest \
  tests.test_sync_relay_http tests.test_sync_relay_auth \
  tests.test_sync_relay_sqlite tests.test_sync_relay -v
```

Then run the complete project quality gate.

## Rollback

Remove the WSGI application from the process manager and revoke every exposed
device credential. Preserve the credential, rate-limit and ciphertext stores
for bounded forensic review. Do not expose the core relay repository directly
as a fallback.

## Completion checklist

- [x] HTTPS and bearer authentication fail closed.
- [x] Request bodies and query parameters are bounded and validated.
- [x] Upload, pull and acknowledgement remain device-scoped.
- [x] Durable rate limits survive restart and concurrent processes.
- [x] Errors disclose no token, ciphertext or internal exception detail.
- [x] Focused and complete quality gates pass.
- [x] Session ends with a separate commit on the COM branch.

## Evidence

On 2026-11-30, six focused HTTP/rate-limit tests and 24 combined relay tests
passed. The complete quality gate passed 488 tests with 87% coverage, Ruff,
mypy across 69 source files, shell syntax checks, sdist/wheel builds and
`git diff --check`. The HTTP tests invoked WSGI in process against temporary
private databases; no socket, credential, endpoint or external request was
created.
