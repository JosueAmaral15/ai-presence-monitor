from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ai_presence_monitor.discord_backfill import (
    DiscordBackfillError,
    discord_webhook_id,
    project_discord_backfill,
)
from ai_presence_monitor.store import PresenceStore

CHANNEL = "200"
WEBHOOK = "400"
WORKER = "computer:codex:project=example-12345678"
AGENT = "codex"


def discord_message(
    message_id: str,
    content: str,
    *,
    webhook_id: str | None = WEBHOOK,
    author_id: str = "400",
    bot: bool = True,
    channel_id: str = CHANNEL,
    reply_to: str | None = None,
    edited: bool = False,
    attachments: list[object] | None = None,
) -> dict[str, object]:
    payload: dict[str, object] = {
        "id": message_id,
        "channel_id": channel_id,
        "author": {"id": author_id, "bot": bot},
        "content": content,
        "timestamp": f"2026-12-10T12:00:{int(message_id) % 60:02d}+00:00",
        "edited_timestamp": "2026-12-10T12:10:00+00:00" if edited else None,
        "attachments": attachments or [],
        "embeds": [],
    }
    if webhook_id is not None:
        payload["webhook_id"] = webhook_id
    if reply_to is not None:
        payload["message_reference"] = {"message_id": reply_to}
    return payload


def chat_marker(*, role: str, worker: str = WORKER, agent: str = AGENT) -> str:
    heading = (
        "Resposta do AI-worker"
        if role == "agent"
        else "Mensagem do usuario para o AI-worker"
    )
    return (
        f"**{heading}**\n"
        f"Mensagem: `{'a' * 32}`\n"
        f"Worker: `{worker}`\n"
        f"Agente: `{agent}`\n\n"
        f"{role} content"
    )


def question_marker(*, worker: str = WORKER) -> str:
    return (
        "**Pergunta do AI-worker**\n"
        f"ID: `{'b' * 32}`\n"
        f"Worker: `{worker}`\n\n"
        "Choose A or B?\n\n"
        "Use **Responder** nesta mensagem. Somente usuarios autorizados serao aceitos."
    )


