from __future__ import annotations

import json
import re
from dataclasses import dataclass

from .store import AgentConversation, AgentMessage
from .sync_crypto import derive_sync_record_id

SYNC_CHAT_RECORD_VERSION = 1
SYNC_CHAT_RECORD_KIND = "chat_message"
HEX_ID = re.compile(r"^[0-9a-f]{32}$")
RECORD_ID = re.compile(r"^[0-9a-f]{64}$")


class SyncRecordError(RuntimeError):
    pass


@dataclass(frozen=True)
class SyncChatRecord:
    version: int
    kind: str
    record_id: str
    origin_device_id: str
    conversation_id: str
    worker_id: str
    agent_name: str
    session_id: str
    title: str | None
    message_id: str
    role: str
    direction: str
    transport: str
    content: str
    correlation_kind: str | None
    correlation_id: str | None
    created_at_ms: int

    def __post_init__(self) -> None:
        _require_version(self.version)
        if self.kind != SYNC_CHAT_RECORD_KIND:
            raise SyncRecordError("Unsupported synchronization record kind.")
        _require_pattern(self.origin_device_id, "origin device ID", HEX_ID)
        _require_pattern(self.conversation_id, "conversation ID", HEX_ID)
        _require_pattern(self.message_id, "message ID", HEX_ID)
        _require_pattern(self.record_id, "record ID", RECORD_ID)
        expected_id = derive_sync_record_id(self.origin_device_id, self.message_id)
        if self.record_id != expected_id:
            raise SyncRecordError("Synchronization record ID does not match its origin.")
        _require_line(self.worker_id, "worker", 512)
        _require_line(self.agent_name, "agent", 200)
        _require_line(self.session_id, "session", 512)
        _optional_line(self.title, "title", 200)
        _require_choice(self.role, "role", {"human", "agent", "system"})
        _require_choice(
            self.direction,
            "direction",
            {"to_agent", "from_agent", "local"},
        )
        _require_choice(self.transport, "transport", {"native", "discord", "local"})
        _require_text(self.content, "content", 16_000)
        _optional_line(self.correlation_kind, "correlation kind", 100)
        _optional_line(self.correlation_id, "correlation ID", 512)
        if (self.correlation_kind is None) != (self.correlation_id is None):
            raise SyncRecordError("Correlation kind and ID must be provided together.")
        if isinstance(self.created_at_ms, bool) or self.created_at_ms < 0:
            raise SyncRecordError("Synchronization record timestamp is invalid.")

    @classmethod
    def from_chat(
        cls,
        conversation: AgentConversation,
        message: AgentMessage,
        *,
        origin_device_id: str,
    ) -> SyncChatRecord:
        if message.conversation_id != conversation.conversation_id:
            raise SyncRecordError("Message does not belong to the conversation.")
        return cls(
            version=SYNC_CHAT_RECORD_VERSION,
            kind=SYNC_CHAT_RECORD_KIND,
            record_id=derive_sync_record_id(origin_device_id, message.message_id),
            origin_device_id=origin_device_id,
            conversation_id=conversation.conversation_id,
            worker_id=conversation.worker_id,
            agent_name=conversation.agent_name,
            session_id=conversation.session_id,
            title=conversation.title,
            message_id=message.message_id,
            role=message.role,
            direction=message.direction,
            transport=message.transport,
            content=message.content,
            correlation_kind=message.correlation_kind,
            correlation_id=message.correlation_id,
            created_at_ms=int(message.created_at * 1000),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "version": self.version,
            "kind": self.kind,
            "record_id": self.record_id,
            "origin_device_id": self.origin_device_id,
            "conversation_id": self.conversation_id,
            "worker_id": self.worker_id,
            "agent_name": self.agent_name,
            "session_id": self.session_id,
            "title": self.title,
            "message_id": self.message_id,
            "role": self.role,
            "direction": self.direction,
            "transport": self.transport,
            "content": self.content,
            "correlation_kind": self.correlation_kind,
            "correlation_id": self.correlation_id,
            "created_at_ms": self.created_at_ms,
        }

    def to_bytes(self) -> bytes:
        return json.dumps(
            self.to_dict(),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        ).encode("utf-8")

    @classmethod
    def from_bytes(cls, value: bytes) -> SyncChatRecord:
        try:
            document = json.loads(value)
        except (json.JSONDecodeError, UnicodeDecodeError, TypeError) as exc:
            raise SyncRecordError("Synchronization record is invalid JSON.") from exc
        if not isinstance(document, dict) or set(document) != set(_FIELD_NAMES):
            raise SyncRecordError("Synchronization record fields are invalid.")
        return cls(**{name: document[name] for name in _FIELD_NAMES})


_FIELD_NAMES = tuple(SyncChatRecord.__dataclass_fields__)


def _require_version(value: object) -> None:
    if value != SYNC_CHAT_RECORD_VERSION or isinstance(value, bool):
        raise SyncRecordError("Unsupported synchronization record version.")


def _require_pattern(value: object, label: str, pattern: re.Pattern[str]) -> str:
    text = _require_line(value, label, 128)
    if pattern.fullmatch(text) is None:
        raise SyncRecordError(f"Invalid synchronization {label}.")
    return text


def _require_choice(value: object, label: str, choices: set[str]) -> str:
    text = _require_line(value, label, 32)
    if text not in choices:
        raise SyncRecordError(f"Invalid synchronization {label}.")
    return text


def _require_line(value: object, label: str, maximum: int) -> str:
    if not isinstance(value, str) or not value or len(value) > maximum:
        raise SyncRecordError(f"Invalid synchronization {label}.")
    if value != value.strip() or any(character in value for character in "\r\n\x00"):
        raise SyncRecordError(f"Invalid synchronization {label}.")
    return value


def _require_text(value: object, label: str, maximum: int) -> str:
    if not isinstance(value, str) or not value or len(value) > maximum:
        raise SyncRecordError(f"Invalid synchronization {label}.")
    if value != value.strip() or "\x00" in value:
        raise SyncRecordError(f"Invalid synchronization {label}.")
    return value


def _optional_line(value: object, label: str, maximum: int) -> str | None:
    if value is None:
        return None
    return _require_line(value, label, maximum)
