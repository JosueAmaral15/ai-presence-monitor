from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from test_cli import make_config

from ai_presence_monitor.alarm import AlarmControlError
from ai_presence_monitor.codex_input import (
    CodexInputError,
    CodexInputResult,
    send_native_message,
)
from ai_presence_monitor.control import ControlSettings, PromptRule
from ai_presence_monitor.platform_integration import UnsupportedPlatformError
from ai_presence_monitor.tray import (
    CHAT_AGENT_BACKGROUND,
    CHAT_AGENT_FOREGROUND,
    CHAT_HUMAN_BACKGROUND,
    CHAT_HUMAN_FOREGROUND,
    CHAT_SELECTED_BACKGROUND,
    CHAT_SELECTED_FOREGROUND,
    alarm_action_should_be_visible,
    build_parser,
    chat_message_colors,
    chat_transcript_stylesheet,
    describe_prompt_rule_status,
    dispatch_tray_message,
    refresh_alarm_action_state,
    run_tray,
)


class FakeClient:
    def __init__(self):
        self.calls: list[dict[str, str | None]] = []

    def send(
        self,
        *,
        thread_id: str,
        text: str,
        remote: str | None = None,
        remote_auth_token_env: str | None = None,
        detached: bool = False,
    ) -> CodexInputResult:
        self.calls.append(
            {
                "thread_id": thread_id,
                "text": text,
                "remote": remote,
                "remote_auth_token_env": remote_auth_token_env,
                "detached": str(detached),
            }
        )
        return CodexInputResult(
            thread_id=thread_id,
            remote=remote,
            state="dispatch_started" if detached else "input_emitted",
        )


