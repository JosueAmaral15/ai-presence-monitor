from __future__ import annotations

import sqlite3
import stat
import tempfile
import threading
import unittest
from pathlib import Path

from ai_presence_monitor.sync_crypto import (
    DevicePrivateIdentity,
    derive_sync_record_id,
    seal_sync_record,
)
from ai_presence_monitor.sync_relay import RelayConflictError, RelayPolicy, RelayService
from ai_presence_monitor.sync_relay_sqlite import (
    RelayStorageError,
    SQLiteRelayRepository,
)


class SQLiteRelayRepositoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.path = self.root / "relay" / "relay.db"
        self.sender = DevicePrivateIdentity.generate()
        self.recipient = DevicePrivateIdentity.generate()

    def envelope(self, suffix: str, content: bytes | None = None):
        return seal_sync_record(
            content or f"private relay content {suffix}".encode(),
            record_id=derive_sync_record_id(
                self.sender.device_id,
                f"message-{suffix}",
            ),
            sender=self.sender,
            recipient=self.recipient.public_identity(),
            created_at_ms=1_000,
        )

    def test_service_state_survives_restart_and_preserves_semantics(self) -> None:
        first = self.envelope("one")
        second = self.envelope("two")
        initial = RelayService(
            SQLiteRelayRepository(self.path),
            policy=RelayPolicy(retention_seconds=10),
        )
        stored_first = initial.upload(
            authenticated_device_id=self.sender.device_id,
            envelope=first,
            now_ms=2_000,
        )
        stored_second = initial.upload(
            authenticated_device_id=self.sender.device_id,
            envelope=second,
            now_ms=2_100,
        )

        restarted = RelayService(
            SQLiteRelayRepository(self.path),
            policy=RelayPolicy(retention_seconds=10),
        )
        page = restarted.pull(
            authenticated_device_id=self.recipient.device_id,
            limit=1,
            now_ms=3_000,
        )
        next_page = restarted.pull(
            authenticated_device_id=self.recipient.device_id,
            cursor=page.next_cursor,
            limit=1,
            now_ms=3_000,
        )

        self.assertEqual(page.items, (stored_first,))
        self.assertEqual(next_page.items, (stored_second,))
        self.assertTrue(
            restarted.acknowledge(
                authenticated_device_id=self.recipient.device_id,
                record_id=first.record_id,
                now_ms=3_100,
            )
        )
        self.assertEqual(
            restarted.pull(
                authenticated_device_id=self.recipient.device_id,
                now_ms=3_200,
            ).items,
            (stored_second,),
        )
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)

    def test_duplicate_is_idempotent_and_conflict_remains_detectable(self) -> None:
        service = RelayService(SQLiteRelayRepository(self.path))
        envelope = self.envelope("same")
        first = service.upload(
            authenticated_device_id=self.sender.device_id,
            envelope=envelope,
            now_ms=2_000,
        )
        repeated = service.upload(
            authenticated_device_id=self.sender.device_id,
            envelope=envelope,
            now_ms=2_100,
        )

        self.assertEqual(first, repeated)
        with self.assertRaisesRegex(RelayConflictError, "different ciphertext"):
            service.upload(
                authenticated_device_id=self.sender.device_id,
                envelope=self.envelope("same"),
                now_ms=2_200,
            )

    def test_recipient_quota_is_atomic_across_repository_instances(self) -> None:
        SQLiteRelayRepository(self.path)
        barrier = threading.Barrier(2)
        results = []
        failures = []

        def insert(suffix: str) -> None:
            try:
                repository = SQLiteRelayRepository(self.path)
                barrier.wait()
                results.append(
                    repository.add_if_capacity(
                        self.envelope(suffix),
                        uploaded_at_ms=2_000,
                        expires_at_ms=12_000,
                        max_active=1,
                    )
                )
            except Exception as exc:  # pragma: no cover - asserted below
                failures.append(exc)

        threads = [
            threading.Thread(target=insert, args=("one",)),
            threading.Thread(target=insert, args=("two",)),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)

        self.assertFalse(failures)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(sum(result is not None for result in results), 1)
        visible = SQLiteRelayRepository(self.path).list_active(
            self.recipient.device_id,
            after_sequence=0,
            limit=10,
            now_ms=3_000,
        )
        self.assertEqual(len(visible), 1)

    def test_retention_purge_keeps_sequence_monotonic(self) -> None:
        repository = SQLiteRelayRepository(self.path)
        first = repository.add_if_capacity(
            self.envelope("old"),
            uploaded_at_ms=2_000,
            expires_at_ms=3_000,
            max_active=10,
        )
        self.assertIsNotNone(first)
        self.assertEqual(repository.purge_expired(now_ms=3_000), 1)

        second = repository.add_if_capacity(
            self.envelope("new"),
            uploaded_at_ms=4_000,
            expires_at_ms=5_000,
            max_active=10,
        )

        assert first is not None and second is not None
        self.assertGreater(second.sequence, first.sequence)

    def test_ciphertext_database_excludes_plaintext_fixture(self) -> None:
        marker = b"PLAINTEXT-MUST-NOT-REACH-DURABLE-RELAY"
        RelayService(SQLiteRelayRepository(self.path)).upload(
            authenticated_device_id=self.sender.device_id,
            envelope=self.envelope("private", marker),
            now_ms=2_000,
        )

        self.assertNotIn(marker, self.path.read_bytes())

    def test_unsafe_schema_and_tampered_routing_fail_closed(self) -> None:
        repository = SQLiteRelayRepository(self.path)
        envelope = self.envelope("tamper")
        repository.add_if_capacity(
            envelope,
            uploaded_at_ms=2_000,
            expires_at_ms=3_000,
            max_active=10,
        )
        with sqlite3.connect(self.path) as conn:
            conn.execute(
                "UPDATE relay_envelopes SET sender_device_id = ?",
                (self.recipient.device_id,),
            )

        with self.assertRaisesRegex(RelayStorageError, "inconsistent"):
            repository.get(envelope.record_id, envelope.recipient_device_id)

        unsupported = self.root / "unsupported.db"
        with sqlite3.connect(unsupported) as conn:
            conn.execute("PRAGMA user_version = 99")
        unsupported.chmod(0o600)
        with self.assertRaisesRegex(RelayStorageError, "Unsupported"):
            SQLiteRelayRepository(unsupported)

        unsafe = self.root / "unsafe.db"
        unsafe.write_text("")
        unsafe.chmod(0o644)
        with self.assertRaisesRegex(RelayStorageError, "permissions"):
            SQLiteRelayRepository(unsafe)

        malformed = self.root / "malformed.db"
        with sqlite3.connect(malformed) as conn:
            conn.execute("CREATE TABLE relay_envelopes (sequence INTEGER)")
        malformed.chmod(0o600)
        with self.assertRaisesRegex(RelayStorageError, "columns"):
            SQLiteRelayRepository(malformed)

        weak = self.root / "weak.db"
        with sqlite3.connect(weak) as conn:
            conn.execute(
                """
                CREATE TABLE relay_envelopes (
                    sequence INTEGER PRIMARY KEY,
                    record_id TEXT NOT NULL,
                    recipient_device_id TEXT NOT NULL,
                    sender_device_id TEXT NOT NULL,
                    envelope_json TEXT NOT NULL,
                    uploaded_at_ms INTEGER NOT NULL,
                    expires_at_ms INTEGER NOT NULL,
                    acknowledged_at_ms INTEGER
                )
                """
            )
        weak.chmod(0o600)
        with self.assertRaisesRegex(RelayStorageError, "constraint"):
            SQLiteRelayRepository(weak)

        broad_parent = self.root / "broad"
        broad_parent.mkdir(mode=0o755)
        broad_parent.chmod(0o755)
        with self.assertRaisesRegex(RelayStorageError, "unsafe"):
            SQLiteRelayRepository(broad_parent / "relay.db")


if __name__ == "__main__":
    unittest.main()
