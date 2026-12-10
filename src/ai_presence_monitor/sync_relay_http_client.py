from __future__ import annotations

import ipaddress
import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from http.client import HTTPException, HTTPMessage
from typing import IO, ContextManager, Protocol, cast
from urllib.parse import urlencode, urlsplit

from .sync_crypto import EncryptedSyncEnvelope, InvalidSyncEnvelopeError
from .sync_relay import DEVICE_ID, RelayPage, RelayStoredEnvelope
from .sync_relay_auth import TOKEN_PATTERN
from .sync_relay_http import MAX_HTTP_PAGE_ITEMS

SAFE_ERROR_CODE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")


class RelayHttpClientError(RuntimeError):
    pass


class RemoteRelayError(RelayHttpClientError):
    def __init__(self, *, status_code: int | None, code: str, retryable: bool):
        self.status_code = status_code
        self.code = code
        self.retryable = retryable
        status = "transport" if status_code is None else str(status_code)
        super().__init__(
            f"Relay HTTP request failed (status={status}, code={code}, "
            f"retryable={str(retryable).lower()})."
        )


@dataclass(frozen=True)
class RelayHttpClientPolicy:
    timeout_seconds: float = 15.0
    max_response_bytes: int = 5 * 1024 * 1024
    max_page_items: int = MAX_HTTP_PAGE_ITEMS

    def __post_init__(self) -> None:
        if (
            isinstance(self.timeout_seconds, bool)
            or not isinstance(self.timeout_seconds, (int, float))
            or not 0 < self.timeout_seconds <= 120
        ):
            raise RelayHttpClientError("Relay HTTP timeout is invalid.")
        for value, label in (
            (self.max_response_bytes, "response size"),
            (self.max_page_items, "page size"),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise RelayHttpClientError(f"Relay HTTP {label} is invalid.")
        if self.max_page_items > MAX_HTTP_PAGE_ITEMS:
            raise RelayHttpClientError(
                "Relay HTTP page size exceeds the supported maximum."
            )


class HttpHeaders(Protocol):
    def get(self, name: str, default: str | None = None) -> str | None:
        ...


class HttpResponse(Protocol):
    status: int
    headers: HttpHeaders

    def read(self, amt: int = -1) -> bytes:
        ...


class RelayUrlOpener(Protocol):
    def __call__(
        self,
        request: urllib.request.Request,
        timeout: float,
    ) -> ContextManager[HttpResponse]:
        ...


class RelayHttpTransport:
    def __init__(
        self,
        base_url: str,
        token: str,
        *,
        device_id: str,
        policy: RelayHttpClientPolicy | None = None,
        opener: RelayUrlOpener | None = None,
    ):
        self.base_url = _https_origin(base_url)
        if not isinstance(token, str) or TOKEN_PATTERN.fullmatch(token) is None:
            raise RelayHttpClientError("Relay HTTP credential is invalid.")
        if not isinstance(device_id, str) or DEVICE_ID.fullmatch(device_id) is None:
            raise RelayHttpClientError("Relay HTTP device ID is invalid.")
        self._token = token
        self.device_id = device_id
        self.policy = policy or RelayHttpClientPolicy()
        self._opener = opener or _default_open

    def upload(
        self,
        *,
        authenticated_device_id: str,
        envelope: EncryptedSyncEnvelope,
        now_ms: int | None = None,
    ) -> RelayStoredEnvelope:
        self._require_device(authenticated_device_id)
        del now_ms
        payload = self._request(
            "POST",
            "/v1/envelopes",
            body=envelope.to_json().encode("utf-8"),
        )
        return _stored_envelope(payload)

    def pull(
        self,
        *,
        authenticated_device_id: str,
        cursor: str | None = None,
        limit: int = 10,
        now_ms: int | None = None,
    ) -> RelayPage:
        self._require_device(authenticated_device_id)
        del now_ms
        if isinstance(limit, bool) or not isinstance(limit, int):
            raise RelayHttpClientError("Relay HTTP page limit is invalid.")
        if not 1 <= limit <= self.policy.max_page_items:
            raise RelayHttpClientError("Relay HTTP page limit is invalid.")
        query: dict[str, str | int] = {"limit": limit}
        if cursor is not None:
            if not cursor.isascii() or not cursor.isdecimal() or len(cursor) > 20:
                raise RelayHttpClientError("Relay HTTP cursor is invalid.")
            query["cursor"] = cursor
        payload = self._request(
            "GET",
            f"/v1/envelopes?{urlencode(query)}",
        )
        return _relay_page(payload, maximum=limit)

    def acknowledge(
        self,
        *,
        authenticated_device_id: str,
        record_id: str,
        now_ms: int | None = None,
    ) -> bool:
        self._require_device(authenticated_device_id)
        del now_ms
        if not re.fullmatch(r"[0-9a-f]{64}", record_id):
            raise RelayHttpClientError("Relay HTTP record ID is invalid.")
        payload = self._request(
            "POST",
            f"/v1/envelopes/{record_id}/ack",
        )
        _exact_keys(payload, {"acknowledged"}, "acknowledgement")
        acknowledged = payload["acknowledged"]
        if not isinstance(acknowledged, bool):
            raise RelayHttpClientError("Relay HTTP acknowledgement is invalid.")
        return acknowledged

    def _require_device(self, value: str) -> None:
        if value != self.device_id:
            raise RelayHttpClientError("Relay HTTP device identity does not match.")

    def _request(
        self,
        method: str,
        path: str,
        *,
        body: bytes | None = None,
    ) -> dict[str, object]:
        headers = {
            "Accept": "application/json",
            "Authorization": f"Bearer {self._token}",
            "User-Agent": "ai-presence-monitor-relay/1",
        }
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(
            self.base_url + path,
            data=body,
            headers=headers,
            method=method,
        )
        try:
            with self._opener(request, float(self.policy.timeout_seconds)) as response:
                status = response.status
                content_type = response.headers.get("Content-Type", "") or ""
                if status != 200:
                    raise RemoteRelayError(
                        status_code=status,
                        code="unexpected_status",
                        retryable=_retryable_status(status),
                    )
                if content_type.split(";", 1)[0].strip().lower() != "application/json":
                    raise RelayHttpClientError("Relay HTTP response type is invalid.")
                raw = response.read(self.policy.max_response_bytes + 1)
        except urllib.error.HTTPError as exc:
            raw = _read_error_body(exc, self.policy.max_response_bytes)
            raise RemoteRelayError(
                status_code=exc.code,
                code=_error_code(raw),
                retryable=_retryable_status(exc.code),
            ) from exc
        except (urllib.error.URLError, HTTPException, TimeoutError, OSError) as exc:
            raise RemoteRelayError(
                status_code=None,
                code="transport_error",
                retryable=True,
            ) from exc
        if not isinstance(raw, bytes) or len(raw) > self.policy.max_response_bytes:
            raise RelayHttpClientError("Relay HTTP response exceeds the size limit.")
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RelayHttpClientError("Relay HTTP response is invalid JSON.") from exc
        if not isinstance(payload, dict):
            raise RelayHttpClientError("Relay HTTP response must be a JSON object.")
        return cast(dict[str, object], payload)


class _RejectRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: IO[bytes],
        code: int,
        msg: str,
        headers: HTTPMessage,
        newurl: str,
    ) -> None:
        del req, fp, code, msg, headers, newurl
        return None


