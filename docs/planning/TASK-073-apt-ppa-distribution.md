# Task 073 - APT and PPA Distribution

## Goal

Turn the validated standalone Debian artifact into a policy-oriented Debian
source package that can be built by Launchpad and consumed through APT on
supported Ubuntu and Linux Mint systems. Preserve the existing standalone
`.deb` release path until repository upgrades have passed an isolated E2E.

## Current State

- Version `0.15.2` has a validated architecture-independent `.deb`.
- Debian 12, Ubuntu 22.04 and Ubuntu 24.04 installation matrices pass for the
  standalone artifact.
- The project contains a validated unsigned Debian source package, but no
  signed repository metadata or Launchpad PPA has been published.
- External publication, account creation, key upload and namespace reservation
  remain operator actions and require separate explicit authorization.

## Phase 1 - Source Package

1. Add Debian source metadata under `debian/` with debhelper compatibility,
   Apache-2.0 copyright data and explicit runtime dependencies.
2. Install the Python package, fixed command wrappers, launcher, example
   configuration and operator documentation without downloading dependencies
   during the package build.
3. Add an `autopkgtest` smoke test covering version discovery, initialization,
   schema inspection and bounded diagnostics.
4. Add a deterministic source-package builder that creates the upstream
   tarball and unsigned `.dsc`, Debian tarball, build-info and changes files
   from an exact clean commit.

## Phase 2 - Validation

1. Add static tests that keep Debian metadata, project version, command entry
   points and supported Python range aligned.
2. Build the binary package through `dpkg-buildpackage`, independently from the
   existing custom `.deb` builder.
3. Run `lintian` and isolated install, initialization, schema, doctor, upgrade
   and removal checks.
4. Exercise source-built packages on Debian 12, Ubuntu 22.04 and Ubuntu 24.04.
5. Retain the standalone package matrix as a regression gate until APT
   repository delivery is proven.

## Phase 3 - Staging PPA Runbook

1. Document Launchpad account, OpenPGP public-key and PPA prerequisites without
   collecting or storing private-key material in the repository.
2. Document signing with `debsign`, upload with `dput`, build-status inspection
   and package installation from a staging PPA.
3. Define an E2E that publishes a second package revision and proves normal
   `apt upgrade`, configuration preservation and clean removal.
4. Define rollback as publishing a newer Debian revision containing the last
   known-good application version; never rewrite an already published version.

## Phase 4 - Stable Channels

1. Promote the exact source package from staging to a stable PPA only after all
   local, hosted and installed-package gates pass.
2. Prepare TestPyPI and PyPI for the base CLI with Trusted Publishing; document
   that Python packaging does not install the system integration.
3. Treat Debian archive sponsorship, Fedora COPR/RPM, Arch AUR and Snap classic
   review as independent later tasks with their own platform matrices.

## Phase 5 - Remote Stable-PPA Verification

1. Add a manually dispatched GitHub Actions workflow with explicit PPA channel
   and expected-version inputs. Keep it read-only and reject unknown channels.
2. Test Ubuntu 22.04 and Ubuntu 24.04 independently, install through APT and
   require the exact expected Debian revision for each series.
3. Verify the CLI version, fresh-user fail-closed diagnostics, absence of
   implicit private state and clean package removal.
4. Use the hosted result to distinguish a workstation routing failure from an
   unpublished or invalid stable archive. Do not convert a failed publication
   check into a release success.

## Gates

- repository and generated source trees contain no `.env`, token, webhook,
  private key or private runtime database;
- `dpkg-buildpackage` builds from source without network access;
- `lintian`, unit tests, quality gate and Python matrix pass;
- source-built package passes the Debian/Ubuntu container matrix;
- staging PPA installs and upgrades through APT on real or disposable Ubuntu
  and Linux Mint systems;
- package version, source commit, tag and publication artifacts are traceable;
- stable PPA publication receives explicit authorization at the external
  boundary.
- the stable PPA exposes the exact tested revisions to clean Jammy and Noble
  runners before its public install commands replace the standalone `.deb`
  guidance.

## Rollback

