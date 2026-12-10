from __future__ import annotations

import base64
import json
import stat
import tempfile
import unittest
from pathlib import Path

from ai_presence_monitor.sync_relay_profile import (
    EncryptedRelayProfileStore,
    RelayProfileAlreadyExistsError,
    RelayProfileAuthenticationError,
    RelayProfileKdf,
    SyncRelayProfile,
    UnsafeRelayProfilePathError,
)


class EncryptedRelayProfileStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.path = self.root / "private" / "relay-profile.json"
        self.store = EncryptedRelayProfileStore(
            self.path,
            parameters=RelayProfileKdf(n=2**10, r=8, p=1),
        )
        self.profile = SyncRelayProfile(
            origin="https://relay.example.test",
            device_id="a" * 32,
            token="apm1_" + "B" * 43,
        )
        self.passphrase = "correct horse battery staple"

    def test_round_trip_encrypts_complete_profile_and_uses_private_permissions(self) -> None:
        self.store.save(self.profile, self.passphrase)

        self.assertEqual(self.store.load(self.passphrase), self.profile)
        raw = self.path.read_text(encoding="utf-8")
        self.assertNotIn(self.profile.origin, raw)
        self.assertNotIn(self.profile.device_id, raw)
        self.assertNotIn(self.profile.token, raw)
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.path.parent.stat().st_mode), 0o700)

    def test_wrong_passphrase_and_tamper_fail_closed(self) -> None:
        self.store.save(self.profile, self.passphrase)
        with self.assertRaises(RelayProfileAuthenticationError):
            self.store.load("incorrect passphrase")

        document = json.loads(self.path.read_text(encoding="utf-8"))
        encoded = document["ciphertext"]
        ciphertext = bytearray(
            base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
        )
        ciphertext[len(ciphertext) // 2] ^= 1
        document["ciphertext"] = base64.urlsafe_b64encode(ciphertext).rstrip(
            b"="
        ).decode("ascii")
        self.path.write_text(json.dumps(document), encoding="utf-8")
        self.path.chmod(0o600)
        with self.assertRaises(RelayProfileAuthenticationError):
            self.store.load(self.passphrase)

    def test_existing_profile_requires_explicit_replacement(self) -> None:
        self.store.save(self.profile, self.passphrase)
        replacement = SyncRelayProfile(
            origin="https://new-relay.example.test",
            device_id=self.profile.device_id,
            token="apm1_" + "C" * 43,
        )

        with self.assertRaises(RelayProfileAlreadyExistsError):
            self.store.save(replacement, self.passphrase)
        self.store.save(replacement, self.passphrase, replace_existing=True)

        self.assertEqual(self.store.load(self.passphrase), replacement)

    def test_symlink_and_open_permissions_are_rejected(self) -> None:
        target = self.root / "target.json"
        target.write_text("{}", encoding="utf-8")
        target.chmod(0o600)
        self.path.parent.mkdir(mode=0o700)
        self.path.symlink_to(target)
        with self.assertRaises(UnsafeRelayProfilePathError):
            self.store.load(self.passphrase)

        self.path.unlink()
        self.path.write_text("{}", encoding="utf-8")
        self.path.chmod(0o644)
        with self.assertRaises(UnsafeRelayProfilePathError):
            self.store.load(self.passphrase)

    def test_remove_unlinks_only_valid_private_profile(self) -> None:
        self.store.save(self.profile, self.passphrase)

        self.store.remove()

        self.assertFalse(self.path.exists())

    def test_atomic_failure_does_not_leave_temporary_file(self) -> None:
        self.store.save(self.profile, self.passphrase)
        with self.assertRaises(RelayProfileAlreadyExistsError):
            self.store.save(self.profile, self.passphrase)
        self.assertEqual(
            [item.name for item in self.path.parent.iterdir()],
            [self.path.name],
        )


if __name__ == "__main__":
    unittest.main()
