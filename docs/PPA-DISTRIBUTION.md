# Launchpad PPA Distribution

## Purpose

This runbook publishes AI Presence Monitor through APT for supported Ubuntu
releases and compatible Linux Mint bases. A PPA is the recommended first
package-manager channel because the current product is already validated as a
Debian package and depends on host integration that is unsuitable for a
sandbox-first store.

The repository prepares unsigned source artifacts. Creating a Launchpad
account, accepting its terms, uploading an OpenPGP public key, creating a PPA,
signing and uploading are external operator actions. Never place a private key,
passphrase, `.env`, webhook, bot token or runtime database in this repository.

## Supported Series

The initial staging matrix is:

| Product | Ubuntu base | PPA series |
|---|---|---|
| Ubuntu 22.04 | 22.04 | `jammy` |
| Linux Mint 21 | 22.04 | `jammy` |
| Ubuntu 24.04 | 24.04 | `noble` |
| Linux Mint 22 | 24.04 | `noble` |

Debian 12 remains covered by the standalone `.deb`. Launchpad PPAs build for
Ubuntu and are not an official Debian distribution channel.

## One-Time Operator Preparation

1. Create or confirm the Launchpad account that will own the PPA.
2. Create an OpenPGP signing key locally if no suitable maintained key exists.
3. Upload only the public key to the Ubuntu keyserver and associate it with the
   Launchpad account.
4. Create separate staging and stable PPAs. Suggested names are
   `ai-presence-monitor-staging` and `ai-presence-monitor`.
5. Record the complete fingerprint in private operator records. Do not use a
   short key ID and do not commit the fingerprint as an authorization token.

Official references:

