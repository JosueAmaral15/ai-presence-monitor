from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ai_presence_monitor.store import PresenceStore
from ai_presence_monitor.sync_crypto import DevicePrivateIdentity
from ai_presence_monitor.sync_identity import EncryptedDeviceIdentityStore
from ai_presence_monitor.sync_relay_profile import (
    EncryptedRelayProfileStore,
    SyncRelayProfile,
)
from ai_presence_monitor.sync_runtime import (
    SyncRuntimeError,
    SyncRuntimeFactory,
    SyncRuntimePaths,
)


class SyncRuntimeFactoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.paths = SyncRuntimePaths.for_user(
            config_dir=self.root / "config",
            state_dir=self.root / "state",
        )
        self.identity_passphrase = "identity passphrase for tests"
        self.profile_passphrase = "profile passphrase for tests"
        self.identity = DevicePrivateIdentity.generate()
        EncryptedDeviceIdentityStore(self.paths.identity).create(
            self.identity_passphrase,
            identity=self.identity,
        )

    def save_profile(self, device_id: str) -> None:
        EncryptedRelayProfileStore(self.paths.relay_profile).save(
            SyncRelayProfile(
                origin="https://relay.example.test",
                device_id=device_id,
                token="apm1_" + "D" * 43,
            ),
            self.profile_passphrase,
        )

    def test_factory_wires_runtime_without_performing_network_io(self) -> None:
        self.save_profile(self.identity.device_id)
        chat_store = PresenceStore(self.root / "presence.db")

        service = SyncRuntimeFactory(self.paths).build(
            chat_store=chat_store,
            identity_passphrase=self.identity_passphrase,
            relay_profile_passphrase=self.profile_passphrase,
        )

        self.assertEqual(service.engine.identity.device_id, self.identity.device_id)
        self.assertEqual(service.engine.relay.device_id, self.identity.device_id)
        self.assertEqual(service.engine.relay.base_url, "https://relay.example.test")
        self.assertTrue(self.paths.journal.is_file())

    def test_factory_rejects_profile_for_another_device(self) -> None:
        self.save_profile(DevicePrivateIdentity.generate().device_id)

        with self.assertRaisesRegex(SyncRuntimeError, "does not match"):
            SyncRuntimeFactory(self.paths).build(
                chat_store=PresenceStore(self.root / "presence.db"),
                identity_passphrase=self.identity_passphrase,
                relay_profile_passphrase=self.profile_passphrase,
            )

    def test_default_layout_separates_configuration_and_state(self) -> None:
        self.assertTrue(self.paths.identity.is_relative_to(self.root / "config"))
        self.assertTrue(self.paths.relay_profile.is_relative_to(self.root / "config"))
        self.assertTrue(self.paths.journal.is_relative_to(self.root / "state"))


if __name__ == "__main__":
    unittest.main()
