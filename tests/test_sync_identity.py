from __future__ import annotations

import base64
import json
import os
import stat
import tempfile
import unittest
from pathlib import Path

from ai_presence_monitor.sync_crypto import DevicePrivateIdentity
from ai_presence_monitor.sync_identity import (
    EncryptedDeviceIdentityStore,
    IdentityAlreadyExistsError,
    IdentityAuthenticationError,
    ScryptParameters,
    SyncIdentityError,
    TrustedPeerStore,
    UnsafeIdentityPathError,
    device_safety_fingerprint,
)

TEST_SCRYPT = ScryptParameters(n=2**10, r=8, p=1)
PASSPHRASE = "correct horse battery staple"


class SyncIdentityTests(unittest.TestCase):
    def test_encrypted_identity_round_trip_is_private_and_non_destructive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sync" / "device.json"
            store = EncryptedDeviceIdentityStore(path, parameters=TEST_SCRYPT)

            created = store.create(PASSPHRASE)
            loaded = store.load(PASSPHRASE)

            self.assertEqual(loaded, created)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            content = path.read_text()
            self.assertNotIn(created.encryption_private_key.hex(), content)
            self.assertNotIn(created.signing_private_key.hex(), content)
            self.assertNotIn(
                base64.urlsafe_b64encode(created.encryption_private_key)
                .rstrip(b"=")
                .decode(),
                content,
            )
            self.assertNotIn(
                base64.urlsafe_b64encode(created.signing_private_key)
                .rstrip(b"=")
                .decode(),
                content,
            )
            with self.assertRaises(IdentityAlreadyExistsError):
                store.create(PASSPHRASE)

    def test_wrong_passphrase_and_ciphertext_tamper_fail_authentication(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "device.json"
            store = EncryptedDeviceIdentityStore(path, parameters=TEST_SCRYPT)
            store.create(PASSPHRASE)

            with self.assertRaises(IdentityAuthenticationError):
                store.load("incorrect passphrase value")

            document = json.loads(path.read_text())
            ciphertext = document["ciphertext"]
            document["ciphertext"] = ("A" if ciphertext[0] != "A" else "B") + ciphertext[1:]
            path.write_text(json.dumps(document))
            path.chmod(0o600)
            with self.assertRaises(IdentityAuthenticationError):
                store.load(PASSPHRASE)

    def test_weak_passphrase_unsafe_permissions_and_symlink_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "device.json"
            store = EncryptedDeviceIdentityStore(path, parameters=TEST_SCRYPT)
            with self.assertRaisesRegex(SyncIdentityError, "at least"):
                store.create("short")

            store.create(PASSPHRASE)
            path.chmod(0o644)
            with self.assertRaises(UnsafeIdentityPathError):
                store.load(PASSPHRASE)

            real = root / "real.json"
            path.rename(real)
            path.symlink_to(real)
            with self.assertRaises(UnsafeIdentityPathError):
                store.load(PASSPHRASE)

    def test_peer_registry_is_idempotent_and_revocation_is_terminal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trusted-peers.json"
            store = TrustedPeerStore(path)
            identity = DevicePrivateIdentity.generate().public_identity()

            approved = store.approve(identity, display_name="Notebook", now_ms=100)
            duplicate = store.approve(identity, display_name="Changed", now_ms=200)
            revoked = store.revoke(identity.device_id, now_ms=300)

            self.assertEqual(approved, duplicate)
            self.assertFalse(revoked.active)
            self.assertEqual(store.list_peers(include_revoked=False), ())
            self.assertEqual(store.get(identity.device_id), revoked)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            with self.assertRaisesRegex(SyncIdentityError, "new device identity"):
                store.approve(identity, display_name="Notebook", now_ms=400)

    def test_same_device_id_cannot_replace_keys_and_fingerprint_is_stable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = TrustedPeerStore(Path(tmp) / "peers.json")
            first = DevicePrivateIdentity.generate().public_identity()
            other = DevicePrivateIdentity.generate().public_identity()
            substituted = type(first)(
                device_id=first.device_id,
                encryption_public_key=other.encryption_public_key,
                signing_public_key=other.signing_public_key,
            )
            store.approve(first, display_name="PC", now_ms=100)

            with self.assertRaisesRegex(SyncIdentityError, "different public keys"):
                store.approve(substituted, display_name="PC", now_ms=200)
            self.assertEqual(device_safety_fingerprint(first), device_safety_fingerprint(first))
            self.assertNotEqual(device_safety_fingerprint(first), device_safety_fingerprint(other))

    def test_registry_rejects_duplicate_or_broadly_readable_records(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "peers.json"
            identity = DevicePrivateIdentity.generate().public_identity()
            peer = {
                "identity": identity.to_dict(),
                "display_name": "PC",
                "approved_at_ms": 1,
                "revoked_at_ms": None,
            }
            path.write_text(json.dumps({"version": 1, "peers": [peer, peer]}))
            os.chmod(path, 0o600)
            with self.assertRaisesRegex(SyncIdentityError, "duplicates"):
                TrustedPeerStore(path).list_peers()
            path.chmod(0o640)
            with self.assertRaises(UnsafeIdentityPathError):
                TrustedPeerStore(path).list_peers()

    def test_unbounded_kdf_metadata_is_rejected_before_derivation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "device.json"
            store = EncryptedDeviceIdentityStore(path, parameters=TEST_SCRYPT)
            store.create(PASSPHRASE)
            document = json.loads(path.read_text())
            document["kdf"]["n"] = 2**20
            path.write_text(json.dumps(document))
            path.chmod(0o600)

            with self.assertRaisesRegex(SyncIdentityError, "exceeds"):
                store.load(PASSPHRASE)


if __name__ == "__main__":
    unittest.main()
