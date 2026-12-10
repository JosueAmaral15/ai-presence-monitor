from __future__ import annotations

import unittest
from pathlib import Path

from ai_presence_monitor.sync_device_preflight import collect_sync_device_preflight


class SyncDevicePreflightTests(unittest.TestCase):
    def test_desktop_linux_supports_one_shot_and_desktop_integration(self) -> None:
        report = collect_sync_device_preflight(
            state_dir=Path("/home/test/.local/state/ai-presence-monitor"),
            environ={},
            system="Linux",
            machine="x86_64",
            python_version=(3, 12, 4),
            cryptography_available=True,
            systemd_available=True,
        )

        self.assertTrue(report.one_shot_sync_supported)
        self.assertTrue(report.desktop_integration_supported)
        self.assertFalse(report.termux_environment)
        self.assertEqual(report.blockers, ())

    def test_termux_supports_transport_but_not_desktop_guarantees(self) -> None:
        report = collect_sync_device_preflight(
            state_dir=Path("/home/test/.local/state/ai-presence-monitor"),
            environ={"TERMUX_VERSION": "0.118"},
            system="Linux",
            machine="aarch64",
            python_version=(3, 11, 9),
            cryptography_available=True,
            systemd_available=False,
        )

        self.assertTrue(report.one_shot_sync_supported)
        self.assertFalse(report.desktop_integration_supported)
        self.assertTrue(report.termux_environment)
        self.assertIn("desktop_tray_not_validated", report.limitations)
        self.assertIn("systemd_user_service_not_validated", report.limitations)

    def test_android_shared_storage_is_rejected(self) -> None:
        report = collect_sync_device_preflight(
            state_dir=Path("/sdcard/ai-presence-monitor"),
            environ={"TERMUX_VERSION": "0.118"},
            system="Linux",
            python_version=(3, 12, 0),
            cryptography_available=True,
        )

        self.assertFalse(report.one_shot_sync_supported)
        self.assertIn("unsafe_state_path", report.blockers)

    def test_missing_crypto_and_unsupported_python_are_blockers(self) -> None:
        report = collect_sync_device_preflight(
            state_dir=Path("/home/test/private"),
            environ={},
            system="Linux",
            python_version=(3, 13, 0),
            cryptography_available=False,
        )

        self.assertEqual(
            report.blockers,
            ("unsupported_python", "cryptography_missing"),
        )


if __name__ == "__main__":
    unittest.main()
