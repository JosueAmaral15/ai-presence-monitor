from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal
from urllib.parse import urlsplit

from .agent_chat import AgentChatError, append_message, ensure_conversation
from .store import AgentMessage, PresenceStore

MAX_BACKFILL_MESSAGES = 1_000
BACKFILL_CORRELATION_KIND = "discord_backfill"

_IDENTIFIER = r"[0-9a-f]{32}"
_CHAT_PATTERN = re.compile(
    rf"\A\*\*(?P<heading>Resposta do AI-worker|Mensagem do usuario para o AI-worker)\*\*\n"
    rf"Mensagem: `(?P<local_id>{_IDENTIFIER})`\n"
    r"Worker: `(?P<worker>[^`\r\n]+)`\n"
    r"Agente: `(?P<agent>[^`\r\n]+)`\n\n"
    r"(?P<content>[\s\S]+)\Z"
)
_QUESTION_PATTERN = re.compile(
    rf"\A\*\*Pergunta do AI-worker\*\*\nID: `(?P<question_id>{_IDENTIFIER})`\n"
    r"Worker: `(?P<worker>[^`\r\n]+)`\n\n"
    r"(?P<content>[\s\S]+)\n\n"
    r"Use \*\*Responder\*\* nesta mensagem\. Somente usuarios autorizados serao aceitos\.\Z"
)


class DiscordBackfillError(RuntimeError):
    pass


@dataclass(frozen=True)
class DiscordBackfillResult:
    scanned: int
    eligible: int
    imported: int
    existing: int
    ignored: int
    conversation_id: str | None


@dataclass(frozen=True)
class _Candidate:
    external_message_id: str
    role: Literal["human", "agent"]
    direction: Literal["to_agent", "from_agent"]
    content: str
    created_at: float


def discord_webhook_id(webhook_url: str) -> str:
    parsed = urlsplit(webhook_url)
    parts = [part for part in parsed.path.split("/") if part]
    try:
        webhooks_index = parts.index("webhooks")
        value = parts[webhooks_index + 1]
    except (ValueError, IndexError) as exc:
        raise DiscordBackfillError(
            "The configured Discord webhook URL has no numeric webhook ID."
        ) from exc
    if not value.isdigit():
        raise DiscordBackfillError(
            "The configured Discord webhook URL has no numeric webhook ID."
        )
    return value


def project_discord_backfill(
    store: PresenceStore,
    *,
    messages: list[dict[str, Any]],
    channel_id: str,
    webhook_id: str,
    allowed_user_ids: tuple[str, ...],
    source_worker_id: str,
    target_worker_id: str,
    agent_name: str,
    session_id: str,
) -> DiscordBackfillResult:
    if not 0 <= len(messages) <= MAX_BACKFILL_MESSAGES:
        raise DiscordBackfillError(
            f"Discord backfill accepts at most {MAX_BACKFILL_MESSAGES} messages."
        )
    if not channel_id.isdigit() or not webhook_id.isdigit():
        raise DiscordBackfillError("Discord channel and webhook IDs must be numeric.")
    if not allowed_user_ids or any(not item.isdigit() for item in allowed_user_ids):
        raise DiscordBackfillError("At least one numeric Discord user ID is required.")
    source_worker = _required_line(source_worker_id, "source worker", 512)
    target_worker = _required_line(target_worker_id, "target worker", 512)
    agent = _required_line(agent_name, "agent", 200)
    session = _required_line(session_id, "session", 512)

    ordered = sorted(messages, key=_message_sort_key)
    candidates: list[_Candidate] = []
    marked_questions: set[str] = set()
    for raw_message in ordered:
        parsed = _monitor_candidate(
            raw_message,
            channel_id=channel_id,
            webhook_id=webhook_id,
            source_worker_id=source_worker,
            agent_name=agent,
        )
        if parsed is None:
            continue
        monitor_candidate, is_question = parsed
        candidates.append(monitor_candidate)
        if is_question:
            marked_questions.add(monitor_candidate.external_message_id)

    allowed_users = frozenset(allowed_user_ids)
    for raw_message in ordered:
        reply_candidate = _human_reply_candidate(
            raw_message,
            channel_id=channel_id,
            allowed_user_ids=allowed_users,
            marked_questions=marked_questions,
        )
        if reply_candidate is not None:
            candidates.append(reply_candidate)

    candidates = _unique_candidates(candidates)
    candidates.sort(key=lambda item: (item.created_at, int(item.external_message_id)))
    if not candidates:
        return DiscordBackfillResult(
            scanned=len(messages),
            eligible=0,
            imported=0,
            existing=0,
            ignored=len(messages),
            conversation_id=None,
        )

    conversation = ensure_conversation(
        store,
        worker_id=target_worker,
        agent_name=agent,
        session_id=session,
    )
    imported = 0
    existing = 0
    for candidate in candidates:
        current = store.get_agent_message_by_correlation(
            BACKFILL_CORRELATION_KIND,
            candidate.external_message_id,
        )
        if current is not None:
            _verify_existing(current, candidate, conversation.conversation_id)
            _ensure_discord_metadata(store, current, candidate, channel_id)
            existing += 1
            continue
        stored_message = append_message(
            store,
            conversation_id=conversation.conversation_id,
            role=candidate.role,
            direction=candidate.direction,
            transport="discord",
            content=candidate.content,
            state="received",
            correlation_kind=BACKFILL_CORRELATION_KIND,
            correlation_id=candidate.external_message_id,
            created_at=candidate.created_at,
        )
        _verify_existing(stored_message, candidate, conversation.conversation_id)
        _ensure_discord_metadata(store, stored_message, candidate, channel_id)
        imported += 1

    return DiscordBackfillResult(
        scanned=len(messages),
        eligible=len(candidates),
        imported=imported,
        existing=existing,
        ignored=len(messages) - len(candidates),
        conversation_id=conversation.conversation_id,
    )


