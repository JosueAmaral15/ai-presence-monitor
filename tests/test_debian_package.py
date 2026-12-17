from __future__ import annotations

import gzip
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.build_deb import (
    _control_text,
    _copyright_text,
    _extract_wheel,
    _postrm_text,
    _safe_wheel_member,
    _validate_maintainer,
    _wrapper_text,
    _write_gzip,
)
from scripts.release_lib import ReleaseError
from scripts.verify_deb import REQUIRED_PATHS


class DebianPackageTests(unittest.TestCase):
    def test_package_requires_first_run_and_distribution_guides(self) -> None:
        for name in (
            "GETTING-STARTED.md",
            "PRIMEIROS-PASSOS.md",
            "DISTRIBUTION-CHANNELS.md",
            "PPA-DISTRIBUTION.md",
            "index.md",
            "AI-WORKER-COMMAND-PROTOCOL.md",
            "USO-COMO-FERRAMENTA.md",
            "SUPPORT.md",
        ):
            self.assertIn(
                f"usr/share/doc/ai-presence-monitor/{name}",
                REQUIRED_PATHS,
            )

    def test_control_declares_portable_python_package(self) -> None:
        control = _control_text("1.2.3-1", "Maintainer <maintainer@example.test>")

        self.assertIn("Package: ai-presence-monitor", control)
        self.assertIn("Version: 1.2.3-1", control)
        self.assertIn("Architecture: all", control)
        self.assertIn("python3 (>= 3.10), python3 (<< 3.13)", control)

    def test_copyright_declares_apache_license(self) -> None:
        copyright_text = _copyright_text()

        self.assertIn("License: Apache-2.0", copyright_text)
        self.assertIn("/usr/share/common-licenses/Apache-2.0", copyright_text)
        self.assertNotIn("Proprietary", copyright_text)

    def test_maintainer_rejects_control_injection(self) -> None:
        with self.assertRaisesRegex(ReleaseError, "maintainer"):
            _validate_maintainer("Maintainer <a@example.test>\nDepends: unsafe")

    def test_wrapper_uses_fixed_system_python_and_module(self) -> None:
        wrapper = _wrapper_text("ai_presence_monitor.cli")

        self.assertTrue(wrapper.startswith("#!/usr/bin/python3\n"))
        self.assertIn("from ai_presence_monitor.cli import main", wrapper)
        self.assertNotIn("eval", wrapper)

    def test_wrapper_rejects_foreign_module(self) -> None:
        with self.assertRaisesRegex(ReleaseError, "module"):
            _wrapper_text("subprocess")

    def test_postrm_only_cleans_package_bytecode_cache(self) -> None:
        postrm = _postrm_text()

        self.assertIn("/usr/lib/python3/dist-packages/ai_presence_monitor", postrm)
        self.assertIn("-name __pycache__", postrm)
        self.assertNotIn("$HOME", postrm)
        self.assertNotIn(".config", postrm)
        self.assertNotIn("presence.db", postrm)

    def test_wheel_member_rejects_path_traversal(self) -> None:
        with self.assertRaisesRegex(ReleaseError, "unsafe path"):
            _safe_wheel_member("../outside")

    def test_wheel_member_accepts_package_path(self) -> None:
        member = _safe_wheel_member("ai_presence_monitor/cli.py")

        self.assertIsNotNone(member)
        assert member is not None
        self.assertEqual(member.as_posix(), "ai_presence_monitor/cli.py")

    def test_bad_wheel_is_rejected_by_metadata_reader(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            wheel = Path(temporary) / "bad.whl"
            with zipfile.ZipFile(wheel, "w") as archive:
                archive.writestr("../outside", "unsafe")

            with self.assertRaises(ReleaseError):
                _extract_wheel(wheel, Path(temporary) / "target")

    def test_wheel_data_files_are_extracted_under_data_root(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            wheel = root / "package.whl"
            with zipfile.ZipFile(wheel, "w") as archive:
                archive.writestr("ai_presence_monitor/__init__.py", "")
                archive.writestr(
                    "ai_presence_monitor-1.0.data/data/share/doc/"
                    "ai-presence-monitor/index.md",
                    "# Guide\n",
                )

            _extract_wheel(wheel, root / "purelib", data_root=root / "usr")

            self.assertTrue(
                (root / "purelib/ai_presence_monitor/__init__.py").is_file()
            )
            self.assertEqual(
                (root / "usr/share/doc/ai-presence-monitor/index.md").read_text(
                    encoding="utf-8"
                ),
                "# Guide\n",
            )

    def test_gzip_header_has_no_build_timestamp(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            archive = Path(temporary) / "manual.gz"

            _write_gzip(archive, "content\n", mtime=0)

            self.assertEqual(archive.read_bytes()[4:8], b"\x00\x00\x00\x00")
            with gzip.open(archive, "rt", encoding="utf-8") as stream:
                self.assertEqual(stream.read(), "content\n")


if __name__ == "__main__":
    unittest.main()
