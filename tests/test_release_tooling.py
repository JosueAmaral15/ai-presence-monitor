from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from ai_presence_monitor import __version__
from scripts.build_release import build_release
from scripts.release_lib import (
    ReleaseError,
    parse_checksums,
    project_version,
    sha256,
    wheel_metadata,
)
from scripts.verify_release import (
    REQUIRED_WHEEL_DOCUMENTS,
    STATIC_ASSETS,
    _validate_installed_doctor,
    _verify_linux_launcher,
    _verify_reproducible_alarm,
    _verify_wheel_documentation,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class ReleaseToolingTests(unittest.TestCase):
    def test_release_requires_first_run_and_distribution_guides(self) -> None:
        self.assertTrue(
            {
                "GETTING-STARTED.md",
                "PRIMEIROS-PASSOS.md",
                "DISTRIBUTION-CHANNELS.md",
                "PPA-DISTRIBUTION.md",
            }.issubset(STATIC_ASSETS)
        )

    def test_package_and_runtime_versions_are_synchronized(self) -> None:
        self.assertEqual(project_version(PROJECT_ROOT), __version__)

    def test_wheel_metadata_reads_expected_package(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wheel = Path(tmp) / "ai_presence_monitor-0.9.0-py3-none-any.whl"
            with zipfile.ZipFile(wheel, "w") as archive:
                archive.writestr(
                    "ai_presence_monitor-0.9.0.dist-info/METADATA",
                    "Metadata-Version: 2.1\n"
                    "Name: ai-presence-monitor\n"
                    "Version: 0.9.0\n",
                )

            self.assertEqual(wheel_metadata(wheel), ("ai-presence-monitor", "0.9.0"))

    def test_wheel_documentation_verifier_accepts_curated_documents(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wheel = Path(tmp) / "package.whl"
            with zipfile.ZipFile(wheel, "w") as archive:
                for relative in REQUIRED_WHEEL_DOCUMENTS:
                    archive.writestr(
                        f"ai_presence_monitor-1.0.data/data/{relative}",
                        "content",
                    )

            _verify_wheel_documentation(wheel)

    def test_wheel_documentation_verifier_rejects_missing_home(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wheel = Path(tmp) / "package.whl"
            with zipfile.ZipFile(wheel, "w") as archive:
                archive.writestr("ai_presence_monitor/__init__.py", "")

            with self.assertRaisesRegex(ReleaseError, "offline documentation"):
                _verify_wheel_documentation(wheel)

    def test_checksum_parser_rejects_path_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            checksums = Path(tmp) / "SHA256SUMS"
            checksums.write_text(f"{'0' * 64}  ../artifact.whl\n", encoding="utf-8")

            with self.assertRaisesRegex(ReleaseError, "artifact name"):
                parse_checksums(checksums)

    def test_checksum_parser_and_hash_agree(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            artifact = root / "artifact.whl"
            artifact.write_bytes(b"release artifact")
            checksums = root / "SHA256SUMS"
            checksums.write_text(
                f"{sha256(artifact)}  {artifact.name}\n",
                encoding="utf-8",
            )

            self.assertEqual(parse_checksums(checksums), {artifact.name: sha256(artifact)})

    def test_release_builder_refuses_existing_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "existing"
            output.mkdir()

            with self.assertRaisesRegex(ReleaseError, "already exists"):
                build_release(output, allow_dirty=True)

    def test_linux_installer_rejects_root_install_target(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wheel = root / "candidate.whl"
            wheel.touch()
            environment = dict(os.environ)
            environment["HOME"] = str(root / "home")
            result = subprocess.run(
                [
                    "bash",
                    str(PROJECT_ROOT / "scripts" / "install-linux.sh"),
                    "--wheel",
                    str(wheel),
                    "--install-root",
                    "/",
                    "--python",
                    sys.executable,
                ],
                check=False,
                capture_output=True,
                text=True,
                env=environment,
            )

            self.assertEqual(result.returncode, 2)
            self.assertIn("absolute, dedicated non-root directory", result.stderr)

    def test_release_accepts_executable_tray_launcher_with_valid_syntax(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            launcher = Path(tmp) / "start-tray.sh"
            launcher.write_text("#!/usr/bin/env bash\nexit 0\n", encoding="utf-8")
            launcher.chmod(0o755)

            _verify_linux_launcher(launcher)

    def test_release_rejects_non_executable_tray_launcher(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            launcher = Path(tmp) / "start-tray.sh"
            launcher.write_text("#!/usr/bin/env bash\nexit 0\n", encoding="utf-8")
            launcher.chmod(0o644)

            with self.assertRaisesRegex(ReleaseError, "not executable"):
                _verify_linux_launcher(launcher)

    def test_release_rejects_tray_launcher_with_invalid_syntax(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            launcher = Path(tmp) / "start-tray.sh"
            launcher.write_text("#!/usr/bin/env bash\nif then\n", encoding="utf-8")
            launcher.chmod(0o755)

            with self.assertRaisesRegex(ReleaseError, "bash"):
                _verify_linux_launcher(launcher)

    def test_release_verifies_reproducible_alarm(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp)
            shutil.copy2(
                PROJECT_ROOT / "scripts" / "generate_alarm_asset.py",
                bundle / "generate_alarm_asset.py",
            )
            shutil.copy2(
                PROJECT_ROOT / "assets" / "ai-presence-alarm.wav",
                bundle / "ai-presence-alarm.wav",
            )

            _verify_reproducible_alarm(bundle)

            with (bundle / "ai-presence-alarm.wav").open("ab") as stream:
                stream.write(b"changed")
            with self.assertRaisesRegex(ReleaseError, "not reproducible"):
                _verify_reproducible_alarm(bundle)

    def test_release_doctor_ignores_host_dependent_errors(self) -> None:
        checks = [
            {"name": name, "status": "ok"}
            for name in ("runtime", "platform", "environment", "database", "controls")
        ]
        checks.append(
            {
                "name": "service:ai-presence-reply-observer.service",
                "status": "error",
            }
        )

        _validate_installed_doctor(
            {"version": __version__, "status": "error", "checks": checks},
            __version__,
        )

    def test_release_doctor_rejects_core_check_failure(self) -> None:
        checks = [
            {"name": name, "status": "error" if name == "database" else "ok"}
            for name in ("runtime", "platform", "environment", "database", "controls")
        ]

        with self.assertRaisesRegex(ReleaseError, "database"):
            _validate_installed_doctor(
                {"version": __version__, "status": "error", "checks": checks},
                __version__,
            )


if __name__ == "__main__":
    unittest.main()
