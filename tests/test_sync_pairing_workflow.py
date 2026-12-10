from __future__ import annotations

import stat
import tempfile
import unittest
from pathlib import Path

from ai_presence_monitor.sync_pairing_workflow import (
    MAX_PAIRING_ARTIFACT_BYTES,
    PairingArtifactError,
    read_pairing_artifact,
    write_pairing_artifact,
)


class PairingArtifactTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.path = self.root / "exchange" / "invitation.json"

    def test_private_round_trip_and_explicit_replacement(self) -> None:
        write_pairing_artifact(self.path, '{"value":1}')

        self.assertEqual(read_pairing_artifact(self.path), '{"value":1}')
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.path.parent.stat().st_mode), 0o700)
        with self.assertRaisesRegex(PairingArtifactError, "explicit replacement"):
            write_pairing_artifact(self.path, '{"value":2}')
        write_pairing_artifact(
            self.path,
            '{"value":2}',
            replace_existing=True,
        )
        self.assertEqual(read_pairing_artifact(self.path), '{"value":2}')

    def test_unsafe_permissions_symlink_and_size_fail_closed(self) -> None:
        self.path.parent.mkdir(mode=0o700)
        self.path.write_text("{}", encoding="utf-8")
        self.path.chmod(0o644)
        with self.assertRaisesRegex(PairingArtifactError, "group or others"):
            read_pairing_artifact(self.path)

        self.path.unlink()
        target = self.root / "target.json"
        target.write_text("{}", encoding="utf-8")
        target.chmod(0o600)
        self.path.symlink_to(target)
        with self.assertRaisesRegex(PairingArtifactError, "unsafe"):
            read_pairing_artifact(self.path)

        self.path.unlink()
        self.path.write_bytes(b"A" * (MAX_PAIRING_ARTIFACT_BYTES + 1))
        self.path.chmod(0o600)
        with self.assertRaisesRegex(PairingArtifactError, "size"):
            read_pairing_artifact(self.path)

    def test_invalid_content_and_failed_create_leave_no_temporary_files(self) -> None:
        for content in ("", "bad\x00content"):
            with self.subTest(content=content), self.assertRaises(PairingArtifactError):
                write_pairing_artifact(self.path, content)

        write_pairing_artifact(self.path, "valid")
        with self.assertRaises(PairingArtifactError):
            write_pairing_artifact(self.path, "replacement")
        self.assertEqual(
            [item.name for item in self.path.parent.iterdir()],
            [self.path.name],
        )


if __name__ == "__main__":
    unittest.main()
