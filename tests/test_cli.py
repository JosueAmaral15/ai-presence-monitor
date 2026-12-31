from __future__ import annotations

import argparse
import os
import sqlite3
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from ai_presence_monitor import __version__
from ai_presence_monitor.alarm import AlarmControlError
from ai_presence_monitor.background_service import BackgroundServiceResult
from ai_presence_monitor.cli import (
    REPLY_OBSERVER_TEMPORARY_FAILURE,
    _ask_user,
    _command_allowed_while_runtime_disabled,
    _continue_task,
    _control,
    _disable_current_automation,
    _disable_current_prompt_rules,
    _dispatch_answer,
    _dispatch_audit,
    _identity,
    _install_background_service,
    _install_codex_hook,
    _install_reply_observer_service,
    _install_systemd_service,
    _observe_prompt_rules,
    _observe_replies_once,
    _record_event,
    _run_codex_hook,
    _run_monitor,
    _run_reply_observer,
    _send_input,
    _show_protocols,
    _show_questions,
    _show_status,
    _stop_alarm,
    _timestamp,
    _uninstall_background_service,
    _uninstall_codex_hook,
    _uninstall_reply_observer_service,
    _uninstall_systemd_service,
    build_parser,
    main,
)
from ai_presence_monitor.config import AppConfig
from ai_presence_monitor.control import (
    ControlError,
    ControlSettings,
    ControlStore,
    PromptRule,
    QuotaRecoveryRule,
)
from ai_presence_monitor.notify import NotificationError
from ai_presence_monitor.store import PresenceStore


def make_config(root: Path) -> AppConfig:
    return AppConfig(
        env_path=root / ".env",
        db_path=root / "presence.db",
        default_protocol="protocol2",
        computer_name="test-computer",
        monitor_interval_seconds=30,
        work_window_enabled=False,
        work_window_start="13:00",
        work_window_end="18:00",
        work_window_timezone="UTC",
        outside_work_window_behavior="suppress_alerts",
        alert_repeat_enabled=False,
        alert_repeat_seconds=300,
        alert_repeat_levels=("yellow", "orange", "red"),
        discord_point_webhook_url=None,
        discord_alert_webhook_url=None,
        discord_red_webhook_url=None,
        telegram_bot_token=None,
        telegram_chat_id=None,
        red_notification_mode="none",
        red_alert_command=None,
        phone_webhook_url=None,
        codex_worker_id=None,
        codex_ai_name="codex",
        codex_protocol="protocol2",
        codex_task=None,
        codex_worker_scope="project",
        codex_auto_start=False,
        codex_hook_fail_closed=False,
    )


def event_args(root: Path, **overrides: object) -> argparse.Namespace:
    values: dict[str, object] = {
        "worker": None,
        "computer": None,
        "ai": "codex",
        "protocol": "protocol2",
        "scope": "project",
        "project": root,
        "session": None,
        "task": "task",
        "message": "message",
        "notify": False,
        "dry_run": True,
    }
    values.update(overrides)
    return argparse.Namespace(**values)


