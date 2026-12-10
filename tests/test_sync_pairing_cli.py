from __future__ import annotations

import argparse
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from typing import cast
from unittest.mock import patch

from ai_presence_monitor.cli import (
    _list_sync_devices,
    _revoke_sync_device,
    _sync_pair_accept,
    _sync_pair_approve_inviter,
    _sync_pair_approve_receiver,
    _sync_pair_invite,
    build_parser,
)
from ai_presence_monitor.config import AppConfig
from ai_presence_monitor.sync_crypto import DevicePrivateIdentity
from ai_presence_monitor.sync_identity import (
    EncryptedDeviceIdentityStore,
    ScryptParameters,
)
from ai_presence_monitor.sync_pairing import (
    PairingAcceptance,
    PairingInvitation,
    pairing_safety_code,
)
from ai_presence_monitor.sync_pairing_workflow import read_pairing_artifact
from ai_presence_monitor.sync_runtime import SyncRuntimePaths


class SyncPairingCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.inviter_root = self.root / "inviter"
        self.receiver_root = self.root / "receiver"
        self.invitation_path = self.root / "exchange" / "invitation.json"
        self.acceptance_path = self.root / "exchange" / "acceptance.json"
        self.passphrase = "device identity passphrase"
        self.config = cast(AppConfig, object())
        parameters = ScryptParameters(n=2**10, r=8, p=1)
        for root in (self.inviter_root, self.receiver_root):
            paths = SyncRuntimePaths.for_user(
                config_dir=root / "config",
                state_dir=root / "state",
            )
            EncryptedDeviceIdentityStore(
                paths.identity,
                parameters=parameters,
            ).create(self.passphrase, identity=DevicePrivateIdentity.generate())

    def args(self, root: Path, **overrides: object) -> argparse.Namespace:
        values: dict[str, object] = {
            "config_dir": root / "config",
            "state_dir": root / "state",
            "dry_run": False,
            "output": self.invitation_path,
            "invitation": self.invitation_path,
            "acceptance": self.acceptance_path,
            "ttl": 600,
            "replace": False,
            "name": "Remote device",
            "json": True,
            "device_id": None,
            "authorize_once": False,
        }
        values.update(overrides)
        return argparse.Namespace(**values)

    def test_parser_exposes_mutual_pairing_without_code_or_passphrase_flags(self) -> None:
        parser = build_parser()
        invite = parser.parse_args(
            ["sync-pair-invite", "--output", "/tmp/invitation.json"]
        )
        approval = parser.parse_args(
            [
                "sync-pair-approve-receiver",
                "--invitation",
                "/tmp/invitation.json",
                "--acceptance",
                "/tmp/acceptance.json",
                "--name",
                "Notebook",
            ]
        )

        self.assertEqual(invite.command, "sync-pair-invite")
        self.assertFalse(hasattr(invite, "passphrase"))
        self.assertFalse(hasattr(approval, "safety_code"))

    def test_two_devices_require_mutual_confirmation_and_support_revocation(self) -> None:
        with patch(
            "ai_presence_monitor.cli.getpass.getpass",
            return_value=self.passphrase,
        ), redirect_stdout(StringIO()):
            self.assertEqual(
                _sync_pair_invite(self.args(self.inviter_root), self.config),
                0,
            )
            self.assertEqual(
                _sync_pair_accept(
                    self.args(
                        self.receiver_root,
                        output=self.acceptance_path,
                    ),
                    self.config,
                ),
                0,
            )

        invitation = PairingInvitation.from_json(
            read_pairing_artifact(self.invitation_path)
        )
        acceptance = PairingAcceptance.from_json(
            read_pairing_artifact(self.acceptance_path)
        )
        code = pairing_safety_code(invitation, acceptance.receiver)

        with patch(
            "ai_presence_monitor.cli.getpass.getpass",
            return_value=self.passphrase,
        ), patch("builtins.input", return_value=code), redirect_stdout(StringIO()):
            self.assertEqual(
                _sync_pair_approve_receiver(
                    self.args(self.inviter_root), self.config
                ),
                0,
            )
            self.assertEqual(
                _sync_pair_approve_inviter(
                    self.args(self.receiver_root), self.config
                ),
                0,
            )

        inviter_output = StringIO()
        receiver_output = StringIO()
        with redirect_stdout(inviter_output):
            _list_sync_devices(self.args(self.inviter_root), self.config)
        with redirect_stdout(receiver_output):
            _list_sync_devices(self.args(self.receiver_root), self.config)
        inviter_peers = json.loads(inviter_output.getvalue())
        receiver_peers = json.loads(receiver_output.getvalue())
        self.assertEqual(inviter_peers[0]["device_id"], acceptance.receiver.device_id)
        self.assertEqual(receiver_peers[0]["device_id"], invitation.inviter.device_id)
        self.assertTrue(inviter_peers[0]["active"])
        self.assertTrue(receiver_peers[0]["active"])

        with redirect_stdout(StringIO()):
            _revoke_sync_device(
                self.args(
                    self.inviter_root,
                    device_id=acceptance.receiver.device_id,
                    authorize_once=True,
                ),
                self.config,
            )
        revoked_output = StringIO()
        with redirect_stdout(revoked_output):
            _list_sync_devices(self.args(self.inviter_root), self.config)
        self.assertFalse(json.loads(revoked_output.getvalue())[0]["active"])

    def test_wrong_safety_code_does_not_create_trust(self) -> None:
        with patch(
            "ai_presence_monitor.cli.getpass.getpass",
            return_value=self.passphrase,
        ), redirect_stdout(StringIO()):
            _sync_pair_invite(self.args(self.inviter_root), self.config)
            _sync_pair_accept(
                self.args(self.receiver_root, output=self.acceptance_path),
                self.config,
            )

        with patch(
            "ai_presence_monitor.cli.getpass.getpass",
            return_value=self.passphrase,
        ), patch("builtins.input", return_value="00000-00000"), redirect_stdout(
            StringIO()
        ), self.assertRaisesRegex(RuntimeError, "confirmation differs"):
            _sync_pair_approve_receiver(self.args(self.inviter_root), self.config)

        output = StringIO()
        with redirect_stdout(output):
            _list_sync_devices(self.args(self.inviter_root), self.config)
        self.assertEqual(json.loads(output.getvalue()), [])


if __name__ == "__main__":
    unittest.main()
