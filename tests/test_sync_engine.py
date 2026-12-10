from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ai_presence_monitor.store import PresenceStore
from ai_presence_monitor.sync_crypto import DevicePrivateIdentity
from ai_presence_monitor.sync_engine import SyncEngine
from ai_presence_monitor.sync_identity import TrustedPeerStore
from ai_presence_monitor.sync_journal import SyncJournal, UntrustedSyncSenderError
from ai_presence_monitor.sync_records import SyncChatRecord
from ai_presence_monitor.sync_relay import InMemoryRelayRepository, RelayService


class FailMarkOnceJournal:
    def __init__(self, delegate: SyncJournal):
        self.delegate = delegate
        self.failed = False

    def list_pending(self, **kwargs):
        return self.delegate.list_pending(**kwargs)

    def mark_uploaded(self, *args, **kwargs):
        if not self.failed:
            self.failed = True
            raise RuntimeError("simulated local evidence failure")
        return self.delegate.mark_uploaded(*args, **kwargs)

    def import_envelope(self, *args, **kwargs):
        return self.delegate.import_envelope(*args, **kwargs)


class FailAckOnceRelay:
    def __init__(self, delegate: RelayService):
        self.delegate = delegate
        self.failed = False

    def upload(self, **kwargs):
        return self.delegate.upload(**kwargs)

    def pull(self, **kwargs):
        return self.delegate.pull(**kwargs)

    def acknowledge(self, **kwargs):
        if not self.failed:
            self.failed = True
            raise RuntimeError("simulated acknowledgement timeout")
        return self.delegate.acknowledge(**kwargs)


class SyncEngineTests(unittest.TestCase):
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
        self.sender_journal = SyncJournal(self.root / "sender-sync.db")
        self.recipient_journal = SyncJournal(self.root / "recipient-sync.db")
        self.relay = RelayService(InMemoryRelayRepository())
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
            content="cross-device message",
            state="published",
            now=2.0,
        )
        self.record = SyncChatRecord.from_chat(
            conversation,
            message,
            origin_device_id=self.sender.device_id,
        )
        self.sender_journal.enqueue(
            self.record,
            sender=self.sender,
            recipient_device_ids=[self.recipient.device_id],
            peers=self.sender_peers,
            now_ms=2_000,
        )

    def sender_engine(self, journal=None, relay=None) -> SyncEngine:
        return SyncEngine(
            identity=self.sender,
            peers=self.sender_peers,
            journal=journal or self.sender_journal,
            relay=relay or self.relay,
        )

    def recipient_engine(self, journal=None, relay=None) -> SyncEngine:
        return SyncEngine(
            identity=self.recipient,
            peers=self.recipient_peers,
            journal=journal or self.recipient_journal,
            relay=relay or self.relay,
        )

    def test_two_devices_exchange_one_record_import_before_ack(self) -> None:
        pushed = self.sender_engine().push_pending(now_ms=3_000)
        pulled = self.recipient_engine().pull_once(now_ms=4_000)

        self.assertEqual(len(pushed.uploaded), 1)
        self.assertEqual(pulled.imported, (self.record,))
        self.assertEqual(pulled.acknowledged_count, 1)
        self.assertEqual(
            self.recipient_journal.list_imported(
                recipient=self.recipient,
                peers=self.recipient_peers,
            ),
            (self.record,),
        )
        self.assertEqual(
            self.relay.pull(
                authenticated_device_id=self.recipient.device_id,
                now_ms=4_000,
            ).items,
            (),
        )

    def test_upload_retry_after_uncertain_local_mark_is_idempotent(self) -> None:
        journal = FailMarkOnceJournal(self.sender_journal)
        engine = self.sender_engine(journal=journal)

        with self.assertRaisesRegex(RuntimeError, "local evidence"):
            engine.push_pending(now_ms=3_000)
        retried = engine.push_pending(now_ms=3_100)

        self.assertEqual(len(retried.uploaded), 1)
        self.assertEqual(
            len(
                self.relay.pull(
                    authenticated_device_id=self.recipient.device_id,
                    now_ms=3_200,
                ).items
            ),
            1,
        )

    def test_ack_retry_uses_duplicate_import_as_durable_evidence(self) -> None:
        self.sender_engine().push_pending(now_ms=3_000)
        relay = FailAckOnceRelay(self.relay)
        engine = self.recipient_engine(relay=relay)

        with self.assertRaisesRegex(RuntimeError, "acknowledgement"):
            engine.pull_once(now_ms=4_000)
        retried = engine.pull_once(now_ms=4_100)

        self.assertEqual(retried.imported, ())
        self.assertEqual(retried.acknowledged_count, 1)
        self.assertEqual(
            self.recipient_journal.list_imported(
                recipient=self.recipient,
                peers=self.recipient_peers,
            ),
            (self.record,),
        )

    def test_revocation_blocks_pending_upload_and_inbound_ack(self) -> None:
        self.sender_peers.revoke(self.recipient.device_id, now_ms=2_500)
        self.assertEqual(
            self.sender_engine().push_pending(now_ms=3_000).uploaded,
            (),
        )

        fresh_sender_peers = TrustedPeerStore(self.root / "fresh-sender-peers.json")
        fresh_sender_peers.approve(
            self.recipient.public_identity(),
            display_name="Recipient notebook",
            now_ms=1,
        )
        SyncEngine(
            identity=self.sender,
            peers=fresh_sender_peers,
            journal=self.sender_journal,
            relay=self.relay,
        ).push_pending(now_ms=3_100)
        self.recipient_peers.revoke(self.sender.device_id, now_ms=3_200)

        with self.assertRaises(UntrustedSyncSenderError):
            self.recipient_engine().pull_once(now_ms=3_300)
        self.assertEqual(
            len(
                self.relay.pull(
                    authenticated_device_id=self.recipient.device_id,
                    now_ms=3_400,
                ).items
            ),
            1,
        )


if __name__ == "__main__":
    unittest.main()
