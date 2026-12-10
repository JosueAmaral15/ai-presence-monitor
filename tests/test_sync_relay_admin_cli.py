from __future__ import annotations

import argparse
import json
import stat
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from ai_presence_monitor.cli import (
    _init_sync_relay_server,
    _issue_sync_relay_credential,
    _revoke_sync_relay_credential,
    build_parser,
)
from ai_presence_monitor.sync_errors import SyncConfigurationError


class SyncRelayAdminCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.root = self.base / "relay"
        self.output = self.base / "private" / "phone.token"
        self.device_id = "b" * 32

    def args(self, **overrides: object) -> argparse.Namespace:
        values: dict[str, object] = {
            "relay_state_dir": self.root,
            "device_id": self.device_id,
            "label": "Phone",
            "output": self.output,
            "credential_id": "c" * 32,
            "authorize_once": False,
            "dry_run": False,
        }
        values.update(overrides)
        return argparse.Namespace(**values)

    def test_parser_exposes_admin_commands_without_secret_arguments(self) -> None:
        parser = build_parser()
        parsed = parser.parse_args(
            [
                "issue-sync-relay-credential",
                "--relay-state-dir",
                str(self.root),
                "--device-id",
                self.device_id,
                "--label",
                "Phone",
                "--output",
                str(self.output),
            ]
        )

        self.assertFalse(hasattr(parsed, "token"))
        self.assertFalse(hasattr(parsed, "passphrase"))
        self.assertEqual(parsed.command, "issue-sync-relay-credential")

    def test_mutations_require_authorization(self) -> None:
        with self.assertRaisesRegex(SyncConfigurationError, "authorize-once"):
            _init_sync_relay_server(self.args(), None)
        with self.assertRaisesRegex(SyncConfigurationError, "authorize-once"):
            _issue_sync_relay_credential(self.args(), None)
        with self.assertRaisesRegex(SyncConfigurationError, "authorize-once"):
            _revoke_sync_relay_credential(self.args(), None)

    def test_issue_output_is_sanitized_and_revoke_is_reported(self) -> None:
        with redirect_stdout(StringIO()):
            _init_sync_relay_server(self.args(authorize_once=True), None)
        output = StringIO()
        with redirect_stdout(output):
            _issue_sync_relay_credential(self.args(authorize_once=True), None)
        payload = json.loads(output.getvalue())
        token = self.output.read_text(encoding="utf-8").strip()

        self.assertNotIn(token, output.getvalue())
        self.assertFalse(payload["credential_in_output"])
        self.assertEqual(stat.S_IMODE(self.output.stat().st_mode), 0o600)

        output = StringIO()
        with redirect_stdout(output):
            _revoke_sync_relay_credential(
                self.args(
                    authorize_once=True,
                    credential_id=payload["credential_id"],
                ),
                None,
            )
        self.assertTrue(json.loads(output.getvalue())["revoked"])

    def test_dry_run_does_not_create_state_or_output(self) -> None:
        output = StringIO()
        with redirect_stdout(output):
            _issue_sync_relay_credential(self.args(dry_run=True), None)

        self.assertFalse(self.root.exists())
        self.assertFalse(self.output.exists())
        self.assertFalse(json.loads(output.getvalue())["persisted"])


if __name__ == "__main__":
    unittest.main()
