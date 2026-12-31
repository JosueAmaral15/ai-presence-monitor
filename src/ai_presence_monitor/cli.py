from __future__ import annotations

import argparse
import getpass
import hmac
import json
import math
import os
import shutil
import sqlite3
import sys
import time
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .sync_crypto import DevicePrivateIdentity
    from .sync_pairing import PairingAcceptance, PairingInvitation
    from .sync_runtime import SyncRuntimePaths

from . import __version__
from .agent_chat import AgentChatError, publish_agent_message
from .alarm import AlarmControlError, AlarmController
from .automation_observer import observe_automations_once
from .background_service import (
    BACKGROUND_COMPONENTS,
    BackgroundServiceError,
    print_background_service_result,
)
from .codex_app_server import CodexAppServerError, probe_codex_app_server
from .codex_evidence import (
    collect_codex_limit_observation,
    record_codex_limit_observation,
)
from .codex_hook import run_from_stdin as run_codex_hook_from_stdin
from .codex_hook_installer import (
    install_codex_hook,
    uninstall_codex_hook,
)
from .codex_hook_installer import (
    print_result as print_hook_install_result,
)
from .codex_input import (
    CodexInputError,
    resolve_native_destination,
    send_native_message,
)
from .codex_repository import CodexRepositoryError, inspect_codex_repository
from .config import AppConfig, load_config, user_config_dir
from .continue_task import ContinueTaskError, execute_continue_task
from .control import CONTROL_NAMES, ControlError, ControlStore
from .diagnosis_engine import diagnose_worker
from .diagnostic_notifications import notify_diagnostic_incident
from .discord_backfill import (
    MAX_BACKFILL_MESSAGES,
    DiscordBackfillError,
    discord_webhook_id,
    project_discord_backfill,
)
from .discord_questions import DiscordQuestionError
from .identity import WORKER_SCOPES, scoped_worker_id
from .linux_evidence import (
    LinuxPowerObserver,
    LinuxProcessObserver,
    observe_linux_network,
    observe_user_service,
    record_linux_observations,
)
from .notify import NotificationError, Notifier
from .platform_integration import (
    UnsupportedPlatformError,
    ensure_runtime_enabled,
    get_platform_factory,
)
from .product_health import collect_doctor_report
from .prompt_rules import disable_all_prompt_rules
from .protocols import (
    PROTOCOLS,
    choose_threshold,
    format_duration,
    get_protocol,
    should_escalate,
)
from .quota_recovery import synchronize_quota_recovery_task_state
from .recovery_coordinator import recover_diagnostic_incident
from .remote_questions import (
    RemoteQuestionError,
    ReplyObserverTransientError,
    ask_remote_question,
    build_discord_client,
    observe_discord_replies_once,
    retry_answer_dispatch,
)
from .store import (
    MAX_TASK_LABEL_LENGTH,
    SCHEMA_VERSION,
    PresenceStore,
    WorkerState,
    inspect_schema,
)
from .sync_errors import SyncConfigurationError
from .systemd_service import (
    install_reply_observer_service,
    install_user_service,
    uninstall_reply_observer_service,
    uninstall_user_service,
)
from .systemd_service import (
    print_result as print_systemd_result,
)
from .updater import UpgradeError, rollback_upgrade, upgrade_from_wheel
from .work_window import get_work_window_status

DEFAULT_EVENT_MESSAGES = {
    "start": "tarefa iniciada",
    "heartbeat": "continuo trabalhando",
    "touch": "atividade interna registrada",
    "finish": "tarefa concluida",
}

REPLY_OBSERVER_TEMPORARY_FAILURE = 75

DISABLED_RUNTIME_SAFE_COMMANDS = frozenset(
    {
        "finish",
        "inspect-codex-repository",
        "doctor",
        "disable-current-automation",
        "disable-current-prompt-rules",
        "dispatch-audit",
        "protocols",
        "questions",
        "schema-status",
        "status",
        "stop-alarm",
        "sync-device-preflight",
        "task-status",
        "uninstall-background-service",
        "uninstall-codex-hook",
        "uninstall-reply-observer-service",
        "uninstall-systemd-service",
    }
)


def _command_allowed_while_runtime_disabled(args: argparse.Namespace) -> bool:
    if args.command in DISABLED_RUNTIME_SAFE_COMMANDS:
        return True
    return args.command == "control" and args.action in {"show", "disable"}


def _enforce_runtime_policy(args: argparse.Namespace, config: AppConfig) -> None:
    if _command_allowed_while_runtime_disabled(args):
        return
    ensure_runtime_enabled(
        experimental_windows_enabled=config.experimental_windows_enabled,
    )


def _timestamp(value: float | None) -> str:
    if value is None:
        return "sem registro"
    return datetime.fromtimestamp(value).isoformat(timespec="seconds")


def _clock_value(worker: WorkerState) -> tuple[str, float | None]:
    protocol = get_protocol(worker.protocol)
    if protocol.monitored_clock == "last_signal_at":
        return protocol.monitored_clock, worker.last_signal_at
    return protocol.monitored_clock, worker.last_activity_at or worker.last_signal_at


def _should_send_alert(
    worker: WorkerState, threshold_level: str, config: AppConfig, now: float
) -> bool:
    if should_escalate(worker.last_alert_level, threshold_level):
        return True

    if threshold_level == "red" and worker.last_alert_level == "red":
        return False

    if not config.alert_repeat_enabled:
        return False
    if threshold_level not in config.alert_repeat_levels:
        return False
    if worker.last_alert_level != threshold_level:
        return False
    if worker.last_alert_at is None:
        return False

    return now - worker.last_alert_at >= config.alert_repeat_seconds


def _identity(args: argparse.Namespace, config: AppConfig) -> tuple[str, str, str, str]:
    computer = args.computer or config.computer_name
    ia_name = args.ai or "codex"
    explicit_worker = getattr(args, "worker", None)
    if explicit_worker:
        worker_id = explicit_worker
    else:
        base_worker_id = config.codex_worker_id or f"{computer}:{ia_name}"
        worker_id = scoped_worker_id(
            base_worker_id,
            getattr(args, "scope", None) or config.codex_worker_scope,
            project_path=getattr(args, "project", None) or Path.cwd(),
            session_id=getattr(args, "session", None),
        )
    protocol = args.protocol or config.default_protocol
    get_protocol(protocol)
    return worker_id, computer, ia_name, protocol


def _current_project_task_identity(
    args: argparse.Namespace,
    config: AppConfig,
) -> tuple[str, str, str, str, Path]:
    current_project = Path.cwd().resolve()
    requested_project = (
        getattr(args, "project", None) or current_project
    ).expanduser().resolve()
    if requested_project != current_project:
        raise ValueError(
            "Task commands can only target the current project directory."
        )
    computer = getattr(args, "computer", None) or config.computer_name
    ia_name = getattr(args, "ai", None) or config.codex_ai_name
    protocol = getattr(args, "protocol", None) or config.default_protocol
    get_protocol(protocol)
    base_worker_id = config.codex_worker_id or f"{computer}:{ia_name}"
    worker_id = scoped_worker_id(
        base_worker_id,
        "project",
        project_path=requested_project,
    )
    return worker_id, computer, ia_name, protocol, requested_project


def _current_chat_identity(
    args: argparse.Namespace,
    config: AppConfig,
) -> tuple[str, str, str]:
    current_project = Path.cwd().resolve()
    requested_project = (args.project or current_project).expanduser().resolve()
    if requested_project != current_project:
        raise AgentChatError(
            "Agent chat commands can only target the current project directory."
        )
    agent_name = (getattr(args, "ai", None) or config.codex_ai_name).strip()
    session_id = (getattr(args, "session", None) or "").strip()
    base_worker_id = config.codex_worker_id or f"{config.computer_name}:{agent_name}"
    worker_id = scoped_worker_id(
        base_worker_id,
        config.codex_worker_scope,
        project_path=requested_project,
        session_id=session_id or None,
    )
    return worker_id, agent_name, session_id


def _show_conversations(args: argparse.Namespace, config: AppConfig) -> int:
    if not 1 <= args.limit <= 200 or args.offset < 0:
        raise AgentChatError("Conversation pagination is out of range.")
    worker_id, _, _ = _current_chat_identity(args, config)
    conversations = PresenceStore(config.db_path).list_conversations(
        worker_id=worker_id,
        limit=args.limit,
        offset=args.offset,
    )
    payload = [
        {
            "conversation_id": item.conversation_id,
            "worker_id": item.worker_id,
            "agent_name": item.agent_name,
            "session_id": item.session_id,
            "title": item.title,
            "updated_at": item.updated_at,
        }
        for item in conversations
    ]
    print(json.dumps(payload, ensure_ascii=True, indent=2))
    return 0


