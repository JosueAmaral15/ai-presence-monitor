from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ai_presence_monitor.store import PresenceStore
from ai_presence_monitor.sync_crypto import DevicePrivateIdentity
from ai_presence_monitor.sync_identity import TrustedPeerStore
from ai_presence_monitor.sync_journal import SyncJournal
from ai_presence_monitor.sync_operations import SyncOperationError, enqueue_chat_message


class SyncOperationsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.store = PresenceStore(self.root / "presence.db")
        self.journal = SyncJournal(self.root / "journal.db")
        self.identity = DevicePrivateIdentity.generate()
        self.recipient = DevicePrivateIdentity.generate()
        self.peers = TrustedPeerStore(self.root / "peers.json")
        self.peers.approve(
            self.recipient.public_identity(),
            display_name="Notebook",
            now_ms=1,
        )
        self.conversation = self.store.get_or_create_conversation(
            worker_id="computer:codex:project=example",
            agent_name="codex",
            session_id="exact-session",
            now=1.0,
        )
        self.message = self.store.append_agent_message(
            conversation_id=self.conversation.conversation_id,
            role="agent",
            direction="from_agent",
            transport="discord",
            content="unique two-device marker",
            state="received",
            now=2.0,
        )

    def enqueue(self, message_id: str | None = None):
        return enqueue_chat_message(
            self.store,
            self.journal,
            identity=self.identity,
            peers=self.peers,
            worker_id=self.conversation.worker_id,
            agent_name=self.conversation.agent_name,
            session_id=self.conversation.session_id,
            message_id=message_id or self.message.message_id,
            recipient_device_ids=(self.recipient.device_id,),
        )

    def test_enqueue_is_idempotent_for_exact_scoped_message(self) -> None:
        first = self.enqueue()
        repeated = self.enqueue()

        self.assertEqual(first.record_id, repeated.record_id)
        self.assertEqual(first.recipient_count, 1)
        self.assertEqual(first.pending_count, 1)
        self.assertEqual(repeated.pending_count, 1)
        self.assertEqual(
            len(self.journal.list_pending(peers=self.peers)),
            1,
        )

    def test_wrong_scope_and_synchronized_import_fail_closed(self) -> None:
        with self.assertRaisesRegex(SyncOperationError, "current scope"):
            enqueue_chat_message(
                self.store,
                self.journal,
                identity=self.identity,
                peers=self.peers,
                worker_id="other-worker",
                agent_name="codex",
                session_id="exact-session",
                message_id=self.message.message_id,
                recipient_device_ids=(self.recipient.device_id,),
            )

        imported = self.store.append_agent_message(
            conversation_id=self.conversation.conversation_id,
            role="agent",
            direction="from_agent",
            transport="discord",
            content="already synchronized",
            state="received",
            correlation_kind="sync_record",
            correlation_id="a" * 64,
            now=3.0,
        )
        with self.assertRaisesRegex(SyncOperationError, "cannot be re-enqueued"):
            self.enqueue(imported.message_id)

    def test_revoked_recipient_is_rejected(self) -> None:
        self.peers.revoke(self.recipient.device_id, now_ms=2)

        with self.assertRaisesRegex(SyncOperationError, "not an active trusted peer"):
            self.enqueue()


if __name__ == "__main__":
    unittest.main()
