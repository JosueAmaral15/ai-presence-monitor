from __future__ import annotations

import re
import threading
import time
from dataclasses import dataclass
from typing import Protocol

from .sync_crypto import EncryptedSyncEnvelope

DEVICE_ID = re.compile(r"^[0-9a-f]{32}$")
RECORD_ID = re.compile(r"^[0-9a-f]{64}$")
DEFAULT_RETENTION_SECONDS = 7 * 24 * 60 * 60
MAX_RETENTION_SECONDS = 30 * 24 * 60 * 60
MAX_FUTURE_CLOCK_SKEW_MS = 5 * 60 * 1000


class RelayError(RuntimeError):
    pass


class RelayAuthorizationError(RelayError):
    pass


class RelayConflictError(RelayError):
    pass


class RelayQuotaError(RelayError):
    pass


@dataclass(frozen=True)
class RelayPolicy:
    max_envelope_bytes: int = 384 * 1024
    max_pending_per_recipient: int = 10_000
    max_page_size: int = 200
    retention_seconds: int = DEFAULT_RETENTION_SECONDS

    def __post_init__(self) -> None:
        for value, label in (
            (self.max_envelope_bytes, "envelope size"),
            (self.max_pending_per_recipient, "recipient quota"),
            (self.max_page_size, "page size"),
            (self.retention_seconds, "retention"),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise RelayError(f"Relay {label} must be a positive integer.")
        if self.retention_seconds > MAX_RETENTION_SECONDS:
            raise RelayError("Relay retention exceeds the supported maximum.")


@dataclass(frozen=True)
class RelayStoredEnvelope:
    sequence: int
    envelope: EncryptedSyncEnvelope
    uploaded_at_ms: int
    expires_at_ms: int
    acknowledged_at_ms: int | None = None

    @property
    def active(self) -> bool:
        return self.acknowledged_at_ms is None


@dataclass(frozen=True)
class RelayPage:
    items: tuple[RelayStoredEnvelope, ...]
    next_cursor: str | None


class RelayRepository(Protocol):
    def get(self, record_id: str, recipient_device_id: str) -> RelayStoredEnvelope | None:
        ...

    def add_if_capacity(
        self,
        envelope: EncryptedSyncEnvelope,
        *,
        uploaded_at_ms: int,
        expires_at_ms: int,
        max_active: int,
    ) -> RelayStoredEnvelope | None:
        ...

    def list_active(
        self,
        recipient_device_id: str,
        *,
        after_sequence: int,
        limit: int,
        now_ms: int,
    ) -> tuple[RelayStoredEnvelope, ...]:
        ...

    def acknowledge(
        self,
        record_id: str,
        recipient_device_id: str,
        *,
        acknowledged_at_ms: int,
    ) -> RelayStoredEnvelope | None:
        ...

    def purge_expired(self, *, now_ms: int) -> int:
        ...


class RelayService:
    def __init__(
        self,
        repository: RelayRepository,
        *,
        policy: RelayPolicy | None = None,
    ):
        self.repository = repository
        self.policy = policy or RelayPolicy()

    def upload(
        self,
        *,
        authenticated_device_id: str,
        envelope: EncryptedSyncEnvelope,
        now_ms: int | None = None,
    ) -> RelayStoredEnvelope:
        device_id = _device_id(authenticated_device_id)
        timestamp = _timestamp(now_ms)
        if envelope.sender_device_id != device_id:
            raise RelayAuthorizationError("Authenticated device is not the sender.")
        if envelope.recipient_device_id == device_id:
            raise RelayAuthorizationError("Relay envelope cannot target its sender.")
        if envelope.created_at_ms > timestamp + MAX_FUTURE_CLOCK_SKEW_MS:
            raise RelayError("Relay envelope timestamp is too far in the future.")
        if len(envelope.to_json().encode("utf-8")) > self.policy.max_envelope_bytes:
            raise RelayQuotaError("Relay envelope exceeds the size limit.")

        self.repository.purge_expired(now_ms=timestamp)
        existing = self.repository.get(
            envelope.record_id,
            envelope.recipient_device_id,
        )
        if existing is not None:
            if existing.envelope != envelope:
                raise RelayConflictError(
                    "Relay record already exists with different ciphertext."
                )
            return existing
        stored = self.repository.add_if_capacity(
            envelope,
            uploaded_at_ms=timestamp,
            expires_at_ms=timestamp + self.policy.retention_seconds * 1000,
            max_active=self.policy.max_pending_per_recipient,
        )
        if stored is None:
            raise RelayQuotaError("Relay recipient pending quota is full.")
        if stored.envelope != envelope:
            raise RelayConflictError(
                "Relay record already exists with different ciphertext."
            )
        return stored

    def pull(
        self,
        *,
        authenticated_device_id: str,
        cursor: str | None = None,
        limit: int = 100,
        now_ms: int | None = None,
    ) -> RelayPage:
        recipient = _device_id(authenticated_device_id)
        if isinstance(limit, bool) or not 1 <= limit <= self.policy.max_page_size:
            raise RelayError("Relay page limit is out of range.")
        after_sequence = _cursor(cursor)
        timestamp = _timestamp(now_ms)
        self.repository.purge_expired(now_ms=timestamp)
        rows = self.repository.list_active(
            recipient,
            after_sequence=after_sequence,
            limit=limit + 1,
            now_ms=timestamp,
        )
        visible = rows[:limit]
        next_cursor = str(visible[-1].sequence) if len(rows) > limit else None
        return RelayPage(items=visible, next_cursor=next_cursor)

    def acknowledge(
        self,
        *,
        authenticated_device_id: str,
        record_id: str,
        now_ms: int | None = None,
    ) -> bool:
        recipient = _device_id(authenticated_device_id)
        clean_record = _record_id(record_id)
        timestamp = _timestamp(now_ms)
        self.repository.purge_expired(now_ms=timestamp)
        stored = self.repository.get(clean_record, recipient)
        if stored is None:
            return False
        if stored.envelope.recipient_device_id != recipient:
            raise RelayAuthorizationError("Authenticated device is not the recipient.")
        result = self.repository.acknowledge(
            clean_record,
            recipient,
            acknowledged_at_ms=timestamp,
        )
        return result is not None

    def purge_expired(self, *, now_ms: int | None = None) -> int:
        return self.repository.purge_expired(now_ms=_timestamp(now_ms))


class InMemoryRelayRepository:
    """Deterministic reference repository for tests; it is not durable storage."""

    def __init__(self) -> None:
        self._records: dict[tuple[str, str], RelayStoredEnvelope] = {}
        self._next_sequence = 1
        self._lock = threading.Lock()

    def get(self, record_id: str, recipient_device_id: str) -> RelayStoredEnvelope | None:
        with self._lock:
            return self._records.get((record_id, recipient_device_id))

    def add_if_capacity(
        self,
        envelope: EncryptedSyncEnvelope,
        *,
        uploaded_at_ms: int,
        expires_at_ms: int,
        max_active: int,
    ) -> RelayStoredEnvelope | None:
        key = (envelope.record_id, envelope.recipient_device_id)
        with self._lock:
            existing = self._records.get(key)
            if existing is not None:
                return existing
            active_count = sum(
                1
                for item in self._records.values()
                if item.envelope.recipient_device_id
                == envelope.recipient_device_id
                and item.active
                and item.expires_at_ms > uploaded_at_ms
            )
            if active_count >= max_active:
                return None
            stored = RelayStoredEnvelope(
                sequence=self._next_sequence,
                envelope=envelope,
                uploaded_at_ms=uploaded_at_ms,
                expires_at_ms=expires_at_ms,
            )
            self._next_sequence += 1
            self._records[key] = stored
            return stored

    def list_active(
        self,
        recipient_device_id: str,
        *,
        after_sequence: int,
        limit: int,
        now_ms: int,
    ) -> tuple[RelayStoredEnvelope, ...]:
        with self._lock:
            matches = (
                item
                for item in self._records.values()
                if item.envelope.recipient_device_id == recipient_device_id
                and item.sequence > after_sequence
                and item.active
                and item.expires_at_ms > now_ms
            )
            return tuple(sorted(matches, key=lambda item: item.sequence)[:limit])

    def acknowledge(
        self,
        record_id: str,
        recipient_device_id: str,
        *,
        acknowledged_at_ms: int,
    ) -> RelayStoredEnvelope | None:
        key = (record_id, recipient_device_id)
        with self._lock:
            stored = self._records.get(key)
            if stored is None:
                return None
            if stored.acknowledged_at_ms is None:
                stored = RelayStoredEnvelope(
                    sequence=stored.sequence,
                    envelope=stored.envelope,
                    uploaded_at_ms=stored.uploaded_at_ms,
                    expires_at_ms=stored.expires_at_ms,
                    acknowledged_at_ms=acknowledged_at_ms,
                )
                self._records[key] = stored
            return stored

    def purge_expired(self, *, now_ms: int) -> int:
        with self._lock:
            keys = [
                key
                for key, item in self._records.items()
                if item.expires_at_ms <= now_ms
            ]
            for key in keys:
                del self._records[key]
            return len(keys)

    def serialized_envelopes(self) -> tuple[str, ...]:
        with self._lock:
            return tuple(
                item.envelope.to_json()
                for item in sorted(
                    self._records.values(),
                    key=lambda value: value.sequence,
                )
            )


def _device_id(value: object) -> str:
    if not isinstance(value, str) or DEVICE_ID.fullmatch(value) is None:
        raise RelayAuthorizationError("Authenticated device ID is invalid.")
    return value


def _record_id(value: object) -> str:
    if not isinstance(value, str) or RECORD_ID.fullmatch(value) is None:
        raise RelayError("Relay record ID is invalid.")
    return value


def _cursor(value: str | None) -> int:
    if value is None:
        return 0
    if not value.isascii() or not value.isdecimal() or len(value) > 20:
        raise RelayError("Relay cursor is invalid.")
    sequence = int(value)
    if sequence < 0:
        raise RelayError("Relay cursor is invalid.")
    return sequence


def _timestamp(value: int | None) -> int:
    timestamp = int(time.time() * 1000) if value is None else value
    if isinstance(timestamp, bool) or not isinstance(timestamp, int) or timestamp < 0:
        raise RelayError("Relay timestamp is invalid.")
    return timestamp
