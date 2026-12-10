from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from ai_presence_monitor.cli import (
    _configure_sync_relay,
    _remove_sync_relay,
    _show_sync_relay,
    build_parser,
)
from ai_presence_monitor.sync_errors import SyncConfigurationError


class SyncRelayCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.path = Path(self.temporary.name) / "relay-profile.json"
        self.token = "apm1_" + "E" * 43
        self.passphrase = "relay profile passphrase"

    def args(self, **overrides: object) -> argparse.Namespace:
        values: dict[str, object] = {
            "origin": "https://relay.example.test",
            "device_id": "e" * 32,
            "profile_path": self.path,
            "replace": False,
            "authorize_once": False,
            "json": True,
            "dry_run": False,
        }
        values.update(overrides)
        return argparse.Namespace(**values)

    def test_parser_exposes_provisioning_commands_without_secret_arguments(self) -> None:
        parser = build_parser()

        configure = parser.parse_args(
            [
                "configure-sync-relay",
                "--origin",
                "https://relay.example.test",
                "--device-id",
                "f" * 32,
            ]
        )

        self.assertEqual(configure.command, "configure-sync-relay")
        self.assertFalse(hasattr(configure, "token"))
        self.assertFalse(hasattr(configure, "passphrase"))
        self.assertEqual(
            parser.parse_args(["show-sync-relay"]).command,
            "show-sync-relay",
        )
        self.assertEqual(
            parser.parse_args(["remove-sync-relay"]).command,
            "remove-sync-relay",
        )

    def test_base_cli_import_does_not_require_optional_cryptography(self) -> None:
        script = """
import builtins
original = builtins.__import__
def guarded(name, *args, **kwargs):
    if name == 'cryptography' or name.startswith('cryptography.'):
        raise ImportError('blocked optional dependency')
    return original(name, *args, **kwargs)
builtins.__import__ = guarded
from ai_presence_monitor.cli import build_parser
build_parser()
"""
        environment = os.environ.copy()
        environment["PYTHONPATH"] = str(Path(__file__).parents[1] / "src")

        completed = subprocess.run(
            [sys.executable, "-c", script],
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_configure_and_show_emit_only_sanitized_metadata(self) -> None:
        output = StringIO()
        with patch(
            "ai_presence_monitor.cli.getpass.getpass",
            side_effect=[self.token, self.passphrase, self.passphrase],
        ), redirect_stdout(output):
            self.assertEqual(_configure_sync_relay(self.args(), None), 0)
        configured = output.getvalue()
        self.assertNotIn(self.token, configured)
        self.assertNotIn(self.passphrase, configured)
        self.assertNotIn(self.token, self.path.read_text(encoding="utf-8"))

        output = StringIO()
        with patch(
            "ai_presence_monitor.cli.getpass.getpass",
            return_value=self.passphrase,
        ), redirect_stdout(output):
            self.assertEqual(_show_sync_relay(self.args(), None), 0)
        shown = json.loads(output.getvalue())
        self.assertEqual(shown["origin"], "https://relay.example.test")
        self.assertTrue(shown["credential_present"])
        self.assertNotIn("token", shown)

    def test_dry_run_does_not_prompt_or_persist(self) -> None:
        output = StringIO()
        with patch("ai_presence_monitor.cli.getpass.getpass") as prompt, redirect_stdout(
            output
        ):
            self.assertEqual(
                _configure_sync_relay(self.args(dry_run=True), None),
                0,
            )

        prompt.assert_not_called()
        self.assertFalse(self.path.exists())
        self.assertFalse(json.loads(output.getvalue())["persisted"])

    def test_remove_requires_one_invocation_authorization(self) -> None:
        with patch(
            "ai_presence_monitor.cli.getpass.getpass",
            side_effect=[self.token, self.passphrase, self.passphrase],
        ), redirect_stdout(StringIO()):
            _configure_sync_relay(self.args(), None)

        with self.assertRaisesRegex(SyncConfigurationError, "authorize-once"):
            _remove_sync_relay(self.args(), None)
        with redirect_stdout(StringIO()):
            self.assertEqual(
                _remove_sync_relay(self.args(authorize_once=True), None),
                0,
            )
        self.assertFalse(self.path.exists())


if __name__ == "__main__":
    unittest.main()