def _show_chat_messages(args: argparse.Namespace, config: AppConfig) -> int:
    if not 1 <= args.limit <= 200:
        raise AgentChatError("Message pagination is out of range.")
    worker_id, _, _ = _current_chat_identity(args, config)
    store = PresenceStore(config.db_path)
    conversation = store.get_conversation(args.conversation)
    if conversation is None or conversation.worker_id != worker_id:
        raise AgentChatError("Conversation not found in the current project scope.")
    messages = store.list_agent_messages(
        conversation_id=conversation.conversation_id,
        limit=args.limit,
    )
    payload = [
        {
            "message_id": item.message_id,
            "role": item.role,
            "direction": item.direction,
            "transport": item.transport,
            "content": item.content,
            "state": item.state,
            "discord_state": item.discord_state,
            "discord_channel_id": item.discord_channel_id,
            "discord_message_id": item.discord_message_id,
            "discord_error_code": item.discord_error_code,
            "created_at": item.created_at,
        }
        for item in messages
    ]
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def _export_chat(args: argparse.Namespace, config: AppConfig) -> int:
    if not 1 <= args.limit <= 10_000:
        raise AgentChatError("Export limit is out of range.")
    worker_id, _, _ = _current_chat_identity(args, config)
    store = PresenceStore(config.db_path)
    conversation = store.get_conversation(args.conversation)
    if conversation is None or conversation.worker_id != worker_id:
        raise AgentChatError("Conversation not found in the current project scope.")
    messages = store.list_agent_messages(
        conversation_id=conversation.conversation_id,
        limit=args.limit,
    )
    payload = {
        "conversation": {
            "conversation_id": conversation.conversation_id,
            "worker_id": conversation.worker_id,
            "agent_name": conversation.agent_name,
            "session_id": conversation.session_id,
            "title": conversation.title,
            "created_at": conversation.created_at,
            "updated_at": conversation.updated_at,
            "archived_at": conversation.archived_at,
        },
        "messages": [
            {
                "message_id": item.message_id,
                "role": item.role,
                "direction": item.direction,
                "transport": item.transport,
                "content": "[redacted]" if args.redact_content else item.content,
                "state": item.state,
                "correlation_kind": item.correlation_kind,
                "discord_state": item.discord_state,
                "discord_channel_id": item.discord_channel_id,
                "discord_message_id": item.discord_message_id,
                "discord_error_code": item.discord_error_code,
                "created_at": item.created_at,
                "updated_at": item.updated_at,
            }
            for item in messages
        ],
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def _archive_chat(args: argparse.Namespace, config: AppConfig) -> int:
    worker_id, _, _ = _current_chat_identity(args, config)
    store = PresenceStore(config.db_path)
    conversation = store.get_conversation(args.conversation)
    if conversation is None or conversation.worker_id != worker_id:
        raise AgentChatError("Conversation not found in the current project scope.")
    if args.dry_run:
        print(f"[dry-run:archive-chat] conversation={conversation.conversation_id}")
        return 0
    archived = store.archive_conversation(conversation.conversation_id)
    print(f"agent-chat: conversation={archived.conversation_id} state=archived")
    return 0


def _publish_agent_chat_message(args: argparse.Namespace, config: AppConfig) -> int:
    worker_id, agent_name, session_id = _current_chat_identity(args, config)
    if not session_id:
        raise AgentChatError("An exact Codex session is required.")
    worker = PresenceStore(config.db_path).get_worker(worker_id)
    if worker is None:
        raise AgentChatError("Current project worker not found. Run start first.")
    if args.dry_run:
        print(
            "[dry-run:agent-chat] "
            f"worker={worker_id} session={session_id} content_length={len(args.text)}"
        )
        return 0
    result = publish_agent_message(
        PresenceStore(config.db_path),
        worker_id=worker_id,
        agent_name=agent_name,
        session_id=session_id,
        content=args.text,
        discord_client=(
            build_discord_client(config)
            if config.remote_questions_enabled
            else None
        ),
    )
    print(
        "agent-chat: "
        f"conversation={result.conversation.conversation_id} "
        f"message={result.message.message_id} state={result.message.state} "
        f"discord={result.message.discord_state or 'disabled'}"
    )
    return 0


def _backfill_discord_chat(args: argparse.Namespace, config: AppConfig) -> int:
    worker_id, agent_name, session_id = _current_chat_identity(args, config)
    if not session_id:
        raise DiscordBackfillError("An exact target Codex session is required.")
    if not 1 <= args.limit <= MAX_BACKFILL_MESSAGES:
        raise DiscordBackfillError(
            f"Discord backfill limit must be 1..{MAX_BACKFILL_MESSAGES}."
        )
    client = build_discord_client(config)
    assert config.discord_question_webhook_url is not None
    assert config.discord_question_channel_id is not None
    webhook_id = discord_webhook_id(config.discord_question_webhook_url)
    if args.dry_run:
        print(
            "[dry-run:discord-backfill] "
            f"worker={worker_id} source_worker={args.source_worker} "
            f"agent={agent_name} session={session_id} limit={args.limit}; "
            "Discord and the local database were not accessed."
        )
        return 0
    if not args.authorize_once:
        raise DiscordBackfillError(
            "A real Discord backfill requires --authorize-once."
        )
    try:
        messages = client.fetch_recent_messages(limit=args.limit)
    except DiscordQuestionError as exc:
        raise DiscordBackfillError(str(exc)) from exc
    result = project_discord_backfill(
        PresenceStore(config.db_path),
        messages=messages,
        channel_id=config.discord_question_channel_id,
        webhook_id=webhook_id,
        allowed_user_ids=config.discord_allowed_user_ids,
        source_worker_id=args.source_worker,
        target_worker_id=worker_id,
        agent_name=agent_name,
        session_id=session_id,
    )
    print(
        "discord-backfill: "
        f"scanned={result.scanned} eligible={result.eligible} "
        f"imported={result.imported} existing={result.existing} "
        f"ignored={result.ignored} conversation={result.conversation_id or '-'}"
    )
    return 0


def _record_event(args: argparse.Namespace, config: AppConfig, event_type: str) -> int:
    worker_id, computer, ia_name, protocol = _identity(args, config)
    stop_failed = False
    if event_type == "finish":
        stop_failed = not _report_stop(args, config, worker_id, "finish")
        if args.dry_run:
            return 0
    message = args.message or DEFAULT_EVENT_MESSAGES[event_type]
    store = PresenceStore(config.db_path)
    worker = store.record_event(
        worker_id=worker_id,
        computer=computer,
        ia_name=ia_name,
        protocol=protocol,
        event_type=event_type,
        message=message,
        task=args.task,
    )
    if event_type in {"start", "finish"}:
        synchronize_quota_recovery_task_state(
            ControlStore.from_config(config),
            profile_id=worker_id,
            active_task=worker.status == "active" and bool(worker.current_task),
        )

    should_notify = event_type != "touch" or getattr(args, "notify", False)
    if should_notify and event_type != "finish":
        try:
            Notifier(config, dry_run=args.dry_run).send_point(
                event_type, worker, message
            )
        except NotificationError as exc:
            print(str(exc), file=sys.stderr)
            return 2

    print(
        f"{event_type}: worker={worker.worker_id} protocolo={worker.protocol} "
        f"status={worker.status} task={worker.current_task or '-'} db={config.db_path}"
    )
    return 2 if stop_failed else 0


def _report_stop(
    args: argparse.Namespace, config: AppConfig, worker_id: str, operation: str,
) -> bool:
    message = (getattr(args, "message", None) or "").strip()
    if not message or len(message) > 1200 or "\x00" in message:
        raise ControlError("Stop operations require a nonblank -m/--message (maximum 1200 characters).")
    if args.dry_run:
        print(f"[dry-run] stop-report: operation={operation}; no notification sent")
        return True
    worker = PresenceStore(config.db_path).get_worker(worker_id)
    if worker is None or not config.discord_point_webhook_url:
        print("Stop report not delivered: worker or Discord point webhook is unavailable; stopping locally.", file=sys.stderr)
        return False
    try:
        Notifier(config).send_point(operation, worker, message)
    except NotificationError as exc:
        print(f"Stop report not confirmed: {exc}; stopping locally without retry.", file=sys.stderr)
        return False
    return True


def _start_task(args: argparse.Namespace, config: AppConfig) -> int:
    worker_id, computer, ia_name, protocol, project = _current_project_task_identity(
        args,
        config,
    )
    task = args.task.strip()
    if not task or len(task) > MAX_TASK_LABEL_LENGTH:
        raise ValueError(
            f"Task label must contain 1..{MAX_TASK_LABEL_LENGTH} characters."
        )
    message = args.message or "task started with an explicit project label"
    store = PresenceStore(config.db_path)
    worker = store.record_event(
        worker_id=worker_id,
        computer=computer,
        ia_name=ia_name,
        protocol=protocol,
        event_type="start",
        message=message,
        task=task,
    )
    synchronize_quota_recovery_task_state(
        ControlStore.from_config(config),
        profile_id=worker_id,
        active_task=True,
    )
    try:
        Notifier(config, dry_run=args.dry_run).send_point("start", worker, message)
    except NotificationError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(
        "start-task: "
        f"worker={worker.worker_id} task={worker.current_task} status={worker.status} "
        f"project={project} automation_profile_visible=true"
    )
    return 0


def _set_task(args: argparse.Namespace, config: AppConfig) -> int:
    worker_id, _, _, _, project = _current_project_task_identity(args, config)
    worker = PresenceStore(config.db_path).update_task_label(
        worker_id=worker_id,
        task=args.task,
        message=args.message or "task label corrected without activity",
    )
    print(
        "set-task: "
        f"worker={worker.worker_id} task={worker.current_task} status={worker.status} "
        f"project={project} activity_recorded=false "
        "automation_profile_visible=true"
    )
    return 0


def _task_status(args: argparse.Namespace, config: AppConfig) -> int:
    worker_id, _, _, _, project = _current_project_task_identity(args, config)
    worker = PresenceStore(config.db_path).get_worker(worker_id)
    payload: dict[str, object] = {
        "project": str(project),
        "worker_id": worker_id,
        "registered": worker is not None,
        "automation_profile_visible": worker is not None,
    }
    if worker is not None:
        payload.update(
            {
                "task": worker.current_task,
                "status": worker.status,
                "protocol": worker.protocol,
                "last_signal_at": worker.last_signal_at,
                "last_activity_at": worker.last_activity_at,
            }
        )
    if args.json:
        print(json.dumps(payload, sort_keys=True))
    elif worker is None:
        print(
            f"task-status: worker={worker_id} project={project} registered=false "
            "automation_profile_visible=false"
        )
    else:
        print(
            "task-status: "
            f"worker={worker.worker_id} task={worker.current_task or '-'} "
            f"status={worker.status} protocol={worker.protocol} project={project} "
            "automation_profile_visible=true"
        )
    return 0 if worker is not None else 1


def _check_once(
    config: AppConfig, dry_run: bool = False, now: float | None = None
) -> int:
    store = PresenceStore(config.db_path)
    notifier = Notifier(config, dry_run=dry_run)
    now = time.time() if now is None else now
    alerts_sent = 0
    window_status = get_work_window_status(config, now)

    if not window_status.alerts_allowed:
        local_hour = window_status.local_now.isoformat(timespec="minutes")
        print(
            f"monitor: {window_status.reason}; alertas suprimidos. agora={local_hour}"
        )
        return 0

    for worker in store.list_workers(only_active=True):
        protocol = get_protocol(worker.protocol)
        clock_name, clock_time = _clock_value(worker)
        if clock_time is None:
            continue

        age_seconds = now - clock_time
        threshold = choose_threshold(protocol, age_seconds)
        if threshold is None:
            continue

        is_escalation = should_escalate(worker.last_alert_level, threshold.level)
        if not _should_send_alert(worker, threshold.level, config, now):
            continue

        try:
            notifier.send_alert(
                worker=worker,
                protocol=protocol,
                threshold=threshold,
                age_seconds=age_seconds,
                clock_name=clock_name,
                trigger_red_escalation=is_escalation,
            )
        except NotificationError as exc:
            print(str(exc), file=sys.stderr)
            continue

        store.record_alert(
            worker_id=worker.worker_id,
            protocol=worker.protocol,
            level=threshold.level,
            signal_age_seconds=age_seconds,
            triggered_at=now,
        )
        alerts_sent += 1
        print(
            f"alerta={threshold.level} worker={worker.worker_id} "
            f"idade={format_duration(age_seconds)}"
        )

    if alerts_sent == 0:
        print("monitor: nenhum alerta novo.")
    return alerts_sent


def _run_monitor(args: argparse.Namespace, config: AppConfig) -> int:
    interval = args.interval or config.monitor_interval_seconds
    while True:
        _check_once(config, dry_run=args.dry_run)
        if args.once:
            return 0
        time.sleep(interval)


def _run_codex_hook(args: argparse.Namespace, config: AppConfig) -> int:
    return run_codex_hook_from_stdin(
        config=config,
        stdin_text=sys.stdin.read(),
        dry_run=args.dry_run,
        quiet=not args.verbose,
        fail_closed=args.fail_closed or None,
        auto_start=True if args.auto_start else False if args.no_auto_start else None,
    )


def _ask_user(args: argparse.Namespace, config: AppConfig) -> int:
    worker_id, _, _, _ = _identity(args, config)
    timeout = config.question_timeout_seconds if args.timeout is None else args.timeout
    if timeout <= 0:
        raise ValueError("O prazo da pergunta precisa ser maior que zero.")
    if args.dry_run:
        answer_transport = (
            getattr(args, "answer_transport", None) or config.question_answer_transport
        )
        answer_destination = (
            getattr(args, "answer_destination", None)
            or config.question_answer_destination
        )
        print(
            f"[dry-run:pergunta] worker={worker_id} prazo={timeout}s "
            f"transporte={answer_transport} destino={answer_destination} "
            f"sessao={getattr(args, 'thread', None) or '-'} "
            f"texto={args.question!r}"
        )
        return 0

    store = PresenceStore(config.db_path)
    controls = ControlStore.from_config(config).load(worker_id)
    try:
        question = ask_remote_question(
            config=config,
            store=store,
            worker_id=worker_id,
            prompt=args.question,
            timeout_seconds=timeout,
            answer_transport=getattr(args, "answer_transport", None),
            thread_id=getattr(args, "thread", None),
            destination=getattr(args, "answer_destination", None),
            window_id=args.window_id,
            title_pattern=args.window_title,
            controls=controls,
        )
    except RemoteQuestionError as exc:
        print(f"Falha ao publicar pergunta: {exc}", file=sys.stderr)
        return 2

    print(
        f"pergunta={question.question_id} status={question.status} "
        f"discord_message={question.external_message_id} worker={question.worker_id} "
        f"transporte={question.answer_transport} "
        f"sessao={question.target_session_id or '-'}"
    )
    return 0


def _observe_replies_once(config: AppConfig, dry_run: bool = False) -> int:
    if dry_run:
        print("[dry-run:respostas] rede, banco e GUI nao foram acessados.")
        return 0
    try:
        store = PresenceStore(config.db_path)
    except sqlite3.OperationalError as exc:
        if "locked" in str(exc).lower() or "busy" in str(exc).lower():
            print(
                "Falha transitoria no observer de respostas: banco SQLite ocupado.",
                file=sys.stderr,
            )
            return REPLY_OBSERVER_TEMPORARY_FAILURE
        print(f"Falha no observer de respostas: {exc}", file=sys.stderr)
        return 2
    try:
        result = observe_discord_replies_once(
            config=config,
            store=store,
            control_store=ControlStore.from_config(config),
        )
    except ReplyObserverTransientError as exc:
        print(f"Falha transitoria no observer de respostas: {exc}", file=sys.stderr)
        return REPLY_OBSERVER_TEMPORARY_FAILURE
    except RemoteQuestionError as exc:
        print(f"Falha no observer de respostas: {exc}", file=sys.stderr)
        return 2
    print(
        f"respostas: lidas={result.fetched} aceitas={result.accepted} "
        f"entregues={result.dispatched} falhas_entrega={result.dispatch_failed} "
        f"orientadas={result.guided} falhas_orientacao={result.guidance_failed}"
    )
    return 0


def _run_reply_observer(args: argparse.Namespace, config: AppConfig) -> int:
    interval = args.interval or config.question_poll_interval_seconds
    if interval <= 0:
        raise ValueError("O intervalo do observer precisa ser maior que zero.")
    retry_max = config.question_retry_max_seconds
    if retry_max <= 0:
        raise ValueError("O teto de retry do observer precisa ser maior que zero.")
    transient_failures = 0
    while True:
        result = _observe_replies_once(config, dry_run=args.dry_run)
        if (
            result == REPLY_OBSERVER_TEMPORARY_FAILURE
            and not args.once
            and not args.dry_run
        ):
            delay = min(
                retry_max,
                interval * (2 ** min(transient_failures, 20)),
            )
            transient_failures += 1
            print(
                "observer: polling transitorio falhou; "
                f"nova tentativa segura em {delay}s.",
                file=sys.stderr,
            )
            time.sleep(delay)
            continue
        if result != 0 or args.once or args.dry_run:
            return result
        transient_failures = 0
        time.sleep(interval)


def _show_questions(args: argparse.Namespace, config: AppConfig) -> int:
    store = PresenceStore(config.db_path)
    store.expire_questions()
    questions = store.list_questions(status=args.status, limit=args.limit)
    if not questions:
        print(f"Nenhuma pergunta registrada em {config.db_path}.")
        return 0

    for question in questions:
        answer = "-"
        if question.answer:
            answer = question.answer.replace("\n", " ")[:120]
        error = "-"
        if question.last_error:
            error = question.last_error.replace("\n", " ")[:120]
        print(
            f"{question.question_id} | {question.status} | worker={question.worker_id} | "
            f"criada={_timestamp(question.created_at)} | "
            f"expira={_timestamp(question.expires_at)} | "
            f"discord={question.external_message_id or '-'} | "
            f"transporte={question.answer_transport or 'legacy'} | "
            f"sessao={question.target_session_id or '-'} | "
            f"destino={question.target_destination or '-'} | "
            f"autor={question.answered_by or '-'} | resposta={answer!r} | erro={error!r}"
        )
    return 0


def _dispatch_answer(args: argparse.Namespace, config: AppConfig) -> int:
    if args.dry_run:
        print(
            f"[dry-run:entrega-resposta] pergunta={args.question_id}; "
            "transporte e banco nao foram alterados."
        )
        return 0
    try:
        store = PresenceStore(config.db_path)
        question = store.require_question(args.question_id)
        question = retry_answer_dispatch(
            config=config,
            store=store,
            question_id=args.question_id,
            controls=ControlStore.from_config(config).load(question.worker_id),
        )
    except (RemoteQuestionError, ValueError) as exc:
        print(f"Falha na entrega da resposta: {exc}", file=sys.stderr)
        return 2
    print(f"pergunta={question.question_id} status={question.status}")
    return 0


def _continue_task(args: argparse.Namespace, config: AppConfig) -> int:
    worker_id, _, _, _ = _identity(args, config)
    control_store = ControlStore.from_config(config)
    controls = control_store.load(worker_id)
    if not args.dry_run and not control_store.load().task_automation_enabled:
        print("Falha: automacao de tarefas desativada globalmente; enable task automation before continue.", file=sys.stderr)
        return 2
    if (
        not args.dry_run
        and not controls.task_automation_enabled
        and not getattr(args, "authorize_once", False)
    ):
        print(
            "Falha ao executar continue: automacao de tarefas desativada. "
            "Habilite o perfil pela bandeja do sistema ou use "
            "--authorize-once para esta execucao.",
            file=sys.stderr,
        )
        return 2
    try:
        result = execute_continue_task(
            config=config,
            worker_id=worker_id,
            message=args.message,
            delay_seconds=args.delay,
            window_id=args.window_id,
            title_pattern=args.window_title,
            allow_title_change=args.allow_title_change,
            sync_activity=args.sync_activity,
            input_transport=getattr(args, "transport", None),
            input_destination=getattr(args, "destination", None),
            thread_id=getattr(args, "thread", None),
            remote=getattr(args, "remote", None),
            remote_auth_token_env=getattr(args, "remote_auth_token_env", None),
            native_detached=getattr(args, "detach", None),
            dry_run=args.dry_run,
            controls=controls,
            permission_check=lambda: (
                control_store.load().task_automation_enabled
                and (control_store.automation_allowed(worker_id)
                     or getattr(args, "authorize_once", False))
            ),
        )
    except ContinueTaskError as exc:
        print(f"Falha ao executar continue: {exc}", file=sys.stderr)
        return 2

    if args.dry_run:
        sync = (
            controls.sync_activity_enabled
            if args.sync_activity is None
            else args.sync_activity
        )
        print(
            f"[dry-run:continue] worker={worker_id} "
            f"atraso={result.delay_seconds}s mensagem={result.message!r} "
            f"transporte={result.transport} "
            f"destino={result.destination} "
            f"sessao={result.thread_id or '-'} "
            f"destacado={str(result.detached).lower()} "
            f"permitir_mudanca_titulo={str(args.allow_title_change).lower()} "
            f"sincronizar_atividade={str(sync).lower()}; "
            "espera, entrada e banco nao foram acessados."
        )
        return 0

    if result.dispatch_state == "dispatch_started":
        print(
            "continue: dispatch_started transporte=native "
            f"destino={result.destination} sessao={result.thread_id} "
            f"worker={worker_id}; aguarde evidencia posterior da sessao"
        )
        return 0

    if result.transport == "native":
        print(
            f"continue: input_emitted transporte=native "
            f"destino={result.destination} sessao={result.thread_id} "
            f"worker={worker_id}"
        )
    else:
        assert result.target is not None
        print(
            f"continue: input_emitted transporte=gui "
            f"janela={result.target.window_id} worker={worker_id}"
        )
    if result.activity_synced:
        print(
            "continue: atividade sincronizada "
            f"worker={worker_id} origem=automation:continue"
        )
        return 0
    if result.sync_reason == "disabled":
        print("continue: sincronizacao de atividade desativada.")
        return 0

    print(
        "continue: entrada emitida, mas a atividade nao foi sincronizada; "
        f"motivo={result.sync_reason}.",
        file=sys.stderr,
    )
    return 2


def _control(args: argparse.Namespace, config: AppConfig) -> int:
    store = ControlStore.from_config(config)
    notified = True
    profile_id = getattr(args, "profile", None)
    if profile_id is not None and args.action != "show":
        raise ControlError(
            "Perfis de outros workers sao somente leitura na CLI. "
            "Use a bandeja para edicao humana ou "
            "'ai-presence disable-current-automation' no projeto corrente."
        )
    settings = store.load(profile_id)
    if args.action in {"enable", "disable"}:
        if args.control_name is None:
            raise ControlError("Informe qual controle deve ser alterado.")
        settings = settings.with_control(
            args.control_name,
            args.action == "enable",
        )
        if args.action == "disable" and args.control_name == "task-automation":
            notified = _report_stop(args, config, _current_worker_id(config), "disable-global-automation")
        if not getattr(args, "dry_run", False):
            store.save(settings, profile_id)
    elif args.action == "target":
        thread_id = (
            None
            if args.clear_thread
            else args.thread
            if args.thread is not None
            else settings.codex_thread_id
        )
        if args.clear_remote:
            remote = None
            auth_env = None
        else:
            remote = args.remote if args.remote is not None else settings.codex_remote
            auth_env = (
                args.remote_auth_token_env
                if args.remote_auth_token_env is not None
                else settings.remote_auth_token_env
            )
        settings = settings.with_target(
            thread_id=thread_id,
            remote=remote,
            remote_auth_token_env=auth_env,
        )
        if not getattr(args, "dry_run", False):
            store.save(settings, profile_id)

    settings_payload = dict(settings.__dict__)
    settings_payload["effective_task_automation_enabled"] = store.automation_allowed(profile_id)
    mouse_keyboard = settings_payload.pop("mouse_keyboard")
    settings_payload["mouse_keyboard_enabled"] = mouse_keyboard.enabled
    settings_payload["mouse_keyboard_text_configured"] = bool(mouse_keyboard.text)
    scheduled_text = settings_payload.pop("scheduled_prompt_text")
    settings_payload["scheduled_prompt_text_configured"] = bool(scheduled_text)
    prompt_rules = settings_payload.pop("prompt_rules")
    settings_payload["prompt_rule_count"] = len(prompt_rules)
    settings_payload["enabled_prompt_rule_count"] = sum(
        1 for rule in prompt_rules if rule.enabled
    )
    quota_recovery_rules = settings_payload.pop("quota_recovery_rules")
    availability_states = [
        {
            "provider": rule.provider,
            "scope": rule.window,
            "enabled": rule.enabled,
            "state": rule.last_state,
        }
        for rule in quota_recovery_rules
    ]
    settings_payload["availability_recovery_rule_count"] = len(
        quota_recovery_rules
    )
    settings_payload["enabled_availability_recovery_rule_count"] = sum(
        1 for rule in quota_recovery_rules if rule.enabled
    )
    settings_payload["availability_recovery_states"] = availability_states
    # Backward-compatible aliases for clients written before Task 066.
    settings_payload["quota_recovery_rule_count"] = len(quota_recovery_rules)
    settings_payload["enabled_quota_recovery_rule_count"] = sum(
        1 for rule in quota_recovery_rules if rule.enabled
    )
    settings_payload["quota_recovery_states"] = [
        {
            "window": rule.window,
            "enabled": rule.enabled,
            "state": rule.last_state,
        }
        for rule in quota_recovery_rules
    ]
    payload = {
        "control_path": str(store.path),
        "profile_id": profile_id,
        **settings_payload,
    }
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        if getattr(args, "dry_run", False) and args.action != "show":
            print("[dry-run:control] alteracao nao persistida")
        print(f"controle={store.path}")
        for key, value in payload.items():
            if key == "control_path":
                continue
            print(f"{key}={value if value is not None else '-'}")
    return 0 if notified else 2


def _dispatch_audit(args: argparse.Namespace, config: AppConfig) -> int:
    if args.limit <= 0 or args.limit > 100:
        raise ValueError("Dispatch audit limit must be between 1 and 100.")
    audits = PresenceStore(config.db_path).list_automation_dispatch_audits(
        worker_id=args.profile,
        confirmation_state=args.confirmation,
        limit=args.limit,
    )
    payload = [
        {
            "audit_id": audit.audit_id,
            "worker_id": audit.worker_id,
            "rule_id": audit.rule_id,
            "source": audit.source,
            "trigger": audit.trigger,
            "provider": audit.provider,
            "target_session_fingerprint": audit.target_session_fingerprint,
            "occurrence_number": audit.occurrence_number,
            "transport_state": audit.transport_state,
            "confirmation_state": audit.confirmation_state,
            "attempted_at": audit.attempted_at,
            "confirmed_at": audit.confirmed_at,
            "updated_at": audit.updated_at,
        }
        for audit in audits
    ]
    if args.json:
        print(json.dumps({"count": len(payload), "dispatches": payload}, indent=2))
        return 0
    if not payload:
        print("dispatch-audit: no records")
        return 0
    for item in payload:
        print(
            "dispatch-audit: "
            f"audit={item['audit_id']} worker={item['worker_id']} "
            f"source={item['source']} rule={item['rule_id']} "
            f"transport={item['transport_state']} "
            f"confirmation={item['confirmation_state']}"
        )
    return 0


def _disable_current_automation(
    args: argparse.Namespace,
    config: AppConfig,
) -> int:
    worker_id = _current_worker_id(config)
    store = ControlStore.from_config(config)
    settings = store.load(worker_id).with_control("task-automation", False)
    notified = _report_stop(args, config, worker_id, "disable-current-automation")
    if not args.dry_run:
        store.save(settings, worker_id)
    prefix = "[dry-run] " if args.dry_run else ""
    print(f"{prefix}automacao desativada somente para worker={worker_id}")
    return 0 if notified else 2


def _disable_current_prompt_rules(
    args: argparse.Namespace,
    config: AppConfig,
) -> int:
    worker_id = _current_worker_id(config)
    store = ControlStore.from_config(config)
    settings = store.load(worker_id)
    enabled_count = sum(1 for rule in settings.prompt_rules if rule.enabled)
    updated = disable_all_prompt_rules(settings)
    notified = _report_stop(args, config, worker_id, "disable-current-prompt-rules")
    if not args.dry_run:
        store.save(updated, worker_id)
    prefix = "[dry-run] " if args.dry_run else ""
    print(
        f"{prefix}regras de prompt desativadas somente para worker={worker_id} "
        f"quantidade={enabled_count}"
    )
    return 0 if notified else 2


def _agent_control(args: argparse.Namespace, config: AppConfig) -> int:
    from .agent_controls import configure_agent_feature

    if config.codex_worker_scope not in {"project", "project-session"}:
        raise ControlError("Agent controls require project or project-session worker scope.")
    worker_id = _current_worker_id(config)
    store = ControlStore.from_config(config)
    settings = store.load(worker_id)
    if args.action == "show":
        print(json.dumps({
            "worker": worker_id,
            "effective_task_automation_enabled": store.automation_allowed(worker_id),
            "prompt_rules": [{"id": r.rule_id, "enabled": r.enabled} for r in settings.prompt_rules],
            "availability_recovery_enabled": any(r.enabled for r in settings.quota_recovery_rules),
            "mouse_keyboard_enabled": settings.mouse_keyboard.enabled,
        }))
        return 0
    changes: dict[str, Any] = {}
    if args.settings is not None:
        if args.settings.stat().st_size > 16_384:
            raise ControlError("Settings JSON exceeds 16 KiB.")
        try:
            changes = json.loads(args.settings.read_text(encoding="utf-8"))
        except (ValueError, OSError) as exc:
            raise ControlError("Cannot read settings JSON.") from exc
        if not isinstance(changes, dict):
            raise ControlError("Settings JSON must be an object.")
    presence = PresenceStore(config.db_path)
    worker = presence.get_worker(worker_id)
    if args.action != "disable" and not (worker and worker.status == "active" and worker.current_task):
        raise ControlError("Start an explicitly labeled task in this project before configuring automation.")
    updated = configure_agent_feature(
        settings, feature=args.feature, action=args.action, changes=changes,
        rule_id=args.rule_id,
        session_ids={s.session_id for s in presence.list_codex_sessions(worker_id=worker_id)},
    )
    store.validate(updated)
    notified = True
    if args.action == "disable":
        notified = _report_stop(args, config, worker_id, f"disable-{args.feature}")
    if not args.dry_run:
        store.save(updated, worker_id)
    print(json.dumps({"worker": worker_id, "feature": args.feature, "action": args.action,
                      "dry_run": args.dry_run, "input_dispatched": False,
                      "effective_task_automation_enabled": store.automation_allowed(worker_id)}))
    return 0 if notified else 2


def _current_worker_id(config: AppConfig) -> str:
    scope = config.codex_worker_scope
    session_id = next(
        (
            value.strip()
            for name in ("CODEX_THREAD_ID", "CODEX_SESSION_ID")
            if (value := os.environ.get(name)) and value.strip()
        ),
        None,
    )
    if scope in {"session", "project-session"} and session_id is None:
        raise ControlError(
            "O escopo atual exige CODEX_THREAD_ID ou CODEX_SESSION_ID para "
            "identificar o worker corrente."
        )
    ia_name = config.codex_ai_name or "codex"
    base_worker_id = config.codex_worker_id or f"{config.computer_name}:{ia_name}"
    worker_id = scoped_worker_id(
        base_worker_id,
        scope,
        project_path=Path.cwd(),
        session_id=session_id,
    )
    return worker_id


def _tray(args: argparse.Namespace, config: AppConfig) -> int:
    from .tray import TrayUnavailableError, run_tray

    try:
        return run_tray(
            config,
            check_only=args.check,
            chat_check_only=args.check_chat,
            preferences_check_only=args.check_preferences,
        )
    except TrayUnavailableError as exc:
        print(f"Bandeja indisponivel: {exc}", file=sys.stderr)
        return 2


def _send_input(args: argparse.Namespace, config: AppConfig) -> int:
    settings = ControlStore.from_config(config).load(getattr(args, "profile", None))
    destination = "remote" if args.destination == "client" else "local"
    try:
        if not args.message.strip():
            raise CodexInputError("A mensagem para o Codex nao pode ficar vazia.")
        thread_id, remote, _ = resolve_native_destination(
            settings=settings,
            destination=destination,
            thread_id=args.thread,
        )
        if args.dry_run:
            print(
                f"[dry-run:input] sessao={thread_id} "
                f"destino={'cliente' if remote else 'local'}; nenhuma entrada foi emitida."
            )
            return 0
        result = send_native_message(
            settings=settings,
            message=args.message,
            destination=destination,
            thread_id=thread_id,
            detached=getattr(args, "detach", None),
        )
    except CodexInputError as exc:
        print(f"Falha ao enviar entrada: {exc}", file=sys.stderr)
        return 2
    print(
        f"{result.state} transporte=native sessao={result.thread_id} "
        f"destino={'cliente' if result.remote else 'local'}"
    )
    return 0


def _install_codex_hook(args: argparse.Namespace, config: AppConfig) -> int:
    result = install_codex_hook(
        target_path=args.target,
        env_file=config.env_path,
        hook_script=args.hook_script,
        python_executable=args.python,
        timeout=args.timeout,
        dry_run=args.dry_run,
        backup=not args.no_backup,
    )
    print_hook_install_result(result, dry_run=args.dry_run)
    return 0


def _uninstall_codex_hook(args: argparse.Namespace, config: AppConfig) -> int:
    result = uninstall_codex_hook(
        target_path=args.target,
        dry_run=args.dry_run,
        backup=not args.no_backup,
    )
    print_hook_install_result(result, dry_run=args.dry_run)
    return 0


def _install_systemd_service(args: argparse.Namespace, config: AppConfig) -> int:
    result = install_user_service(
        env_file=config.env_path,
        target_path=args.target,
        python_executable=args.python,
        dry_run=args.dry_run,
        backup=not args.no_backup,
    )
    print_systemd_result(result, dry_run=args.dry_run)
    if not args.dry_run and result.changed:
        print("Execute: systemctl --user daemon-reload")
        print("Execute: systemctl --user enable --now ai-presence-monitor.service")
    return 0


def _uninstall_systemd_service(args: argparse.Namespace, config: AppConfig) -> int:
    result = uninstall_user_service(
        target_path=args.target,
        dry_run=args.dry_run,
        backup=not args.no_backup,
    )
    print_systemd_result(result, dry_run=args.dry_run)
    if not args.dry_run and result.changed:
        print("Execute: systemctl --user daemon-reload")
    return 0


def _install_reply_observer_service(
    args: argparse.Namespace,
    config: AppConfig,
) -> int:
    result = install_reply_observer_service(
        env_file=config.env_path,
        target_path=args.target,
        python_executable=args.python,
        dry_run=args.dry_run,
        backup=not args.no_backup,
    )
    print_systemd_result(result, dry_run=args.dry_run)
    if not args.dry_run and result.changed:
        print("Execute: systemctl --user daemon-reload")
        print(
            "Execute: systemctl --user enable --now ai-presence-reply-observer.service"
        )
    return 0


def _uninstall_reply_observer_service(
    args: argparse.Namespace,
    config: AppConfig,
) -> int:
    result = uninstall_reply_observer_service(
        target_path=args.target,
        dry_run=args.dry_run,
        backup=not args.no_backup,
    )
    print_systemd_result(result, dry_run=args.dry_run)
    if not args.dry_run and result.changed:
        print("Execute: systemctl --user daemon-reload")
    return 0


def _install_background_service(args: argparse.Namespace, config: AppConfig) -> int:
    try:
        codex_executable = getattr(args, "codex_executable", None)
        if args.component == "prompt-rule-observer":
            codex_executable = codex_executable or shutil.which("codex")
            if codex_executable is None:
                raise BackgroundServiceError(
                    "Codex executable not found; use --codex-executable."
                )
            codex_executable = str(Path(codex_executable).expanduser().resolve())
        manager = get_platform_factory(
            experimental_windows_enabled=config.experimental_windows_enabled,
        ).create_background_service_manager()
        result = manager.install(
            component=args.component,
            env_file=config.env_path,
            target_path=args.target,
            python_executable=args.python,
            codex_executable=codex_executable,
            dry_run=args.dry_run,
            backup=not args.no_backup,
        )
    except (BackgroundServiceError, UnsupportedPlatformError) as exc:
        print(f"Falha ao instalar execucao continua: {exc}", file=sys.stderr)
        return 2
    print_background_service_result(result, dry_run=args.dry_run)
    return 0


def _uninstall_background_service(args: argparse.Namespace, config: AppConfig) -> int:
    try:
        manager = get_platform_factory(
            experimental_windows_enabled=True,
        ).create_background_service_manager()
        result = manager.uninstall(
            component=args.component,
            target_path=args.target,
            dry_run=args.dry_run,
            backup=not args.no_backup,
        )
    except (BackgroundServiceError, UnsupportedPlatformError) as exc:
        print(f"Falha ao remover execucao continua: {exc}", file=sys.stderr)
        return 2
    print_background_service_result(result, dry_run=args.dry_run)
    return 0


def _show_status(config: AppConfig) -> int:
    store = PresenceStore(config.db_path)
    now = time.time()
    workers = store.list_workers()
    if not workers:
        print(f"Nenhum worker registrado em {config.db_path}.")
        return 0

    for worker in workers:
        clock_name, clock_time = _clock_value(worker)
        age = None if clock_time is None else now - clock_time
        print(
            f"{worker.worker_id} | {worker.status} | {worker.protocol} | "
            f"computador={worker.computer} | ia={worker.ia_name} | "
            f"tarefa={worker.current_task or '-'} | "
            f"{clock_name}={_timestamp(clock_time)} | idade={format_duration(age)} | "
            f"ultimo_alerta={worker.last_alert_level or '-'} | "
            f"ultimo_alerta_em={_timestamp(worker.last_alert_at)}"
        )
    return 0


def _show_schema_status(args: argparse.Namespace, config: AppConfig) -> int:
    schema = inspect_schema(config.db_path)
    payload = {
        "database_exists": schema.database_exists,
        "current_version": schema.current_version,
        "expected_version": schema.expected_version,
        "migration_status": schema.migration_status,
        "integrity": schema.integrity,
        "missing_table_count": len(schema.missing_tables),
        "healthy": schema.healthy,
    }
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(
            "schema: "
            f"status={schema.migration_status} "
            f"current={schema.current_version if schema.current_version is not None else '-'} "
            f"expected={schema.expected_version} integrity={schema.integrity} "
            f"missing_tables={len(schema.missing_tables)}"
        )
    return 0 if schema.healthy else 1


def _doctor(args: argparse.Namespace, config: AppConfig) -> int:
    report = collect_doctor_report(config)
    if args.json:
        print(report.render_json())
    else:
        for check in report.checks:
            print(f"[{check.status}] {check.name}: {check.summary}")
        print(f"doctor: {report.status}")
    return report.exit_code(strict=args.strict)


def _upgrade(args: argparse.Namespace, config: AppConfig) -> int:
    try:
        result = upgrade_from_wheel(
            config=config,
            target_wheel=args.package,
            rollback_wheel=args.rollback_package,
            authorized=args.authorize_once,
            dry_run=args.dry_run,
        )
    except UpgradeError as exc:
        print(f"Upgrade failed: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result.as_dict(), indent=2, sort_keys=True))
    else:
        print(
            f"upgrade: status={result.status} from={result.from_version} "
            f"to={result.to_version} manifest={result.manifest_path or '-'}"
        )
    return 0


def _rollback_upgrade(args: argparse.Namespace, config: AppConfig) -> int:
    try:
        result = rollback_upgrade(
            config=config,
            manifest_path=args.manifest,
            authorized=args.authorize_once,
            restore_database=args.restore_database,
            dry_run=args.dry_run,
        )
    except UpgradeError as exc:
        print(f"Rollback failed: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result.as_dict(), indent=2, sort_keys=True))
    else:
        print(
            f"rollback: status={result.status} from={result.from_version} "
            f"to={result.to_version} manifest={result.manifest_path or '-'}"
        )
    return 0


def _show_protocols() -> int:
    for protocol in PROTOCOLS.values():
        print(f"{protocol.protocol_id}: {protocol.title}")
        print(f"  {protocol.description}")
        for threshold in protocol.thresholds:
            print(
                f"  - {threshold.color_name}: depois de {format_duration(threshold.after_seconds)}"
            )
    return 0


def _stop_alarm(args: argparse.Namespace) -> int:
    try:
        result = AlarmController(experimental_windows_enabled=True).stop(
            timeout_seconds=args.timeout,
            force=not args.no_force,
            dry_run=args.dry_run,
        )
    except AlarmControlError as exc:
        print(f"Falha ao interromper alarme: {exc}", file=sys.stderr)
        return 2

    if result.status == "would_stop":
        print(f"[dry-run:alarme] interromperia PID {result.pid}.")
    elif result.status == "stopped":
        mode = "forcado" if result.forced else "normal"
        print(f"alarme interrompido: pid={result.pid} modo={mode}")
    elif result.status == "stale_state":
        print(f"alarme ja estava inativo; estado obsoleto removido: pid={result.pid}")
    else:
        print("nenhum alarme controlado esta ativo.")
    return 0


def _probe_codex_app_server(args: argparse.Namespace) -> int:
    result = probe_codex_app_server(
        args.thread,
        subscription_seconds=args.subscribe_seconds,
        codex_executable=args.codex_executable,
        request_timeout=args.request_timeout,
    )
    payload = result.to_dict()
    if args.json:
        print(json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True))
        return 0

    print(
        "Codex app-server probe: "
        f"thread={result.thread.thread_id} status={result.thread.status or 'unknown'}"
    )
    print(
        "Rate limits: "
        f"ordinary_usage_allowed={result.rate_limits.ordinary_usage_allowed} "
        f"reached_type={result.rate_limits.reached_type or 'none'}"
    )
    print(
        "Separate stdio subscription: "
        f"seconds={result.subscription_seconds:g} events={len(result.events)}"
    )
    return 0


def _inspect_codex_repository(args: argparse.Namespace) -> int:
    try:
        inventory = inspect_codex_repository(args.root)
    except CodexRepositoryError as exc:
        print(f"Codex repository inventory failed: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(inventory.as_dict(), ensure_ascii=True, indent=2))
        return 0
    print(f"Codex repository: {inventory.repository_name}")
    for category in inventory.categories:
        sync = "schema-review-only" if category.schema_review_candidate else "blocked"
        entries = ",".join(category.top_level_entries)
        print(
            f"{category.name}: files={category.file_count} "
            f"bytes={category.byte_count} sync={sync} roots={entries}"
        )
    print(
        f"symlinks_skipped={inventory.symlink_count} "
        f"unreadable_skipped={inventory.unreadable_count}"
    )
    return 0


def _observe_codex_limits(args: argparse.Namespace, config: AppConfig) -> int:
    worker_id, _, _, _ = _identity(args, config)
    interval = (
        args.interval
        if args.interval is not None
        else config.codex_limit_poll_interval_seconds
    )
    evidence_ttl = (
        args.evidence_ttl
        if args.evidence_ttl is not None
        else config.codex_limit_evidence_ttl_seconds
    )
    if interval <= 0:
        raise ValueError("Codex limit poll interval must be greater than zero.")
    if evidence_ttl <= 0:
        raise ValueError("Codex limit evidence TTL must be greater than zero.")

    while True:
        if not args.dry_run:
            worker = PresenceStore(config.db_path).get_worker(worker_id)
            if worker is None:
                raise ValueError(
                    f"Worker not found: {worker_id}. Run start before recording evidence."
                )
            if worker.status != "active":
                if args.watch:
                    print(
                        f"codex-limit: worker={worker_id} inativo; observer encerrado."
                    )
                    return 0
                raise ValueError(
                    f"Worker is not active: {worker_id}. Run start before recording evidence."
                )
        observation = collect_codex_limit_observation(
            codex_executable=args.codex_executable,
            request_timeout=args.request_timeout,
            ttl_seconds=evidence_ttl,
        )
        if args.dry_run:
            print(f"[dry-run:codex-limit] worker={worker_id} state={observation.state}")
            return 0
        else:
            worker = PresenceStore(config.db_path).get_worker(worker_id)
            if worker is None or worker.status != "active":
                if args.watch:
                    print(
                        f"codex-limit: worker={worker_id} inativo; observer encerrado."
                    )
                    return 0
                raise ValueError(
                    f"Worker became inactive before evidence was recorded: {worker_id}."
                )
            evidence = record_codex_limit_observation(
                db_path=config.db_path,
                worker_id=worker_id,
                session_id=args.session,
                observation=observation,
            )
            print(
                "codex-limit: "
                f"worker={worker_id} state={evidence.state} "
                f"evidence={evidence.evidence_id}"
            )
        if not args.watch:
            return 0
        time.sleep(interval)


def _observe_prompt_rules(args: argparse.Namespace, config: AppConfig) -> int:
    usage_interval = (
        args.interval
        if args.interval is not None
        else config.codex_limit_poll_interval_seconds
    )
    local_interval = (
        args.local_interval
        if args.local_interval is not None
        else config.monitor_interval_seconds
    )
    evidence_ttl = (
        args.evidence_ttl
        if args.evidence_ttl is not None
        else config.codex_limit_evidence_ttl_seconds
    )
    if usage_interval <= 0:
        raise ValueError("Usage observer interval must be greater than zero.")
    if local_interval <= 0:
        raise ValueError("Local prompt-rule interval must be greater than zero.")
    if evidence_ttl <= 0:
        raise ValueError("Codex limit evidence TTL must be greater than zero.")

    control_store = ControlStore.from_config(config)
    presence_store = PresenceStore(config.db_path)
    next_usage_poll_at = 0.0
    while True:
        checked_at = time.time()
        observe_usage = args.once or checked_at >= next_usage_poll_at
        result = observe_automations_once(
            control_store=control_store,
            presence_store=presence_store,
            evidence_ttl_seconds=evidence_ttl,
            request_timeout=args.request_timeout,
            codex_executable=args.codex_executable,
            now=checked_at,
            observe_usage=observe_usage,
        )
        if observe_usage:
            next_usage_poll_at = checked_at + usage_interval
        prompt_result = result.prompt_rules
        quota_result = result.quota_recovery
        if (
            prompt_result.rule_results
            or prompt_result.targets
            or quota_result.targets
        ):
            prompt_states = ",".join(
                item.state for item in prompt_result.rule_results
            ) or "none"
            quota_states = ",".join(
                f"{item.window}:{item.state}"
                for item in quota_result.rule_results
            ) or "none"
            print(
                "automation-observer: "
                f"prompt_targets={len(prompt_result.targets)} "
                f"quota_targets={len(quota_result.targets)} "
                f"usage={prompt_result.observation_state or 'not-recorded'} "
                f"prompt_rules={prompt_states} quota_recovery={quota_states}",
                flush=True,
            )
        if args.once:
            return 0
        until_usage = max(0.1, next_usage_poll_at - time.time())
        time.sleep(min(local_interval, until_usage))


def _observe_linux_state(args: argparse.Namespace, config: AppConfig) -> int:
    if not sys.platform.startswith("linux"):
        raise UnsupportedPlatformError(
            "The Linux evidence observer is available only on Linux."
        )
    worker_id, _, _, _ = _identity(args, config)
    interval = (
        args.interval
        if args.interval is not None
        else config.linux_observer_interval_seconds
    )
    evidence_ttl = (
        args.evidence_ttl
        if args.evidence_ttl is not None
        else config.linux_evidence_ttl_seconds
    )
    suspend_gap = (
        args.suspend_gap
        if args.suspend_gap is not None
        else config.linux_suspend_gap_seconds
    )
    service_timeout = (
        args.service_timeout
        if args.service_timeout is not None
        else config.linux_service_timeout_seconds
    )
    if interval <= 0:
        raise ValueError("Linux observer interval must be greater than zero.")
    if evidence_ttl <= 0:
        raise ValueError("Linux evidence TTL must be greater than zero.")
    if suspend_gap <= 0:
        raise ValueError("Linux suspend gap must be greater than zero.")
    if service_timeout <= 0:
        raise ValueError("Linux service timeout must be greater than zero.")
    if args.expected_process_name is not None and args.process_pid is None:
        raise ValueError("--expected-process-name requires --process-pid.")

    process_observer = (
        LinuxProcessObserver(
            args.process_pid,
            expected_name=args.expected_process_name,
        )
        if args.process_pid is not None
        else None
    )
    power_observer = (
        None if args.skip_power else LinuxPowerObserver(suspend_gap_seconds=suspend_gap)
    )
    if args.no_services:
        services: tuple[str, ...] = ()
    elif args.services is not None:
        services = tuple(dict.fromkeys(args.services))
    else:
        services = tuple(dict.fromkeys(config.linux_user_services))
    if (
        process_observer is None
        and args.skip_network
        and power_observer is None
        and not services
    ):
        raise ValueError("At least one Linux evidence collector must be enabled.")

    while True:
        if not args.dry_run:
            worker = PresenceStore(config.db_path).get_worker(worker_id)
            if worker is None:
                raise ValueError(
                    f"Worker not found: {worker_id}. Run start before recording evidence."
                )
            if worker.status != "active":
                if args.watch:
                    print(
                        f"linux-evidence: worker={worker_id} inativo; observer encerrado."
                    )
                    return 0
                raise ValueError(
                    f"Worker is not active: {worker_id}. Run start before recording evidence."
                )

        observations = []
        if process_observer is not None:
            observations.append(process_observer.sample())
        if not args.skip_network:
            observations.append(observe_linux_network())
        if power_observer is not None:
            observations.append(power_observer.sample())
        observations.extend(
            observe_user_service(service, timeout_seconds=service_timeout)
            for service in services
        )
        states = ",".join(
            f"{observation.source.value}:{observation.state}"
            for observation in observations
        )

        if args.dry_run:
            print(f"[dry-run:linux-evidence] worker={worker_id} states={states}")
            return 0

        worker = PresenceStore(config.db_path).get_worker(worker_id)
        if worker is None or worker.status != "active":
            if args.watch:
                print(
                    f"linux-evidence: worker={worker_id} inativo; observer encerrado."
                )
                return 0
            raise ValueError(
                f"Worker became inactive before evidence was recorded: {worker_id}."
            )
        evidence = record_linux_observations(
            db_path=config.db_path,
            worker_id=worker_id,
            session_id=args.session,
            observations=tuple(observations),
            observed_at=time.time(),
            ttl_seconds=evidence_ttl,
        )
        print(
            f"linux-evidence: worker={worker_id} records={len(evidence)} states={states}"
        )
        if not args.watch:
            return 0
        time.sleep(interval)


def _diagnose(args: argparse.Namespace, config: AppConfig) -> int:
    worker_id, _, _, _ = _identity(args, config)
    result = diagnose_worker(
        db_path=config.db_path,
        worker_id=worker_id,
        session_id=args.session,
        dry_run=args.dry_run,
        presence_ttl_seconds=args.presence_ttl,
    )
    payload = {
        "worker_id": result.worker_id,
        "session_id": result.session_id,
        "age_seconds": None if math.isinf(result.age_seconds) else result.age_seconds,
        "severity": result.severity.value,
        "kind": result.assessment.kind.value,
        "confidence": result.assessment.confidence.value,
        "summary": result.assessment.summary,
        "transition": result.transition,
        "diagnosis_id": result.diagnosis.diagnosis_id if result.diagnosis else None,
        "incident_id": result.incident.incident_id if result.incident else None,
        "dry_run": args.dry_run,
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True))
    else:
        prefix = "[dry-run:diagnosis]" if args.dry_run else "diagnosis:"
        age = (
            "unknown"
            if math.isinf(result.age_seconds)
            else f"{result.age_seconds:.0f}s"
        )
        print(
            f"{prefix} worker={result.worker_id} kind={result.assessment.kind.value} "
            f"confidence={result.assessment.confidence.value} "
            f"severity={result.severity.value} age={age} "
            f"transition={result.transition}"
        )
    return 0


def _notify_diagnostic_incident(args: argparse.Namespace, config: AppConfig) -> int:
    worker_id, _, _, _ = _identity(args, config)
    result = notify_diagnostic_incident(
        db_path=config.db_path,
        worker_id=worker_id,
        discord_alert_webhook_url=config.discord_alert_webhook_url,
        discord_red_webhook_url=config.discord_red_webhook_url,
        dry_run=args.dry_run,
        timeout_seconds=args.timeout,
    )
    payload = {
        "worker_id": result.worker_id,
        "status": result.status,
        "event_key": result.event_key,
        "incident_id": result.incident_id,
        "diagnosis_id": result.diagnosis_id,
        "notification_id": result.notification_id,
        "diagnosis_kind": result.diagnosis_kind,
        "confidence": result.confidence,
        "severity": result.severity,
        "dry_run": args.dry_run,
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True))
    else:
        prefix = (
            "[dry-run:diagnostic-notification]"
            if args.dry_run
            else "diagnostic-notification:"
        )
        print(
            f"{prefix} worker={result.worker_id} status={result.status} "
            f"cause={result.diagnosis_kind or '-'} "
            f"confidence={result.confidence or '-'} "
            f"severity={result.severity or '-'}"
        )
    return 2 if result.status in {"rejected", "uncertain"} else 0


def _recover_diagnostic_incident(args: argparse.Namespace, config: AppConfig) -> int:
    worker_id, _, _, _ = _identity(args, config)
    result = recover_diagnostic_incident(
        db_path=config.db_path,
        worker_id=worker_id,
        controls=ControlStore.from_config(config).load(worker_id),
        message=config.continue_message,
        authorized=args.authorize_once,
        dry_run=args.dry_run,
    )
    payload = {
        "worker_id": result.worker_id,
        "status": result.status,
        "incident_id": result.incident_id,
        "diagnosis_id": result.diagnosis_id,
        "recovery_id": result.recovery_id,
        "diagnosis_kind": result.diagnosis_kind,
        "confidence": result.confidence,
        "severity": result.severity,
        "session_id": result.session_id,
        "stored_status": result.stored_status,
        "dry_run": args.dry_run,
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True))
    else:
        prefix = (
            "[dry-run:diagnostic-recovery]" if args.dry_run else "diagnostic-recovery:"
        )
        print(
            f"{prefix} worker={result.worker_id} status={result.status} "
            f"cause={result.diagnosis_kind or '-'} "
            f"confidence={result.confidence or '-'} "
            f"severity={result.severity or '-'} "
            f"session={result.session_id or '-'}"
        )
    return 2 if result.status == "uncertain" else 0


