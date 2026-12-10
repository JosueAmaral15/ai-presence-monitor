# Task 074 - Session 18: Termux and Relay Readiness

## Goal

Remove the locally solvable prerequisites for the encrypted physical-device E2E:
classify Ubuntu-on-Termux as an independent Linux-capable transport device,
provide a sanitized compatibility preflight, and expose bounded relay
administration without placing bearer credentials in command arguments or
terminal output.

## Scope

- Add a read-only `sync-device-preflight` command for desktop Linux and
  Ubuntu-on-Termux.
- Detect Python support, private-state storage safety, required cryptography,
  platform limitations and whether desktop integration is available.
- Add an application factory for the existing WSGI relay stores.
- Add explicitly authorized relay initialization, credential issue and
  credential revocation commands.
- Write newly issued bearer credentials only to a caller-selected new file
  created with mode `0600`; report identifiers and paths, never the token.
- Document a PC plus Ubuntu-on-Termux workflow and the remaining HTTPS hosting
  boundary.

## Boundaries

- Termux counts as a second independent physical Linux-capable device only for
  identity, pairing, encrypted transport, restart, duplicate and revocation
  tests. It does not validate systemd, the desktop tray, `.deb` installation or
  Codex GUI control.
- No relay listener, public endpoint, DNS record, TLS certificate or external
  account is created in this session.
- No identity, peer, production credential or relay profile is provisioned by
  tests.
- Commands do not accept passphrases or bearer tokens as CLI arguments.
- The real phone-to-PC E2E remains a separate, explicitly authorized action.

## Validation

1. Unit-test native Linux and simulated Termux preflight classifications.
2. Unit-test private relay state initialization and WSGI factory wiring.
3. Unit-test issue/revoke authorization, mode `0600`, exclusive output-file
   creation and sanitized output.
4. Run focused tests, Ruff, mypy and the complete project gate.
5. Run the preflight locally in read-only mode and record sanitized evidence.

## Rollback

Stop using the new administration commands and remove the new WSGI factory from
the deployment configuration. Revoke any credential that was issued outside
tests before deleting its one-time transfer file. Preserve relay databases for
forensic review; do not delete conversation, identity or journal state.

## Completion Boundary

This session is complete when the preflight and relay-administration surfaces
pass local gates and the Termux workflow is documented. Task 074 remains open
until a trusted HTTPS relay is deployed and one explicitly authorized physical
PC-to-phone E2E proves interruption, duplicate retry and revocation.

## Checklist

- [x] Sanitized device preflight is implemented and tested.
- [x] Relay application factory is implemented and tested.
- [x] Credential issue/revoke lifecycle is explicitly authorized and tested.
- [x] Ubuntu-on-Termux runbook states supported and unsupported guarantees.
- [x] Full quality gate passes and evidence is recorded.
- [ ] Real physical-device E2E passes through a trusted HTTPS relay.

## Evidence

On 2026-12-10, 14 focused tests passed for native Linux and simulated Termux
classification, shared-storage rejection, private relay stores, WSGI factory
loading, authorization, exclusive mode-`0600` credential output and revocation.
The complete quality gate then passed 543 tests with 87% coverage, Ruff, mypy
across 79 source files, shell syntax, sdist/wheel build and `git diff --check`.

The source/development Python passed the real read-only preflight on Linux Mint:
Linux `x86_64`, Python 3.12.4, systemd available, private state path accepted,
cryptography available and one-shot plus desktop synchronization supported.
The installed 0.15.2 runtime reported `cryptography_missing`; it remains usable
for the base monitor but must receive the declared `sync` extra before the
physical synchronization E2E. No identity, peer, production credential,
listener, external endpoint or network request was created by this session.

Python 3.10 passed all 543 tests in the host matrix. The host's Python 3.11
initially failed synchronization imports because that interpreter lacked the
declared optional `cryptography` dependency; an isolated Python 3.11 venv
installed with `.[dev]` then passed all 543 tests. The complete Python 3.12
quality gate also passed. This is an environment dependency distinction, not a
code-regression waiver.
