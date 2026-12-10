from __future__ import annotations

import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from ai_presence_monitor.store import PresenceStore
from ai_presence_monitor.sync_crypto import DevicePrivateIdentity
from ai_presence_monitor.sync_records import SyncChatRecord, SyncRecordError


class SyncRecordTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.store = PresenceStore(Path(self.temporary.name) / "presence.db")
        self.conversation = self.store.get_or_create_conversation(
            worker_id="computer:codex:project=example",
            agent_name="Codex",
            session_id="session-example",
            title="Example project",
            now=10.0,
        )
        self.message = self.store.append_agent_message(
            conversation_id=self.conversation.conversation_id,
            role="agent",
            direction="from_agent",
            transport="discord",
            content="A synchronized answer",
            state="published",
            correlation_kind="remote_question",
            correlation_id="question-1",
            now=11.5,
        )
        self.origin = DevicePrivateIdentity.generate()

    def test_chat_record_round_trip_is_canonical_and_deterministic(self) -> None:
        record = SyncChatRecord.from_chat(
            self.conversation,
            self.message,
            origin_device_id=self.origin.device_id,
        )

        restored = SyncChatRecord.from_bytes(record.to_bytes())

        self.assertEqual(restored, record)
        self.assertEqual(restored.created_at_ms, 11_500)
        self.assertEqual(restored.to_bytes(), record.to_bytes())

    def test_mutable_delivery_state_does_not_change_immutable_record(self) -> None:
        first = SyncChatRecord.from_chat(
            self.conversation,
            self.message,
            origin_device_id=self.origin.device_id,
        )
        updated = self.store.update_agent_message_state(
            self.message.message_id,
            state="delivery_confirmed",
            now=30.0,
        )
        updated = self.store.update_agent_message_discord(
            updated.message_id,
            state="published",
            channel_id="123456789",
            external_message_id="987654321",
            now=31.0,
        )

        second = SyncChatRecord.from_chat(
            self.conversation,
            updated,
            origin_device_id=self.origin.device_id,
        )

        self.assertEqual(first, second)

    def test_record_tamper_unknown_fields_and_wrong_conversation_fail_closed(self) -> None:
        record = SyncChatRecord.from_chat(
            self.conversation,
            self.message,
            origin_device_id=self.origin.device_id,
        )
        with self.assertRaisesRegex(SyncRecordError, "does not match"):
            replace(record, record_id="0" * 64)
        with self.assertRaisesRegex(SyncRecordError, "fields"):
            SyncChatRecord.from_bytes(record.to_bytes()[:-1] + b',"extra":true}')

        other = self.store.get_or_create_conversation(
            worker_id="other",
            agent_name="Codex",
            session_id="other-session",
            now=40.0,
        )
        with self.assertRaisesRegex(SyncRecordError, "does not belong"):
            SyncChatRecord.from_chat(
                other,
                self.message,
                origin_device_id=self.origin.device_id,
            )


if __name__ == "__main__":
    unittest.main()
