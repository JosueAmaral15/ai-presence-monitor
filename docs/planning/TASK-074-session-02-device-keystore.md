# Task 074 - Session 02: Device Keystore and Trusted Peers

## TL;DR

Persist one device identity in a passphrase-encrypted file outside the project,
and persist approved peer public keys in a revocable registry. No relay or
pairing network exchange is enabled in this session.

## Deliverables

1. Add an encrypted device identity store with atomic writes and restrictive
   permissions.
2. Derive the file-encryption key from the user passphrase with scrypt.
3. Encrypt the private identity with AES-256-GCM and authenticated metadata.
4. Reject weak passphrases, symlinks, broad file permissions, malformed files,
   wrong passphrases and modified ciphertext.
5. Add a trusted-peer registry containing public identities, approval time,
   display name and optional revocation time.
6. Never persist a private key, passphrase or pairing secret in SQLite,
   project files, logs or command output.

## Parameters

Production keystores use scrypt `N=2^15`, `r=8`, `p=3`, one of the equivalent
minimum configurations documented by the OWASP Password Storage Cheat Sheet.
Tests use smaller injected parameters so the suite remains bounded. A random
128-bit salt and random 96-bit AES-GCM nonce are generated for every new file.

References:

- <https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html>
- <https://cryptography.io/en/stable/hazmat/primitives/aead/>

## Files

- `src/ai_presence_monitor/sync_identity.py`
- `tests/test_sync_identity.py`
- security and architecture records

## Validation

```bash
PYTHONPATH=src:tests python -m unittest tests.test_sync_identity -v
```

Then run the complete quality gate.

## Risks

- Passphrase compromise permits decryption of the local private identity.
- A process running as the same OS user can replace both files; the registry is
  a local trust boundary, not hardware-backed attestation.
- Concurrent peer-registry writers are not enabled in this phase; the future
  synchronization service must serialize registry mutation explicitly.
- An unlocked in-memory key can be read by a sufficiently privileged local
  attacker.
- Losing both the key file and passphrase makes old recipient-specific records
  unrecoverable by design.

## Rollback

The feature remains unused by runtime services. Revert the session commit and
remove only test keystores created by the operator. Never delete a real
identity file automatically because encrypted remote records may depend on it.

## Completion checklist

- [x] Focused identity tests pass.
- [x] Existing cryptographic and chat tests remain green.
- [x] Full quality gate passes.
- [x] No secret is created in the repository or SQLite database.
- [x] Session ends with a separate commit on the COM branch.

## Validation record

Seven focused identity tests and the combined 25 synchronization/chat tests
passed. The complete quality gate passed 431 tests directly and under coverage,
with 87% total coverage. Ruff, mypy, shell syntax, sdist/wheel build and diff
checks passed. Tests used only temporary directories; no real identity,
passphrase, registry, database row or network request was created.
