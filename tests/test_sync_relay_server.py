from __future__ import annotations

import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ai_presence_monitor.sync_relay_admin import (
    RelayAdministrationError,
    issue_relay_credential,
    revoke_relay_credential,
)
from ai_presence_monitor.sync_relay_auth import SQLiteRelayCredentialStore
from ai_presence_monitor.sync_relay_http import RelayHttpApplication
from ai_presence_monitor.sync_relay_server import (
    RELAY_STATE_DIR_ENV,
    RelayServerConfigurationError,
    create_relay_application,
    create_relay_application_from_environment,
    initialize_relay_server,
)


class SyncRelayServerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.root = self.base / "relay-server"
        self.output_dir = self.base / "transfer"
        self.device_id = "a" * 32

    def test_initialization_creates_private_stores_and_application(self) -> None:
        paths = initialize_relay_server(self.root)

        self.assertEqual(stat.S_IMODE(self.root.stat().st_mode), 0o700)
        for path in (paths.envelopes, paths.credentials, paths.rate_limits):
            self.assertTrue(path.is_file())
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertIsInstance(create_relay_application(self.root), RelayHttpApplication)

    def test_environment_factory_requires_absolute_private_root(self) -> None:
        with patch.dict(
            os.environ,
            {RELAY_STATE_DIR_ENV: str(self.root)},
        ):
            self.assertIsInstance(
                create_relay_application_from_environment(),
                RelayHttpApplication,
            )
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(
                RelayServerConfigurationError,
                RELAY_STATE_DIR_ENV,
            ):
                create_relay_application_from_environment()

    def test_relative_root_is_rejected(self) -> None:
        with self.assertRaisesRegex(
            RelayServerConfigurationError,
            "absolute path",
        ):
            initialize_relay_server(Path("relative-relay"))

    def test_unsafe_existing_root_is_rejected(self) -> None:
        self.root.mkdir(mode=0o755)
        os.chmod(self.root, 0o755)

        with self.assertRaisesRegex(
            RelayServerConfigurationError,
            "permissions are unsafe",
        ):
            initialize_relay_server(self.root)

    def test_issue_writes_one_private_file_and_revoke_disables_token(self) -> None:
        output = self.output_dir / "phone.token"
        issued = issue_relay_credential(
            root=self.root,
            device_id=self.device_id,
            label="Phone",
            output=output,
        )

        self.assertEqual(stat.S_IMODE(output.stat().st_mode), 0o600)
        self.assertEqual(output.read_text(encoding="utf-8").strip(), issued.token)
        store = SQLiteRelayCredentialStore(self.root / "auth" / "credentials.db")
        self.assertEqual(store.authenticate(issued.token).device_id, self.device_id)

        credential_id = revoke_relay_credential(
            root=self.root,
            credential_id=issued.credential.credential_id,
        )
        self.assertEqual(credential_id, issued.credential.credential_id)
        self.assertFalse(store.get_active(self.device_id))

    def test_existing_output_is_not_replaced_and_credential_is_revoked(self) -> None:
        self.output_dir.mkdir(mode=0o700)
        output = self.output_dir / "phone.token"
        output.write_text("preserve\n", encoding="utf-8")
        os.chmod(output, 0o600)

        with self.assertRaisesRegex(
            RelayAdministrationError,
            "already exists",
        ):
            issue_relay_credential(
                root=self.root,
                device_id=self.device_id,
                label="Phone",
                output=output,
            )

        self.assertEqual(output.read_text(encoding="utf-8"), "preserve\n")
        store = SQLiteRelayCredentialStore(self.root / "auth" / "credentials.db")
        self.assertIsNone(store.get_active(self.device_id))


if __name__ == "__main__":
    unittest.main()
