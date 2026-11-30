from __future__ import annotations

import sqlite3
import stat
import tempfile
import unittest
from pathlib import Path

from ai_presence_monitor.store import PresenceStore
from ai_presence_monitor.sync_crypto import (
    DevicePrivateIdentity,
    SyncReplayError,
    seal_sync_record,
)
from ai_presence_monitor.sync_identity import TrustedPeerStore
from ai_presence_monitor.sync_journal import (
    SyncJournal,
    SyncJournalError,
    UntrustedSyncSenderError,
)
from ai_presence_monitor.sync_records import SyncChatRecord, SyncRecordError


class SyncJournalTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.sender = DevicePrivateIdentity.generate()
        self.recipient = DevicePrivateIdentity.generate()
        self.sender_peers = TrustedPeerStore(self.root / "sender-peers.json")
        self.sender_peer = self.sender_peers.approve(
            self.recipient.public_identity(),
            display_name="Recipient notebook",
            now_ms=1,
        )
        self.recipient_peers = TrustedPeerStore(self.root / "recipient-peers.json")
        self.recipient_peers.approve(
            self.sender.public_identity(),
            display_name="Sender PC",
            now_ms=1,
        )
        store = PresenceStore(self.root / "presence.db")
        conversation = store.get_or_create_conversation(
            worker_id="computer:codex:project=example",
            agent_name="Codex",
            session_id="session-example",
            now=1.0,
        )
        message = store.append_agent_message(
            conversation_id=conversation.conversation_id,
            role="agent",
            direction="from_agent",
            transport="local",
            content="private synchronized content",
            state="published",
            now=2.0,
        )
        self.record = SyncChatRecord.from_chat(
            conversation,
            message,
            origin_device_id=self.sender.device_id,
        )

    def test_outbox_is_private_idempotent_and_survives_restart(self) -> None:
        path = self.root / "sender-sync.db"
        journal = SyncJournal(path)

        first = journal.enqueue(
            self.record,
            sender=self.sender,
            recipient_device_ids=[self.recipient.device_id],
            peers=self.sender_peers,
            now_ms=3_000,
        )[0]
        repeated = journal.enqueue(
            self.record,
            sender=self.sender,
            recipient_device_ids=[self.recipient.device_id],
            peers=self.sender_peers,
            now_ms=4_000,
        )[0]

        self.assertEqual(first.envelope, repeated.envelope)
        self.assertNotIn(self.record.content, first.envelope.to_json())
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        restarted = SyncJournal(path)
        self.assertEqual(restarted.list_pending(peers=self.sender_peers), (first,))

        uploaded = restarted.mark_uploaded(
            first.record_id,
            first.recipient_device_id,
            receipt_id="relay-receipt-1",
            now_ms=5_000,
        )
        same = restarted.mark_uploaded(
            first.record_id,
            first.recipient_device_id,
            receipt_id="relay-receipt-1",
            now_ms=6_000,
        )
        self.assertEqual(uploaded, same)
        self.assertEqual(restarted.list_pending(peers=self.sender_peers), ())
        with self.assertRaisesRegex(SyncJournalError, "conflicting"):
            restarted.mark_uploaded(
                first.record_id,
                first.recipient_device_id,
                receipt_id="another-receipt",
            )

    def test_two_device_import_is_idempotent_and_survives_restart(self) -> None:
        sender_journal = SyncJournal(self.root / "sender.db")
        recipient_path = self.root / "recipient.db"
        envelope = sender_journal.enqueue(
            self.record,
            sender=self.sender,
            recipient_device_ids=[self.recipient.device_id],
            peers=self.sender_peers,
            now_ms=3_000,
        )[0].envelope

        imported = SyncJournal(recipient_path).import_envelope(
            envelope,
            recipient=self.recipient,
            peers=self.recipient_peers,
            now_ms=4_000,
        )

        self.assertEqual(imported, self.record)
        restarted = SyncJournal(recipient_path)
        self.assertEqual(
            restarted.list_imported(
                recipient=self.recipient,
                peers=self.recipient_peers,
            ),
            (self.record,),
        )
        with self.assertRaisesRegex(SyncReplayError, "already imported"):
            restarted.import_envelope(
                envelope,
                recipient=self.recipient,
                peers=self.recipient_peers,
            )

    def test_schema_one_migrates_without_losing_unmerged_inbox(self) -> None:
        envelope = SyncJournal(self.root / "sender.db").enqueue(
            self.record,
            sender=self.sender,
            recipient_device_ids=[self.recipient.device_id],
            peers=self.sender_peers,
            now_ms=3_000,
        )[0].envelope
        path = self.root / "schema-one.db"
        with sqlite3.connect(path) as conn:
            conn.executescript(
                """
                CREATE TABLE sync_outbox (
                    record_id TEXT NOT NULL,
                    recipient_device_id TEXT NOT NULL,
                    envelope_json TEXT NOT NULL,
                    state TEXT NOT NULL CHECK (state IN ('pending', 'uploaded')),
                    receipt_id TEXT,
                    created_at_ms INTEGER NOT NULL,
                    updated_at_ms INTEGER NOT NULL,
                    PRIMARY KEY (record_id, recipient_device_id)
                );
                CREATE TABLE sync_inbox (
                    record_id TEXT PRIMARY KEY,
                    sender_device_id TEXT NOT NULL,
                    envelope_json TEXT NOT NULL,
                    imported_at_ms INTEGER NOT NULL
                );
                PRAGMA user_version = 1;
                """
            )
            conn.execute(
                "INSERT INTO sync_inbox VALUES (?, ?, ?, ?)",
                (
                    self.record.record_id,
                    self.sender.device_id,
                    envelope.to_json(),
                    4_000,
                ),
            )
        path.chmod(0o600)

        migrated = SyncJournal(path)

        with sqlite3.connect(path) as conn:
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            columns = {
                row[1] for row in conn.execute("PRAGMA table_info(sync_inbox)")
            }
        self.assertEqual(version, 2)
        self.assertIn("merged_at_ms", columns)
        self.assertEqual(
            migrated.list_unmerged(
                recipient=self.recipient,
                peers=self.recipient_peers,
            ),
            (self.record,),
        )
        self.assertEqual(migrated.mark_merged(self.record.record_id, now_ms=5_000), 5_000)
        self.assertEqual(migrated.mark_merged(self.record.record_id, now_ms=6_000), 5_000)
        self.assertEqual(
            migrated.list_unmerged(
                recipient=self.recipient,
                peers=self.recipient_peers,
            ),
            (),
        )

    def test_untrusted_revoked_and_malformed_sender_input_fail_closed(self) -> None:
        envelope = SyncJournal(self.root / "sender.db").enqueue(
            self.record,
            sender=self.sender,
            recipient_device_ids=[self.recipient.device_id],
            peers=self.sender_peers,
        )[0].envelope
        empty_peers = TrustedPeerStore(self.root / "empty-peers.json")
        inbox = SyncJournal(self.root / "inbox.db")

        with self.assertRaises(UntrustedSyncSenderError):
            inbox.import_envelope(
                envelope,
                recipient=self.recipient,
                peers=empty_peers,
            )

        self.recipient_peers.revoke(self.sender.device_id, now_ms=10)
        with self.assertRaises(UntrustedSyncSenderError):
            inbox.import_envelope(
                envelope,
                recipient=self.recipient,
                peers=self.recipient_peers,
            )

        active_peers = TrustedPeerStore(self.root / "active-peers.json")
        active_peers.approve(
            self.sender.public_identity(),
            display_name="Sender PC",
            now_ms=1,
        )
        malformed = seal_sync_record(
            b"not a sync record",
            record_id=self.record.record_id,
            sender=self.sender,
            recipient=self.recipient.public_identity(),
        )
        with self.assertRaises(SyncRecordError):
            inbox.import_envelope(
                malformed,
                recipient=self.recipient,
                peers=active_peers,
            )
        self.assertEqual(
            inbox.list_imported(recipient=self.recipient, peers=active_peers),
            (),
        )

        self.sender_peers.revoke(self.recipient.device_id, now_ms=20)
        self.assertEqual(
            SyncJournal(self.root / "sender.db").list_pending(
                peers=self.sender_peers,
            ),
            (),
        )
        with self.assertRaisesRegex(SyncJournalError, "active trusted peer"):
            SyncJournal(self.root / "revoked-outbox.db").enqueue(
                self.record,
                sender=self.sender,
                recipient_device_ids=[self.recipient.device_id],
                peers=self.sender_peers,
            )


if __name__ == "__main__":
    unittest.main()