_NO_REDIRECT_OPENER = urllib.request.build_opener(_RejectRedirect())


def _default_open(
    request: urllib.request.Request,
    timeout: float,
) -> ContextManager[HttpResponse]:
    return cast(
        ContextManager[HttpResponse],
        _NO_REDIRECT_OPENER.open(request, timeout=timeout),
    )


def _https_origin(value: object) -> str:
    if not isinstance(value, str) or not value.isascii() or len(value) > 2048:
        raise RelayHttpClientError("Relay HTTP base URL is invalid.")
    parsed = urlsplit(value)
    try:
        port = parsed.port
    except ValueError as exc:
        raise RelayHttpClientError("Relay HTTP base URL is invalid.") from exc
    hostname = parsed.hostname
    if (
        parsed.scheme != "https"
        or not hostname
        or not _valid_hostname(hostname)
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
    ):
        raise RelayHttpClientError("Relay HTTP base URL must be an HTTPS origin.")
    if port is not None and not 1 <= port <= 65535:
        raise RelayHttpClientError("Relay HTTP base URL is invalid.")
    host_text = f"[{hostname}]" if ":" in hostname else hostname
    expected_netloc = host_text if port is None else f"{host_text}:{port}"
    if parsed.netloc.lower() != expected_netloc.lower():
        raise RelayHttpClientError("Relay HTTP base URL is invalid.")
    return value.rstrip("/")


