from __future__ import annotations

import sqlite3
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from ai_presence_monitor.store import SCHEMA_VERSION, PresenceStore, inspect_schema
from ai_presence_monitor.sync_crypto import DevicePrivateIdentity
from ai_presence_monitor.sync_merge import (
    SyncMergeConflictError,
    get_sync_import_provenance,
    merge_sync_chat_record,
)
from ai_presence_monitor.sync_records import SyncChatRecord


class SyncMergeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        source = PresenceStore(self.root / "source.db")
        conversation = source.get_or_create_conversation(
            worker_id="computer:codex:project=shared",
            agent_name="Codex",
            session_id="session-shared",
            title="Shared work",
            now=10.0,
        )
        message = source.append_agent_message(
            conversation_id=conversation.conversation_id,
            role="agent",
            direction="from_agent",
            transport="discord",
            content="Answer from the other computer",
            state="published",
            correlation_kind="remote_question",
            correlation_id="question-42",
            now=11.5,
        )
        self.origin = DevicePrivateIdentity.generate()
        self.record = SyncChatRecord.from_chat(
            conversation,
            message,
            origin_device_id=self.origin.device_id,
        )
        self.target = PresenceStore(self.root / "target.db")

    def test_schema_four_migrates_additively_to_schema_five(self) -> None:
        path = self.root / "schema-four.db"
        store = PresenceStore(path)
        conversation = store.get_or_create_conversation(
            worker_id="worker",
            agent_name="Codex",
            session_id="session",
            now=1.0,
        )
        original = store.append_agent_message(
            conversation_id=conversation.conversation_id,
            role="agent",
            direction="from_agent",
            transport="local",
            content="preserved",
            state="published",
            now=2.0,
        )
        with sqlite3.connect(path) as conn:
            conn.execute("DROP TABLE agent_sync_imports")
            conn.execute("PRAGMA user_version = 4")

        migrated = PresenceStore(path)

        self.assertEqual(SCHEMA_VERSION, 5)
        self.assertTrue(inspect_schema(path).healthy)
        self.assertEqual(migrated.get_agent_message(original.message_id), original)
        with sqlite3.connect(path) as conn:
            table = conn.execute(
                "SELECT name FROM sqlite_master WHERE name = 'agent_sync_imports'"
            ).fetchone()
        self.assertIsNotNone(table)

    def test_remote_record_is_merged_once_without_overwriting_local_chat(self) -> None:
        conversation = self.target.get_or_create_conversation(
            worker_id=self.record.worker_id,
            agent_name=self.record.agent_name,
            session_id=self.record.session_id,
            title="Local title",
            now=1.0,
        )
        local = self.target.append_agent_message(
            conversation_id=conversation.conversation_id,
            role="human",
            direction="to_agent",
            transport="local",
            content="Existing local message",
            state="published",
            now=2.0,
        )

        first = merge_sync_chat_record(self.target, self.record, now=20.0)
        repeated = merge_sync_chat_record(self.target, self.record, now=30.0)

        self.assertTrue(first.imported)
        self.assertFalse(repeated.imported)
        self.assertEqual(first.message, repeated.message)
        self.assertEqual(first.conversation.conversation_id, conversation.conversation_id)
        self.assertEqual(first.conversation.title, "Local title")
        self.assertEqual(first.message.transport, "sync")
        self.assertEqual(first.message.state, "received")
        self.assertEqual(first.message.content, self.record.content)
        messages = self.target.list_agent_messages(
            conversation_id=conversation.conversation_id,
        )
        self.assertEqual({message.message_id for message in messages}, {
            local.message_id,
            first.message.message_id,
        })

    def test_source_provenance_is_preserved_but_not_native_correlation(self) -> None:
        merged = merge_sync_chat_record(self.target, self.record, now=20.0)

        provenance = get_sync_import_provenance(self.target, self.record.record_id)

        self.assertEqual(provenance, merged.provenance)
        assert provenance is not None
        self.assertEqual(provenance.origin_device_id, self.record.origin_device_id)
        self.assertEqual(provenance.source_message_id, self.record.message_id)
        self.assertEqual(provenance.source_transport, "discord")
        self.assertEqual(provenance.source_correlation_kind, "remote_question")
        self.assertEqual(provenance.source_correlation_id, "question-42")
        self.assertEqual(merged.message.correlation_kind, "sync_record")
        self.assertEqual(merged.message.correlation_id, self.record.record_id)

    def test_equivocating_payload_for_same_record_id_fails_closed(self) -> None:
        merge_sync_chat_record(self.target, self.record, now=20.0)
        conflicting = replace(self.record, content="Changed remote content")

        with self.assertRaisesRegex(SyncMergeConflictError, "conflicts"):
            merge_sync_chat_record(self.target, conflicting, now=30.0)


if __name__ == "__main__":
    unittest.main()