Before external publication, rollback is deletion of generated artifacts and
reversion of this task branch. After a PPA upload, published versions are
immutable: disable the affected PPA entry if necessary and publish a higher
Debian revision built from the last known-good source. User configuration and
SQLite data must not be removed by package rollback or ordinary uninstall.

## Operator Inputs

The operator will eventually need to provide or confirm:

- a Launchpad account and accepted Launchpad terms;
- the public fingerprint of a locally controlled OpenPGP signing key;
- the desired staging and stable PPA names;
- the maintainer name and email used for signed uploads;
- explicit authorization for each external upload.

The private signing key, passphrase, `.env` and service credentials must never
be sent to an AI-worker, committed or written into build scripts.

## Local Validation Record

On 2026-11-29, the full quality gate passed 417 direct and coverage tests with
87% total coverage, Ruff, mypy, shell syntax, Python package construction and
diff checks. After adding the final safe-archive regression, Python 3.10, 3.11
and 3.12 each passed 418 tests.

The clean source builder produced an unsigned upstream tarball, Debian tarball,
`.dsc`, source build-info and source changes set with valid checksums and the
exact source commit in its manifest. Extraction followed by an independent
`dpkg-buildpackage` rebuild passed. The source package was then built,
installed through APT, initialized at schema 4 and removed in disposable
Debian 12, Ubuntu 22.04 and Ubuntu 24.04 containers. `lintian` reported no
findings against the supported policy baseline. The host installation was not
modified.

This evidence completes the local preparation phases. It does not prove a
Launchpad build, PPA publication, Linux Mint installation or repository-driven
upgrade. Those remain the explicit external staging E2E.

## Hosted Validation Record