def _add_identity_args(
    parser: argparse.ArgumentParser,
    *,
    include_task_message: bool = True,
    require_message: bool = False,
) -> None:
    parser.add_argument(
        "--worker",
        help="ID exato do worker; quando informado, ignora a derivacao por escopo.",
    )
    parser.add_argument(
        "--computer", help="Nome do computador. Padrao: hostname ou .env."
    )
    parser.add_argument("--ai", help="Nome da IA/agente. Padrao: codex.")
    parser.add_argument(
        "--protocol", choices=sorted(PROTOCOLS), help="Protocolo de monitoramento."
    )
    parser.add_argument(
        "--scope",
        choices=WORKER_SCOPES,
        help="Escopo do worker. Padrao: PRESENCE_CODEX_WORKER_SCOPE.",
    )
    parser.add_argument(
        "--project",
        type=Path,
        help="Diretorio do projeto usado na identidade. Padrao: diretorio atual.",
    )
    parser.add_argument("--session", help="ID de sessao para escopos que usam sessao.")
    if include_task_message:
        parser.add_argument("--task", help="Nome ou ID da tarefa/algoritmo atual.")
        parser.add_argument("-m", "--message", required=require_message,
                            help="Mensagem descritiva para o registro.")


def _add_sync_storage_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--config-dir",
        type=Path,
        help="Raiz de configuracao avancada. Padrao: diretorio privado do usuario.",
    )
    parser.add_argument(
        "--state-dir",
        type=Path,
        help="Raiz de estado avancada. Padrao: diretorio privado do usuario.",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Monitor de presenca artificial com alertas Discord/Telegram."
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"ai-presence {__version__}",
    )
    parser.add_argument(
        "--env-file",
        help="Arquivo .env. Padrao: arquivo dedicado do projeto ou configuracao do usuario.",
    )
    parser.add_argument(
        "--db", help="Caminho do banco SQLite. Sobrescreve PRESENCE_DB_PATH."
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Mostra notificacoes sem enviar."
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Cria/valida o banco local.")
    init_parser.set_defaults(func=lambda args, config: _init_db(config))

    protocols_parser = subparsers.add_parser(
        "protocols", help="Lista os protocolos disponiveis."
    )
    protocols_parser.set_defaults(func=lambda args, config: _show_protocols())

    start_parser = subparsers.add_parser("start", help="Registra inicio de tarefa.")
    _add_identity_args(start_parser)
    start_parser.set_defaults(
        func=lambda args, config: _record_event(args, config, "start")
    )

    start_task_parser = subparsers.add_parser(
        "start-task",
        help="Inicia a tarefa atual com rotulo obrigatorio e perfil verificavel.",
    )
    start_task_parser.add_argument("--project", type=Path)
    start_task_parser.add_argument("--computer")
    start_task_parser.add_argument("--ai")
    start_task_parser.add_argument("--protocol", choices=sorted(PROTOCOLS))
    start_task_parser.add_argument("--task", required=True)
    start_task_parser.add_argument("--message")
    start_task_parser.set_defaults(func=lambda args, config: _start_task(args, config))

    set_task_parser = subparsers.add_parser(
        "set-task",
        help="Corrige somente o rotulo da tarefa ativa do projeto corrente.",
    )
    set_task_parser.add_argument("--project", type=Path)
    set_task_parser.add_argument("--computer")
    set_task_parser.add_argument("--ai")
    set_task_parser.add_argument("--protocol", choices=sorted(PROTOCOLS))
    set_task_parser.add_argument("--task", required=True)
    set_task_parser.add_argument("--message")
    set_task_parser.set_defaults(func=lambda args, config: _set_task(args, config))

    task_status_parser = subparsers.add_parser(
        "task-status",
        help="Confirma tarefa e visibilidade no Automation Controls.",
    )
    task_status_parser.add_argument("--project", type=Path)
    task_status_parser.add_argument("--computer")
    task_status_parser.add_argument("--ai")
    task_status_parser.add_argument("--protocol", choices=sorted(PROTOCOLS))
    task_status_parser.add_argument("--json", action="store_true")
    task_status_parser.set_defaults(func=lambda args, config: _task_status(args, config))

    heartbeat_parser = subparsers.add_parser(
        "heartbeat", help="Registra ponto de atividade."
    )
    _add_identity_args(heartbeat_parser)
    heartbeat_parser.set_defaults(
        func=lambda args, config: _record_event(args, config, "heartbeat")
    )

    touch_parser = subparsers.add_parser(
        "touch",
        help="Registra atividade silenciosa, util no protocolo 2.",
    )
    _add_identity_args(touch_parser)
    touch_parser.add_argument(
        "--notify", action="store_true", help="Tambem posta no canal de ponto."
    )
    touch_parser.set_defaults(
        func=lambda args, config: _record_event(args, config, "touch")
    )

    finish_parser = subparsers.add_parser("finish", help="Registra fim de tarefa.")
    _add_identity_args(finish_parser, require_message=True)
    finish_parser.set_defaults(
        func=lambda args, config: _record_event(args, config, "finish")
    )

    conversations_parser = subparsers.add_parser(
        "conversations",
        help="Lista conversas do worker derivado do projeto corrente.",
    )
    conversations_parser.add_argument("--project", type=Path)
    conversations_parser.add_argument("--session")
    conversations_parser.add_argument("--ai")
    conversations_parser.add_argument("--limit", type=int, default=50)
    conversations_parser.add_argument("--offset", type=int, default=0)
    conversations_parser.set_defaults(
        func=lambda args, config: _show_conversations(args, config)
    )

    messages_parser = subparsers.add_parser(
        "messages",
        help="Lista mensagens de uma conversa do projeto corrente.",
    )
    messages_parser.add_argument("--project", type=Path)
    messages_parser.add_argument("--session")
    messages_parser.add_argument("--ai")
    messages_parser.add_argument("--conversation", required=True)
    messages_parser.add_argument("--limit", type=int, default=50)
    messages_parser.set_defaults(
        func=lambda args, config: _show_chat_messages(args, config)
    )

    export_chat_parser = subparsers.add_parser(
        "export-conversation",
        help="Exporta uma conversa do projeto corrente como JSON.",
    )
    export_chat_parser.add_argument("--project", type=Path)
    export_chat_parser.add_argument("--session")
    export_chat_parser.add_argument("--ai")
    export_chat_parser.add_argument("--conversation", required=True)
    export_chat_parser.add_argument("--limit", type=int, default=200)
    export_chat_parser.add_argument("--redact-content", action="store_true")
    export_chat_parser.set_defaults(
        func=lambda args, config: _export_chat(args, config)
    )

    archive_chat_parser = subparsers.add_parser(
        "archive-conversation",
        help="Arquiva sem excluir uma conversa do projeto corrente.",
    )
    archive_chat_parser.add_argument("--project", type=Path)
    archive_chat_parser.add_argument("--session")
    archive_chat_parser.add_argument("--ai")
    archive_chat_parser.add_argument("--conversation", required=True)
    archive_chat_parser.set_defaults(
        func=lambda args, config: _archive_chat(args, config)
    )

    publish_chat_parser = subparsers.add_parser(
        "publish-agent-message",
        help="Publica uma resposta explicita do agente no chat do projeto corrente.",
    )
    publish_chat_parser.add_argument("--project", type=Path)
    publish_chat_parser.add_argument("--session", required=True)
    publish_chat_parser.add_argument("--ai")
    publish_chat_parser.add_argument("--text", required=True)
    publish_chat_parser.set_defaults(
        func=lambda args, config: _publish_agent_chat_message(args, config)
    )

    backfill_chat_parser = subparsers.add_parser(
        "backfill-discord-chat",
        help="Importa um conjunto limitado de mensagens marcadas do Discord.",
    )
    backfill_chat_parser.add_argument("--project", type=Path, required=True)
    backfill_chat_parser.add_argument("--session", required=True)
    backfill_chat_parser.add_argument("--ai")
    backfill_chat_parser.add_argument(
        "--source-worker",
        required=True,
        help="Worker exato presente nos marcadores Discord de origem.",
    )
    backfill_chat_parser.add_argument("--limit", type=int, default=100)
    backfill_chat_parser.add_argument("--authorize-once", action="store_true")
    backfill_chat_parser.set_defaults(
        func=lambda args, config: _backfill_discord_chat(args, config)
    )

    monitor_parser = subparsers.add_parser(
        "monitor", help="Monitora atrasos e envia alertas."
    )
    monitor_parser.add_argument(
        "--once", action="store_true", help="Executa uma verificacao e sai."
    )
    monitor_parser.add_argument(
        "--interval", type=int, help="Intervalo do loop em segundos."
    )
    monitor_parser.set_defaults(func=lambda args, config: _run_monitor(args, config))

    stop_alarm_parser = subparsers.add_parser(
        "stop-alarm",
        help="Interrompe o processo de alarme local iniciado pelo monitor.",
    )
    stop_alarm_parser.add_argument(
        "--timeout",
        type=float,
        default=3.0,
        help="Segundos para aguardar parada normal antes do fallback forcado. Padrao: 3.",
    )
    stop_alarm_parser.add_argument(
        "--no-force",
        action="store_true",
        help="Nao forca a arvore se o processo ignorar a parada normal.",
    )
    stop_alarm_parser.set_defaults(func=lambda args, config: _stop_alarm(args))

    app_server_parser = subparsers.add_parser(
        "probe-codex-app-server",
        help="Inspeciona metadados Codex por um app-server filho sem enviar entrada.",
    )
    app_server_parser.add_argument(
        "--thread",
        required=True,
        help="ID exato da sessao Codex persistida.",
    )
    app_server_parser.add_argument(
        "--subscribe-seconds",
        type=float,
        default=0.0,
        help="Janela observacional via thread/resume. Padrao: 0 (sem assinatura).",
    )
    app_server_parser.add_argument(
        "--request-timeout",
        type=float,
        default=10.0,
        help="Timeout de cada requisicao JSON-RPC. Padrao: 10 segundos.",
    )
    app_server_parser.add_argument(
        "--codex-executable",
        default="codex",
        help="Executavel Codex. Padrao: codex no PATH.",
    )
    app_server_parser.add_argument(
        "--json",
        action="store_true",
        help="Emite somente campos sanitizados em JSON.",
    )
    app_server_parser.set_defaults(
        func=lambda args, config: _probe_codex_app_server(args)
    )

    repository_parser = subparsers.add_parser(
        "inspect-codex-repository",
        help="Inventaria categorias de ~/.codex sem ler conteudo de conversas.",
    )
    repository_parser.add_argument(
        "--root",
        type=Path,
        default=Path.home() / ".codex",
        help="Repositorio Codex a inspecionar. Padrao: ~/.codex.",
    )
    repository_parser.add_argument(
        "--json",
        action="store_true",
        help="Emite somente contagens e categorias em JSON.",
    )
    repository_parser.set_defaults(
        func=lambda args, config: _inspect_codex_repository(args)
    )

    codex_limits_parser = subparsers.add_parser(
        "observe-codex-limits",
        help="Registra evidencia sanitizada dos limites da conta Codex.",
    )
    _add_identity_args(codex_limits_parser, include_task_message=False)
    codex_limits_parser.add_argument(
        "--watch",
        action="store_true",
        help="Repete a leitura no intervalo configurado. Padrao: uma leitura.",
    )
    codex_limits_parser.add_argument(
        "--interval",
        type=int,
        help="Intervalo do modo watch em segundos.",
    )
    codex_limits_parser.add_argument(
        "--evidence-ttl",
        type=int,
        help="Validade da evidencia em segundos.",
    )
    codex_limits_parser.add_argument(
        "--request-timeout",
        type=float,
        default=10.0,
        help="Timeout da leitura JSON-RPC. Padrao: 10 segundos.",
    )
    codex_limits_parser.add_argument(
        "--codex-executable",
        default="codex",
        help="Executavel Codex. Padrao: codex no PATH.",
    )
    codex_limits_parser.set_defaults(
        func=lambda args, config: _observe_codex_limits(args, config)
    )

    prompt_rule_observer_parser = subparsers.add_parser(
        "observe-prompt-rules",
        help=(
            "Observa disponibilidade de uso, prompt rules vencidas e regras "
            "independentes de recuperacao de cotas."
        ),
    )
    prompt_rule_observer_parser.add_argument(
        "--once",
        action="store_true",
        help="Executa um ciclo e encerra. Padrao: observer continuo.",
    )
    prompt_rule_observer_parser.add_argument(
        "--interval",
        type=int,
        help="Intervalo da leitura de tokens em segundos.",
    )
    prompt_rule_observer_parser.add_argument(
        "--local-interval",
        type=int,
        help=(
            "Intervalo local para timers de Prompt Rules. "
            "Padrao: PRESENCE_MONITOR_INTERVAL_SECONDS."
        ),
    )
    prompt_rule_observer_parser.add_argument(
        "--evidence-ttl",
        type=int,
        help="Validade da evidencia de uso em segundos.",
    )
    prompt_rule_observer_parser.add_argument(
        "--request-timeout",
        type=float,
        default=10.0,
        help="Timeout da leitura JSON-RPC. Padrao: 10 segundos.",
    )
    prompt_rule_observer_parser.add_argument(
        "--codex-executable",
        default="codex",
        help="Executavel Codex. Padrao: codex no PATH.",
    )
    prompt_rule_observer_parser.set_defaults(
        func=lambda args, config: _observe_prompt_rules(args, config)
    )

    linux_state_parser = subparsers.add_parser(
        "observe-linux-state",
        help="Registra evidencias locais de processo, rede, energia e servicos.",
    )
    _add_identity_args(linux_state_parser, include_task_message=False)
    linux_state_parser.add_argument(
        "--process-pid",
        type=int,
        help="PID Linux exato a observar.",
    )
    linux_state_parser.add_argument(
        "--expected-process-name",
        help="Nome exato esperado em /proc/PID/comm.",
    )
    linux_state_parser.add_argument(
        "--service",
        dest="services",
        action="append",
        help="Unidade systemd --user .service; pode ser repetida.",
    )
    linux_state_parser.add_argument(
        "--no-services",
        action="store_true",
        help="Ignora unidades configuradas no ambiente.",
    )
    linux_state_parser.add_argument(
        "--skip-network",
        action="store_true",
        help="Nao le rota e estado dos links locais.",
    )
    linux_state_parser.add_argument(
        "--skip-power",
        action="store_true",
        help="Nao observa intervalos de suspensao/retomada.",
    )
    linux_state_parser.add_argument(
        "--watch",
        action="store_true",
        help="Repete a coleta no intervalo configurado. Padrao: uma coleta.",
    )
    linux_state_parser.add_argument(
        "--interval",
        type=int,
        help="Intervalo do modo watch em segundos.",
    )
    linux_state_parser.add_argument(
        "--evidence-ttl",
        type=int,
        help="Validade comum das evidencias em segundos.",
    )
    linux_state_parser.add_argument(
        "--suspend-gap",
        type=float,
        help="Diferenca minima de relogios para detectar retomada.",
    )
    linux_state_parser.add_argument(
        "--service-timeout",
        type=float,
        help="Timeout de cada consulta systemctl --user.",
    )
    linux_state_parser.set_defaults(
        func=lambda args, config: _observe_linux_state(args, config)
    )

    diagnose_parser = subparsers.add_parser(
        "diagnose",
        help="Correlaciona evidencia atual e aplica uma transicao de incidente.",
    )
    _add_identity_args(diagnose_parser, include_task_message=False)
    diagnose_parser.add_argument(
        "--presence-ttl",
        type=int,
        default=60,
        help="Validade do fato derivado do relogio de presenca. Padrao: 60 segundos.",
    )
    diagnose_parser.add_argument(
        "--json",
        action="store_true",
        help="Emite somente o resultado sanitizado em JSON.",
    )
    diagnose_parser.set_defaults(func=lambda args, config: _diagnose(args, config))

    diagnostic_notification_parser = subparsers.add_parser(
        "notify-diagnostic-incident",
        help="Envia uma notificacao Discord deduplicada para o incidente atual.",
    )
    _add_identity_args(
        diagnostic_notification_parser,
        include_task_message=False,
    )
    diagnostic_notification_parser.add_argument(
        "--timeout",
        type=float,
        default=15.0,
        help="Timeout do unico POST Discord. Padrao: 15 segundos.",
    )
    diagnostic_notification_parser.add_argument(
        "--json",
        action="store_true",
        help="Emite somente o resultado sanitizado em JSON.",
    )
    diagnostic_notification_parser.set_defaults(
        func=lambda args, config: _notify_diagnostic_incident(args, config)
    )

    recovery_parser = subparsers.add_parser(
        "recover-diagnostic-incident",
        help="Executa uma recuperacao nativa one-shot para um incidente elegivel.",
    )
    _add_identity_args(recovery_parser, include_task_message=False)
    recovery_parser.add_argument(
        "--authorize-once",
        action="store_true",
        help="Autoriza somente esta tentativa real de recuperacao.",
    )
    recovery_parser.add_argument(
        "--json",
        action="store_true",
        help="Emite somente o resultado sanitizado em JSON.",
    )
    recovery_parser.set_defaults(
        func=lambda args, config: _recover_diagnostic_incident(args, config)
    )

    ask_parser = subparsers.add_parser(
        "ask-user",
        help="Publica uma pergunta no Discord e aguarda resposta correlacionada.",
    )
    _add_identity_args(ask_parser)
    ask_parser.add_argument(
        "--question", required=True, help="Pergunta enviada ao usuario."
    )
    ask_parser.add_argument(
        "--timeout", type=int, help="Prazo da pergunta em segundos."
    )
    ask_parser.add_argument(
        "--answer-transport",
        choices=("native", "gui", "store"),
        help=(
            "Entrega da resposta. Padrao: PRESENCE_QUESTION_ANSWER_TRANSPORT ou native."
        ),
    )
    ask_parser.add_argument(
        "--thread",
        help="UUID ou nome exato da sessao Codex para entrega nativa.",
    )
    ask_parser.add_argument(
        "--answer-destination",
        choices=("local", "client"),
        help="Computador da sessao Codex. Padrao: local.",
    )
    ask_parser.add_argument(
        "--window-id",
        help="ID exato da janela. Se omitido, exige um unico titulo correspondente.",
    )
    ask_parser.add_argument(
        "--window-title",
        help="Padrao de titulo da janela; sobrescreve PRESENCE_CODEX_GUI_WINDOW_TITLE.",
    )
    ask_parser.set_defaults(func=lambda args, config: _ask_user(args, config))

    replies_parser = subparsers.add_parser(
        "observe-replies",
        help="Observa respostas autorizadas no canal de perguntas do Discord.",
    )
    replies_parser.add_argument(
        "--once", action="store_true", help="Consulta uma vez e sai."
    )
    replies_parser.add_argument(
        "--interval", type=int, help="Intervalo do polling em segundos."
    )
    replies_parser.set_defaults(
        func=lambda args, config: _run_reply_observer(args, config)
    )

    questions_parser = subparsers.add_parser(
        "questions",
        help="Lista perguntas e estados de entrega.",
    )
    questions_parser.add_argument("--status", help="Filtra por estado exato.")
    questions_parser.add_argument(
        "--limit", type=int, default=50, help="Quantidade maxima."
    )
    questions_parser.set_defaults(
        func=lambda args, config: _show_questions(args, config)
    )

    dispatch_parser = subparsers.add_parser(
        "dispatch-answer",
        help="Reenvia manualmente uma resposta apos revisar uma falha de entrega.",
    )
    dispatch_parser.add_argument("question_id", help="ID local da pergunta.")
    dispatch_parser.set_defaults(
        func=lambda args, config: _dispatch_answer(args, config)
    )

    continue_parser = subparsers.add_parser(
        "continue-task",
        aliases=["continue"],
        help="Agenda e envia uma mensagem de continuidade a uma sessao Codex.",
    )
    _add_identity_args(continue_parser, include_task_message=False)
    continue_parser.add_argument(
        "--message",
        help="Texto enviado. Padrao: PRESENCE_CONTINUE_MESSAGE ou 'continue'.",
    )
    continue_parser.add_argument(
        "--delay",
        type=int,
        help="Atraso em segundos. Padrao: PRESENCE_CONTINUE_DELAY_SECONDS ou 60.",
    )
    continue_parser.add_argument(
        "--window-id",
        help="ID exato da janela. Se omitido, exige um unico titulo correspondente.",
    )
    continue_parser.add_argument(
        "--window-title",
        help="Padrao de titulo; sobrescreve PRESENCE_CODEX_GUI_WINDOW_TITLE.",
    )
    continue_parser.add_argument(
        "--allow-title-change",
        action="store_true",
        help=(
            "Aceita mudanca do titulo completo durante a espera, mantendo "
            "a revalidacao do ID explicito e do padrao de titulo."
        ),
    )
    continue_parser.add_argument(
        "--sync-activity",
        action=argparse.BooleanOptionalAction,
        default=None,
        help=(
            "Sincroniza a emissao bem-sucedida com um worker ativo. "
            "Padrao: PRESENCE_CONTINUE_SYNC_ACTIVITY."
        ),
    )
    continue_parser.add_argument(
        "--transport",
        choices=("auto", "native", "gui"),
        help="Transporte de entrada. Padrao: PRESENCE_CONTINUE_TRANSPORT ou auto.",
    )
    continue_parser.add_argument(
        "--thread",
        help="UUID ou nome exato da sessao Codex para transporte nativo.",
    )
    continue_parser.add_argument(
        "--destination",
        choices=("local", "client"),
        help="Computador de destino. Padrao: local.",
    )
    continue_parser.add_argument(
        "--remote",
        help="Endpoint app-server ws://, wss:// ou unix:// no computador cliente.",
    )
    continue_parser.add_argument(
        "--remote-auth-token-env",
        help="Nome da variavel de ambiente com o token do endpoint remoto.",
    )
    continue_parser.add_argument(
        "--authorize-once",
        action="store_true",
        help="Autoriza somente esta execucao quando a automacao persistente esta desligada.",
    )
    continue_parser.add_argument(
        "--detach",
        action=argparse.BooleanOptionalAction,
        default=None,
        help=(
            "Executa codex queue em segundo plano. Padrao: automatico ao enviar "
            "para a propria sessao Codex."
        ),
    )
    continue_parser.set_defaults(func=lambda args, config: _continue_task(args, config))

    control_parser = subparsers.add_parser(
        "control",
        help="Consulta ou altera autorizacoes compartilhadas pela CLI e bandeja.",
    )
    control_parser.add_argument(
        "action",
        nargs="?",
        default="show",
        choices=("show", "enable", "disable", "target"),
    )
    control_parser.add_argument("control_name", nargs="?", choices=CONTROL_NAMES)
    control_parser.add_argument("-m", "--message", help="Required when disabling global task automation.")
    control_parser.add_argument(
        "--profile",
        help="ID exato do worker; sem esta opcao consulta os defaults globais.",
    )
    control_parser.add_argument("--thread", help="UUID ou nome exato da sessao Codex.")
    control_parser.add_argument("--clear-thread", action="store_true")
    control_parser.add_argument("--remote", help="Endpoint app-server remoto.")
    control_parser.add_argument(
        "--remote-auth-token-env",
        help="Nome da variavel de ambiente com o token remoto.",
    )
    control_parser.add_argument("--clear-remote", action="store_true")
    control_parser.add_argument("--json", action="store_true")
    control_parser.set_defaults(func=lambda args, config: _control(args, config))

    dispatch_audit_parser = subparsers.add_parser(
        "dispatch-audit",
        help="Consulta a proveniencia sanitizada de despachos automaticos.",
    )
    dispatch_audit_parser.add_argument(
        "--profile",
        help="Limita a consulta ao ID exato de um worker.",
    )
    dispatch_audit_parser.add_argument(
        "--confirmation",
        choices=("pending", "confirmed", "not_applicable"),
        help="Filtra pelo estado de confirmacao posterior.",
    )
    dispatch_audit_parser.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Quantidade maxima de registros, de 1 a 100. Padrao: 20.",
    )
    dispatch_audit_parser.add_argument("--json", action="store_true")
    dispatch_audit_parser.set_defaults(
        func=lambda args, config: _dispatch_audit(args, config)
    )

    disable_current_parser = subparsers.add_parser(
        "disable-current-automation",
        help=(
            "Desativa a automacao somente para o worker derivado do projeto "
            "e da sessao correntes."
        ),
    )
    disable_current_parser.set_defaults(
        func=lambda args, config: _disable_current_automation(args, config)
    )
    disable_current_parser.add_argument("-m", "--message", required=True)

    disable_rules_parser = subparsers.add_parser(
        "disable-current-prompt-rules",
        help=(
            "Desativa as regras de prompt somente para o worker derivado do "
            "projeto e da sessao correntes."
        ),
    )
    disable_rules_parser.set_defaults(
        func=lambda args, config: _disable_current_prompt_rules(args, config)
    )
    disable_rules_parser.add_argument("-m", "--message", required=True)

    agent_parser = subparsers.add_parser("agent-control", help="Edit feature settings for the current project only.")
    agent_parser.add_argument("feature", choices=("prompt-rules", "availability-recovery", "mouse-keyboard"))
    agent_parser.add_argument("action", choices=("show", "configure", "enable", "disable"))
    agent_parser.add_argument("--rule-id")
    agent_parser.add_argument("--settings", type=Path, help="Bounded JSON file with editable configuration fields.")
    agent_parser.add_argument("-m", "--message", help="Mandatory reason when disabling a feature.")
    agent_parser.set_defaults(func=lambda args, config: _agent_control(args, config))

    tray_parser = subparsers.add_parser(
        "tray",
        help="Inicia o controlador na bandeja do sistema.",
    )
    tray_parser.add_argument(
        "--check",
        action="store_true",
        help="Verifica suporte a bandeja sem manter o processo aberto.",
    )
    tray_parser.add_argument(
        "--check-chat",
        action="store_true",
        help="Constroi a janela de chat, valida seus controles e encerra.",
    )
    tray_parser.add_argument(
        "--check-preferences",
        action="store_true",
        help="Constroi as preferencias, valida as tres abas e encerra.",
    )
    tray_parser.set_defaults(func=lambda args, config: _tray(args, config))

    input_parser = subparsers.add_parser(
        "send-input",
        help="Envia texto diretamente para uma sessao Codex, sem mouse ou teclado.",
    )
    input_parser.add_argument("--message", required=True, help="Texto a enfileirar.")
    input_parser.add_argument(
        "--profile",
        help="ID exato do worker cujos controles devem ser aplicados.",
    )
    input_parser.add_argument(
        "--destination",
        choices=("local", "client"),
        default="local",
        help="Instancia Codex local ou endpoint do computador cliente.",
    )
    input_parser.add_argument(
        "--thread",
        help="UUID ou nome exato; sobrescreve o alvo persistente.",
    )
    input_parser.add_argument(
        "--detach",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Despacha em segundo plano; automatico para a propria sessao.",
    )
    input_parser.set_defaults(func=lambda args, config: _send_input(args, config))

    hook_parser = subparsers.add_parser(
        "codex-hook",
        help="Recebe JSON de hook do Codex e registra atividade observada.",
    )
    hook_parser.add_argument(
        "--verbose", action="store_true", help="Mostra resultado do hook."
    )
    hook_parser.add_argument(
        "--fail-closed",
        action="store_true",
        help="Retorna erro se nao conseguir registrar atividade.",
    )
    hook_parser.add_argument(
        "--auto-start",
        action="store_true",
        help="Cria ou reativa worker automaticamente a partir do hook.",
    )
    hook_parser.add_argument(
        "--no-auto-start",
        action="store_true",
        help="Nao cria nem reativa worker automaticamente a partir do hook.",
    )
    hook_parser.set_defaults(func=lambda args, config: _run_codex_hook(args, config))

    install_hook_parser = subparsers.add_parser(
        "install-codex-hook",
        help="Instala hooks do AI Presence Monitor em hooks.json do Codex.",
    )
    install_hook_parser.add_argument(
        "--target", type=Path, help="Caminho do hooks.json."
    )
    install_hook_parser.add_argument("--hook-script", type=Path, help="Script de hook.")
    install_hook_parser.add_argument(
        "--python",
        help="Executavel Python. Padrao: o mesmo Python desta instalacao.",
    )
    install_hook_parser.add_argument(
        "--timeout", type=int, default=5, help="Timeout do hook."
    )
    install_hook_parser.add_argument(
        "--no-backup", action="store_true", help="Nao cria backup."
    )
    install_hook_parser.set_defaults(
        func=lambda args, config: _install_codex_hook(args, config)
    )

    uninstall_hook_parser = subparsers.add_parser(
        "uninstall-codex-hook",
        help="Remove hooks do AI Presence Monitor de hooks.json do Codex.",
    )
    uninstall_hook_parser.add_argument(
        "--target", type=Path, help="Caminho do hooks.json."
    )
    uninstall_hook_parser.add_argument(
        "--no-backup", action="store_true", help="Nao cria backup."
    )
    uninstall_hook_parser.set_defaults(
        func=lambda args, config: _uninstall_codex_hook(args, config)
    )

    install_service_parser = subparsers.add_parser(
        "install-systemd-service",
        help="Gera o servico systemd de usuario para o monitor continuo.",
    )
    install_service_parser.add_argument(
        "--target", type=Path, help="Caminho do arquivo .service."
    )
    install_service_parser.add_argument(
        "--python",
        help="Executavel Python. Padrao: o mesmo Python desta instalacao.",
    )
    install_service_parser.add_argument(
        "--no-backup", action="store_true", help="Nao cria backup."
    )
    install_service_parser.set_defaults(
        func=lambda args, config: _install_systemd_service(args, config)
    )

    uninstall_service_parser = subparsers.add_parser(
        "uninstall-systemd-service",
        help="Remove o arquivo de servico systemd de usuario.",
    )
    uninstall_service_parser.add_argument(
        "--target", type=Path, help="Caminho do arquivo .service."
    )
    uninstall_service_parser.add_argument(
        "--no-backup", action="store_true", help="Nao cria backup."
    )
    uninstall_service_parser.set_defaults(
        func=lambda args, config: _uninstall_systemd_service(args, config)
    )

    install_reply_service_parser = subparsers.add_parser(
        "install-reply-observer-service",
        help="Gera o servico systemd do observer continuo de respostas.",
    )
    install_reply_service_parser.add_argument(
        "--target",
        type=Path,
        help="Caminho do arquivo .service.",
    )
    install_reply_service_parser.add_argument(
        "--python",
        help="Executavel Python. Padrao: o mesmo Python desta instalacao.",
    )
    install_reply_service_parser.add_argument(
        "--no-backup",
        action="store_true",
        help="Nao cria backup.",
    )
    install_reply_service_parser.set_defaults(
        func=lambda args, config: _install_reply_observer_service(args, config)
    )

    uninstall_reply_service_parser = subparsers.add_parser(
        "uninstall-reply-observer-service",
        help="Remove o servico systemd do observer de respostas.",
    )
    uninstall_reply_service_parser.add_argument(
        "--target",
        type=Path,
        help="Caminho do arquivo .service.",
    )
    uninstall_reply_service_parser.add_argument(
        "--no-backup",
        action="store_true",
        help="Nao cria backup.",
    )
    uninstall_reply_service_parser.set_defaults(
        func=lambda args, config: _uninstall_reply_observer_service(args, config)
    )

    install_background_parser = subparsers.add_parser(
        "install-background-service",
        help="Instala execucao continua via systemd ou Task Scheduler.",
    )
    install_background_parser.add_argument(
        "--component",
        choices=BACKGROUND_COMPONENTS,
        default="monitor",
        help="Componente continuo. Padrao: monitor.",
    )
    install_background_parser.add_argument(
        "--target",
        type=Path,
        help="Caminho opcional da definicao gerada.",
    )
    install_background_parser.add_argument(
        "--python",
        help="Executavel Python. Padrao: o mesmo Python desta instalacao.",
    )
    install_background_parser.add_argument(
        "--codex-executable",
        help=(
            "Executavel Codex absoluto usado pelo prompt-rule-observer. "
            "Padrao: resolve codex no PATH durante a instalacao."
        ),
    )
    install_background_parser.add_argument(
        "--no-backup",
        action="store_true",
        help="Nao cria backup da definicao anterior.",
    )
    install_background_parser.set_defaults(
        func=lambda args, config: _install_background_service(args, config)
    )

    uninstall_background_parser = subparsers.add_parser(
        "uninstall-background-service",
        help="Remove execucao continua via systemd ou Task Scheduler.",
    )
    uninstall_background_parser.add_argument(
        "--component",
        choices=BACKGROUND_COMPONENTS,
        default="monitor",
        help="Componente continuo. Padrao: monitor.",
    )
    uninstall_background_parser.add_argument(
        "--target",
        type=Path,
        help="Caminho opcional da definicao administrada.",
    )
    uninstall_background_parser.add_argument(
        "--no-backup",
        action="store_true",
        help="Nao cria backup da definicao removida.",
    )
    uninstall_background_parser.set_defaults(
        func=lambda args, config: _uninstall_background_service(args, config)
    )

    sync_device_preflight_parser = subparsers.add_parser(
        "sync-device-preflight",
        help="Verifica suporte local para sincronizacao sem alterar estado.",
    )
    sync_device_preflight_parser.add_argument("--state-dir", type=Path)
    sync_device_preflight_parser.add_argument("--json", action="store_true")
    sync_device_preflight_parser.set_defaults(
        func=lambda args, config: _sync_device_preflight(args, config)
    )

    init_relay_server_parser = subparsers.add_parser(
        "init-sync-relay-server",
        help="Inicializa bancos privados do relay; nao inicia listener ou TLS.",
    )
    init_relay_server_parser.add_argument("--relay-state-dir", type=Path, required=True)
    init_relay_server_parser.add_argument("--authorize-once", action="store_true")
    init_relay_server_parser.set_defaults(
        func=lambda args, config: _init_sync_relay_server(args, config)
    )

    issue_relay_credential_parser = subparsers.add_parser(
        "issue-sync-relay-credential",
        help="Emite credencial do relay em novo arquivo privado.",
    )
    issue_relay_credential_parser.add_argument(
        "--relay-state-dir", type=Path, required=True
    )
    issue_relay_credential_parser.add_argument("--device-id", required=True)
    issue_relay_credential_parser.add_argument("--label", required=True)
    issue_relay_credential_parser.add_argument("--output", type=Path, required=True)
    issue_relay_credential_parser.add_argument("--authorize-once", action="store_true")
    issue_relay_credential_parser.set_defaults(
        func=lambda args, config: _issue_sync_relay_credential(args, config)
    )

    revoke_relay_credential_parser = subparsers.add_parser(
        "revoke-sync-relay-credential",
        help="Revoga uma credencial do relay preservando evidencia.",
    )
    revoke_relay_credential_parser.add_argument(
        "--relay-state-dir", type=Path, required=True
    )
    revoke_relay_credential_parser.add_argument("--credential-id", required=True)
    revoke_relay_credential_parser.add_argument("--authorize-once", action="store_true")
    revoke_relay_credential_parser.set_defaults(
        func=lambda args, config: _revoke_sync_relay_credential(args, config)
    )

    configure_sync_relay_parser = subparsers.add_parser(
        "configure-sync-relay",
        help="Grava um perfil de relay criptografado sem expor segredos em argumentos.",
    )
    configure_sync_relay_parser.add_argument("--origin", required=True)
    configure_sync_relay_parser.add_argument("--device-id", required=True)
    configure_sync_relay_parser.add_argument("--profile-path", type=Path)
    configure_sync_relay_parser.add_argument(
        "--replace",
        action="store_true",
        help="Substitui explicitamente um perfil local existente.",
    )
    configure_sync_relay_parser.set_defaults(
        func=lambda args, config: _configure_sync_relay(args, config)
    )

    show_sync_relay_parser = subparsers.add_parser(
        "show-sync-relay",
        help="Desbloqueia e mostra somente metadados sanitizados do relay.",
    )
    show_sync_relay_parser.add_argument("--profile-path", type=Path)
    show_sync_relay_parser.add_argument("--json", action="store_true")
    show_sync_relay_parser.set_defaults(
        func=lambda args, config: _show_sync_relay(args, config)
    )

    remove_sync_relay_parser = subparsers.add_parser(
        "remove-sync-relay",
        help="Remove o perfil local; revogacao remota continua obrigatoria.",
    )
    remove_sync_relay_parser.add_argument("--profile-path", type=Path)
    remove_sync_relay_parser.add_argument("--authorize-once", action="store_true")
    remove_sync_relay_parser.set_defaults(
        func=lambda args, config: _remove_sync_relay(args, config)
    )

    init_sync_device_parser = subparsers.add_parser(
        "init-sync-device",
        help="Cria uma identidade criptografada para este dispositivo.",
    )
    _add_sync_storage_args(init_sync_device_parser)
    init_sync_device_parser.set_defaults(
        func=lambda args, config: _init_sync_device(args, config)
    )

    show_sync_device_parser = subparsers.add_parser(
        "show-sync-device",
        help="Mostra somente o ID publico da identidade local desbloqueada.",
    )
    _add_sync_storage_args(show_sync_device_parser)
    show_sync_device_parser.add_argument("--json", action="store_true")
    show_sync_device_parser.set_defaults(
        func=lambda args, config: _show_sync_device(args, config)
    )

    pair_invite_parser = subparsers.add_parser(
        "sync-pair-invite",
        help="Cria um convite privado e temporario de pareamento.",
    )
    _add_sync_storage_args(pair_invite_parser)
    pair_invite_parser.add_argument("--output", type=Path, required=True)
    pair_invite_parser.add_argument("--ttl", type=int, default=600)
    pair_invite_parser.add_argument("--replace", action="store_true")
    pair_invite_parser.set_defaults(
        func=lambda args, config: _sync_pair_invite(args, config)
    )

    pair_accept_parser = subparsers.add_parser(
        "sync-pair-accept",
        help="Cria um aceite privado sem ainda conceder confianca.",
    )
    _add_sync_storage_args(pair_accept_parser)
    pair_accept_parser.add_argument("--invitation", type=Path, required=True)
    pair_accept_parser.add_argument("--output", type=Path, required=True)
    pair_accept_parser.add_argument("--replace", action="store_true")
    pair_accept_parser.set_defaults(
        func=lambda args, config: _sync_pair_accept(args, config)
    )

    for command, help_text, handler in (
        (
            "sync-pair-approve-receiver",
            "No convidante, aprova o dispositivo que aceitou o convite.",
            _sync_pair_approve_receiver,
        ),
        (
            "sync-pair-approve-inviter",
            "No recebedor, aprova o dispositivo que criou o convite.",
            _sync_pair_approve_inviter,
        ),
    ):
        approval_parser = subparsers.add_parser(command, help=help_text)
        _add_sync_storage_args(approval_parser)
        approval_parser.add_argument("--invitation", type=Path, required=True)
        approval_parser.add_argument("--acceptance", type=Path, required=True)
        approval_parser.add_argument("--name", required=True)
        approval_parser.set_defaults(
            func=lambda args, config, selected=handler: selected(args, config)
        )

    recover_pairing_parser = subparsers.add_parser(
        "recover-sync-pairing",
        help="Conclui idempotentemente um commit de pareamento interrompido.",
    )
    _add_sync_storage_args(recover_pairing_parser)
    recover_pairing_parser.set_defaults(
        func=lambda args, config: _recover_sync_pairing(args, config)
    )

    sync_devices_parser = subparsers.add_parser(
        "sync-devices",
        help="Lista dispositivos confiaveis sem mostrar chaves publicas.",
    )
    _add_sync_storage_args(sync_devices_parser)
    sync_devices_parser.add_argument("--json", action="store_true")
    sync_devices_parser.set_defaults(
        func=lambda args, config: _list_sync_devices(args, config)
    )

    revoke_sync_device_parser = subparsers.add_parser(
        "revoke-sync-device",
        help="Revoga localmente um dispositivo; nao revoga credencial do relay.",
    )
    _add_sync_storage_args(revoke_sync_device_parser)
    revoke_sync_device_parser.add_argument("--device-id", required=True)
    revoke_sync_device_parser.add_argument("--authorize-once", action="store_true")
    revoke_sync_device_parser.set_defaults(
        func=lambda args, config: _revoke_sync_device(args, config)
    )

    enqueue_sync_parser = subparsers.add_parser(
        "enqueue-sync-message",
        help="Criptografa uma mensagem exata para dispositivos confiaveis.",
    )
    enqueue_sync_parser.add_argument("--project", type=Path, required=True)
    enqueue_sync_parser.add_argument("--session", required=True)
    enqueue_sync_parser.add_argument("--ai")
    enqueue_sync_parser.add_argument("--message-id", required=True)
    enqueue_sync_parser.add_argument(
        "--recipient-device",
        action="append",
        required=True,
        dest="recipient_devices",
    )
    enqueue_sync_parser.add_argument("--authorize-once", action="store_true")
    _add_sync_storage_args(enqueue_sync_parser)
    enqueue_sync_parser.set_defaults(
        func=lambda args, config: _enqueue_sync_message(args, config)
    )

    sync_once_parser = subparsers.add_parser(
        "sync-once",
        help="Executa um ciclo limitado de push, pull e merge criptografado.",
    )
    _add_sync_storage_args(sync_once_parser)
    sync_once_parser.add_argument("--push-limit", type=int, default=100)
    sync_once_parser.add_argument("--pull-limit", type=int, default=100)
    sync_once_parser.add_argument("--merge-limit", type=int, default=100)
    sync_once_parser.add_argument("--authorize-once", action="store_true")
    sync_once_parser.set_defaults(
        func=lambda args, config: _sync_once(args, config)
    )

    status_parser = subparsers.add_parser("status", help="Mostra estado dos workers.")
    status_parser.set_defaults(func=lambda args, config: _show_status(config))

    schema_parser = subparsers.add_parser(
        "schema-status",
        help="Inspeciona versao, migracao e integridade do banco sem altera-lo.",
    )
    schema_parser.add_argument(
        "--json",
        action="store_true",
        help="Emite somente o resultado sanitizado em JSON.",
    )
    schema_parser.set_defaults(
        func=lambda args, config: _show_schema_status(args, config)
    )

    doctor_parser = subparsers.add_parser(
        "doctor",
        help="Verifica saude local sem imprimir segredos ou alterar estado.",
    )
    doctor_parser.add_argument(
        "--json",
        action="store_true",
        help="Emite somente o relatorio sanitizado em JSON.",
    )
    doctor_parser.add_argument(
        "--strict",
        action="store_true",
        help="Retorna codigo 1 quando houver avisos.",
    )
    doctor_parser.set_defaults(func=lambda args, config: _doctor(args, config))

    upgrade_parser = subparsers.add_parser(
        "upgrade",
        help="Atualiza por wheel local com backup e rollback automatico.",
    )
    upgrade_parser.add_argument("--package", type=Path, required=True)
    upgrade_parser.add_argument("--rollback-package", type=Path, required=True)
    upgrade_parser.add_argument("--authorize-once", action="store_true")
    upgrade_parser.add_argument("--json", action="store_true")
    upgrade_parser.set_defaults(func=lambda args, config: _upgrade(args, config))

    rollback_upgrade_parser = subparsers.add_parser(
        "rollback-upgrade",
        help="Restaura wheel e banco de um manifesto de upgrade concluido.",
    )
    rollback_upgrade_parser.add_argument("--manifest", type=Path, required=True)
    rollback_upgrade_parser.add_argument("--authorize-once", action="store_true")
    rollback_upgrade_parser.add_argument(
        "--restore-database",
        action="store_true",
        help="Confirma a restauracao destrutiva do snapshot anterior.",
    )
    rollback_upgrade_parser.add_argument("--json", action="store_true")
    rollback_upgrade_parser.set_defaults(
        func=lambda args, config: _rollback_upgrade(args, config)
    )

    return parser


