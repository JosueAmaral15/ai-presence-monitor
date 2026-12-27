from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from test_cli import make_config

from ai_presence_monitor.sync_errors import SyncConfigurationError
from ai_presence_monitor.sync_gui import GuiSyncSummary, run_authorized_gui_sync


class GuiSyncTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = make_config(Path("/tmp/ai-presence-sync-gui-test"))

    def test_requires_explicit_action_and_both_passphrases(self) -> None:
        with self.assertRaisesRegex(SyncConfigurationError, "explicit user action"):
            run_authorized_gui_sync(
                self.config,
                identity_passphrase="identity",
                relay_profile_passphrase="relay",
                authorized=False,
            )
        with self.assertRaisesRegex(SyncConfigurationError, "both local"):
            run_authorized_gui_sync(
                self.config,
                identity_passphrase="",
                relay_profile_passphrase="relay",
                authorized=True,
            )

    def test_runs_one_bounded_cycle_and_returns_counts_only(self) -> None:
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
        with patch(
            "ai_presence_monitor.sync_gui.SyncRuntimeFactory",
            return_value=factory,
        ):
            summary = run_authorized_gui_sync(
                self.config,
                identity_passphrase="identity secret",
                relay_profile_passphrase="relay secret",
                authorized=True,
                push_limit=10,
                pull_limit=20,
                merge_limit=30,
            )

        self.assertEqual(
            summary,
            GuiSyncSummary(1, 2, 2, 2, 1, True),
        )
        service.run_once.assert_called_once_with(
            push_limit=10,
            pull_limit=20,
            merge_limit=30,
        )
        self.assertNotIn("secret", repr(summary))


if __name__ == "__main__":
    unittest.main()
