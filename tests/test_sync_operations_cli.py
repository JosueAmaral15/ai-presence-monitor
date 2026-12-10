from __future__ import annotations

import argparse
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from test_cli import make_config

from ai_presence_monitor.cli import _enqueue_sync_message, _sync_once, build_parser
from ai_presence_monitor.identity import scoped_worker_id
from ai_presence_monitor.store import PresenceStore
from ai_presence_monitor.sync_crypto import DevicePrivateIdentity
from ai_presence_monitor.sync_errors import SyncConfigurationError
from ai_presence_monitor.sync_identity import (
    EncryptedDeviceIdentityStore,
    ScryptParameters,
    TrustedPeerStore,
)
from ai_presence_monitor.sync_runtime import SyncRuntimePaths


class SyncOperationsCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.project = Path.cwd()
        self.config = make_config(self.root)
        self.config_root = self.root / "config"
        self.state_root = self.root / "state"
        self.paths = SyncRuntimePaths.for_user(
            config_dir=self.config_root,
            state_dir=self.state_root,
        )
        self.passphrase = "device passphrase"
        self.identity = DevicePrivateIdentity.generate()
        EncryptedDeviceIdentityStore(
            self.paths.identity,
            parameters=ScryptParameters(n=2**10, r=8, p=1),
        ).create(self.passphrase, identity=self.identity)
        self.recipient = DevicePrivateIdentity.generate()
        TrustedPeerStore(self.paths.peers).approve(
            self.recipient.public_identity(),
            display_name="Notebook",
            now_ms=1,
        )
        self.session = "exact-session"
        self.worker = scoped_worker_id(
            "test-computer:codex",
            "project",
            project_path=self.project,
        )
        store = PresenceStore(self.config.db_path)
        conversation = store.get_or_create_conversation(
            worker_id=self.worker,
            agent_name="codex",
            session_id=self.session,
            now=1.0,
        )
        self.message = store.append_agent_message(
            conversation_id=conversation.conversation_id,
            role="agent",
            direction="from_agent",
            transport="discord",
            content="marker",
            state="received",
            now=2.0,
        )

    def enqueue_args(self, **overrides: object) -> argparse.Namespace:
        values: dict[str, object] = {
            "project": self.project,
            "session": self.session,
            "ai": "codex",
            "message_id": self.message.message_id,
            "recipient_devices": [self.recipient.device_id],
            "authorize_once": False,
            "config_dir": self.config_root,
            "state_dir": self.state_root,
            "dry_run": False,
        }
        values.update(overrides)
        return argparse.Namespace(**values)

    def sync_args(self, **overrides: object) -> argparse.Namespace:
        values: dict[str, object] = {
            "config_dir": self.config_root,
            "state_dir": self.state_root,
            "push_limit": 100,
            "pull_limit": 100,
            "merge_limit": 100,
            "authorize_once": False,
            "dry_run": False,
        }
        values.update(overrides)
        return argparse.Namespace(**values)

    def test_parser_exposes_commands_without_secret_arguments(self) -> None:
        parser = build_parser()
        enqueue = parser.parse_args(
            [
                "enqueue-sync-message",
                "--project",
                str(self.project),
                "--session",
                self.session,
                "--message-id",
                "a" * 32,
                "--recipient-device",
                "b" * 32,
            ]
        )
        cycle = parser.parse_args(["sync-once"])

        self.assertEqual(enqueue.command, "enqueue-sync-message")
        self.assertEqual(cycle.command, "sync-once")
        self.assertFalse(hasattr(enqueue, "passphrase"))
        self.assertFalse(hasattr(cycle, "token"))

    def test_dry_runs_do_not_prompt_or_create_journal(self) -> None:
        with patch("ai_presence_monitor.cli.getpass.getpass") as prompt, redirect_stdout(
            StringIO()
        ):
            self.assertEqual(
                _enqueue_sync_message(
                    self.enqueue_args(dry_run=True),
                    self.config,
                ),
                0,
            )
            self.assertEqual(_sync_once(self.sync_args(dry_run=True), self.config), 0)

        prompt.assert_not_called()
        self.assertFalse(self.paths.journal.exists())

    def test_real_commands_require_per_invocation_authorization(self) -> None:
        with self.assertRaisesRegex(SyncConfigurationError, "authorize-once"):
            _enqueue_sync_message(self.enqueue_args(), self.config)
        with self.assertRaisesRegex(SyncConfigurationError, "authorize-once"):
            _sync_once(self.sync_args(), self.config)

    def test_enqueue_outputs_sanitized_idempotent_counts(self) -> None:
        outputs = []
        for _ in range(2):
            output = StringIO()
            with patch(
                "ai_presence_monitor.cli.getpass.getpass",
                return_value=self.passphrase,
            ), redirect_stdout(output):
                self.assertEqual(
                    _enqueue_sync_message(
                        self.enqueue_args(authorize_once=True),
                        self.config,
                    ),
                    0,
                )
            outputs.append(json.loads(output.getvalue()))

        self.assertEqual(outputs[0]["record_id"], outputs[1]["record_id"])
        self.assertEqual(outputs[0]["pending_count"], 1)
        self.assertNotIn("marker", json.dumps(outputs))
        self.assertNotIn(self.passphrase, json.dumps(outputs))

    def test_sync_once_emits_counts_only(self) -> None:
        result = SimpleNamespace(
            push=SimpleNamespace(uploaded=(object(),)),
            pull=SimpleNamespace(
                imported=(object(), object()),
                acknowledged_count=2,
                next_cursor="opaque",
            ),
            merged=(SimpleNamespace(imported=True), SimpleNamespace(imported=False)),
        )
        service = Mock()
        service.run_once.return_value = result
        factory = Mock()
        factory.build.return_value = service
        output = StringIO()
        with patch(
            "ai_presence_monitor.cli.getpass.getpass",
            side_effect=["identity secret", "relay secret"],
        ), patch(
            "ai_presence_monitor.sync_runtime.SyncRuntimeFactory",
            return_value=factory,
        ), redirect_stdout(output):
            self.assertEqual(
                _sync_once(self.sync_args(authorize_once=True), self.config),
                0,
            )

        payload = json.loads(output.getvalue())
        self.assertEqual(payload["uploaded_count"], 1)
        self.assertEqual(payload["imported_count"], 2)
        self.assertEqual(payload["merged_count"], 2)
        self.assertEqual(payload["new_projection_count"], 1)
        self.assertTrue(payload["more_available"])
        self.assertNotIn("secret", output.getvalue())


if __name__ == "__main__":
    unittest.main()
