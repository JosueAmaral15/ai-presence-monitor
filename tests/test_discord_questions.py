from __future__ import annotations

import http.client
import json
import unittest
import urllib.error
from unittest.mock import patch

from ai_presence_monitor import __version__
from ai_presence_monitor.discord_questions import (
    DiscordQuestionClient,
    DiscordQuestionError,
)


class FakeResponse:
    def __init__(self, payload: object):
        self.body = json.dumps(payload).encode("utf-8")

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def read(self) -> bytes:
        return self.body


class DiscordQuestionClientTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = DiscordQuestionClient(
            webhook_url="https://discord.com/api/webhooks/1/token?thread_id=7",
            bot_token="secret",
            channel_id="200",
        )

    def test_post_question_requests_wait_and_disables_mentions(self) -> None:
        with patch(
            "ai_presence_monitor.discord_questions.urllib.request.urlopen",
            return_value=FakeResponse({"id": "100", "channel_id": "200"}),
        ) as urlopen:
            posted = self.client.post_question(
                question_id="question-id",
                worker_id="worker",
                prompt="@everyone escolha B",
            )

        self.assertEqual(posted.message_id, "100")
        request = urlopen.call_args.args[0]
        self.assertIn("wait=true", request.full_url)
        self.assertIn("thread_id=7", request.full_url)
        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(payload["allowed_mentions"], {"parse": []})
        self.assertIn("@everyone escolha B", payload["content"])
        self.assertEqual(
            request.headers["User-agent"], f"ai-presence-monitor/{__version__}"
        )

    def test_post_chat_message_verifies_channel_and_disables_mentions(self) -> None:
        with patch(
            "ai_presence_monitor.discord_questions.urllib.request.urlopen",
            return_value=FakeResponse({"id": "105", "channel_id": "200"}),
        ) as urlopen:
            posted = self.client.post_chat_message(
                message_id="local-message",
                worker_id="worker",
                agent_name="codex",
                role="agent",
                content="@everyone task completed",
            )

        self.assertEqual(posted.message_id, "105")
        request = urlopen.call_args.args[0]
        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(payload["allowed_mentions"], {"parse": []})
        self.assertIn("Resposta do AI-worker", payload["content"])
        self.assertIn("@everyone task completed", payload["content"])

        with self.assertRaisesRegex(DiscordQuestionError, "2000"):
            self.client.post_chat_message(
                message_id="local-message",
                worker_id="worker",
                agent_name="codex",
                role="human",
                content="x" * 2000,
            )

    def test_fetch_messages_uses_bot_authorization_and_orders_snowflakes(self) -> None:
        with patch(
            "ai_presence_monitor.discord_questions.urllib.request.urlopen",
            return_value=FakeResponse(
                [
                    {"id": "12", "channel_id": "200"},
                    {"id": "10", "channel_id": "200"},
                ]
            ),
        ) as urlopen:
            messages = self.client.fetch_messages(after="9")

        self.assertEqual([item["id"] for item in messages], ["10", "12"])
        request = urlopen.call_args.args[0]
        self.assertIn("after=9", request.full_url)
        self.assertEqual(request.headers["Authorization"], "Bot secret")
        self.assertIsNone(request.data)

    def test_fetch_recent_messages_is_bounded_and_paginates_backwards(self) -> None:
        pages = [
            FakeResponse([{"id": str(item)} for item in range(250, 150, -1)]),
            FakeResponse([{"id": str(item)} for item in range(150, 100, -1)]),
        ]
        with patch(
            "ai_presence_monitor.discord_questions.urllib.request.urlopen",
            side_effect=pages,
        ) as urlopen:
            messages = self.client.fetch_recent_messages(limit=150)

        self.assertEqual(len(messages), 150)
        self.assertEqual(messages[0]["id"], "101")
        self.assertEqual(messages[-1]["id"], "250")
        first_request = urlopen.call_args_list[0].args[0]
        second_request = urlopen.call_args_list[1].args[0]
        self.assertNotIn("before=", first_request.full_url)
        self.assertIn("before=151", second_request.full_url)
        self.assertIn("limit=50", second_request.full_url)

        with self.assertRaisesRegex(DiscordQuestionError, "1 e 1000"):
            self.client.fetch_recent_messages(limit=1001)

    def test_reply_guidance_mentions_only_allowed_author_and_explains_recovery(
        self,
    ) -> None:
        with patch(
            "ai_presence_monitor.discord_questions.urllib.request.urlopen",
            return_value=FakeResponse({"id": "101", "channel_id": "200"}),
        ) as urlopen:
            self.client.post_reply_guidance(
                author_id="300",
                pending_count=2,
                reasons=("missing_reference", "empty_content"),
            )

        request = urlopen.call_args.args[0]
        payload = json.loads(request.data.decode("utf-8"))
        self.assertIn("<@300>", payload["content"])
        self.assertIn("2 perguntas ativas", payload["content"])
        self.assertIn("Responder", payload["content"])
        self.assertIn("Message Content Intent", payload["content"])
        self.assertEqual(
            payload["allowed_mentions"],
            {"parse": [], "users": ["300"], "replied_user": False},
        )

        with self.assertRaisesRegex(DiscordQuestionError, "ao menos uma"):
            self.client.post_reply_guidance(
                author_id="300",
                pending_count=0,
                reasons=("missing_reference",),
            )

    def test_full_page_paginates_back_toward_cursor_without_skipping(self) -> None:
        newest = [{"id": str(value), "channel_id": "200"} for value in range(201, 301)]
        older = [{"id": str(value), "channel_id": "200"} for value in range(101, 201)]
        boundary = [{"id": "100", "channel_id": "200"}]
        with patch(
            "ai_presence_monitor.discord_questions.urllib.request.urlopen",
            side_effect=[
                FakeResponse(newest),
                FakeResponse(older),
                FakeResponse(boundary),
            ],
        ) as urlopen:
            messages = self.client.fetch_messages(after="100")

        ids = [int(item["id"]) for item in messages]
        self.assertEqual(ids[0], 101)
        self.assertEqual(ids[-1], 300)
        self.assertEqual(len(ids), 200)
        second_request = urlopen.call_args_list[1].args[0]
        self.assertIn("before=201", second_request.full_url)

    def test_invalid_ids_payload_and_network_errors_are_rejected(self) -> None:
        with self.assertRaisesRegex(DiscordQuestionError, "numerico"):
            DiscordQuestionClient(
                webhook_url="https://example.invalid",
                bot_token="secret",
                channel_id="not-an-id",
            )

        with patch(
            "ai_presence_monitor.discord_questions.urllib.request.urlopen",
            return_value=FakeResponse({"id": "100", "channel_id": "999"}),
        ):
            with self.assertRaisesRegex(DiscordQuestionError, "canal diferente"):
                self.client.post_question(
                    question_id="id",
                    worker_id="worker",
                    prompt="Pergunta",
                )

        with patch(
            "ai_presence_monitor.discord_questions.urllib.request.urlopen",
            side_effect=urllib.error.URLError("offline"),
        ):
            with self.assertRaisesRegex(DiscordQuestionError, "offline") as caught:
                self.client.fetch_messages()
            self.assertTrue(caught.exception.retryable)

    def test_only_temporary_http_and_timeout_errors_are_retryable(self) -> None:
        cases = (
            (urllib.error.HTTPError("url", 429, "rate", None, None), True),
            (urllib.error.HTTPError("url", 503, "down", None, None), True),
            (urllib.error.HTTPError("url", 401, "unauthorized", None, None), False),
            (TimeoutError("timed out"), True),
            (http.client.RemoteDisconnected("connection closed"), True),
            (ConnectionResetError("connection reset"), True),
        )

        for error, expected in cases:
            with self.subTest(error=error):
                with patch(
                    "ai_presence_monitor.discord_questions.urllib.request.urlopen",
                    side_effect=error,
                ):
                    with self.assertRaises(DiscordQuestionError) as caught:
                        self.client.fetch_messages()
                self.assertEqual(caught.exception.retryable, expected)


if __name__ == "__main__":
    unittest.main()