class DiscordBackfillTests(unittest.TestCase):
    def test_imports_only_marked_webhook_messages_and_direct_allowed_reply(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = PresenceStore(Path(tmp) / "presence.db")
            messages = [
                discord_message("100", chat_marker(role="agent")),
                discord_message("101", chat_marker(role="human")),
                discord_message("102", question_marker()),
                discord_message(
                    "103",
                    "Answer B",
                    webhook_id=None,
                    author_id="300",
                    bot=False,
                    reply_to="102",
                ),
                discord_message("104", chat_marker(role="agent"), webhook_id="999"),
                discord_message(
                    "105",
                    "unrelated",
                    webhook_id=None,
                    author_id="300",
                    bot=False,
                ),
                discord_message("106", chat_marker(role="agent"), edited=True),
                discord_message(
                    "107",
                    "unknown user",
                    webhook_id=None,
                    author_id="301",
                    bot=False,
                    reply_to="102",
                ),
                discord_message(
                    "108",
                    chat_marker(role="agent"),
                    attachments=[{"id": "1"}],
                ),
                discord_message(
                    "99",
                    "Impossible older reply",
                    webhook_id=None,
                    author_id="300",
                    bot=False,
                    reply_to="102",
                ),
            ]

            result = project_discord_backfill(
                store,
                messages=messages,
                channel_id=CHANNEL,
                webhook_id=WEBHOOK,
                allowed_user_ids=("300",),
                source_worker_id=WORKER,
                target_worker_id="local-worker",
                agent_name=AGENT,
                session_id="exact-session",
            )

            self.assertEqual(result.scanned, 10)
            self.assertEqual(result.eligible, 4)
            self.assertEqual(result.imported, 4)
            self.assertEqual(result.ignored, 6)
            conversation = store.list_conversations(worker_id="local-worker")[0]
            imported = store.list_agent_messages(
                conversation_id=conversation.conversation_id,
                limit=20,
            )
            self.assertEqual(
                [(item.role, item.content) for item in imported],
                [
                    ("agent", "agent content"),
                    ("human", "human content"),
                    ("agent", "Choose A or B?"),
                    ("human", "Answer B"),
                ],
            )
            self.assertTrue(all(item.transport == "discord" for item in imported))
            self.assertTrue(all(item.discord_state == "received" for item in imported))

    def test_wrong_scope_and_malformed_messages_are_ignored_without_conversation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = PresenceStore(Path(tmp) / "presence.db")
            messages = [
                discord_message("100", chat_marker(role="agent", worker="other")),
                discord_message("101", chat_marker(role="agent", agent="claude")),
                discord_message(
                    "102", chat_marker(role="agent"), channel_id="201"
                ),
                discord_message("103", "**Resposta do AI-worker**\nmalformed"),
                discord_message("104", question_marker(worker="other")),
            ]

            result = project_discord_backfill(
                store,
                messages=messages,
                channel_id=CHANNEL,
                webhook_id=WEBHOOK,
                allowed_user_ids=("300",),
                source_worker_id=WORKER,
                target_worker_id="local-worker",
                agent_name=AGENT,
                session_id="exact-session",
            )

            self.assertEqual(result.eligible, 0)
            self.assertEqual(result.imported, 0)
            self.assertIsNone(result.conversation_id)
            self.assertEqual(store.list_conversations(worker_id="local-worker"), [])

    def test_repeated_import_after_restart_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "presence.db"
            messages = [discord_message("100", chat_marker(role="agent"))]
            kwargs = {
                "messages": messages,
                "channel_id": CHANNEL,
                "webhook_id": WEBHOOK,
                "allowed_user_ids": ("300",),
                "source_worker_id": WORKER,
                "target_worker_id": "local-worker",
                "agent_name": AGENT,
                "session_id": "exact-session",
            }

            first = project_discord_backfill(PresenceStore(path), **kwargs)
            second = project_discord_backfill(PresenceStore(path), **kwargs)

            self.assertEqual((first.imported, first.existing), (1, 0))
            self.assertEqual((second.imported, second.existing), (0, 1))
            conversation = PresenceStore(path).list_conversations(
                worker_id="local-worker"
            )[0]
            self.assertEqual(
                len(
                    PresenceStore(path).list_agent_messages(
                        conversation_id=conversation.conversation_id
                    )
                ),
                1,
            )

    def test_retry_repairs_missing_discord_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = PresenceStore(Path(tmp) / "presence.db")
            conversation = store.get_or_create_conversation(
                worker_id="local-worker",
                agent_name=AGENT,
                session_id="exact-session",
            )
            store.append_agent_message(
                conversation_id=conversation.conversation_id,
                role="agent",
                direction="from_agent",
                transport="discord",
                content="agent content",
                state="received",
                correlation_kind="discord_backfill",
                correlation_id="100",
                now=1_765_368_040.0,
            )

            result = project_discord_backfill(
                store,
                messages=[discord_message("100", chat_marker(role="agent"))],
                channel_id=CHANNEL,
                webhook_id=WEBHOOK,
                allowed_user_ids=("300",),
                source_worker_id=WORKER,
                target_worker_id="local-worker",
                agent_name=AGENT,
                session_id="exact-session",
            )

            self.assertEqual((result.imported, result.existing), (0, 1))
            repaired = store.list_agent_messages(
                conversation_id=conversation.conversation_id
            )[0]
            self.assertEqual(repaired.discord_state, "received")
            self.assertEqual(repaired.discord_channel_id, CHANNEL)
            self.assertEqual(repaired.discord_message_id, "100")

    def test_webhook_url_and_input_bounds_fail_closed(self) -> None:
        self.assertEqual(
            discord_webhook_id("https://discord.com/api/webhooks/123/token"),
            "123",
        )
        with self.assertRaises(DiscordBackfillError):
            discord_webhook_id("https://discord.com/channels/123")
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(DiscordBackfillError, "user ID"):
                project_discord_backfill(
                    PresenceStore(Path(tmp) / "presence.db"),
                    messages=[],
                    channel_id=CHANNEL,
                    webhook_id=WEBHOOK,
                    allowed_user_ids=(),
                    source_worker_id=WORKER,
                    target_worker_id="local-worker",
                    agent_name=AGENT,
                    session_id="exact-session",
                )


if __name__ == "__main__":
    unittest.main()
