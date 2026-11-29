from __future__ import annotations

import argparse
import json
import os
import shutil
from pathlib import Path

try:
    from .build_deb import COMMANDS, _manual_text, _wrapper_text
    from .release_lib import project_version
except ImportError:
    from build_deb import (  # type: ignore[import-not-found,no-redef]
        COMMANDS,
        _manual_text,
        _wrapper_text,
    )
    from release_lib import project_version  # type: ignore[import-not-found,no-redef]

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def generate_assets(output: Path) -> None:
    target = output.expanduser().resolve()
    if target.exists():
        shutil.rmtree(target)
    bin_dir = target / "bin"
    man_dir = target / "man"
    bin_dir.mkdir(parents=True)
    man_dir.mkdir(parents=True)

    for command, module in COMMANDS.items():
        wrapper = bin_dir / command
        wrapper.write_text(_wrapper_text(module), encoding="utf-8")
        wrapper.chmod(0o755)
        (man_dir / f"{command}.1").write_text(
            _manual_text(command),
            encoding="utf-8",
        )

    source_commit_file = PROJECT_ROOT / "debian" / "source-commit"
    source_commit = "unavailable"
    if source_commit_file.is_file():
        candidate = source_commit_file.read_text(encoding="ascii").strip()
        if candidate and not any(character.isspace() for character in candidate):
            source_commit = candidate
    metadata = {
        "debian_version": os.environ.get(
            "DEB_VERSION",
            f"{project_version(PROJECT_ROOT)}-2",
        ),
        "product": "ai-presence-monitor",
        "source_commit": source_commit,
        "source_dirty": False,
        "source_package": True,
        "version": project_version(PROJECT_ROOT),
    }
    (target / "build-info.json").write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n",
        encoding="ascii",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate deterministic Debian wrappers, manuals and metadata."
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    generate_assets(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
