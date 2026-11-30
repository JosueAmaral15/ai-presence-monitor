from __future__ import annotations

import io
import tempfile
import unittest
import urllib.error
import urllib.request
from http.client import HTTPMessage
from pathlib import Path
from urllib.parse import urlsplit

from ai_presence_monitor.sync_crypto import (
    DevicePrivateIdentity,
    derive_sync_record_id,
    seal_sync_record,
)
from ai_presence_monitor.sync_relay import RelayService
from ai_presence_monitor.sync_relay_auth import SQLiteRelayCredentialStore
from ai_presence_monitor.sync_relay_http import RelayHttpApplication
from ai_presence_monitor.sync_relay_http_client import (
    RelayHttpClientError,
    RelayHttpClientPolicy,
    RelayHttpTransport,
    RemoteRelayError,
    _RejectRedirect,
)
from ai_presence_monitor.sync_relay_rate_limit import SQLiteRelayRateLimitStore
from ai_presence_monitor.sync_relay_sqlite import SQLiteRelayRepository


class FakeResponse:
    def __init__(
        self,
        status: int,
        body: bytes,
        *,
        content_type: str = "application/json",
    ):
        self.status = status
        self.body = body
        self.headers = {"Content-Type": content_type}

    def read(self, amt: int = -1) -> bytes:
        return self.body if amt < 0 else self.body[:amt]

    def __enter__(self):
        return self

    def __exit__(self, *_: object) -> None:
        return None


class WsgiBridge:
    def __init__(self, app: RelayHttpApplication):
        self.app = app
        self.requests: list[urllib.request.Request] = []

    def __call__(
        self,
        request: urllib.request.Request,
        timeout: float,
    ) -> FakeResponse:
        del timeout
        self.requests.append(request)
        parsed = urlsplit(request.full_url)
        body = request.data or b""
        environ: dict[str, object] = {
            "wsgi.url_scheme": parsed.scheme,
            "REQUEST_METHOD": request.method,
            "PATH_INFO": parsed.path,
            "QUERY_STRING": parsed.query,
            "CONTENT_LENGTH": str(len(body)),
            "CONTENT_TYPE": request.get_header("Content-type", ""),
            "HTTP_AUTHORIZATION": request.get_header("Authorization", ""),
            "wsgi.input": io.BytesIO(body),
        }
        captured: dict[str, object] = {}

        def start_response(status: str, headers: list[tuple[str, str]]) -> None:
            captured["status"] = status
            captured["headers"] = dict(headers)

        response_body = b"".join(self.app(environ, start_response))
        status_text = str(captured["status"])
        status_code = int(status_text.split(" ", 1)[0])
        headers = dict(captured["headers"])
        if status_code >= 400:
            message = HTTPMessage()
            for name, value in headers.items():
                message[name] = value
            raise urllib.error.HTTPError(
                request.full_url,
                status_code,
                status_text,
                message,
                io.BytesIO(response_body),
            )
        return FakeResponse(
            status_code,
            response_body,
            content_type=headers.get("Content-Type", ""),
        )


class RelayHttpTransportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.credentials = SQLiteRelayCredentialStore(
            self.root / "auth" / "credentials.db"
        )
        self.sender = DevicePrivateIdentity.generate()
        self.recipient = DevicePrivateIdentity.generate()
        self.sender_token = self.credentials.issue(
            self.sender.device_id,
            label="Sender",
            now_ms=1_000,
        ).token
        self.recipient_token = self.credentials.issue(
            self.recipient.device_id,
            label="Recipient",
            now_ms=1_000,
        ).token
        app = RelayHttpApplication(
            relay=RelayService(
                SQLiteRelayRepository(self.root / "relay" / "relay.db")
            ),
            credentials=SQLiteRelayCredentialStore(self.credentials.path),
            rate_limits=SQLiteRelayRateLimitStore(
                self.root / "rate" / "limits.db"
            ),
            now_ms=lambda: 2_000,
        )
        self.bridge = WsgiBridge(app)
        self.sender_transport = self.transport(
            self.sender.device_id,
            self.sender_token,
        )
        self.recipient_transport = self.transport(
            self.recipient.device_id,
            self.recipient_token,
        )

    def transport(
        self,
        device_id: str,
        token: str,
        **kwargs: object,
    ) -> RelayHttpTransport:
        return RelayHttpTransport(
            "https://relay.example.test",
            token,
            device_id=device_id,
            opener=self.bridge,
            **kwargs,
        )

    def envelope(self):
        return seal_sync_record(
            b"CLIENT-TO-WSGI-PRIVATE-PLAINTEXT",
            record_id=derive_sync_record_id(self.sender.device_id, "client-message"),
            sender=self.sender,
            recipient=self.recipient.public_identity(),
            created_at_ms=1_000,
        )

    def test_client_to_wsgi_upload_pull_and_acknowledge(self) -> None:
        envelope = self.envelope()
        stored = self.sender_transport.upload(
            authenticated_device_id=self.sender.device_id,
            envelope=envelope,
        )
        page = self.recipient_transport.pull(
            authenticated_device_id=self.recipient.device_id,
            limit=10,
        )
        acknowledged = self.recipient_transport.acknowledge(
            authenticated_device_id=self.recipient.device_id,
            record_id=envelope.record_id,
        )

        self.assertEqual(stored.envelope, envelope)
        self.assertEqual(page.items, (stored,))
        self.assertIsNone(page.next_cursor)
        self.assertTrue(acknowledged)
        self.assertEqual(len(self.bridge.requests), 3)
        self.assertEqual(
            self.bridge.requests[0].get_header("Authorization"),
            f"Bearer {self.sender_token}",
        )
        serialized = b"".join(request.data or b"" for request in self.bridge.requests)
        self.assertNotIn(b"CLIENT-TO-WSGI-PRIVATE-PLAINTEXT", serialized)

    def test_origin_token_and_local_device_identity_fail_closed(self) -> None:
        for url in (
            "http://relay.example.test",
            "https://user@relay.example.test",
            "https://relay.example.test/path",
            "https://relay.example.test/?query=1",
            "https://relay.example.test\\@other.example.test",
            "https://invalid_host.example.test",
        ):
            with self.subTest(url=url), self.assertRaises(RelayHttpClientError):
                RelayHttpTransport(
                    url,
                    self.sender_token,
                    device_id=self.sender.device_id,
                )
        with self.assertRaises(RelayHttpClientError):
            RelayHttpTransport(
                "https://relay.example.test",
                "invalid",
                device_id=self.sender.device_id,
            )

        request_count = len(self.bridge.requests)
        with self.assertRaisesRegex(RelayHttpClientError, "does not match"):
            self.sender_transport.pull(
                authenticated_device_id=self.recipient.device_id,
            )
        self.assertEqual(len(self.bridge.requests), request_count)

    def test_http_errors_are_classified_without_disclosing_secrets(self) -> None:
        wrong_token = "apm1_" + "A" * 43
        transport = self.transport(self.sender.device_id, wrong_token)
        with self.assertRaises(RemoteRelayError) as raised:
            transport.pull(authenticated_device_id=self.sender.device_id)

        error = raised.exception
        self.assertEqual(error.status_code, 401)
        self.assertEqual(error.code, "unauthorized")
        self.assertFalse(error.retryable)
        self.assertNotIn(wrong_token, str(error))
        self.assertNotIn(self.sender_token, str(error))

    def test_rate_limit_is_retryable_but_not_automatically_retried(self) -> None:
        class RateLimited:
            def __init__(self) -> None:
                self.calls = 0

            def __call__(self, request, timeout):
                del timeout
                self.calls += 1
                body = b'{"error":{"code":"rate_limited"}}'
                raise urllib.error.HTTPError(
                    request.full_url,
                    429,
                    "rate",
                    HTTPMessage(),
                    io.BytesIO(body),
                )

        opener = RateLimited()
        transport = RelayHttpTransport(
            "https://relay.example.test",
            self.sender_token,
            device_id=self.sender.device_id,
            opener=opener,
        )
        with self.assertRaises(RemoteRelayError) as raised:
            transport.pull(authenticated_device_id=self.sender.device_id)

        self.assertTrue(raised.exception.retryable)
        self.assertEqual(opener.calls, 1)

    def test_oversized_and_malformed_responses_fail_closed(self) -> None:
        class StaticOpener:
            def __init__(self, response: FakeResponse):
                self.response = response

            def __call__(self, request, timeout):
                del request, timeout
                return self.response

        oversized = RelayHttpTransport(
            "https://relay.example.test",
            self.sender_token,
            device_id=self.sender.device_id,
            policy=RelayHttpClientPolicy(max_response_bytes=10),
            opener=StaticOpener(FakeResponse(200, b"{" + b"x" * 20)),
        )
        with self.assertRaisesRegex(RelayHttpClientError, "size limit"):
            oversized.pull(authenticated_device_id=self.sender.device_id)

        malformed = RelayHttpTransport(
            "https://relay.example.test",
            self.sender_token,
            device_id=self.sender.device_id,
            opener=StaticOpener(FakeResponse(200, b'{"items":[]}')),
        )
        with self.assertRaisesRegex(RelayHttpClientError, "fields"):
            malformed.pull(authenticated_device_id=self.sender.device_id)

        wrong_type = RelayHttpTransport(
            "https://relay.example.test",
            self.sender_token,
            device_id=self.sender.device_id,
            opener=StaticOpener(FakeResponse(200, b"{}", content_type="text/plain")),
        )
        with self.assertRaisesRegex(RelayHttpClientError, "type"):
            wrong_type.pull(authenticated_device_id=self.sender.device_id)

    def test_redirects_and_page_sizes_are_rejected(self) -> None:
        handler = _RejectRedirect()
        redirected = handler.redirect_request(
            urllib.request.Request("https://relay.example.test/v1/envelopes"),
            io.BytesIO(),
            302,
            "Found",
            HTTPMessage(),
            "https://other.example.test/steal",
        )
        self.assertIsNone(redirected)
        with self.assertRaisesRegex(RelayHttpClientError, "page limit"):
            self.sender_transport.pull(
                authenticated_device_id=self.sender.device_id,
                limit=11,
            )
        with self.assertRaisesRegex(RelayHttpClientError, "supported maximum"):
            RelayHttpClientPolicy(max_page_items=11)


if __name__ == "__main__":
    unittest.main()
