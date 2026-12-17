from __future__ import annotations

import sys
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlparse

DOCUMENTATION_DIRECTORY = Path("share/doc/ai-presence-monitor")
DOCUMENTATION_HOME = "index.md"
PUBLIC_DOCUMENTATION_URL = (
    "https://github.com/JosueAmaral15/ai-presence-monitor/tree/main/docs"
)


class DocumentationError(RuntimeError):
    pass


def documentation_candidates() -> tuple[Path, ...]:
    source_docs = Path(__file__).resolve().parents[2] / "docs"
    candidates = (
        Path(sys.prefix) / DOCUMENTATION_DIRECTORY,
        Path("/usr") / DOCUMENTATION_DIRECTORY,
        source_docs,
    )
    return tuple(dict.fromkeys(path.resolve() for path in candidates))


def find_documentation_root(candidates: tuple[Path, ...] | None = None) -> Path:
    for candidate in candidates or documentation_candidates():
        root = candidate.expanduser().resolve()
        if (root / DOCUMENTATION_HOME).is_file():
            return root
    raise DocumentationError(
        "Offline documentation is not installed. Use the online documentation "
        f"at {PUBLIC_DOCUMENTATION_URL}."
    )


def resolve_document(root: Path, link: str) -> Path:
    parsed = urlparse(link)
    if parsed.scheme or parsed.netloc:
        raise DocumentationError("External links are not offline documents.")
    relative = PurePosixPath(unquote(parsed.path or DOCUMENTATION_HOME))
    if relative.is_absolute():
        raise DocumentationError("The documentation link leaves the documentation root.")
    if relative.suffix.lower() not in {"", ".md", ".markdown"}:
        raise DocumentationError("Only Markdown documentation can open in the viewer.")
    target = root.joinpath(*relative.parts).resolve()
    try:
        target.relative_to(root.resolve())
    except ValueError as exc:
        raise DocumentationError(
            "The documentation link leaves the documentation root."
        ) from exc
    if target.is_dir():
        target = target / DOCUMENTATION_HOME
    if not target.is_file():
        raise DocumentationError(f"Offline document not found: {relative.as_posix()}.")
    return target


def read_document(root: Path, link: str = DOCUMENTATION_HOME) -> tuple[Path, str]:
    target = resolve_document(root, link)
    try:
        return target, target.read_text(encoding="utf-8")
    except OSError as exc:
        raise DocumentationError(f"Unable to read offline document: {target.name}.") from exc
