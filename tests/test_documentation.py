from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ai_presence_monitor.documentation import (
    DocumentationError,
    find_documentation_root,
    read_document,
    resolve_document,
)


class DocumentationTests(unittest.TestCase):
    def test_finds_first_candidate_with_home_page(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            missing = root / "missing"
            available = root / "available"
            available.mkdir()
            (available / "index.md").write_text("# Guide\n", encoding="utf-8")

            self.assertEqual(
                find_documentation_root((missing, available)),
                available.resolve(),
            )

    def test_reads_nested_markdown_document(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            security = root / "security"
            security.mkdir()
            document = security / "SECURITY.md"
            document.write_text("# Security\n", encoding="utf-8")

            target, content = read_document(root, "security/SECURITY.md#reporting")

            self.assertEqual(target, document.resolve())
            self.assertEqual(content, "# Security\n")

    def test_rejects_external_and_traversal_links(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "index.md").write_text("# Guide\n", encoding="utf-8")

            for link in ("https://example.test/guide", "../secret.md"):
                with self.subTest(link=link), self.assertRaises(DocumentationError):
                    resolve_document(root, link)

    def test_allows_normalized_parent_link_inside_root(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "security").mkdir()
            document = root / "GETTING-STARTED.md"
            document.write_text("# Start\n", encoding="utf-8")

            self.assertEqual(
                resolve_document(root, "security/../GETTING-STARTED.md"),
                document.resolve(),
            )

    def test_rejects_non_markdown_files(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "image.png").write_bytes(b"not an image")

            with self.assertRaisesRegex(DocumentationError, "Markdown"):
                resolve_document(root, "image.png")


if __name__ == "__main__":
    unittest.main()
