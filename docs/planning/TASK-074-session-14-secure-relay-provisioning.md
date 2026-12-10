# Task 074 - Session 14: Secure Relay Provisioning

## TL;DR

Add an encrypted local relay profile, human-controlled CLI provisioning and a
runtime factory that connects the existing identity, journal, HTTPS transport
and chat projection components. Keep synchronization disabled until a human
explicitly invokes a future run command or enables a future scheduler.

## Flow

1. Validate the relay HTTPS origin, local device ID and bearer credential.
2. Ask for secrets through a non-echoing terminal prompt, never command-line
   arguments, environment variables or project files.
3. Encrypt the complete relay profile with scrypt and AES-256-GCM.
4. Persist it atomically under the private user configuration directory.
5. Load the encrypted device identity and require its ID to match the profile.
6. Build the trusted-peer store, journal, HTTPS transport, sync engine and
   application service without performing network I/O.

## Scope

- Add a versioned encrypted relay-profile store.
- Add configure, inspect and remove CLI commands with explicit replacement and
  removal authorization.
- Add a runtime path layout and factory for the existing synchronization
  components.
- Return only sanitized profile information from CLI inspection.
- Add focused tests for encryption, permissions, tamper, path safety, CLI
  behavior and component wiring.

## Boundaries

- No relay listener, DNS lookup, socket, external request or credential
  issuance is performed.
- No background timer or automatic synchronization is enabled.
- Bearer credentials and passphrases never enter CLI arguments, JSON output,
  logs, exceptions or project configuration.
- Removing a profile unlinks the local encrypted file; it is not a substitute
  for server-side credential revocation.
- OS credential-store integration remains a future production hardening step.

## Validation

```bash
PYTHONPATH=src:tests python -m unittest \
  tests.test_sync_relay_profile tests.test_sync_runtime -v
PYTHONPATH=src:tests python -m unittest tests.test_cli -v
```

Then run the complete project quality gate.

## Rollback

Do not invoke the runtime factory and remove the encrypted profile through the
authorized CLI command. Preserve identity, peers, journal and local chat data.
If credential exposure is suspected, revoke the relay credential server-side;
local profile deletion alone is insufficient.

## Completion checklist

- [x] The encrypted profile is private, atomic and fail-closed.
- [x] CLI provisioning never accepts secrets as process arguments.
- [x] Replacement and removal require explicit human intent.
- [x] Runtime wiring rejects a profile/identity device mismatch.
- [x] Building the runtime performs no network request.
- [x] Focused and complete quality gates pass.
- [x] Session ends with a separate commit on the COM branch.

## Evidence

On 2026-12-10, 14 focused provisioning/runtime tests and 62 combined
CLI/relay/engine/service tests passed. The complete quality gate passed 508
tests with 87% coverage, Ruff, mypy across 73 source files, shell syntax,
sdist/wheel builds and `git diff --check`. A fresh subprocess proved that the
base CLI still imports when the optional cryptography dependency is blocked.
All profile and runtime tests used temporary paths and synthetic credentials;
no socket, endpoint, production identity or operational database was touched.