def _init_db(config: AppConfig) -> int:
    PresenceStore(config.db_path)
    print(f"Banco pronto: {config.db_path} schema={SCHEMA_VERSION}")
    return 0


def _sync_relay_profile_path(args: argparse.Namespace) -> Path:
    explicit = getattr(args, "profile_path", None)
    if explicit is not None:
        return Path(explicit).expanduser()
    return user_config_dir() / "sync" / "relay-profile.json"


def _sync_device_preflight(args: argparse.Namespace, config: AppConfig) -> int:
    from .sync_device_preflight import collect_sync_device_preflight

    del config
    report = collect_sync_device_preflight(state_dir=args.state_dir)
    payload = report.sanitized()
    if args.json:
        print(json.dumps(payload, sort_keys=True))
    else:
        for key, value in payload.items():
            print(f"{key}={value}")
    return 0 if report.one_shot_sync_supported else 1


def _relay_server_preview(root: Path) -> dict[str, object]:
    from .sync_relay_server import RelayServerPaths

    paths = RelayServerPaths.for_root(root)
    return {
        **paths.sanitized(),
        "initialized": all(
            path.is_file()
            for path in (paths.envelopes, paths.credentials, paths.rate_limits)
        ),
        "listener_started": False,
        "tls_configured": False,
    }