def _monitor_candidate(
    message: dict[str, Any],
    *,
    channel_id: str,
    webhook_id: str,
    source_worker_id: str,
    agent_name: str,
) -> tuple[_Candidate, bool] | None:
    if not _base_message_allowed(message, channel_id=channel_id):
        return None
    if _snowflake(message.get("webhook_id")) != webhook_id:
        return None
    author = message.get("author")
    if not isinstance(author, dict) or author.get("bot") is not True:
        return None
    content = message.get("content")
    if not isinstance(content, str):
        return None
    external_id = _snowflake(message.get("id"))
    created_at = _discord_timestamp(message.get("timestamp"))
    if external_id is None or created_at is None:
        return None

    chat_match = _CHAT_PATTERN.fullmatch(content)
    if chat_match is not None:
        if (
            chat_match.group("worker") != source_worker_id
            or chat_match.group("agent") != agent_name
        ):
            return None
        body = chat_match.group("content").strip()
        if not body:
            return None
        is_agent = chat_match.group("heading") == "Resposta do AI-worker"
        return (
            _Candidate(
                external_message_id=external_id,
                role="agent" if is_agent else "human",
                direction="from_agent" if is_agent else "to_agent",
                content=body,
                created_at=created_at,
            ),
            False,
        )

    question_match = _QUESTION_PATTERN.fullmatch(content)
    if question_match is None or question_match.group("worker") != source_worker_id:
        return None
    prompt = question_match.group("content").strip()
    if not prompt:
        return None
    return (
        _Candidate(
            external_message_id=external_id,
            role="agent",
            direction="from_agent",
            content=prompt,
            created_at=created_at,
        ),
        True,
    )


def _human_reply_candidate(
    message: dict[str, Any],
    *,
    channel_id: str,
    allowed_user_ids: frozenset[str],
    marked_questions: set[str],
) -> _Candidate | None:
    if not _base_message_allowed(message, channel_id=channel_id):
        return None
    if message.get("webhook_id") is not None:
        return None
    author = message.get("author")
    if not isinstance(author, dict) or author.get("bot") is True:
        return None
    if _snowflake(author.get("id")) not in allowed_user_ids:
        return None
    reference = message.get("message_reference")
    referenced_id = (
        _snowflake(reference.get("message_id"))
        if isinstance(reference, dict)
        else None
    )
    if referenced_id not in marked_questions:
        return None
    external_id = _snowflake(message.get("id"))
    created_at = _discord_timestamp(message.get("timestamp"))
    content = message.get("content")
    body = content.strip() if isinstance(content, str) else ""
    if external_id is None or created_at is None or not body:
        return None
    if int(external_id) <= int(referenced_id):
        return None
    return _Candidate(
        external_message_id=external_id,
        role="human",
        direction="to_agent",
        content=body,
        created_at=created_at,
    )


def _base_message_allowed(message: dict[str, Any], *, channel_id: str) -> bool:
    return (
        _snowflake(message.get("channel_id")) == channel_id
        and message.get("edited_timestamp") is None
        and not message.get("attachments")
        and not message.get("embeds")
    )


def _discord_timestamp(value: object) -> float | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.timestamp()


def _message_sort_key(message: dict[str, Any]) -> int:
    value = _snowflake(message.get("id"))
    return int(value) if value is not None else -1


def _snowflake(value: object) -> str | None:
    return value if isinstance(value, str) and value.isdigit() else None


def _required_line(value: str, label: str, maximum: int) -> str:
    clean = value.strip()
    if (
        not clean
        or len(clean) > maximum
        or any(character in clean for character in ("\r", "\n", "\x00"))
    ):
        raise DiscordBackfillError(f"Invalid Discord backfill {label}.")
    return clean


def _unique_candidates(candidates: list[_Candidate]) -> list[_Candidate]:
    unique: dict[str, _Candidate] = {}
    for candidate in candidates:
        previous = unique.get(candidate.external_message_id)
        if previous is not None and previous != candidate:
            raise DiscordBackfillError(
                "Discord returned conflicting payloads for one message ID."
            )
        unique[candidate.external_message_id] = candidate
    return list(unique.values())


def _verify_existing(
    message: AgentMessage,
    candidate: _Candidate,
    conversation_id: str,
) -> None:
    if (
        message.conversation_id != conversation_id
        or message.role != candidate.role
        or message.direction != candidate.direction
        or message.transport != "discord"
        or message.content != candidate.content
    ):
        raise AgentChatError(
            "Discord backfill correlation conflicts with an existing chat message."
        )


def _ensure_discord_metadata(
    store: PresenceStore,
    message: AgentMessage,
    candidate: _Candidate,
    channel_id: str,
) -> AgentMessage:
    if message.discord_channel_id not in {None, channel_id} or (
        message.discord_message_id
        not in {None, candidate.external_message_id}
    ):
        raise AgentChatError(
            "Discord backfill metadata conflicts with an existing chat message."
        )
    if (
        message.discord_state == "received"
        and message.discord_channel_id == channel_id
        and message.discord_message_id == candidate.external_message_id
    ):
        return message
    return store.update_agent_message_discord(
        message.message_id,
        state="received",
        channel_id=channel_id,
        external_message_id=candidate.external_message_id,
        now=candidate.created_at,
    )
