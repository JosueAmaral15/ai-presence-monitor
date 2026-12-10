from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ai_presence_monitor.store import PresenceStore
from ai_presence_monitor.sync_crypto import DevicePrivateIdentity
from ai_presence_monitor.sync_engine import SyncEngine
from ai_presence_monitor.sync_identity import TrustedPeerStore
from ai_presence_monitor.sync_journal import SyncJournal
from ai_presence_monitor.sync_records import SyncChatRecord
from ai_presence_monitor.sync_relay import InMemoryRelayRepository, RelayService
from ai_presence_monitor.sync_service import SyncApplicationService


class FailMarkOnceJournal:
    def __init__(self, delegate: SyncJournal):
        self.delegate = delegate
        self.failed = False

    def list_unmerged(self, **kwargs):
        return self.delegate.list_unmerged(**kwargs)

    def mark_merged(self, *args, **kwargs):
        if not self.failed:
            self.failed = True
            raise RuntimeError("simulated projection evidence failure")
        return self.delegate.mark_merged(*args, **kwargs)


class FailPullRelay:
    def __init__(self, delegate: RelayService):
        self.delegate = delegate

    def upload(self, **kwargs):
        return self.delegate.upload(**kwargs)

    def pull(self, **kwargs):
        raise RuntimeError("simulated relay failure")

    def acknowledge(self, **kwargs):
        return self.delegate.acknowledge(**kwargs)


class SyncApplicationServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.sender = DevicePrivateIdentity.generate()
        self.recipient = DevicePrivateIdentity.generate()
        self.sender_peers = TrustedPeerStore(self.root / "sender-peers.json")
        self.sender_peers.approve(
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
        source = PresenceStore(self.root / "source.db")
        conversation = source.get_or_create_conversation(
            worker_id="computer:codex:project=example",
            agent_name="Codex",
            session_id="session-example",
            title="Shared work",
            now=1.0,
        )
        message = source.append_agent_message(
            conversation_id=conversation.conversation_id,
            role="agent",
            direction="from_agent",
            transport="discord",
            content="cross-device message",
            state="published",
            now=2.0,
        )
        self.record = SyncChatRecord.from_chat(
            conversation,
            message,
            origin_device_id=self.sender.device_id,
        )
        self.sender_journal = SyncJournal(self.root / "sender-sync.db")
        self.recipient_journal = SyncJournal(self.root / "recipient-sync.db")
        self.sender_journal.enqueue(
            self.record,
            sender=self.sender,
            recipient_device_ids=[self.recipient.device_id],
            peers=self.sender_peers,
            now_ms=2_000,
        )
        self.relay = RelayService(InMemoryRelayRepository())
        self.target = PresenceStore(self.root / "target.db")

    def engine(self, *, journal=None, relay=None) -> SyncEngine:
        return SyncEngine(
            identity=self.recipient,
            peers=self.recipient_peers,
            journal=journal or self.recipient_journal,
            relay=relay or self.relay,
        )

    def push_source(self) -> None:
        SyncEngine(
            identity=self.sender,
            peers=self.sender_peers,
            journal=self.sender_journal,
            relay=self.relay,
        ).push_pending(now_ms=3_000)

    def service(
        self,
        *,
        journal=None,
        engine_journal=None,
        relay=None,
    ) -> SyncApplicationService:
        return SyncApplicationService(
            engine=self.engine(journal=engine_journal, relay=relay),
            journal=journal or self.recipient_journal,
            chat_store=self.target,
        )

    def assert_one_projection(self) -> None:
        merged = self.service().run_once(now_ms=8_000).merged
        self.assertEqual(merged, ())
        conversation = self.target.get_or_create_conversation(
            worker_id=self.record.worker_id,
            agent_name=self.record.agent_name,
            session_id=self.record.session_id,
            now=9.0,
        )
        messages = self.target.list_agent_messages(
            conversation_id=conversation.conversation_id,
        )
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].content, self.record.content)

    def test_run_once_pulls_merges_and_marks_projection(self) -> None:
        self.push_source()

        result = self.service().run_once(now_ms=4_000)

        self.assertEqual(result.pull.imported, (self.record,))
        self.assertEqual(len(result.merged), 1)
        self.assertTrue(result.merged[0].imported)
        self.assertEqual(
            self.recipient_journal.list_unmerged(
                recipient=self.recipient,
                peers=self.recipient_peers,
            ),
            (),
        )
        self.assert_one_projection()

    def test_restart_merges_durable_backlog_after_relay_ack(self) -> None:
        self.push_source()
        pulled = self.engine().pull_once(now_ms=4_000)
        self.assertEqual(pulled.imported, (self.record,))

        restarted = SyncJournal(self.root / "recipient-sync.db")
        result = self.service(
            journal=restarted,
            engine_journal=restarted,
        ).run_once(now_ms=5_000)

        self.assertEqual(len(result.merged), 1)
        self.assertEqual(result.pull.imported, ())
        self.assert_one_projection()

    def test_retry_repairs_projection_marker_without_duplicate_chat_message(self) -> None:
        self.push_source()
        self.engine().pull_once(now_ms=4_000)
        uncertain = FailMarkOnceJournal(self.recipient_journal)

        with self.assertRaisesRegex(RuntimeError, "projection evidence"):
            self.service(journal=uncertain).run_once(now_ms=5_000)
        result = self.service().run_once(now_ms=6_000)

        self.assertEqual(len(result.merged), 1)
        self.assertFalse(result.merged[0].imported)
        self.assert_one_projection()

    def test_durable_backlog_is_merged_before_relay_failure(self) -> None:
        self.push_source()
        self.engine().pull_once(now_ms=4_000)

        with self.assertRaisesRegex(RuntimeError, "relay failure"):
            self.service(relay=FailPullRelay(self.relay)).run_once(now_ms=5_000)

        self.assert_one_projection()


if __name__ == "__main__":
    unittest.main()