def _init_sync_relay_server(args: argparse.Namespace, config: AppConfig) -> int:
    from .sync_relay_server import initialize_relay_server

    del config
    if args.dry_run:
        try:
            payload = _relay_server_preview(args.relay_state_dir)
        except RuntimeError as exc:
            raise SyncConfigurationError(str(exc)) from exc
        print(json.dumps(payload, sort_keys=True))
        return 0
    if not args.authorize_once:
        raise SyncConfigurationError("Relay initialization requires --authorize-once.")
    try:
        paths = initialize_relay_server(args.relay_state_dir)
    except RuntimeError as exc:
        raise SyncConfigurationError(str(exc)) from exc
    print(
        json.dumps(
            {
                **paths.sanitized(),
                "initialized": True,
                "listener_started": False,
                "tls_configured": False,
            },
            sort_keys=True,
        )
    )
    return 0


def _issue_sync_relay_credential(args: argparse.Namespace, config: AppConfig) -> int:
    from .sync_relay_admin import issue_relay_credential

    del config
    if args.dry_run:
        print(
            json.dumps(
                {
                    "device_id": args.device_id,
                    "output": str(args.output.expanduser().absolute()),
                    "persisted": False,
                    "authorization_required": True,
                },
                sort_keys=True,
            )
        )
        return 0
    if not args.authorize_once:
        raise SyncConfigurationError("Credential issuance requires --authorize-once.")
    try:
        issued = issue_relay_credential(
            root=args.relay_state_dir,
            device_id=args.device_id,
            label=args.label,
            output=args.output,
        )
    except RuntimeError as exc:
        raise SyncConfigurationError(str(exc)) from exc
    print(
        json.dumps(
            {
                "credential_id": issued.credential.credential_id,
                "device_id": issued.credential.device_id,
                "output": str(args.output.expanduser().absolute()),
                "persisted": True,
                "credential_in_output": False,
            },
            sort_keys=True,
        )
    )
    return 0