class CliBehaviorTests(unittest.TestCase):
    def test_parser_builds_every_command_and_parses_identity_options(self) -> None:
        parser = build_parser()
        args = parser.parse_args(
            [
                "--dry-run",
                "start",
                "--scope",
                "project-session",
                "--project",
                "/tmp/project",
                "--session",
                "session-1",
            ]
        )

        self.assertEqual(args.command, "start")
        self.assertTrue(args.dry_run)
        self.assertEqual(args.scope, "project-session")

        ask_args = parser.parse_args(
            [
                "--dry-run",
                "ask-user",
                "--question",
                "Which option?",
                "--answer-transport",
                "native",
                "--thread",
                "session-1",
                "--answer-destination",
                "local",
            ]
        )
        self.assertEqual(ask_args.answer_transport, "native")
        self.assertEqual(ask_args.thread, "session-1")
        self.assertEqual(ask_args.answer_destination, "local")

        continue_args = parser.parse_args(
            [
                "--dry-run",
                "continue",
                "--message",
                "continue",
                "--delay",
                "60",
                "--window-title",
                "Codex",
                "--allow-title-change",
                "--no-sync-activity",
                "--detach",
            ]
        )
        self.assertEqual(continue_args.command, "continue")
        self.assertTrue(continue_args.allow_title_change)
        self.assertFalse(continue_args.sync_activity)
        self.assertIsNone(continue_args.destination)
        self.assertTrue(continue_args.detach)

        control_args = parser.parse_args(
            ["control", "enable", "task-automation", "--json"]
        )
        self.assertEqual(control_args.action, "enable")
        self.assertEqual(control_args.control_name, "task-automation")

        disable_current_args = parser.parse_args(
            ["--dry-run", "disable-current-automation", "-m", "Stopping"]
        )
        self.assertEqual(
            disable_current_args.command,
            "disable-current-automation",
        )

        disable_rules_args = parser.parse_args(
            ["--dry-run", "disable-current-prompt-rules", "-m", "Stopping"]
        )
        self.assertEqual(
            disable_rules_args.command,
            "disable-current-prompt-rules",
        )
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            parser.parse_args(
                ["disable-current-prompt-rules", "--profile", "other-worker"]
            )

        input_args = parser.parse_args(
            [
                "--dry-run",
                "send-input",
                "--message",
                "continue",
                "--thread",
                "thread-1",
                "--no-detach",
            ]
        )
        self.assertEqual(input_args.destination, "local")
        self.assertFalse(input_args.detach)

        stop_alarm_args = parser.parse_args(
            ["--dry-run", "stop-alarm", "--timeout", "1", "--no-force"]
        )
        self.assertEqual(stop_alarm_args.command, "stop-alarm")
        self.assertEqual(stop_alarm_args.timeout, 1)
        self.assertTrue(stop_alarm_args.no_force)

        background_args = parser.parse_args(
            ["--dry-run", "install-background-service", "--component", "reply-observer"]
        )
        self.assertEqual(background_args.component, "reply-observer")
        self.assertTrue(background_args.dry_run)

        observer_args = parser.parse_args(
            [
                "observe-prompt-rules",
                "--interval",
                "300",
                "--local-interval",
                "30",
            ]
        )
        self.assertEqual(observer_args.interval, 300)
        self.assertEqual(observer_args.local_interval, 30)

        schema_args = parser.parse_args(["schema-status", "--json"])
        self.assertTrue(schema_args.json)

        audit_args = parser.parse_args(
            [
                "dispatch-audit",
                "--profile",
                "worker-1",
                "--confirmation",
                "confirmed",
                "--limit",
                "5",
                "--json",
            ]
        )
        self.assertEqual(audit_args.profile, "worker-1")
        self.assertEqual(audit_args.limit, 5)
        self.assertTrue(audit_args.json)

        doctor_args = parser.parse_args(["doctor", "--json", "--strict"])
        self.assertTrue(doctor_args.json)
        self.assertTrue(doctor_args.strict)

        upgrade_args = parser.parse_args(
            [
                "--dry-run",
                "upgrade",
                "--package",
                "/tmp/new.whl",
                "--rollback-package",
                "/tmp/old.whl",
            ]
        )
        self.assertEqual(upgrade_args.command, "upgrade")
        self.assertTrue(upgrade_args.dry_run)

        rollback_args = parser.parse_args(
            [
                "rollback-upgrade",
                "--manifest",
                "/tmp/manifest.json",
                "--authorize-once",
                "--restore-database",
            ]
        )
        self.assertEqual(rollback_args.command, "rollback-upgrade")
        self.assertTrue(rollback_args.authorize_once)
        self.assertTrue(rollback_args.restore_database)

    def test_global_version_does_not_require_configuration(self) -> None:
        with redirect_stdout(StringIO()) as output, self.assertRaises(
            SystemExit
        ) as exit_context:
            build_parser().parse_args(["--version"])

        self.assertEqual(exit_context.exception.code, 0)
        self.assertEqual(output.getvalue().strip(), f"ai-presence {__version__}")

    def test_identity_respects_explicit_worker_and_rejects_protocol(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(Path(tmp))
            args = event_args(
                Path(tmp),
                worker="exact-worker",
                computer="computer",
                ai="agent",
            )
            worker_id, computer, ai_name, protocol = _identity(args, config)

            self.assertEqual(worker_id, "exact-worker")
            self.assertEqual((computer, ai_name, protocol), ("computer", "agent", "protocol2"))

            args.protocol = "invalid"
            with self.assertRaises(ValueError):
                _identity(args, config)

    def test_record_event_covers_public_touch_and_notification_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config(root)
            args = event_args(root)

            with redirect_stdout(StringIO()):
                self.assertEqual(_record_event(args, config, "start"), 0)
            worker = PresenceStore(config.db_path).list_workers()[0]
            self.assertEqual(worker.status, "active")

            with patch(
                "ai_presence_monitor.cli.Notifier.send_point",
                side_effect=NotificationError("offline"),
            ), redirect_stderr(StringIO()) as stderr:
                self.assertEqual(_record_event(args, config, "heartbeat"), 2)
            self.assertIn("offline", stderr.getvalue())

            with patch("ai_presence_monitor.cli.Notifier.send_point") as send_point:
                with redirect_stdout(StringIO()):
                    self.assertEqual(_record_event(args, config, "touch"), 0)
                send_point.assert_not_called()

            args.notify = True
            with patch("ai_presence_monitor.cli.Notifier.send_point") as send_point:
                with redirect_stdout(StringIO()):
                    self.assertEqual(_record_event(args, config, "touch"), 0)
                send_point.assert_called_once()

    def test_finish_pauses_availability_recovery_for_current_worker(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = replace(make_config(root), control_path=root / "control.json")
            args = event_args(root)
            worker_id, _, _, _ = _identity(args, config)
            recovery = QuotaRecoveryRule(
                window="availability",
                enabled=True,
                thread_id="session-1",
                text="resume",
                last_state="waiting_for_availability",
                exhausted_observed_at=900.0,
            )
            controls = ControlStore.from_config(config)
            controls.save(
                ControlSettings(
                    task_automation_enabled=True,
                    native_input_enabled=True,
                    quota_recovery_rules=(recovery,),
                ),
                worker_id,
            )

            with patch("ai_presence_monitor.cli.Notifier.send_point"), redirect_stdout(
                StringIO()
            ):
                self.assertEqual(_record_event(args, config, "start"), 0)
                args.message = "Completed accepted task"
                args.dry_run = False
                self.assertEqual(_record_event(args, config, "finish"), 2)

            saved = controls.load(worker_id).quota_recovery_rules[0]
            worker = PresenceStore(config.db_path).get_worker(worker_id)
            self.assertIsNotNone(worker)
            assert worker is not None
            self.assertEqual(worker.status, "idle")
            self.assertIsNone(worker.current_task)
            self.assertTrue(saved.enabled)
            self.assertEqual(saved.last_state, "paused_idle")
            self.assertIsNone(saved.exhausted_observed_at)

    def test_monitor_once_and_continuous_interrupt(self) -> None:
        args = argparse.Namespace(once=True, interval=None, dry_run=True)
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(Path(tmp))
            with patch("ai_presence_monitor.cli._check_once", return_value=0) as check:
                self.assertEqual(_run_monitor(args, config), 0)
                check.assert_called_once()

            args.once = False
            args.interval = 2
            with patch("ai_presence_monitor.cli._check_once"), patch(
                "ai_presence_monitor.cli.time.sleep",
                side_effect=KeyboardInterrupt,
            ):
                with self.assertRaises(KeyboardInterrupt):
                    _run_monitor(args, config)

    def test_status_protocols_and_timestamp_outputs(self) -> None:
        self.assertEqual(_timestamp(None), "sem registro")
        self.assertNotEqual(_timestamp(0), "sem registro")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config(root)
            with redirect_stdout(StringIO()) as output:
                self.assertEqual(_show_status(config), 0)
            self.assertIn("Nenhum worker", output.getvalue())

            PresenceStore(config.db_path).record_event(
                worker_id="worker",
                computer="computer",
                ia_name="codex",
                protocol="protocol2",
                event_type="start",
                task="task",
            )
            with redirect_stdout(StringIO()) as output:
                self.assertEqual(_show_status(config), 0)
            self.assertIn("worker | active", output.getvalue())

        with redirect_stdout(StringIO()) as output:
            self.assertEqual(_show_protocols(), 0)
        self.assertIn("protocol1", output.getvalue())
        self.assertIn("protocol2", output.getvalue())

    def test_codex_and_service_install_helpers_are_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config(root)
            hooks_target = root / "hooks.json"
            hook_args = argparse.Namespace(
                target=hooks_target,
                hook_script=None,
                python=None,
                timeout=5,
                dry_run=False,
                no_backup=False,
            )
            with redirect_stdout(StringIO()):
                self.assertEqual(_install_codex_hook(hook_args, config), 0)
                self.assertEqual(_install_codex_hook(hook_args, config), 0)
                self.assertEqual(_uninstall_codex_hook(hook_args, config), 0)

            service_target = root / "monitor.service"
            service_args = argparse.Namespace(
                target=service_target,
                python="/usr/bin/python3",
                dry_run=False,
                no_backup=False,
            )
            with redirect_stdout(StringIO()) as output:
                self.assertEqual(_install_systemd_service(service_args, config), 0)
            self.assertIn("daemon-reload", output.getvalue())
            with redirect_stdout(StringIO()):
                self.assertEqual(_uninstall_systemd_service(service_args, config), 0)

            reply_target = root / "reply.service"
            service_args.target = reply_target
            with redirect_stdout(StringIO()):
                self.assertEqual(
                    _install_reply_observer_service(service_args, config),
                    0,
                )
                self.assertEqual(
                    _uninstall_reply_observer_service(service_args, config),
                    0,
                )

    def test_portable_background_service_helpers_use_platform_factory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config(root)
            result = BackgroundServiceResult(
                action="install",
                component="monitor",
                target_path=root / "service.xml",
                changed=True,
                backup_path=None,
                rendered_definition="definition\n",
                follow_up_commands=(),
            )
            manager = SimpleNamespace(
                install=Mock(return_value=result),
                uninstall=Mock(
                    return_value=replace(result, action="uninstall")
                ),
            )
            factory = SimpleNamespace(
                create_background_service_manager=lambda: manager,
            )
            args = argparse.Namespace(
                component="monitor",
                target=None,
                python=None,
                dry_run=True,
                no_backup=False,
            )
            with patch(
                "ai_presence_monitor.cli.get_platform_factory",
                return_value=factory,
            ), redirect_stdout(StringIO()):
                self.assertEqual(_install_background_service(args, config), 0)
                self.assertEqual(_uninstall_background_service(args, config), 0)

            manager.install.assert_called_once()
            manager.uninstall.assert_called_once()

    def test_remote_question_cli_helpers_are_safe_in_dry_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config(root)
            args = event_args(
                root,
                question="Qual opcao?",
                timeout=None,
                window_id=None,
                window_title=None,
            )

            with redirect_stdout(StringIO()) as output:
                self.assertEqual(_ask_user(args, config), 0)
            self.assertIn("[dry-run:pergunta]", output.getvalue())
            self.assertFalse(config.db_path.exists())

            args.timeout = 0
            with self.assertRaisesRegex(ValueError, "maior que zero"):
                _ask_user(args, config)

            observer_args = argparse.Namespace(once=True, interval=None, dry_run=True)
            with redirect_stdout(StringIO()) as output:
                self.assertEqual(_run_reply_observer(observer_args, config), 0)
            self.assertIn("nao foram acessados", output.getvalue())

            dispatch_args = argparse.Namespace(
                question_id="question-id",
                dry_run=True,
            )
            with redirect_stdout(StringIO()) as output:
                self.assertEqual(_dispatch_answer(dispatch_args, config), 0)
            self.assertIn("transporte e banco", output.getvalue())

            list_args = argparse.Namespace(status=None, limit=50)
            with redirect_stdout(StringIO()) as output:
                self.assertEqual(_show_questions(list_args, config), 0)
            self.assertIn("Nenhuma pergunta", output.getvalue())

            with redirect_stdout(StringIO()):
                self.assertEqual(_observe_replies_once(config, dry_run=True), 0)

    def test_reply_observer_classifies_initial_database_lock_as_temporary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(Path(tmp))

            with patch(
                "ai_presence_monitor.cli.PresenceStore",
                side_effect=sqlite3.OperationalError("database is locked"),
            ), redirect_stderr(StringIO()) as error:
                result = _observe_replies_once(config)

            self.assertEqual(result, REPLY_OBSERVER_TEMPORARY_FAILURE)
            self.assertIn("SQLite ocupado", error.getvalue())

    def test_reply_observer_backs_off_caps_and_resets_after_success(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            config = replace(
                make_config(Path(tmp)),
                question_poll_interval_seconds=5,
                question_retry_max_seconds=6,
            )
            args = argparse.Namespace(once=False, interval=None, dry_run=False)
            results = [
                REPLY_OBSERVER_TEMPORARY_FAILURE,
                REPLY_OBSERVER_TEMPORARY_FAILURE,
                0,
                REPLY_OBSERVER_TEMPORARY_FAILURE,
                2,
            ]

            with patch(
                "ai_presence_monitor.cli._observe_replies_once",
                side_effect=results,
            ), patch("ai_presence_monitor.cli.time.sleep") as sleep, redirect_stderr(
                StringIO()
            ):
                result = _run_reply_observer(args, config)

            self.assertEqual(result, 2)
            self.assertEqual(
                [call.args[0] for call in sleep.call_args_list],
                [5, 6, 5, 5],
            )

    def test_reply_observer_once_returns_temporary_failure_without_retry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(Path(tmp))
            args = argparse.Namespace(once=True, interval=None, dry_run=False)

            with patch(
                "ai_presence_monitor.cli._observe_replies_once",
                return_value=REPLY_OBSERVER_TEMPORARY_FAILURE,
            ), patch("ai_presence_monitor.cli.time.sleep") as sleep:
                result = _run_reply_observer(args, config)

            self.assertEqual(result, REPLY_OBSERVER_TEMPORARY_FAILURE)
            sleep.assert_not_called()

    def test_continue_cli_dry_run_does_not_use_gui_or_database(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = replace(
                make_config(root),
                continue_transport="gui",
                gui_fallback_enabled=True,
            )
            args = event_args(
                root,
                message=None,
                delay=None,
                window_id=None,
                window_title="Codex",
                allow_title_change=False,
                sync_activity=None,
            )

            with redirect_stdout(StringIO()) as output:
                self.assertEqual(_continue_task(args, config), 0)

            self.assertIn("[dry-run:continue]", output.getvalue())
            self.assertIn("atraso=60s", output.getvalue())
            self.assertFalse(config.db_path.exists())

    def test_continue_cli_fails_closed_when_automation_is_disabled(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = replace(
                make_config(root),
                control_path=root / "control.json",
                continue_transport="native",
                codex_thread_id="thread",
            )
            args = event_args(
                root,
                dry_run=False,
                message=None,
                delay=0,
                window_id=None,
                window_title=None,
                allow_title_change=False,
                sync_activity=None,
                transport=None,
                thread=None,
                remote=None,
                remote_auth_token_env=None,
                destination=None,
                authorize_once=False,
            )

            with redirect_stderr(StringIO()) as error:
                self.assertEqual(_continue_task(args, config), 2)

            self.assertIn("automacao de tarefas desativada", error.getvalue())

    def test_dispatch_audit_cli_is_read_only_and_sanitized(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config(root)
            store = PresenceStore(config.db_path)
            raw_session = "11111111-2222-3333-4444-555555555555"
            audit = store.claim_automation_dispatch(
                worker_id="worker-1",
                rule_id="rule-1",
                source="prompt_rule",
                trigger="after_delay",
                provider="codex",
                session_id=raw_session,
                attempted_at=100.0,
            )
            store.complete_automation_dispatch(
                audit.audit_id,
                transport_state="dispatch_started",
                updated_at=101.0,
            )
            args = argparse.Namespace(
                profile="worker-1",
                confirmation=None,
                limit=20,
                json=True,
            )

            with redirect_stdout(StringIO()) as output:
                self.assertEqual(_dispatch_audit(args, config), 0)

            payload = output.getvalue()
            self.assertIn('"source": "prompt_rule"', payload)
            self.assertIn('"confirmation_state": "pending"', payload)
            self.assertNotIn(raw_session, payload)

    def test_control_and_send_input_dry_run_share_runtime_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = replace(make_config(root), control_path=root / "control.json")
            enable_args = argparse.Namespace(
                action="enable",
                control_name="task-automation",
                clear_thread=False,
                clear_remote=False,
                thread=None,
                remote=None,
                remote_auth_token_env=None,
                json=False,
            )
            with redirect_stdout(StringIO()):
                self.assertEqual(_control(enable_args, config), 0)
            saved = ControlStore.from_config(config).load()
            self.assertTrue(saved.task_automation_enabled)

            ControlStore.from_config(config).save(
                ControlSettings(
                    task_automation_enabled=True,
                    native_input_enabled=True,
                    codex_thread_id="thread-1",
                )
            )
            input_args = argparse.Namespace(
                destination="local",
                thread=None,
                message="answer",
                dry_run=True,
            )
            with redirect_stdout(StringIO()) as output:
                self.assertEqual(_send_input(input_args, config), 0)
            self.assertIn("sessao=thread-1", output.getvalue())

            dry_control = argparse.Namespace(
                action="disable",
                message="Pause all automation",
                control_name="task-automation",
                clear_thread=False,
                clear_remote=False,
                thread=None,
                remote=None,
                remote_auth_token_env=None,
                json=False,
                dry_run=True,
            )
            with redirect_stdout(StringIO()) as output:
                self.assertEqual(_control(dry_control, config), 0)
            self.assertIn("alteracao nao persistida", output.getvalue())
            self.assertTrue(
                ControlStore.from_config(config).load().task_automation_enabled
            )

            input_args.message = " "
            with redirect_stderr(StringIO()) as error:
                self.assertEqual(_send_input(input_args, config), 2)
            self.assertIn("nao pode ficar vazia", error.getvalue())

    def test_control_show_does_not_print_scheduled_prompt_text(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = replace(make_config(root), control_path=root / "control.json")
            ControlStore.from_config(config).save(
                ControlSettings(
                    native_input_enabled=True,
                    scheduled_prompt_enabled=True,
                    scheduled_prompt_text="private scheduled prompt",
                    scheduled_prompt_thread_id="thread-1",
                    scheduled_prompt_due_at=20_000.0,
                    scheduled_prompt_id="schedule-1",
                    scheduled_prompt_last_state="armed",
                    prompt_rules=(
                        PromptRule(
                            rule_id="private-rule",
                            text="private rule prompt",
                        ),
                    ),
                    quota_recovery_rules=(
                        QuotaRecoveryRule(
                            window="availability",
                            enabled=True,
                            thread_id="private-token-session",
                            text="private token recovery prompt",
                            last_state="waiting_for_availability",
                        ),
                    ),
                )
            )
            args = argparse.Namespace(
                action="show",
                control_name=None,
                clear_thread=False,
                clear_remote=False,
                thread=None,
                remote=None,
                remote_auth_token_env=None,
                json=True,
                dry_run=False,
            )

            with redirect_stdout(StringIO()) as output:
                self.assertEqual(_control(args, config), 0)

            payload = output.getvalue()
            self.assertNotIn("private scheduled prompt", payload)
            self.assertNotIn("private rule prompt", payload)
            self.assertNotIn("private token recovery prompt", payload)
            self.assertNotIn("private-token-session", payload)
            self.assertIn('"scheduled_prompt_text_configured": true', payload)
            self.assertIn('"prompt_rule_count": 1', payload)
            self.assertIn('"quota_recovery_rule_count": 1', payload)
            self.assertIn('"enabled_quota_recovery_rule_count": 1', payload)
            self.assertIn('"availability_recovery_rule_count": 1', payload)
            self.assertIn(
                '"enabled_availability_recovery_rule_count": 1',
                payload,
            )
            self.assertIn('"provider": "codex"', payload)
            self.assertIn('"scope": "availability"', payload)
            self.assertIn('"state": "waiting_for_availability"', payload)

    def test_prompt_rule_observer_separates_local_and_token_polling(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = replace(
                make_config(root),
                control_path=root / "control.json",
                monitor_interval_seconds=30,
                codex_limit_poll_interval_seconds=300,
            )
            args = argparse.Namespace(
                interval=None,
                local_interval=None,
                evidence_ttl=None,
                request_timeout=10.0,
                codex_executable="codex",
                once=False,
            )
            empty_result = SimpleNamespace(
                prompt_rules=SimpleNamespace(
                    targets=(),
                    observation_state=None,
                    rule_results=(),
                ),
                quota_recovery=SimpleNamespace(targets=(), rule_results=()),
            )

            with (
                patch(
                    "ai_presence_monitor.cli.observe_automations_once",
                    return_value=empty_result,
                ) as observe,
                patch(
                    "ai_presence_monitor.cli.time.time",
                    side_effect=[1_000.0, 1_000.0, 1_030.0, 1_030.0],
                ),
                patch(
                    "ai_presence_monitor.cli.time.sleep",
                    side_effect=[None, KeyboardInterrupt],
                ),
                self.assertRaises(KeyboardInterrupt),
            ):
                _observe_prompt_rules(args, config)

            self.assertEqual(observe.call_count, 2)
            self.assertTrue(observe.call_args_list[0].kwargs["observe_usage"])
            self.assertFalse(observe.call_args_list[1].kwargs["observe_usage"])

    def test_profile_mutation_is_rejected_but_profile_remains_readable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = replace(make_config(root), control_path=root / "control.json")
            enable_args = argparse.Namespace(
                action="enable",
                control_name="task-automation",
                profile="worker-clarify",
                clear_thread=False,
                clear_remote=False,
                thread=None,
                remote=None,
                remote_auth_token_env=None,
                json=False,
                dry_run=False,
            )

            with self.assertRaisesRegex(ControlError, "somente leitura"):
                _control(enable_args, config)

            store = ControlStore.from_config(config)
            self.assertFalse(store.load().task_automation_enabled)
            store.save(
                replace(
                    store.load("worker-clarify"),
                    task_automation_enabled=True,
                    codex_thread_id="clarify-session",
                ),
                "worker-clarify",
            )
            input_args = argparse.Namespace(
                profile="worker-clarify",
                destination="local",
                thread=None,
                message="continue",
                dry_run=True,
            )
            with redirect_stdout(StringIO()) as output:
                self.assertEqual(_send_input(input_args, config), 0)
            self.assertIn("sessao=clarify-session", output.getvalue())

    def test_disable_current_automation_only_changes_derived_project_profile(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "current-project"
            project.mkdir()
            config = replace(make_config(root), control_path=root / "control.json")
            store = ControlStore.from_config(config)
            current_worker = _identity(
                event_args(project, ai=None, project=project),
                config,
            )[0]
            other_worker = "other-worker"
            store.save(
                replace(ControlSettings(), task_automation_enabled=True),
                current_worker,
            )
            store.save(
                replace(ControlSettings(), task_automation_enabled=True),
                other_worker,
            )
            args = argparse.Namespace(dry_run=False, message="Pause this project")

            with patch("pathlib.Path.cwd", return_value=project), redirect_stdout(
                StringIO()
            ):
                self.assertEqual(_disable_current_automation(args, config), 2)

            self.assertFalse(store.load(current_worker).task_automation_enabled)
            self.assertTrue(store.load(other_worker).task_automation_enabled)

    def test_disable_current_prompt_rules_only_changes_derived_project_profile(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "current-project"
            project.mkdir()
            config = replace(make_config(root), control_path=root / "control.json")
            store = ControlStore.from_config(config)
            current_worker = _identity(
                event_args(project, ai=None, project=project),
                config,
            )[0]
            other_worker = "other-worker"
            current_rule = PromptRule(
                rule_id="current-rule",
                enabled=True,
                thread_id="session-1",
                armed_at=1_000.0,
                next_due_at=2_000.0,
                last_state="armed",
            )
            other_rule = replace(current_rule, rule_id="other-rule")
            store.save(
                ControlSettings(
                    task_automation_enabled=True,
                    prompt_rules=(current_rule,),
                ),
                current_worker,
            )
            store.save(
                ControlSettings(
                    task_automation_enabled=True,
                    prompt_rules=(other_rule,),
                ),
                other_worker,
            )
            args = argparse.Namespace(dry_run=False, message="Pause prompt rules")

            with patch("pathlib.Path.cwd", return_value=project), redirect_stdout(
                StringIO()
            ) as output:
                self.assertEqual(_disable_current_prompt_rules(args, config), 2)

            current = store.load(current_worker)
            other = store.load(other_worker)
            self.assertTrue(current.task_automation_enabled)
            self.assertFalse(current.prompt_rules[0].enabled)
            self.assertIsNone(current.prompt_rules[0].next_due_at)
            self.assertTrue(other.prompt_rules[0].enabled)
            self.assertEqual(other.prompt_rules[0].next_due_at, 2_000.0)
            self.assertIn("quantidade=1", output.getvalue())

            args.dry_run = True
            store.save(
                replace(current, prompt_rules=(current_rule,)),
                current_worker,
            )
            with patch("pathlib.Path.cwd", return_value=project), redirect_stdout(
                StringIO()
            ) as dry_output:
                self.assertEqual(_disable_current_prompt_rules(args, config), 0)
            self.assertTrue(store.load(current_worker).prompt_rules[0].enabled)
            self.assertIn("[dry-run]", dry_output.getvalue())

    def test_stop_alarm_reports_each_outcome_and_errors(self) -> None:
        args = argparse.Namespace(timeout=3.0, no_force=False, dry_run=False)
        outcomes = (
            ("stopped", "alarme interrompido"),
            ("stale_state", "estado obsoleto removido"),
            ("not_running", "nenhum alarme controlado"),
        )
        for status, expected in outcomes:
            with self.subTest(status=status), patch(
                "ai_presence_monitor.cli.AlarmController.stop",
                return_value=SimpleNamespace(
                    status=status,
                    pid=123 if status != "not_running" else None,
                    forced=False,
                ),
            ), redirect_stdout(StringIO()) as output:
                self.assertEqual(_stop_alarm(args), 0)
                self.assertIn(expected, output.getvalue())

        args.dry_run = True
        with patch(
            "ai_presence_monitor.cli.AlarmController.stop",
            return_value=SimpleNamespace(
                status="would_stop",
                pid=123,
                forced=False,
            ),
        ), redirect_stdout(StringIO()) as output:
            self.assertEqual(_stop_alarm(args), 0)
        self.assertIn("interromperia PID 123", output.getvalue())

        with patch(
            "ai_presence_monitor.cli.AlarmController.stop",
            side_effect=AlarmControlError("falha"),
        ), redirect_stderr(StringIO()) as error:
            self.assertEqual(_stop_alarm(args), 2)
        self.assertIn("falha", error.getvalue())

    def test_run_codex_hook_reads_stdin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(Path(tmp))
            args = argparse.Namespace(
                dry_run=True,
                verbose=True,
                fail_closed=False,
                auto_start=False,
                no_auto_start=False,
            )
            payload = '{"hook_event_name":"PostToolUse","cwd":"/tmp/project"}'
            with patch("ai_presence_monitor.cli.sys.stdin", StringIO(payload)):
                self.assertEqual(_run_codex_hook(args, config), 0)

    def test_main_success_db_override_and_configuration_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env_path = root / ".env"
            env_path.write_text(
                "PRESENCE_DB_PATH=./presence.db\n"
                "PRESENCE_EXPERIMENTAL_WINDOWS_ENABLED=true\n",
                encoding="utf-8",
            )

            with redirect_stdout(StringIO()), self.assertRaises(SystemExit) as exit_context:
                main(["--env-file", str(env_path), "protocols"])
            self.assertEqual(exit_context.exception.code, 0)

            override_db = root / "override.db"
            with redirect_stdout(StringIO()), self.assertRaises(SystemExit) as exit_context:
                main(
                    [
                        "--env-file",
                        str(env_path),
                        "--db",
                        str(override_db),
                        "init",
                    ]
                )
            self.assertEqual(exit_context.exception.code, 0)
            self.assertTrue(override_db.exists())

            invalid_env = root / "invalid.env"
            invalid_env.write_text("PRESENCE_CODEX_WORKER_SCOPE=invalid\n", encoding="utf-8")
            with patch.dict(os.environ, {}, clear=False), redirect_stderr(
                StringIO()
            ) as stderr, self.assertRaises(SystemExit) as exit_context:
                main(["--env-file", str(invalid_env), "status"])
            self.assertEqual(exit_context.exception.code, 1)
            self.assertIn("Escopo de worker invalido", stderr.getvalue())

    def test_main_blocks_windows_operations_without_explicit_opt_in(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env_path = root / ".env"
            env_path.write_text(
                "PRESENCE_DB_PATH=./presence.db\n"
                "PRESENCE_EXPERIMENTAL_WINDOWS_ENABLED=false\n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {}, clear=True), patch(
                "ai_presence_monitor.platform_integration.sys.platform",
                "win32",
            ), redirect_stderr(StringIO()) as error, self.assertRaises(
                SystemExit
            ) as exit_context:
                main(["--env-file", str(env_path), "init"])

            self.assertEqual(exit_context.exception.code, 1)
            self.assertIn("Windows e experimental", error.getvalue())
            self.assertFalse((root / "presence.db").exists())

    def test_main_allows_explicit_windows_opt_in_and_safe_diagnostics(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            enabled_env = root / "enabled.env"
            enabled_env.write_text(
                "PRESENCE_DB_PATH=./enabled.db\n"
                "PRESENCE_EXPERIMENTAL_WINDOWS_ENABLED=true\n",
                encoding="utf-8",
            )
            disabled_env = root / "disabled.env"
            disabled_env.write_text(
                "PRESENCE_DB_PATH=./disabled.db\n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {}, clear=True), patch(
                "ai_presence_monitor.platform_integration.sys.platform",
                "win32",
            ):
                with redirect_stdout(StringIO()), self.assertRaises(
                    SystemExit
                ) as enabled_exit:
                    main(["--env-file", str(enabled_env), "init"])
                with redirect_stdout(StringIO()), self.assertRaises(
                    SystemExit
                ) as status_exit:
                    main(["--env-file", str(disabled_env), "status"])

            self.assertEqual(enabled_exit.exception.code, 0)
            self.assertEqual(status_exit.exception.code, 0)
            self.assertTrue((root / "enabled.db").exists())

    def test_main_does_not_let_dry_run_bypass_windows_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env_path = root / ".env"
            env_path.write_text("PRESENCE_DB_PATH=./presence.db\n", encoding="utf-8")
            with patch.dict(os.environ, {}, clear=True), patch(
                "ai_presence_monitor.platform_integration.sys.platform",
                "win32",
            ), redirect_stderr(StringIO()) as error, self.assertRaises(
                SystemExit
            ) as exit_context:
                main(
                    [
                        "--env-file",
                        str(env_path),
                        "--dry-run",
                        "start",
                        "--project",
                        str(root),
                    ]
                )

            self.assertEqual(exit_context.exception.code, 1)
            self.assertIn("Windows e experimental", error.getvalue())
            self.assertFalse((root / "presence.db").exists())

    def test_disabled_runtime_preserves_only_diagnostics_and_recovery(self) -> None:
        for command in (
            "doctor",
            "disable-current-automation",
            "disable-current-prompt-rules",
            "finish",
            "protocols",
            "questions",
            "schema-status",
            "status",
            "stop-alarm",
            "uninstall-background-service",
            "uninstall-codex-hook",
            "uninstall-reply-observer-service",
            "uninstall-systemd-service",
        ):
            with self.subTest(command=command):
                self.assertTrue(
                    _command_allowed_while_runtime_disabled(
                        argparse.Namespace(command=command)
                    )
                )

        self.assertTrue(
            _command_allowed_while_runtime_disabled(
                argparse.Namespace(command="control", action="show")
            )
        )
        self.assertTrue(
            _command_allowed_while_runtime_disabled(
                argparse.Namespace(command="control", action="disable")
            )
        )
        self.assertFalse(
            _command_allowed_while_runtime_disabled(
                argparse.Namespace(command="control", action="enable")
            )
        )


if __name__ == "__main__":
    unittest.main()
