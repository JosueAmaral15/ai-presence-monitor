# Linux Release Process

## Candidate Requirements

Use a dedicated task branch from current `develop`. The root `README.md`
remains English. Release code, runtime constant and documentation must identify
the same semantic version.

The release builder refuses a dirty worktree by default and binds the bundle to
the exact Git commit. `--allow-dirty` exists only for development validation;
such a bundle records `source_dirty=true` and the normal verifier rejects it.

## Local Candidate Gate

From a clean candidate commit:

```bash
version="$(python3 -c 'from pathlib import Path; from scripts.release_lib import project_version; print(project_version(Path.cwd()))')"
./scripts/release-gate.sh "$PWD/dist/release-$version"
```

This executes:

1. compilation, full tests, coverage, Ruff, mypy, shell syntax, package build
   and diff checks;
2. tests on locally installed Python 3.10, 3.11 and 3.12;
3. a clean wheel and sdist build without package-index access;
4. release manifest and SHA-256 generation;
5. offline verification in a fresh virtual environment and temporary home;
6. executable mode and Bash syntax verification for `start-tray.sh`;
7. two-project identity isolation.
8. Debian package metadata, checksum, maintainer-script and isolated CLI/schema
   verification.
9. Apache-2.0 licence, third-party notices and reproducible alarm provenance
   assets.

For a Linux candidate that includes the `.deb`, also run `lintian` and the
disposable distribution matrix against the exact clean artifact:

```bash
deb="$PWD/dist/release-$version/ai-presence-monitor_${version}-1_all.deb"
lintian --display-info --display-experimental "$deb"
./scripts/test-deb-containers.sh "$deb"
```

The matrix must pass installation, CLI, schema, doctor and removal on Debian
12, Ubuntu 22.04 and Ubuntu 24.04. It is not evidence for tray, user systemd,
Codex GUI, X11/Wayland or suspend/resume behavior.

For a candidate that changes Debian source packaging, build and inspect the
binary package independently from the standalone builder:

```bash
dpkg-buildpackage -b -us -uc
lintian --pedantic ../ai-presence-monitor_*_amd64.changes
```

After committing the exact candidate, build the unsigned source upload set:

```bash
version="$(dpkg-parsechangelog -S Version)"
python3 scripts/build_debian_source.py \
  --output "$PWD/dist/source-$version"
cd "dist/source-$version"
sha256sum -c SHA256SUMS
```

Run `scripts/test-debian-source-containers.sh` from that clean commit. Signing,
PPA creation and upload remain separate external actions governed by
`PPA-DISTRIBUTION.md`; an unsigned local source package is not a publication.

The output directory must not already exist. This prevents stale artifacts
from being mixed into a release bundle.

## Hosted CI

The `Quality` workflow defines Ubuntu jobs for Python 3.10, 3.11 and 3.12 plus
an independent Debian-source binary build and `lintian` job. Windows is manual,
experimental and non-blocking. A zero-step failure caused by account billing is
an external non-pass, not test evidence.

A Linux prerelease may bypass that external gate only through a new,
version-specific documented user decision after all local and real integration
gates pass. The release notes must disclose the missing hosted evidence. A
stable public release cannot use this exception, and an exception for one
prerelease never covers a later release.

## Operational Gate

Preserve the authentic prior wheel and record its checksum. Run the updater
dry-run before requesting authorization. A real gate must prove:

- upgrade from the installed prior version;
- schema and doctor health;
- original service-state restoration;
- controls and hooks preserved;
- one manual rollback with database restoration;
- final upgrade back to the candidate;
- any release-required external integration with unique correlation.

Do not retry uncertain transactions or input. Do not tag while the machine is
left on the rollback version.

## Promotion and Tag

After every gate passes on the exact candidate:

```bash
git switch develop
git merge --ff-only TASK_BRANCH
git push origin develop

git switch main
git merge --ff-only develop
git push origin main

version="$(python3 -c 'from pathlib import Path; from scripts.release_lib import project_version; print(project_version(Path.cwd()))')"
git tag -a "v$version" -m "AI Presence Monitor $version"
git push origin "v$version"
```

Create a canonical archive containing the complete verified bundle directory
and publish a separate SHA-256 sidecar for that archive. This preserves the
required `.env.example` filename; GitHub renames a leading-dot file when it is
uploaded individually. Users must verify the sidecar, extract the archive, then
run both `sha256sum -c SHA256SUMS` and `python3 verify_release.py .` inside it.
The sidecar must contain only the archive basename, never a build-machine path,
and must pass from a fresh directory containing only the downloaded pair.

Individual bundle files may be attached as supplementary assets, but they are
not the canonical downloadable set. Do not attach a real `.env`, SQLite
databases, control state, service logs or local backup manifests. After upload,
download the canonical archive into a fresh directory and repeat both checksum
layers and the isolated verifier.

Confirm the release tag, main commit and `release-manifest.json` source commit
agree at publication before declaring the release complete.

Starting with 0.10.4, the complete Linux bundle includes `start-tray.sh`. The
verifier rejects a launcher that is missing, not owner-executable or invalid
Bash. PySide6 remains an optional external dependency and is not vendored in
the base bundle.

Starting with 0.13.0, it also includes the `.deb`, its SHA-256 sidecar,
`verify_deb.py`, the Apache-2.0 licence, third-party notices and reproducible
alarm provenance files. The package is supplementary to the canonical complete
archive and does not perform user configuration during installation.
