from __future__ import annotations

import io
import json
import tarfile
import tempfile
import unittest
from pathlib import Path

from scripts.build_deb import COMMANDS, _wrapper_text
from scripts.build_debian_source import _extract_archive
from scripts.generate_debian_assets import generate_assets
from scripts.release_lib import ReleaseError, project_version

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class DebianSourcePackageTests(unittest.TestCase):
    def test_changelog_matches_project_and_advances_standalone_revision(self) -> None:
        first_line = (PROJECT_ROOT / "debian" / "changelog").read_text(
            encoding="utf-8"
        ).splitlines()[0]

        self.assertEqual(
            first_line,
            f"ai-presence-monitor ({project_version(PROJECT_ROOT)}-2) UNRELEASED; "
            "urgency=medium",
        )

    def test_control_declares_offline_build_and_runtime_range(self) -> None:
        control = (PROJECT_ROOT / "debian" / "control").read_text(encoding="utf-8")

        self.assertIn("debhelper-compat (= 13)", control)
        self.assertIn("Standards-Version: 4.6.0.1", control)
        self.assertIn("Rules-Requires-Root: no", control)
        self.assertIn("python3 (>= 3.10)", control)
        self.assertIn("python3 (<< 3.13)", control)
        self.assertNotIn("python3-pip", control)
        self.assertNotIn("python3-build", control)

    def test_source_format_is_quilt(self) -> None:
        source_format = (PROJECT_ROOT / "debian" / "source" / "format").read_text(
            encoding="ascii"
        )

        self.assertEqual(source_format, "3.0 (quilt)\n")

    def test_generated_commands_match_python_entry_points(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "generated"

            generate_assets(output)

            for command, module in COMMANDS.items():
                wrapper = output / "bin" / command
                self.assertEqual(wrapper.read_text(encoding="utf-8"), _wrapper_text(module))
                self.assertEqual(wrapper.stat().st_mode & 0o777, 0o755)
                self.assertTrue((output / "man" / f"{command}.1").is_file())
            metadata = json.loads(
                (output / "build-info.json").read_text(encoding="ascii")
            )
            self.assertEqual(metadata["version"], project_version(PROJECT_ROOT))
            self.assertTrue(metadata["source_package"])
            self.assertFalse(metadata["source_dirty"])

    def test_postrm_does_not_remove_user_state(self) -> None:
        postrm = (PROJECT_ROOT / "debian" / "ai-presence-monitor.postrm").read_text(
            encoding="utf-8"
        )

        self.assertIn("/usr/lib/python3/dist-packages/ai_presence_monitor", postrm)
        self.assertIn("#DEBHELPER#", postrm)
        self.assertNotIn("$HOME", postrm)
        self.assertNotIn(".config", postrm)
        self.assertNotIn("presence.db", postrm)

    def test_archive_extraction_rejects_path_traversal(self) -> None:
        payload = io.BytesIO()
        with tarfile.open(fileobj=payload, mode="w") as archive:
            info = tarfile.TarInfo("ai-presence-monitor-1.0/../../outside")
            info.size = 1
            archive.addfile(info, io.BytesIO(b"x"))

        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(ReleaseError, "unsafe path"):
                _extract_archive(
                    payload.getvalue(),
                    Path(temporary),
                    "ai-presence-monitor-1.0/",
                )

    def test_archive_extraction_accepts_exact_root_directory(self) -> None:
        payload = io.BytesIO()
        with tarfile.open(fileobj=payload, mode="w") as archive:
            root = tarfile.TarInfo("ai-presence-monitor-1.0")
            root.type = tarfile.DIRTYPE
            archive.addfile(root)

        with tempfile.TemporaryDirectory() as temporary:
            _extract_archive(
                payload.getvalue(),
                Path(temporary),
                "ai-presence-monitor-1.0/",
            )
            self.assertTrue((Path(temporary) / "ai-presence-monitor-1.0").is_dir())


if __name__ == "__main__":
    unittest.main()
