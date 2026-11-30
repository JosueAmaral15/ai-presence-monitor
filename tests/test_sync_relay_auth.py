from __future__ import annotations

import sqlite3
import stat
import tempfile
import threading
import unittest
from pathlib import Path

from ai_presence_monitor.sync_crypto import DevicePrivateIdentity
from ai_presence_monitor.sync_relay_auth import (
    RelayAuthenticationError,
    RelayCredentialConflictError,
    RelayCredentialError,
    SQLiteRelayCredentialStore,
)


class SQLiteRelayCredentialStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.path = self.root / "auth" / "credentials.db"
        self.device = DevicePrivateIdentity.generate()

    def test_issue_authenticate_and_restart_store_only_hash(self) -> None:
        store = SQLiteRelayCredentialStore(self.path)

        issued = store.issue(
            self.device.device_id,
            label="Office PC",
            now_ms=1_000,
        )
        authenticated = SQLiteRelayCredentialStore(self.path).authenticate(
            issued.token
        )

        self.assertEqual(authenticated, issued.credential)
        self.assertEqual(authenticated.device_id, self.device.device_id)
        self.assertNotIn(issued.token.encode(), self.path.read_bytes())
        self.assertEqual(len(issued.token.removeprefix("apm1_")), 43)
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)

    def test_wrong_malformed_and_revoked_tokens_fail_generically(self) -> None:
        store = SQLiteRelayCredentialStore(self.path)
        issued = store.issue(self.device.device_id, label="Office PC", now_ms=1_000)

        for token in ("invalid", "apm1_" + "A" * 43):
            with self.subTest(token=token), self.assertRaisesRegex(
                RelayAuthenticationError,
                "invalid or revoked",
            ):
                store.authenticate(token)

        revoked = store.revoke(issued.credential.credential_id, now_ms=2_000)
        self.assertFalse(revoked.active)
        with self.assertRaisesRegex(
            RelayAuthenticationError,
            "invalid or revoked",
        ):
            store.authenticate(issued.token)

    def test_rotation_revokes_old_token_and_survives_restart(self) -> None:
        store = SQLiteRelayCredentialStore(self.path)
        original = store.issue(
            self.device.device_id,
            label="Office PC",
            now_ms=1_000,
        )

        replacement = store.rotate(
            self.device.device_id,
            label="Office PC rotated",
            now_ms=2_000,
        )
        restarted = SQLiteRelayCredentialStore(self.path)

        with self.assertRaises(RelayAuthenticationError):
            restarted.authenticate(original.token)
        self.assertEqual(
            restarted.authenticate(replacement.token),
            replacement.credential,
        )
        self.assertEqual(
            restarted.get_active(self.device.device_id),
            replacement.credential,
        )

    def test_concurrent_issue_allows_one_active_credential(self) -> None:
        SQLiteRelayCredentialStore(self.path)
        barrier = threading.Barrier(2)
        issued = []
        conflicts = []
        failures = []

        def issue(label: str) -> None:
            try:
                store = SQLiteRelayCredentialStore(self.path)
                barrier.wait()
                issued.append(
                    store.issue(self.device.device_id, label=label, now_ms=1_000)
                )
            except RelayCredentialConflictError as exc:
                conflicts.append(exc)
            except Exception as exc:  # pragma: no cover - asserted below
                failures.append(exc)

        threads = [
            threading.Thread(target=issue, args=("PC one",)),
            threading.Thread(target=issue, args=("PC two",)),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)

        self.assertFalse(failures)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(len(issued), 1)
        self.assertEqual(len(conflicts), 1)
        active = SQLiteRelayCredentialStore(self.path).get_active(
            self.device.device_id
        )
        self.assertEqual(active, issued[0].credential)

    def test_duplicate_active_issue_and_missing_rotation_fail_closed(self) -> None:
        store = SQLiteRelayCredentialStore(self.path)
        store.issue(self.device.device_id, label="Office PC", now_ms=1_000)

        with self.assertRaises(RelayCredentialConflictError):
            store.issue(self.device.device_id, label="Duplicate", now_ms=2_000)
        with self.assertRaisesRegex(RelayCredentialError, "not found"):
            store.rotate(
                DevicePrivateIdentity.generate().device_id,
                label="Unknown",
                now_ms=2_000,
            )

    def test_unsafe_schema_permissions_and_tampering_fail_closed(self) -> None:
        store = SQLiteRelayCredentialStore(self.path)
        store.issue(self.device.device_id, label="Office PC", now_ms=1_000)
        with sqlite3.connect(self.path) as conn:
            conn.execute(
                "UPDATE relay_device_credentials SET label = ?",
                ("invalid\nlabel",),
            )
        with self.assertRaisesRegex(RelayCredentialError, "label"):
            store.get_active(self.device.device_id)

        unsupported = self.root / "unsupported.db"
        with sqlite3.connect(unsupported) as conn:
            conn.execute("PRAGMA user_version = 99")
        unsupported.chmod(0o600)
        with self.assertRaisesRegex(RelayCredentialError, "Unsupported"):
            SQLiteRelayCredentialStore(unsupported)

        unsafe = self.root / "unsafe.db"
        unsafe.write_text("")
        unsafe.chmod(0o644)
        with self.assertRaisesRegex(RelayCredentialError, "permissions"):
            SQLiteRelayCredentialStore(unsafe)

        weak = self.root / "weak.db"
        with sqlite3.connect(weak) as conn:
            conn.execute(
                """
                CREATE TABLE relay_device_credentials (
                    credential_id TEXT PRIMARY KEY,
                    device_id TEXT NOT NULL,
                    label TEXT NOT NULL,
                    token_hash TEXT NOT NULL,
                    created_at_ms INTEGER NOT NULL,
                    revoked_at_ms INTEGER
                )
                """
            )
        weak.chmod(0o600)
        with self.assertRaisesRegex(RelayCredentialError, "constraint"):
            SQLiteRelayCredentialStore(weak)

        broad_parent = self.root / "broad"
        broad_parent.mkdir(mode=0o755)
        broad_parent.chmod(0o755)
        with self.assertRaisesRegex(RelayCredentialError, "unsafe"):
            SQLiteRelayCredentialStore(broad_parent / "credentials.db")


if __name__ == "__main__":
    unittest.main()
