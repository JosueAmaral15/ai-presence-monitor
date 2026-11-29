from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

try:
    from .release_lib import ReleaseError, project_version
except ImportError:
    from release_lib import (  # type: ignore[import-not-found,no-redef]
        ReleaseError,
        project_version,
    )

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PACKAGE_NAME = "ai-presence-monitor"
FORBIDDEN_TRACKED_NAMES = {".env", "presence.db", "control.json"}


def build_source_package(output_dir: Path) -> list[Path]:
    output = output_dir.expanduser().resolve()
    _require_clean_repository()
    _reject_private_tracked_files()
    version = project_version(PROJECT_ROOT)
    debian_version = _debian_version()
    if not debian_version.startswith(f"{version}-"):
        raise ReleaseError(
            "Debian changelog version does not match the project version: "
            f"project={version} debian={debian_version}."
        )
    source_commit = _git_text("rev-parse", "HEAD")
    source_epoch = int(_git_text("log", "-1", "--format=%ct"))
    prefix = f"{PACKAGE_NAME}-{version}/"

    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise ReleaseError(f"Debian source output directory is not empty: {output}.")

    with tempfile.TemporaryDirectory(prefix="ai-presence-source-") as temporary:
        workspace = Path(temporary)
        source_root = workspace / f"{PACKAGE_NAME}-{version}"
        full_archive = _git_archive(prefix)
        _extract_archive(full_archive, workspace, prefix)
        source_commit_file = source_root / "debian" / "source-commit"
        source_commit_file.write_text(f"{source_commit}\n", encoding="ascii")

        upstream_archive = _git_archive(prefix, exclude_debian=True)
        orig_name = f"{PACKAGE_NAME}_{version}.orig.tar.gz"
        orig_path = workspace / orig_name
        with orig_path.open("wb") as raw:
            with gzip.GzipFile(
                filename="",
                mode="wb",
                fileobj=raw,
                mtime=source_epoch,
            ) as compressed:
                compressed.write(upstream_archive)

        _run(
            ["dpkg-buildpackage", "-S", "-us", "-uc"],
            cwd=source_root,
            env={**os.environ, "SOURCE_DATE_EPOCH": str(source_epoch)},
        )

        expected_prefix = f"{PACKAGE_NAME}_{debian_version}"
        generated = [orig_path]
        generated.extend(
            sorted(
                path
                for path in workspace.iterdir()
                if path.is_file() and path.name.startswith(expected_prefix)
            )
        )
        if not any(path.suffix == ".dsc" for path in generated):
            raise ReleaseError("dpkg-buildpackage did not produce a .dsc file.")
        copied = [Path(shutil.copy2(path, output / path.name)) for path in generated]

    checksum_path = output / "SHA256SUMS"
    checksum_path.write_text(
        "".join(
            f"{_sha256(path)}  {path.name}\n"
            for path in sorted(copied, key=lambda item: item.name)
        ),
        encoding="ascii",
    )
    manifest_path = output / "source-manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "debian_version": debian_version,
                "files": [path.name for path in sorted(copied)],
                "product": PACKAGE_NAME,
                "signed": False,
                "source_commit": source_commit,
                "source_dirty": False,
                "source_epoch": source_epoch,
                "version": version,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="ascii",
    )
    return [*copied, checksum_path, manifest_path]


def _require_clean_repository() -> None:
    status = _git_text("status", "--porcelain=v1", "--untracked-files=all")
    if status:
        raise ReleaseError("Debian source package requires a clean repository.")


def _reject_private_tracked_files() -> None:
    tracked = _git_text("ls-files").splitlines()
    forbidden = [
        name
        for name in tracked
        if PurePosixPath(name).name in FORBIDDEN_TRACKED_NAMES
    ]
    if forbidden:
        raise ReleaseError(f"Private runtime files are tracked: {forbidden}.")


def _debian_version() -> str:
    result = _run(
        ["dpkg-parsechangelog", "-S", "Version"],
        cwd=PROJECT_ROOT,
    )
    version = result.stdout.strip()
    if not version or any(character.isspace() for character in version):
        raise ReleaseError("Debian changelog version is invalid.")
    return version


def _git_archive(prefix: str, *, exclude_debian: bool = False) -> bytes:
    command = ["git", "archive", "--format=tar", f"--prefix={prefix}", "HEAD", "--", "."]
    if exclude_debian:
        command.append(":(exclude)debian")
    return _run_bytes(command, cwd=PROJECT_ROOT)


def _extract_archive(archive: bytes, destination: Path, prefix: str) -> None:
    archive_root = prefix.rstrip("/")
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as source:
        for member in source.getmembers():
            path = PurePosixPath(member.name)
            if (
                path.is_absolute()
                or ".." in path.parts
                or (
                    member.name != archive_root
                    and not member.name.startswith(prefix)
                )
                or member.isdev()
                or member.isfifo()
            ):
                raise ReleaseError(f"Git archive contains an unsafe path: {member.name}.")
        if hasattr(tarfile, "data_filter"):
            source.extractall(destination, filter="data")
        else:
            source.extractall(destination)


def _git_text(*arguments: str) -> str:
    return _run(["git", *arguments], cwd=PROJECT_ROOT).stdout.strip()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _run(
    command: list[str],
    *,
    cwd: Path,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            command,
            cwd=cwd,
            env=env,
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        detail = ""
        if isinstance(exc, subprocess.CalledProcessError):
            detail = (exc.stderr or exc.stdout or "").strip()
        raise ReleaseError(
            f"Command failed: {' '.join(command)}" + (f"\n{detail}" if detail else "")
        ) from exc


def _run_bytes(command: list[str], *, cwd: Path) -> bytes:
    try:
        result = subprocess.run(command, cwd=cwd, check=True, capture_output=True)
    except (OSError, subprocess.CalledProcessError) as exc:
        detail = ""
        if isinstance(exc, subprocess.CalledProcessError):
            detail = exc.stderr.decode("utf-8", errors="replace").strip()
        raise ReleaseError(
            f"Command failed: {' '.join(command)}" + (f"\n{detail}" if detail else "")
        ) from exc
    return result.stdout


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build an unsigned Debian source package from a clean commit."
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        files = build_source_package(args.output)
    except ReleaseError as exc:
        parser.error(str(exc))
    for path in files:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
