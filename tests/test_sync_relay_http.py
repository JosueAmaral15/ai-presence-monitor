from __future__ import annotations

import io
import json
import tempfile
import threading
import unittest
from pathlib import Path

from ai_presence_monitor.sync_crypto import (
    DevicePrivateIdentity,
    EncryptedSyncEnvelope,
    derive_sync_record_id,
    seal_sync_record,
)
from ai_presence_monitor.sync_relay import RelayPolicy, RelayService
from ai_presence_monitor.sync_relay_auth import SQLiteRelayCredentialStore
from ai_presence_monitor.sync_relay_http import (
    RelayHttpApplication,
    RelayHttpPolicy,
)
from ai_presence_monitor.sync_relay_rate_limit import SQLiteRelayRateLimitStore
from ai_presence_monitor.sync_relay_sqlite import SQLiteRelayRepository


class RelayHttpApplicationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.credentials = SQLiteRelayCredentialStore(
            self.root / "auth" / "credentials.db"
        )
        self.rate_path = self.root / "rate" / "limits.db"
        self.relay_path = self.root / "relay" / "relay.db"
        self.sender = DevicePrivateIdentity.generate()
        self.recipient = DevicePrivateIdentity.generate()
        self.other = DevicePrivateIdentity.generate()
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
        self.other_token = self.credentials.issue(
            self.other.device_id,
            label="Other",
            now_ms=1_000,
        ).token
        self.now = 2_000
        self.app = self.make_app()

    def make_app(
        self,
        *,
        policy: RelayHttpPolicy | None = None,
        relay: object | None = None,
    ) -> RelayHttpApplication:
        return RelayHttpApplication(
            relay=relay
            or RelayService(
                SQLiteRelayRepository(self.relay_path),
                policy=RelayPolicy(retention_seconds=60),
            ),
            credentials=SQLiteRelayCredentialStore(self.credentials.path),
            rate_limits=SQLiteRelayRateLimitStore(self.rate_path),
            policy=policy,
            now_ms=lambda: self.now,
        )

    def envelope(self, marker: bytes = b"PRIVATE-HTTP-PLAINTEXT"):
        return seal_sync_record(
            marker,
            record_id=derive_sync_record_id(self.sender.device_id, "http-message"),
            sender=self.sender,
            recipient=self.recipient.public_identity(),
            created_at_ms=1_000,
        )

    def invoke(
        self,
        app: RelayHttpApplication,
        *,
        method: str,
        path: str,
        token: str | None = None,
        body: bytes | None = None,
        query: str = "",
        scheme: str = "https",
        content_type: str = "application/json",
        include_length: bool = True,
    ) -> tuple[str, dict[str, str], dict[str, object]]:
        raw_body = body or b""
        environ: dict[str, object] = {
            "wsgi.url_scheme": scheme,
            "REQUEST_METHOD": method,
            "PATH_INFO": path,
            "QUERY_STRING": query,
            "wsgi.input": io.BytesIO(raw_body),
            "CONTENT_TYPE": content_type,
        }
        if include_length:
            environ["CONTENT_LENGTH"] = str(len(raw_body))
        if token is not None:
            environ["HTTP_AUTHORIZATION"] = f"Bearer {token}"
        captured: dict[str, object] = {}

        def start_response(status: str, headers: list[tuple[str, str]]) -> None:
            captured["status"] = status
            captured["headers"] = dict(headers)

        response = b"".join(app(environ, start_response))
        return (
            str(captured["status"]),
            dict(captured["headers"]),
            json.loads(response),
        )

    def test_upload_pull_and_acknowledge_ciphertext_end_to_end(self) -> None:
        marker = b"PRIVATE-HTTP-PLAINTEXT"
        envelope = self.envelope(marker)

        upload_status, upload_headers, uploaded = self.invoke(
            self.app,
            method="POST",
            path="/v1/envelopes",
            token=self.sender_token,
            body=envelope.to_json().encode(),
        )
        pull_status, _, pulled = self.invoke(
            self.app,
            method="GET",
            path="/v1/envelopes",
            token=self.recipient_token,
            query="limit=10",
        )
        ack_status, _, acknowledged = self.invoke(
            self.app,
            method="POST",
            path=f"/v1/envelopes/{envelope.record_id}/ack",
            token=self.recipient_token,
        )

        self.assertEqual(upload_status, "200 OK")
        self.assertEqual(pull_status, "200 OK")
        self.assertEqual(ack_status, "200 OK")
        self.assertEqual(upload_headers["Cache-Control"], "no-store")
        self.assertEqual(
            EncryptedSyncEnvelope.from_dict(uploaded["envelope"]),
            envelope,
        )
        self.assertEqual(len(pulled["items"]), 1)
        self.assertEqual(pulled["next_cursor"], None)
        self.assertEqual(acknowledged, {"acknowledged": True})
        self.assertNotIn(marker, json.dumps(uploaded).encode())
        self.assertNotIn(marker, self.relay_path.read_bytes())

    def test_https_authentication_routes_and_methods_fail_closed(self) -> None:
        insecure = self.invoke(
            self.app,
            method="GET",
            path="/v1/envelopes",
            token=self.sender_token,
            scheme="http",
        )
        missing = self.invoke(
            self.app,
            method="GET",
            path="/v1/envelopes",
        )
        wrong = self.invoke(
            self.app,
            method="GET",
            path="/v1/envelopes",
            token="apm1_" + "A" * 43,
        )
        method = self.invoke(
            self.app,
            method="DELETE",
            path="/v1/envelopes",
        )
        missing_route = self.invoke(
            self.app,
            method="GET",
            path="/v1/unknown",
        )

        self.assertEqual(insecure[0], "426 Upgrade Required")
        self.assertEqual(missing[0], "401 Unauthorized")
        self.assertEqual(wrong[0], "401 Unauthorized")
        self.assertEqual(missing[2], wrong[2])
        self.assertIn("WWW-Authenticate", missing[1])
        self.assertEqual(method[0], "405 Method Not Allowed")
        self.assertEqual(method[1]["Allow"], "GET, POST")
        self.assertEqual(missing_route[0], "404 Not Found")

    def test_ownership_and_internal_details_are_not_disclosed(self) -> None:
        envelope = self.envelope()
        status, _, payload = self.invoke(
            self.app,
            method="POST",
            path="/v1/envelopes",
            token=self.other_token,
            body=envelope.to_json().encode(),
        )

        self.assertEqual(status, "403 Forbidden")
        self.assertEqual(payload, {"error": {"code": "forbidden"}})
        self.assertNotIn(self.other.device_id, json.dumps(payload))

        class ExplodingRelay:
            def upload(self, **_: object) -> None:
                raise RuntimeError("DO-NOT-DISCLOSE-INTERNAL-SECRET")

        exploding = self.make_app(relay=ExplodingRelay())
        status, _, payload = self.invoke(
            exploding,
            method="POST",
            path="/v1/envelopes",
            token=self.sender_token,
            body=envelope.to_json().encode(),
        )
        self.assertEqual(status, "500 Internal Server Error")
        self.assertNotIn("SECRET", json.dumps(payload))

    def test_request_and_query_bounds_are_enforced(self) -> None:
        envelope = self.envelope()
        tiny = self.make_app(policy=RelayHttpPolicy(max_request_bytes=10))
        oversized = self.invoke(
            tiny,
            method="POST",
            path="/v1/envelopes",
            token=self.sender_token,
            body=envelope.to_json().encode(),
        )
        no_length = self.invoke(
            self.app,
            method="POST",
            path="/v1/envelopes",
            token=self.sender_token,
            body=envelope.to_json().encode(),
            include_length=False,
        )
        wrong_type = self.invoke(
            self.app,
            method="POST",
            path="/v1/envelopes",
            token=self.sender_token,
            body=envelope.to_json().encode(),
            content_type="text/plain",
        )
        duplicate_query = self.invoke(
            self.app,
            method="GET",
            path="/v1/envelopes",
            token=self.recipient_token,
            query="limit=1&limit=2",
        )
        excessive_limit = self.invoke(
            self.app,
            method="GET",
            path="/v1/envelopes",
            token=self.recipient_token,
            query="limit=999999",
        )
        pull_body = self.invoke(
            self.app,
            method="GET",
            path="/v1/envelopes",
            token=self.recipient_token,
            body=b"{}",
        )

        self.assertEqual(oversized[0], "413 Content Too Large")
        self.assertEqual(no_length[0], "411 Length Required")
        self.assertEqual(wrong_type[0], "415 Unsupported Media Type")
        self.assertEqual(duplicate_query[0], "400 Bad Request")
        self.assertEqual(excessive_limit[0], "400 Bad Request")
        self.assertEqual(
            pull_body[2],
            {"error": {"code": "request_body_not_allowed"}},
        )

    def test_http_rate_limit_survives_application_restart(self) -> None:
        policy = RelayHttpPolicy(requests_per_window=1, rate_window_seconds=60)
        first_app = self.make_app(policy=policy)
        first = self.invoke(
            first_app,
            method="GET",
            path="/v1/envelopes",
            token=self.recipient_token,
        )
        restarted = self.make_app(policy=policy)
        limited = self.invoke(
            restarted,
            method="GET",
            path="/v1/envelopes",
            token=self.recipient_token,
        )

        self.assertEqual(first[0], "200 OK")
        self.assertEqual(limited[0], "429 Too Many Requests")
        self.assertEqual(limited[1]["Retry-After"], "58")
        self.assertEqual(limited[2], {"error": {"code": "rate_limited"}})

    def test_rate_limit_is_atomic_across_store_instances(self) -> None:
        path = self.root / "concurrent-rate" / "limits.db"
        SQLiteRelayRateLimitStore(path)
        barrier = threading.Barrier(8)
        decisions = []
        failures = []

        def consume() -> None:
            try:
                store = SQLiteRelayRateLimitStore(path)
                barrier.wait()
                decisions.append(
                    store.consume(
                        self.sender.device_id,
                        "upload",
                        now_ms=2_000,
                        limit=3,
                        window_seconds=60,
                    )
                )
            except Exception as exc:  # pragma: no cover - asserted below
                failures.append(exc)

        threads = [threading.Thread(target=consume) for _ in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)

        self.assertFalse(failures)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(sum(item.allowed for item in decisions), 3)
        self.assertEqual(sum(not item.allowed for item in decisions), 5)


if __name__ == "__main__":
    unittest.main()
