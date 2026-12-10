from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .store import PresenceStore
from .sync_crypto import DevicePrivateIdentity
from .sync_engine import PullResult, PushResult, SyncEngine
from .sync_identity import TrustedPeerStore
from .sync_merge import SyncMergeResult, merge_sync_chat_record
from .sync_records import SyncChatRecord


class SyncProjectionJournal(Protocol):
    def list_unmerged(
        self,
        *,
        recipient: DevicePrivateIdentity,
        peers: TrustedPeerStore,
        limit: int = 100,
    ) -> tuple[SyncChatRecord, ...]:
        ...

    def mark_merged(
        self,
        record_id: str,
        *,
        now_ms: int | None = None,
    ) -> int:
        ...


@dataclass(frozen=True)
class SyncServiceResult:
    push: PushResult
    pull: PullResult
    merged: tuple[SyncMergeResult, ...]


class SyncApplicationService:
    def __init__(
        self,
        *,
        engine: SyncEngine,
        journal: SyncProjectionJournal,
        chat_store: PresenceStore,
    ):
        self.engine = engine
        self.journal = journal
        self.chat_store = chat_store

    def run_once(
        self,
        *,
        push_limit: int = 100,
        pull_limit: int = 100,
        merge_limit: int = 100,
        cursor: str | None = None,
        now_ms: int | None = None,
    ) -> SyncServiceResult:
        merged = list(self._merge_backlog(limit=merge_limit, now_ms=now_ms))
        push = self.engine.push_pending(limit=push_limit, now_ms=now_ms)
        pull = self.engine.pull_once(
            cursor=cursor,
            limit=pull_limit,
            now_ms=now_ms,
        )
        merged.extend(self._merge_backlog(limit=merge_limit, now_ms=now_ms))
        return SyncServiceResult(
            push=push,
            pull=pull,
            merged=tuple(merged),
        )

    def _merge_backlog(
        self,
        *,
        limit: int,
        now_ms: int | None,
    ) -> tuple[SyncMergeResult, ...]:
        merged = []
        for record in self.journal.list_unmerged(
            recipient=self.engine.identity,
            peers=self.engine.peers,
            limit=limit,
        ):
            result = merge_sync_chat_record(
                self.chat_store,
                record,
                now=None if now_ms is None else now_ms / 1000,
            )
            self.journal.mark_merged(record.record_id, now_ms=now_ms)
            merged.append(result)
        return tuple(merged)