- [Create and use a PPA](https://help.launchpad.net/Packaging/PPA)
- [Upload a source package](https://help.launchpad.net/Packaging/PPA/Uploading)
- [Ubuntu packaging setup](https://documentation.ubuntu.com/project/contributors/setup/set-up-for-ubuntu-development/)

Install local packaging tools:

```bash
sudo apt install build-essential debhelper devscripts dput lintian
```

## Prepare a Series-Specific Candidate

PPA versions must be newer than the existing standalone `0.15.2-1` package.
Prepare each Ubuntu series on a dedicated packaging branch or disposable
worktree. Do not edit an already tagged release.

For Ubuntu 22.04 and Linux Mint 21:

```bash
dch --newversion '0.15.2-2~jammy1' \
  --distribution jammy \
  'Build the validated 0.15.2 source for Ubuntu 22.04.'
```

For Ubuntu 24.04 and Linux Mint 22:

```bash
dch --newversion '0.15.2-2~noble1' \
  --distribution noble \
  'Build the validated 0.15.2 source for Ubuntu 24.04.'
```

Review and commit the changelog. The source builder refuses a dirty repository:

```bash
version="$(dpkg-parsechangelog -S Version)"
python3 scripts/build_debian_source.py \
  --output "$PWD/dist/source-$version"
cd "dist/source-$version"
sha256sum -c SHA256SUMS
```

The generated manifest must report the expected clean source commit and
`signed: false`. The source package contains `.dsc`, `.orig.tar.gz`, Debian
tarball, build-info and source changes files. It contains tracked source only;
private runtime files are rejected.

## Inspect and Sign

Run source-package checks before signing:

```bash
lintian --pedantic ai-presence-monitor_*_source.changes
dscverify ai-presence-monitor_*.dsc
```

`dscverify` will report an unsigned package before signing. Sign only after the
checksums, version, distribution and source commit have been reviewed:

```bash
debsign -k'FULL_OPENPGP_FINGERPRINT' \
  ai-presence-monitor_*_source.changes
dscverify ai-presence-monitor_*.dsc
```

The passphrase must be entered through the local GPG agent. Do not place it in
shell history, environment variables, command arguments, `.env` or CI secrets.

## Upload to Staging

An upload is an external publication and requires explicit authorization for
that exact PPA, series and version:

```bash
dput ppa:LAUNCHPAD_ACCOUNT/ai-presence-monitor-staging \
  ai-presence-monitor_*_source.changes
```

Launchpad acceptance is not build success. Wait for the source to be accepted
and every requested architecture-independent build to finish. Review the build
log and published binaries before installation testing.

For the first upload to a new PPA, also wait for Launchpad to generate the
archive signing key and publish the first series. Build success can precede
repository publication. Prepare later series with `dpkg-buildpackage -S -sd`
so their source changes reference the already published upstream tarball
instead of uploading duplicate `.orig.tar.gz` bytes. Do not submit a diff-only
series until the first source is accepted and its upstream tarball is available
to the archive.

The later-series `.dsc` must reference the exact checksum of the upstream
tarball already stored by Launchpad. Equivalent source trees are insufficient:
archive timestamps or metadata can produce different tarball bytes. Reuse the
canonical first-series `.orig.tar.gz` while rebuilding the later-series source,
then compare its SHA-256 with the `.dsc` entry before signing and uploading. If
Launchpad reports that the same-version `.orig.tar.gz` already exists with
different contents, do not incrementally retry the rejected upload; rebuild the
series delta against the canonical tarball.

## Staging E2E

Use a disposable Ubuntu or Linux Mint VM. First record the system and current
state:

```bash
. /etc/os-release
printf '%s %s\n' "$ID" "$VERSION_ID"
dpkg-query -W ai-presence-monitor 2>/dev/null || true
```

Add the staging PPA and install:

```bash
sudo add-apt-repository \
  ppa:LAUNCHPAD_ACCOUNT/ai-presence-monitor-staging
sudo apt update
sudo apt install ai-presence-monitor
apt-cache policy ai-presence-monitor
ai-presence --version
```

Then validate:

```bash
ai-presence schema-status --json
ai-presence doctor --json --strict
systemctl --user status ai-presence-monitor.service --no-pager
systemctl --user status ai-presence-reply-observer.service --no-pager
systemctl --user status ai-presence-prompt-rule-observer.service --no-pager
```

Services are user choices and may legitimately be disabled. A package install
must not enable them, create an `.env`, initialize a database, install hooks or
start automation.

Publish a higher staging revision and prove:

```bash
sudo apt update
apt list --upgradable 2>/dev/null | grep ai-presence-monitor
sudo apt upgrade ai-presence-monitor
ai-presence --version
```

Confirm that the existing `.env`, control profiles, SQLite database, hooks and
service enablement state are unchanged. Finally test removal:

```bash
sudo apt remove ai-presence-monitor
test ! -e /usr/bin/ai-presence
```

User configuration and data must remain after ordinary removal.

## Stable Promotion

Promote only the exact staging source and binaries that passed the E2E. Use
Launchpad package copying where possible instead of rebuilding unrelated source.
Update `INSTALL-DEB.md`, the root README files and release notes only after the
stable PPA actually exists and its install commands have been verified.

The verified stable PPA is:

```bash
sudo add-apt-repository ppa:josueamaral15/ai-presence-monitor
sudo apt update
sudo apt install ai-presence-monitor
```

Hosted run
[`46407075583`](https://github.com/JosueAmaral15/ai-presence-monitor/actions/runs/46407075583)
installed the exact `0.15.2-3~jammy1` and `0.15.2-3~noble1` revisions on clean
Ubuntu 22.04 and 24.04 runners. It verified CLI version, fresh-user read-only
diagnostics, absence of implicit `.env`, SQLite database and Codex hooks, and
clean removal. The reusable manual workflow is `PPA smoke`.

Do not describe the PPA as official Ubuntu or Debian archive inclusion. It is a
project-maintained repository hosted by Launchpad.

## Rollback

Published versions are immutable. Never replace a published artifact with
different bytes. If a candidate is defective:

1. stop copying it to additional series or the stable PPA;
2. disable the PPA entry on affected test machines if immediate containment is
   necessary;
3. restore the last known-good application source;
4. publish it with a higher Debian revision, such as
   `0.15.2-3~ubuntu24.04.1`;
5. repeat install, upgrade, schema, service and removal checks.

Package rollback must not delete or downgrade user databases without a
separately reviewed migration and backup procedure.