def _revoke_sync_relay_credential(args: argparse.Namespace, config: AppConfig) -> int:
    from .sync_relay_admin import revoke_relay_credential

    del config
    if args.dry_run:
        print(
            json.dumps(
                {
                    "credential_id": args.credential_id,
                    "revoked": False,
                    "authorization_required": True,
                },
                sort_keys=True,
            )
        )
        return 0
    if not args.authorize_once:
        raise SyncConfigurationError("Credential revocation requires --authorize-once.")
    try:
        credential_id = revoke_relay_credential(
            root=args.relay_state_dir,
            credential_id=args.credential_id,
        )
    except RuntimeError as exc:
        raise SyncConfigurationError(str(exc)) from exc
    print(json.dumps({"credential_id": credential_id, "revoked": True}, sort_keys=True))
    return 0


def _configure_sync_relay(args: argparse.Namespace, config: AppConfig) -> int:
    from .sync_relay_profile import EncryptedRelayProfileStore, SyncRelayProfile

    del config
    path = _sync_relay_profile_path(args)
    placeholder_token = "apm1_" + "A" * 43
    preview = SyncRelayProfile(
        origin=args.origin,
        device_id=args.device_id,
        token=placeholder_token,
    )
    if args.dry_run:
        payload = {
            **preview.sanitized(),
            "credential_present": False,
            "profile_path": str(path),
            "replace_existing": bool(args.replace),
            "persisted": False,
        }
        print(json.dumps(payload, sort_keys=True))
        return 0

    token = getpass.getpass("Relay bearer credential: ")
    passphrase = getpass.getpass("Relay profile passphrase: ")
    confirmation = getpass.getpass("Confirm relay profile passphrase: ")
    if passphrase != confirmation:
        raise SyncConfigurationError("Relay profile passphrase confirmation differs.")
    profile = SyncRelayProfile(
        origin=args.origin,
        device_id=args.device_id,
        token=token,
    )
    EncryptedRelayProfileStore(path).save(
        profile,
        passphrase,
        replace_existing=bool(args.replace),
    )
    payload = {
        **profile.sanitized(),
        "profile_path": str(path),
        "persisted": True,
    }
    print(json.dumps(payload, sort_keys=True))
    return 0


