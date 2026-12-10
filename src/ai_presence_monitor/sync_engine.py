from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .sync_crypto import DevicePrivateIdentity, EncryptedSyncEnvelope, SyncReplayError
from .sync_identity import TrustedPeerStore
from .sync_journal import OutboxItem
from .sync_records import SyncChatRecord
from .sync_relay import RelayPage, RelayStoredEnvelope


class SyncEngineError(RuntimeError):
    pass


class SyncJournalPort(Protocol):
    def list_pending(
        self,
        *,
        peers: TrustedPeerStore,
        limit: int = 100,
    ) -> tuple[OutboxItem, ...]:
        ...

    def mark_uploaded(
        self,
        record_id: str,
        recipient_device_id: str,
        *,
        receipt_id: str,
        now_ms: int | None = None,
    ) -> OutboxItem:
        ...

    def import_envelope(
        self,
        envelope: EncryptedSyncEnvelope,
        *,
        recipient: DevicePrivateIdentity,
        peers: TrustedPeerStore,
        now_ms: int | None = None,
    ) -> SyncChatRecord:
        ...


class RelayTransport(Protocol):
    def upload(
        self,
        *,
        authenticated_device_id: str,
        envelope: EncryptedSyncEnvelope,
        now_ms: int | None = None,
    ) -> RelayStoredEnvelope:
        ...

    def pull(
        self,
        *,
        authenticated_device_id: str,
        cursor: str | None = None,
        limit: int = 100,
        now_ms: int | None = None,
    ) -> RelayPage:
        ...

    def acknowledge(
        self,
        *,
        authenticated_device_id: str,
        record_id: str,
        now_ms: int | None = None,
    ) -> bool:
        ...


@dataclass(frozen=True)
class PushResult:
    uploaded: tuple[OutboxItem, ...]


@dataclass(frozen=True)
class PullResult:
    imported: tuple[SyncChatRecord, ...]
    acknowledged_count: int
    next_cursor: str | None


class SyncEngine:
    def __init__(
        self,
        *,
        identity: DevicePrivateIdentity,
        peers: TrustedPeerStore,
        journal: SyncJournalPort,
        relay: RelayTransport,
    ):
        self.identity = identity
        self.peers = peers
        self.journal = journal
        self.relay = relay

    def push_pending(
        self,
        *,
        limit: int = 100,
        now_ms: int | None = None,
    ) -> PushResult:
        uploaded = []
        for item in self.journal.list_pending(peers=self.peers, limit=limit):
            stored = self.relay.upload(
                authenticated_device_id=self.identity.device_id,
                envelope=item.envelope,
                now_ms=now_ms,
            )
            receipt_id = f"relay-sequence:{stored.sequence}"
            uploaded.append(
                self.journal.mark_uploaded(
                    item.record_id,
                    item.recipient_device_id,
                    receipt_id=receipt_id,
                    now_ms=now_ms,
                )
            )
        return PushResult(uploaded=tuple(uploaded))

    def pull_once(
        self,
        *,
        cursor: str | None = None,
        limit: int = 100,
        now_ms: int | None = None,
    ) -> PullResult:
        page = self.relay.pull(
            authenticated_device_id=self.identity.device_id,
            cursor=cursor,
            limit=limit,
            now_ms=now_ms,
        )
        imported = []
        acknowledged = 0
        for item in page.items:
            try:
                record = self.journal.import_envelope(
                    item.envelope,
                    recipient=self.identity,
                    peers=self.peers,
                    now_ms=now_ms,
                )
            except SyncReplayError:
                record = None
            confirmed = self.relay.acknowledge(
                authenticated_device_id=self.identity.device_id,
                record_id=item.envelope.record_id,
                now_ms=now_ms,
            )
            if not confirmed:
                raise SyncEngineError(
                    "Relay did not confirm an envelope that was durably imported."
                )
            acknowledged += 1
            if record is not None:
                imported.append(record)
        return PullResult(
            imported=tuple(imported),
            acknowledged_count=acknowledged,
            next_cursor=page.next_cursor,
        )