class TrayMessageTests(unittest.TestCase):
    @staticmethod
    def _contrast_ratio(foreground: str, background: str) -> float:
        def luminance(color: str) -> float:
            channels = [int(color[index : index + 2], 16) / 255 for index in (1, 3, 5)]
            linear = [
                channel / 12.92
                if channel <= 0.04045
                else ((channel + 0.055) / 1.055) ** 2.4
                for channel in channels
            ]
            return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

        foreground_luminance = luminance(foreground)
        background_luminance = luminance(background)
        lighter = max(foreground_luminance, background_luminance)
        darker = min(foreground_luminance, background_luminance)
        return (lighter + 0.05) / (darker + 0.05)

    def test_agent_chat_palettes_meet_wcag_aa_contrast(self) -> None:
        palettes = (
            (CHAT_HUMAN_FOREGROUND, CHAT_HUMAN_BACKGROUND),
            (CHAT_AGENT_FOREGROUND, CHAT_AGENT_BACKGROUND),
            (CHAT_SELECTED_FOREGROUND, CHAT_SELECTED_BACKGROUND),
        )

        for foreground, background in palettes:
            with self.subTest(foreground=foreground, background=background):
                self.assertGreaterEqual(
                    self._contrast_ratio(foreground, background),
                    4.5,
                )

    def test_agent_chat_role_palette_is_explicit(self) -> None:
        self.assertEqual(
            chat_message_colors("human"),
            (CHAT_HUMAN_BACKGROUND, CHAT_HUMAN_FOREGROUND),
        )
        self.assertEqual(
            chat_message_colors("agent"),
            (CHAT_AGENT_BACKGROUND, CHAT_AGENT_FOREGROUND),
        )
        selected_style = chat_transcript_stylesheet()
        self.assertIn(CHAT_SELECTED_BACKGROUND, selected_style)
        self.assertIn(CHAT_SELECTED_FOREGROUND, selected_style)

    def test_alarm_action_tracks_managed_process_and_stop_progress(self) -> None:
        action = Mock()
        controller = Mock()
        controller.is_running.return_value = True

        self.assertTrue(
            refresh_alarm_action_state(
                action,
                controller,
                stop_in_progress=False,
            )
        )
        action.setVisible.assert_called_with(True)
        action.setEnabled.assert_called_with(True)

        refresh_alarm_action_state(action, controller, stop_in_progress=True)
        action.setEnabled.assert_called_with(False)

        controller.is_running.return_value = False
        self.assertFalse(
            refresh_alarm_action_state(
                action,
                controller,
                stop_in_progress=False,
            )
        )
        action.setVisible.assert_called_with(False)
        action.setEnabled.assert_called_with(False)

    def test_alarm_action_hides_invalid_controller_state(self) -> None:
        controller = Mock()
        controller.is_running.side_effect = AlarmControlError("invalid")

        self.assertFalse(alarm_action_should_be_visible(controller))

    def test_tray_parser_supports_check_without_loading_qt(self) -> None:
        args = build_parser().parse_args(
            [
                "--env-file",
                "/tmp/test.env",
                "--check",
                "--check-chat",
                "--check-preferences",
                "--check-documentation",
                "--check-sync",
                "--screenshot",
                "/tmp/tray.png",
            ]
        )
        self.assertEqual(args.env_file, "/tmp/test.env")
        self.assertTrue(args.check)
        self.assertTrue(args.check_chat)
        self.assertTrue(args.check_preferences)
        self.assertTrue(args.check_documentation)
        self.assertTrue(args.check_sync)
        self.assertEqual(args.screenshot, Path("/tmp/tray.png"))

    def test_packaged_application_icon_exists(self) -> None:
        icon = (
            Path(__file__).parents[1]
            / "src"
            / "ai_presence_monitor"
            / "assets"
            / "ai-presence-monitor.png"
        )
        self.assertTrue(icon.is_file())
        self.assertGreater(icon.stat().st_size, 1_000)

    def test_repeat_waiting_status_preserves_confirmed_dispatch_history(self) -> None:
        rule = PromptRule(
            rule_id="rule",
            enabled=True,
            thread_id="thread",
            trigger="last_activity",
            delay_minutes=2,
            text="continue",
            require_usage_available=True,
            repeat_enabled=True,
            repeat_interval_minutes=2,
            max_occurrences=99,
            occurrence_count=3,
            last_state="waiting_for_usage",
            last_dispatch_at=1_700_000_000.0,
        )

        status = describe_prompt_rule_status(rule)

        self.assertIn("Last send was confirmed", status)
        self.assertIn("3/99 sends used", status)
        self.assertIn("current repeat", status)

    def test_local_message_ignores_remote_target(self) -> None:
        client = FakeClient()
        settings = ControlSettings(
            native_input_enabled=True,
            remote_input_enabled=True,
            codex_thread_id="thread",
            codex_remote="wss://client",
            remote_auth_token_env="TOKEN",
        )

        result = send_native_message(
            settings=settings,
            message="continue",
            destination="local",
            client=client,  # type: ignore[arg-type]
        )

        self.assertIsNone(result.remote)
        self.assertIsNone(client.calls[0]["remote"])

    def test_tray_message_is_always_dispatched_without_blocking_ui(self) -> None:
        client = FakeClient()
        settings = ControlSettings(
            native_input_enabled=True,
            codex_thread_id="thread",
        )

        result = dispatch_tray_message(
            settings=settings,
            message="continue",
            destination="local",
            thread_id=None,
            client=client,  # type: ignore[arg-type]
        )

        self.assertEqual(result.state, "dispatch_started")
        self.assertEqual(client.calls[0]["detached"], "True")

    def test_remote_message_uses_configured_client(self) -> None:
        client = FakeClient()
        settings = ControlSettings(
            native_input_enabled=True,
            remote_input_enabled=True,
            codex_thread_id="thread",
            codex_remote="wss://client",
            remote_auth_token_env="TOKEN",
        )

        send_native_message(
            settings=settings,
            message="answer",
            destination="remote",
            client=client,  # type: ignore[arg-type]
        )

        self.assertEqual(client.calls[0]["remote"], "wss://client")
        self.assertEqual(client.calls[0]["remote_auth_token_env"], "TOKEN")

    def test_disabled_or_incomplete_controls_fail_before_send(self) -> None:
        client = FakeClient()
        with self.assertRaisesRegex(CodexInputError, "nativo"):
            send_native_message(
                settings=ControlSettings(native_input_enabled=False),
                message="answer",
                destination="local",
                thread_id="thread",
                client=client,  # type: ignore[arg-type]
            )
        with self.assertRaisesRegex(CodexInputError, "cliente"):
            send_native_message(
                settings=ControlSettings(
                    native_input_enabled=True,
                    remote_input_enabled=False,
                    codex_thread_id="thread",
                ),
                message="answer",
                destination="remote",
                client=client,  # type: ignore[arg-type]
            )
        with self.assertRaisesRegex(CodexInputError, "nome da variavel"):
            send_native_message(
                settings=ControlSettings(
                    native_input_enabled=True,
                    remote_input_enabled=True,
                    codex_thread_id="thread",
                    codex_remote="wss://client",
                ),
                message="answer",
                destination="remote",
                client=client,  # type: ignore[arg-type]
            )
        self.assertEqual(client.calls, [])

    def test_tray_blocks_windows_before_loading_qt(self) -> None:
        config = make_config(Path("/tmp"))
        with (
            patch(
                "ai_presence_monitor.platform_integration.sys.platform",
                "win32",
            ),
            self.assertRaisesRegex(UnsupportedPlatformError, "experimental"),
        ):
            run_tray(config, check_only=True)


if __name__ == "__main__":
    unittest.main()