GitHub Actions run
[`46252138428`](https://github.com/JosueAmaral15/ai-presence-monitor/actions/runs/46252138428)
passed on 2026-11-29 for commit
`28dd3ef574ab2671bc2585302f5c7dc62b208286`. The run covered Python 3.10,
3.11 and 3.12 and independently built and inspected the Debian binary package
from the source metadata. The experimental Windows job remained intentionally
disabled by the current Linux-only product policy.

This hosted result confirms that the committed Debian metadata builds in a
clean GitHub runner. It does not replace the staging-PPA E2E because Launchpad
signing, publication, APT installation and repository-driven upgrade use
external infrastructure and credentials that were not exercised by this run.

## Launchpad Onboarding Checkpoint

On 2026-11-29, the public Launchpad API confirmed the account
[`~josueamaral15`](https://launchpad.net/~josueamaral15). The account had no
associated OpenPGP public keys and no PPAs. The local workstation also had no
OpenPGP public or secret key and did not have `devscripts` or `dput` installed.
Non-interactive `sudo` was unavailable, so these security-sensitive operator
steps could not be completed unattended.

The operator must complete the following checkpoint before an upload:

1. install `devscripts` and `dput` through an interactive `sudo` prompt;
2. create a passphrase-protected OpenPGP signing key locally;
3. publish only its public key and associate its full fingerprint with the
   Launchpad account;
4. create `ai-presence-monitor-staging` and `ai-presence-monitor` under that
   account;
5. report completion without sharing the private key or passphrase.

After the checkpoint, the AI-worker may independently verify the public key and
PPA records, prepare series-specific signed source changes with the local GPG
agent, upload the explicitly authorized candidates, and monitor the staging
build. The operator remains responsible for entering the key passphrase when
the GPG agent requests it.

## Staging Publication Record

On 2026-11-29, Launchpad exposed the operator key fingerprint
`320805642A5039977C203C7492CF09BB0146ECD8` and the public staging and stable
PPAs. The isolated series branches produced these candidates:

- Jammy `0.15.2-2~jammy1` from commit
  `b899e96af0017bbf3379124ac0f4566c9a1ffd2d`;
- Noble `0.15.2-2~noble1` from commit
  `89c7f559c900eb8e3a577d51aee789e02b4e92a7`.

Both source sets passed checksums, manifest checks, `lintian` and direct GPG
signature verification. `dscverify` could not establish trust because the new
project key is not in the Debian Developer keyrings; direct `gpg --verify`
confirmed every signed `.dsc`, build-info and source changes file.

Jammy was accepted and published by the staging PPA. Launchpad build
[`34033724`](https://launchpad.net/~josueamaral15/+archive/ubuntu/ai-presence-monitor-staging/+build/34033724)
completed successfully. Launchpad generated repository signing fingerprint
`0EEC46C548D80EB153AF0E3D172D6DB992908F30`.

The first Noble upload was rejected because its `.dsc` referenced a separately
generated `.orig.tar.gz` whose timestamps produced different bytes from the
same-version tarball already stored by Launchpad. A diff-only upload does not
include that tarball, but its `.dsc` must still reference the archive's exact
canonical checksum. The non-`debian/` source trees were verified as identical,
then Noble was rebuilt against Jammy's canonical tarball (SHA-256
`1cc85a82689201d86e76febd85506fe8dd8b7fadc95823104be1de0a094d8446`).
Both signatures and the `.dsc` reference were verified before the one corrected
upload. Launchpad accepted source publication
[`18993003`](https://launchpad.net/~josueamaral15/+archive/ubuntu/ai-presence-monitor-staging/+sourcepub/18993003),
and Noble build
[`34034051`](https://launchpad.net/~josueamaral15/+archive/ubuntu/ai-presence-monitor-staging/+build/34034051)
completed successfully and was published.

Real staging-PPA installation, diagnostics and removal passed in disposable
Ubuntu 22.04 and 24.04 containers. A fresh user retained an uninitialized
schema and warnings for intentionally absent configuration, hooks, Codex CLI,
services and tray; the package did not create those resources implicitly.

Metadata-only upgrade candidates `0.15.2-3~jammy1` and
`0.15.2-3~noble1` reused the canonical upstream tarball and passed Launchpad
builds
[`34034211`](https://launchpad.net/~josueamaral15/+archive/ubuntu/ai-presence-monitor-staging/+build/34034211)
and
[`34034212`](https://launchpad.net/~josueamaral15/+archive/ubuntu/ai-presence-monitor-staging/+build/34034212).
APT exposed each `-3` candidate to a container held on `-2`; both real upgrades
completed and preserved the recorded SHA-256 hashes of user configuration and
database sentinels.

Launchpad's **Copy existing binaries** operation accepted both tested revisions
for the stable PPA as source publications
[`18993234`](https://launchpad.net/~josueamaral15/+archive/ubuntu/ai-presence-monitor/+sourcepub/18993234)
and
[`18993235`](https://launchpad.net/~josueamaral15/+archive/ubuntu/ai-presence-monitor/+sourcepub/18993235).
They remained `Pending` during the bounded observation period. Stable-PPA
installation and documentation promotion remained blocked until publication
completed.

On 2026-11-30, the stable package list still reported both copies as
`Pending`, although their copied binaries were built successfully. This is
well beyond Launchpad's documented usual copy-publication interval. During the
same check, this workstation timed out reaching `launchpad.net`,
`api.launchpad.net` and `ppa.launchpadcontent.net`; Canonical's public status
page did not report a current PPA outage. A manual hosted smoke workflow will
therefore query and install from the selected PPA on clean Jammy and Noble
runners. A green hosted smoke is required before stable commands are presented
as verified; a timeout or missing exact revision remains a blocked external
gate.

Rollback for this verification phase is removal of the workflow and its
documentation commit. It does not delete, recopy or mutate any Launchpad
publication. Published package versions remain immutable and recovery still
requires a higher Debian revision if the archive content is defective.

## Stable Publication Record

On 2026-11-30, the stable APT indexes exposed exact revisions
`0.15.2-3~jammy1` and `0.15.2-3~noble1`. GitHub Actions run
[`46407075583`](https://github.com/JosueAmaral15/ai-presence-monitor/actions/runs/46407075583)
installed them from `ppa:josueamaral15/ai-presence-monitor` on clean Ubuntu
22.04 and 24.04 runners. Both jobs verified the CLI version, expected
fresh-user diagnostic statuses and sanitized JSON, absence of implicit
configuration, database and Codex hooks, and clean package removal.

This closes the stable-PPA publication and installation gate. The separate
PyPI, Debian archive, COPR/RPM, AUR and Snap channels remain independent
backlog work and are not implied by this result.
