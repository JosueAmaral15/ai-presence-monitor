from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from typing import BinaryIO, Callable, Iterable, Mapping, cast
from urllib.parse import parse_qs

from .sync_crypto import EncryptedSyncEnvelope, InvalidSyncEnvelopeError
from .sync_relay import (
    RelayAuthorizationError,
    RelayConflictError,
    RelayError,
    RelayPage,
    RelayQuotaError,
    RelayService,
    RelayStoredEnvelope,
)
from .sync_relay_auth import (
    RelayAuthenticationError,
    RelayCredentialError,
    RelayDeviceCredential,
    SQLiteRelayCredentialStore,
)
from .sync_relay_rate_limit import (
    RelayRateLimitError,
    SQLiteRelayRateLimitStore,
)
from .sync_relay_sqlite import RelayStorageError

StartResponse = Callable[[str, list[tuple[str, str]]], object]
NowProvider = Callable[[], int]
ACK_PATH = re.compile(r"^/v1/envelopes/([0-9a-f]{64})/ack$")
MAX_HTTP_PAGE_ITEMS = 10


@dataclass(frozen=True)
class RelayHttpPolicy:
    max_request_bytes: int = 400 * 1024
    max_query_bytes: int = 256
    max_authorization_bytes: int = 128
    max_page_items: int = MAX_HTTP_PAGE_ITEMS
    requests_per_window: int = 120
    rate_window_seconds: int = 60

    def __post_init__(self) -> None:
        for value, label in (
            (self.max_request_bytes, "request size"),
            (self.max_query_bytes, "query size"),
            (self.max_authorization_bytes, "authorization size"),
            (self.max_page_items, "page size"),
            (self.requests_per_window, "request limit"),
            (self.rate_window_seconds, "rate window"),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValueError(f"Relay HTTP {label} must be positive.")
        if self.max_page_items > MAX_HTTP_PAGE_ITEMS:
            raise ValueError("Relay HTTP page size exceeds the supported maximum.")


class RelayHttpApplication:
    def __init__(
        self,
        *,
        relay: RelayService,
        credentials: SQLiteRelayCredentialStore,
        rate_limits: SQLiteRelayRateLimitStore,
        policy: RelayHttpPolicy | None = None,
        now_ms: NowProvider | None = None,
    ):
        self.relay = relay
        self.credentials = credentials
        self.rate_limits = rate_limits
        self.policy = policy or RelayHttpPolicy()
        self.now_ms = now_ms or (lambda: int(time.time() * 1000))

    def __call__(
        self,
        environ: Mapping[str, object],
        start_response: StartResponse,
    ) -> Iterable[bytes]:
        try:
            response = self._dispatch(environ)
        except _HttpProblem as exc:
            response = _json_response(
                exc.status,
                {"error": {"code": exc.code}},
                extra_headers=exc.headers,
            )
        except (RelayCredentialError, RelayRateLimitError, RelayStorageError):
            response = _json_response(
                "503 Service Unavailable",
                {"error": {"code": "service_unavailable"}},
            )
        except Exception:
            response = _json_response(
                "500 Internal Server Error",
                {"error": {"code": "internal_error"}},
            )
        status, headers, body = response
        start_response(status, headers)
        return (body,)

    def _dispatch(
        self,
        environ: Mapping[str, object],
    ) -> tuple[str, list[tuple[str, str]], bytes]:
        if environ.get("wsgi.url_scheme") != "https":
            raise _HttpProblem("426 Upgrade Required", "https_required")
        method = _text(environ.get("REQUEST_METHOD"), maximum=16).upper()
        path = _text(environ.get("PATH_INFO"), maximum=200)
        route, allowed = _route(path)
        if route is None:
            raise _HttpProblem("404 Not Found", "not_found")
        if method not in allowed:
            raise _HttpProblem(
                "405 Method Not Allowed",
                "method_not_allowed",
                headers=(("Allow", ", ".join(sorted(allowed))),),
            )

        operation = (
            "pull" if method == "GET" else "upload"
        ) if route == "envelopes" else route

        credential = self._authenticate(environ)
        timestamp = self.now_ms()
        decision = self.rate_limits.consume(
            credential.device_id,
            operation,
            now_ms=timestamp,
            limit=self.policy.requests_per_window,
            window_seconds=self.policy.rate_window_seconds,
        )
        rate_headers = (
            ("X-RateLimit-Limit", str(self.policy.requests_per_window)),
            ("X-RateLimit-Remaining", str(decision.remaining)),
        )
        if not decision.allowed:
            raise _HttpProblem(
                "429 Too Many Requests",
                "rate_limited",
                headers=rate_headers
                + (("Retry-After", str(decision.retry_after_seconds)),),
            )

        try:
            if operation == "upload":
                envelope = EncryptedSyncEnvelope.from_dict(
                    self._read_json_object(environ)
                )
                stored = self.relay.upload(
                    authenticated_device_id=credential.device_id,
                    envelope=envelope,
                    now_ms=timestamp,
                )
                payload: object = _stored_dict(stored)
            elif operation == "pull":
                self._require_empty_body(environ)
                cursor, limit = self._pull_query(environ)
                page = self.relay.pull(
                    authenticated_device_id=credential.device_id,
                    cursor=cursor,
                    limit=limit,
                    now_ms=timestamp,
                )
                payload = _page_dict(page)
            else:
                self._require_empty_body(environ)
                match = ACK_PATH.fullmatch(path)
                if match is None:  # pragma: no cover - guaranteed by _route
                    raise _HttpProblem("404 Not Found", "not_found")
                acknowledged = self.relay.acknowledge(
                    authenticated_device_id=credential.device_id,
                    record_id=match.group(1),
                    now_ms=timestamp,
                )
                payload = {"acknowledged": acknowledged}
        except InvalidSyncEnvelopeError as exc:
            raise _HttpProblem("400 Bad Request", "invalid_envelope") from exc
        except RelayAuthorizationError as exc:
            raise _HttpProblem("403 Forbidden", "forbidden") from exc
        except RelayConflictError as exc:
            raise _HttpProblem("409 Conflict", "conflict") from exc
        except RelayQuotaError as exc:
            raise _HttpProblem("429 Too Many Requests", "relay_quota_exceeded") from exc
        except RelayError as exc:
            raise _HttpProblem("400 Bad Request", "invalid_request") from exc
        return _json_response("200 OK", payload, extra_headers=rate_headers)

    def _authenticate(
        self,
        environ: Mapping[str, object],
    ) -> RelayDeviceCredential:
        value = environ.get("HTTP_AUTHORIZATION")
        try:
            header = _text(value, maximum=self.policy.max_authorization_bytes)
        except _HttpProblem as exc:
            raise _unauthorized() from exc
        prefix = "Bearer "
        if not header.startswith(prefix) or header.count(" ") != 1:
            raise _unauthorized()
        try:
            return self.credentials.authenticate(header.removeprefix(prefix))
        except RelayAuthenticationError as exc:
            raise _unauthorized() from exc

    def _read_json_object(self, environ: Mapping[str, object]) -> dict[str, object]:
        content_type = environ.get("CONTENT_TYPE")
        if content_type not in {"application/json", "application/json; charset=utf-8"}:
            raise _HttpProblem("415 Unsupported Media Type", "unsupported_media_type")
        raw_length = environ.get("CONTENT_LENGTH")
        if (
            not isinstance(raw_length, str)
            or len(raw_length) > 20
            or not raw_length.isascii()
            or not raw_length.isdecimal()
        ):
            raise _HttpProblem("411 Length Required", "content_length_required")
        length = int(raw_length)
        if length <= 0:
            raise _HttpProblem("400 Bad Request", "invalid_json")
        if length > self.policy.max_request_bytes:
            raise _HttpProblem("413 Content Too Large", "request_too_large")
        stream = environ.get("wsgi.input")
        if stream is None or not hasattr(stream, "read"):
            raise _HttpProblem("400 Bad Request", "invalid_request")
        body = cast(BinaryIO, stream).read(length)
        if not isinstance(body, bytes) or len(body) != length:
            raise _HttpProblem("400 Bad Request", "invalid_request")
        try:
            parsed = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise _HttpProblem("400 Bad Request", "invalid_json") from exc
        if not isinstance(parsed, dict):
            raise _HttpProblem("400 Bad Request", "invalid_json")
        return cast(dict[str, object], parsed)

    @staticmethod
    def _require_empty_body(environ: Mapping[str, object]) -> None:
        raw_length = environ.get("CONTENT_LENGTH", "")
        if raw_length == "" or raw_length == "0":
            return
        if not isinstance(raw_length, str) or len(raw_length) > 20:
            raise _HttpProblem("400 Bad Request", "invalid_request")
        if not raw_length.isascii() or not raw_length.isdecimal():
            raise _HttpProblem("400 Bad Request", "invalid_request")
        if int(raw_length) != 0:
            raise _HttpProblem("400 Bad Request", "request_body_not_allowed")

    def _pull_query(self, environ: Mapping[str, object]) -> tuple[str | None, int]:
        query = _text(environ.get("QUERY_STRING", ""), maximum=self.policy.max_query_bytes)
        try:
            parsed = parse_qs(
                query,
                keep_blank_values=True,
                strict_parsing=True,
                max_num_fields=2,
            ) if query else {}
        except ValueError as exc:
            raise _HttpProblem("400 Bad Request", "invalid_query") from exc
        if set(parsed) - {"cursor", "limit"} or any(
            len(values) != 1 for values in parsed.values()
        ):
            raise _HttpProblem("400 Bad Request", "invalid_query")
        cursor_values = parsed.get("cursor")
        cursor = cursor_values[0] if cursor_values else None
        if cursor == "":
            raise _HttpProblem("400 Bad Request", "invalid_query")
        limit_values = parsed.get("limit")
        if not limit_values:
            return cursor, self.policy.max_page_items
        raw_limit = limit_values[0]
        if not raw_limit.isascii() or not raw_limit.isdecimal():
            raise _HttpProblem("400 Bad Request", "invalid_query")
        limit = int(raw_limit)
        if limit <= 0 or limit > self.policy.max_page_items:
            raise _HttpProblem("400 Bad Request", "invalid_query")
        return cursor, limit


@dataclass(frozen=True)
class _HttpProblem(Exception):
    status: str
    code: str
    headers: tuple[tuple[str, str], ...] = ()


def _unauthorized() -> _HttpProblem:
    return _HttpProblem(
        "401 Unauthorized",
        "unauthorized",
        headers=(("WWW-Authenticate", 'Bearer realm="ai-presence-relay"'),),
    )


def _route(path: str) -> tuple[str | None, frozenset[str]]:
    if path == "/v1/envelopes":
        return "envelopes", frozenset({"GET", "POST"})
    if ACK_PATH.fullmatch(path) is not None:
        return "ack", frozenset({"POST"})
    return None, frozenset()


def _text(value: object, *, maximum: int) -> str:
    if not isinstance(value, str) or len(value.encode("utf-8")) > maximum:
        raise _HttpProblem("400 Bad Request", "invalid_request")
    return value


def _stored_dict(stored: RelayStoredEnvelope) -> dict[str, object]:
    return {
        "sequence": stored.sequence,
        "envelope": stored.envelope.to_dict(),
        "uploaded_at_ms": stored.uploaded_at_ms,
        "expires_at_ms": stored.expires_at_ms,
    }


def _page_dict(page: RelayPage) -> dict[str, object]:
    return {
        "items": [_stored_dict(item) for item in page.items],
        "next_cursor": page.next_cursor,
    }


def _json_response(
    status: str,
    payload: object,
    *,
    extra_headers: tuple[tuple[str, str], ...] = (),
) -> tuple[str, list[tuple[str, str]], bytes]:
    body = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")
    headers = [
        ("Content-Type", "application/json"),
        ("Content-Length", str(len(body))),
        ("Cache-Control", "no-store"),
        ("X-Content-Type-Options", "nosniff"),
        *extra_headers,
    ]
    return status, headers, body