def _valid_hostname(value: str) -> bool:
    if ":" in value:
        if "%" in value:
            return False
        try:
            ipaddress.IPv6Address(value)
        except ipaddress.AddressValueError:
            return False
        return True
    hostname = value[:-1] if value.endswith(".") else value
    if not hostname or len(hostname) > 253:
        return False
    label_pattern = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$")
    return all(label_pattern.fullmatch(label) is not None for label in hostname.split("."))


def _stored_envelope(value: object) -> RelayStoredEnvelope:
    if not isinstance(value, dict):
        raise RelayHttpClientError("Relay HTTP stored envelope is invalid.")
    payload = cast(dict[str, object], value)
    _exact_keys(
        payload,
        {"sequence", "envelope", "uploaded_at_ms", "expires_at_ms"},
        "stored envelope",
    )
    sequence = _positive_integer(payload["sequence"], "sequence")
    uploaded = _non_negative_integer(payload["uploaded_at_ms"], "upload time")
    expires = _non_negative_integer(payload["expires_at_ms"], "expiry time")
    if expires <= uploaded:
        raise RelayHttpClientError("Relay HTTP stored envelope expiry is invalid.")
    envelope_value = payload["envelope"]
    if not isinstance(envelope_value, dict):
        raise RelayHttpClientError("Relay HTTP envelope is invalid.")
    try:
        envelope = EncryptedSyncEnvelope.from_dict(envelope_value)
    except InvalidSyncEnvelopeError as exc:
        raise RelayHttpClientError("Relay HTTP envelope is invalid.") from exc
    return RelayStoredEnvelope(
        sequence=sequence,
        envelope=envelope,
        uploaded_at_ms=uploaded,
        expires_at_ms=expires,
    )


def _relay_page(value: dict[str, object], *, maximum: int) -> RelayPage:
    _exact_keys(value, {"items", "next_cursor"}, "page")
    items_value = value["items"]
    if not isinstance(items_value, list) or len(items_value) > maximum:
        raise RelayHttpClientError("Relay HTTP page items are invalid.")
    items = tuple(_stored_envelope(item) for item in items_value)
    cursor = value["next_cursor"]
    if cursor is not None and (
        not isinstance(cursor, str)
        or not cursor.isascii()
        or not cursor.isdecimal()
        or len(cursor) > 20
    ):
        raise RelayHttpClientError("Relay HTTP next cursor is invalid.")
    return RelayPage(items=items, next_cursor=cursor)


def _exact_keys(value: dict[str, object], expected: set[str], label: str) -> None:
    if set(value) != expected:
        raise RelayHttpClientError(f"Relay HTTP {label} fields are invalid.")


def _positive_integer(value: object, label: str) -> int:
    result = _non_negative_integer(value, label)
    if result == 0:
        raise RelayHttpClientError(f"Relay HTTP {label} is invalid.")
    return result


def _non_negative_integer(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise RelayHttpClientError(f"Relay HTTP {label} is invalid.")
    return value


def _read_error_body(exc: urllib.error.HTTPError, maximum: int) -> bytes:
    try:
        body = exc.read(maximum + 1)
    except (HTTPException, OSError):
        return b""
    return body if isinstance(body, bytes) and len(body) <= maximum else b""


def _error_code(raw: bytes) -> str:
    try:
        payload = json.loads(raw.decode("utf-8"))
        code = payload["error"]["code"]
    except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError):
        return "remote_error"
    if not isinstance(code, str) or SAFE_ERROR_CODE.fullmatch(code) is None:
        return "remote_error"
    return code


def _retryable_status(status: int) -> bool:
    return status in {408, 425, 429} or 500 <= status <= 599