def _show_sync_relay(args: argparse.Namespace, config: AppConfig) -> int:
    from .sync_relay_profile import EncryptedRelayProfileStore

    del config
    path = _sync_relay_profile_path(args)
    passphrase = getpass.getpass("Relay profile passphrase: ")
    profile = EncryptedRelayProfileStore(path).load(passphrase)
    payload = {**profile.sanitized(), "profile_path": str(path)}
    if args.json:
        print(json.dumps(payload, sort_keys=True))
    else:
        print(f"relay_profile={path}")
        print(f"origin={profile.origin}")
        print(f"device_id={profile.device_id}")
        print("credential_present=true")
    return 0


def _remove_sync_relay(args: argparse.Namespace, config: AppConfig) -> int:
    from .sync_relay_profile import EncryptedRelayProfileStore

    del config
    path = _sync_relay_profile_path(args)
    if args.dry_run:
        print(
            json.dumps(
                {
                    "profile_path": str(path),
                    "removed": False,
                    "authorization_required": True,
                },
                sort_keys=True,
            )
        )
        return 0
    if not args.authorize_once:
        raise SyncConfigurationError(
            "Removing the relay profile requires --authorize-once."
        )
    EncryptedRelayProfileStore(path).remove()
    print(json.dumps({"profile_path": str(path), "removed": True}, sort_keys=True))
    return 0


def _sync_runtime_paths(args: argparse.Namespace) -> SyncRuntimePaths:
    from .sync_runtime import SyncRuntimePaths

    return SyncRuntimePaths.for_user(
        config_dir=getattr(args, "config_dir", None),
        state_dir=getattr(args, "state_dir", None),
    )


def _load_sync_identity(args: argparse.Namespace) -> DevicePrivateIdentity:
    from .sync_identity import EncryptedDeviceIdentityStore

    passphrase = getpass.getpass("Device identity passphrase: ")
    return EncryptedDeviceIdentityStore(_sync_runtime_paths(args).identity).load(
        passphrase
    )


def _init_sync_device(args: argparse.Namespace, config: AppConfig) -> int:
    from .sync_identity import EncryptedDeviceIdentityStore

    del config
    paths = _sync_runtime_paths(args)
    if args.dry_run:
        print(json.dumps({"identity_path": str(paths.identity), "created": False}))
        return 0
    passphrase = getpass.getpass("New device identity passphrase: ")
    confirmation = getpass.getpass("Confirm device identity passphrase: ")
    if passphrase != confirmation:
        raise SyncConfigurationError("Device identity passphrase confirmation differs.")
    identity = EncryptedDeviceIdentityStore(paths.identity).create(passphrase)
    print(
        json.dumps(
            {
                "device_id": identity.device_id,
                "identity_path": str(paths.identity),
                "created": True,
            },
            sort_keys=True,
        )
    )
    return 0


def _show_sync_device(args: argparse.Namespace, config: AppConfig) -> int:
    del config
    paths = _sync_runtime_paths(args)
    identity = _load_sync_identity(args)
    payload = {"device_id": identity.device_id, "identity_path": str(paths.identity)}
    if args.json:
        print(json.dumps(payload, sort_keys=True))
    else:
        print(f"device_id={identity.device_id}")
        print(f"identity_path={paths.identity}")
    return 0


def _sync_pair_invite(args: argparse.Namespace, config: AppConfig) -> int:
    from .sync_pairing import create_pairing_invitation
    from .sync_pairing_workflow import write_pairing_artifact

    del config
    if args.dry_run:
        print(json.dumps({"output": str(args.output), "created": False}))
        return 0
    identity = _load_sync_identity(args)
    invitation = create_pairing_invitation(identity, ttl_seconds=args.ttl)
    write_pairing_artifact(
        args.output,
        invitation.to_json(),
        replace_existing=bool(args.replace),
    )
    print(
        json.dumps(
            {
                "pairing_id": invitation.pairing_id,
                "inviter_device_id": invitation.inviter.device_id,
                "expires_at_ms": invitation.expires_at_ms,
                "output": str(args.output),
                "created": True,
            },
            sort_keys=True,
        )
    )
    return 0


def _sync_pair_accept(args: argparse.Namespace, config: AppConfig) -> int:
    from .sync_pairing import (
        PairingInvitation,
        create_pairing_acceptance,
        pairing_safety_code,
    )
    from .sync_pairing_workflow import read_pairing_artifact, write_pairing_artifact

    del config
    invitation = PairingInvitation.from_json(read_pairing_artifact(args.invitation))
    identity = _load_sync_identity(args)
    code = pairing_safety_code(invitation, identity.public_identity())
    if args.dry_run:
        print(json.dumps({"output": str(args.output), "created": False}))
        return 0
    acceptance = create_pairing_acceptance(
        invitation,
        identity,
        confirmed_safety_code=code,
    )
    write_pairing_artifact(
        args.output,
        acceptance.to_json(),
        replace_existing=bool(args.replace),
    )
    print(f"safety_code={code}")
    print(f"acceptance={args.output}")
    print("trusted=false")
    return 0


def _load_pairing_artifacts(
    args: argparse.Namespace,
) -> tuple[PairingInvitation, PairingAcceptance]:
    from .sync_pairing import PairingAcceptance, PairingInvitation
    from .sync_pairing_workflow import read_pairing_artifact

    invitation = PairingInvitation.from_json(read_pairing_artifact(args.invitation))
    acceptance = PairingAcceptance.from_json(read_pairing_artifact(args.acceptance))
    return invitation, acceptance


def _confirm_pairing_code(expected: str) -> str:
    print(f"safety_code={expected}")
    supplied = input("Type the matching code shown on the other device: ").strip()
    if not hmac.compare_digest(supplied, expected):
        raise SyncConfigurationError("Pairing safety code confirmation differs.")
    return supplied


def _sync_pair_approve_receiver(args: argparse.Namespace, config: AppConfig) -> int:
    from .sync_pairing import pairing_safety_code
    from .sync_pairing_workflow import build_pairing_coordinator

    del config
    invitation, acceptance = _load_pairing_artifacts(args)
    identity = _load_sync_identity(args)
    code = pairing_safety_code(invitation, acceptance.receiver)
    confirmed = _confirm_pairing_code(code)
    if args.dry_run:
        print("trusted=false")
        return 0
    peer = build_pairing_coordinator(_sync_runtime_paths(args)).approve_receiver(
        invitation,
        acceptance,
        local_inviter=identity,
        confirmed_safety_code=confirmed,
        display_name=args.name,
    )
    print(f"trusted_device_id={peer.identity.device_id}")
    return 0


def _sync_pair_approve_inviter(args: argparse.Namespace, config: AppConfig) -> int:
    from .sync_pairing import pairing_safety_code
    from .sync_pairing_workflow import build_pairing_coordinator

    del config
    invitation, acceptance = _load_pairing_artifacts(args)
    identity = _load_sync_identity(args)
    code = pairing_safety_code(invitation, acceptance.receiver)
    confirmed = _confirm_pairing_code(code)
    if args.dry_run:
        print("trusted=false")
        return 0
    peer = build_pairing_coordinator(_sync_runtime_paths(args)).approve_inviter(
        invitation,
        acceptance,
        local_receiver=identity,
        confirmed_safety_code=confirmed,
        display_name=args.name,
    )
    print(f"trusted_device_id={peer.identity.device_id}")
    return 0


def _recover_sync_pairing(args: argparse.Namespace, config: AppConfig) -> int:
    from .sync_pairing_workflow import build_pairing_coordinator

    del config
    if args.dry_run:
        print("recovered=false")
        return 0
    peer = build_pairing_coordinator(_sync_runtime_paths(args)).recover_pending()
    payload = {
        "recovered": peer is not None,
        "device_id": None if peer is None else peer.identity.device_id,
    }
    print(json.dumps(payload, sort_keys=True))
    return 0


def _list_sync_devices(args: argparse.Namespace, config: AppConfig) -> int:
    from .sync_identity import TrustedPeerStore

    del config
    peers = TrustedPeerStore(_sync_runtime_paths(args).peers).list_peers()
    payload = [
        {
            "device_id": peer.identity.device_id,
            "display_name": peer.display_name,
            "approved_at_ms": peer.approved_at_ms,
            "revoked_at_ms": peer.revoked_at_ms,
            "active": peer.active,
        }
        for peer in peers
    ]
    if args.json:
        print(json.dumps(payload, sort_keys=True))
    else:
        for peer in payload:
            state = "active" if peer["active"] else "revoked"
            print(f"{peer['device_id']}\t{state}\t{peer['display_name']}")
    return 0


def _revoke_sync_device(args: argparse.Namespace, config: AppConfig) -> int:
    from .sync_identity import TrustedPeerStore

    del config
    if args.dry_run:
        print(json.dumps({"device_id": args.device_id, "revoked": False}))
        return 0
    if not args.authorize_once:
        raise SyncConfigurationError(
            "Revoking a synchronized device requires --authorize-once."
        )
    peer = TrustedPeerStore(_sync_runtime_paths(args).peers).revoke(args.device_id)
    print(json.dumps({"device_id": peer.identity.device_id, "revoked": True}))
    return 0


def _enqueue_sync_message(args: argparse.Namespace, config: AppConfig) -> int:
    from .sync_identity import TrustedPeerStore
    from .sync_journal import SyncJournal
    from .sync_operations import MAX_SYNC_RECIPIENTS, enqueue_chat_message

    worker_id, agent_name, session_id = _current_chat_identity(args, config)
    if not session_id:
        raise SyncConfigurationError("An exact Codex session is required.")
    if not 1 <= len(args.recipient_devices) <= MAX_SYNC_RECIPIENTS:
        raise SyncConfigurationError(
            f"Synchronization requires 1..{MAX_SYNC_RECIPIENTS} recipients."
        )
    if args.dry_run:
        print(
            json.dumps(
                {
                    "worker_id": worker_id,
                    "agent_name": agent_name,
                    "session_id": session_id,
                    "message_id": args.message_id,
                    "recipient_count": len(args.recipient_devices),
                    "queued": False,
                    "authorization_required": True,
                },
                sort_keys=True,
            )
        )
        return 0
    if not args.authorize_once:
        raise SyncConfigurationError(
            "Queueing a synchronized message requires --authorize-once."
        )
    paths = _sync_runtime_paths(args)
    try:
        identity = _load_sync_identity(args)
        result = enqueue_chat_message(
            PresenceStore(config.db_path),
            SyncJournal(paths.journal),
            identity=identity,
            peers=TrustedPeerStore(paths.peers),
            worker_id=worker_id,
            agent_name=agent_name,
            session_id=session_id,
            message_id=args.message_id,
            recipient_device_ids=args.recipient_devices,
        )
    except SyncConfigurationError:
        raise
    except RuntimeError as exc:
        raise SyncConfigurationError(str(exc)) from exc
    print(
        json.dumps(
            {
                "record_id": result.record_id,
                "recipient_count": result.recipient_count,
                "pending_count": result.pending_count,
                "uploaded_count": result.uploaded_count,
                "queued": True,
            },
            sort_keys=True,
        )
    )
    return 0


def _sync_once(args: argparse.Namespace, config: AppConfig) -> int:
    from .sync_runtime import SyncRuntimeFactory

    limits = (args.push_limit, args.pull_limit, args.merge_limit)
    if any(isinstance(value, bool) or not 1 <= value <= 1_000 for value in limits):
        raise SyncConfigurationError("Synchronization limits must be between 1 and 1000.")
    paths = _sync_runtime_paths(args)
    if args.dry_run:
        print(
            json.dumps(
                {
                    "identity_present": paths.identity.is_file(),
                    "peers_present": paths.peers.is_file(),
                    "relay_profile_present": paths.relay_profile.is_file(),
                    "journal_present": paths.journal.is_file(),
                    "push_limit": args.push_limit,
                    "pull_limit": args.pull_limit,
                    "merge_limit": args.merge_limit,
                    "network_accessed": False,
                    "authorization_required": True,
                },
                sort_keys=True,
            )
        )
        return 0
    if not args.authorize_once:
        raise SyncConfigurationError(
            "A synchronization cycle requires --authorize-once."
        )
    identity_passphrase = getpass.getpass("Device identity passphrase: ")
    relay_passphrase = getpass.getpass("Relay profile passphrase: ")
    try:
        service = SyncRuntimeFactory(paths).build(
            chat_store=PresenceStore(config.db_path),
            identity_passphrase=identity_passphrase,
            relay_profile_passphrase=relay_passphrase,
        )
        result = service.run_once(
            push_limit=args.push_limit,
            pull_limit=args.pull_limit,
            merge_limit=args.merge_limit,
        )
    except RuntimeError as exc:
        raise SyncConfigurationError(str(exc)) from exc
    print(
        json.dumps(
            {
                "uploaded_count": len(result.push.uploaded),
                "imported_count": len(result.pull.imported),
                "acknowledged_count": result.pull.acknowledged_count,
                "merged_count": len(result.merged),
                "new_projection_count": sum(item.imported for item in result.merged),
                "more_available": result.pull.next_cursor is not None,
            },
            sort_keys=True,
        )
    )
    return 0


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        config = load_config(args.env_file)
        if args.db:
            config = replace(config, db_path=Path(args.db).expanduser())
        _enforce_runtime_policy(args, config)
        raise_code = args.func(args, config)
    except (
        CodexAppServerError,
        AgentChatError,
        ControlError,
        DiscordBackfillError,
        SyncConfigurationError,
        UnsupportedPlatformError,
        ValueError,
        KeyboardInterrupt,
    ) as exc:
        print(str(exc), file=sys.stderr)
        raise_code = 1
    raise SystemExit(raise_code)
