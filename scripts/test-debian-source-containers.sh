#!/usr/bin/env bash
set -euo pipefail

project_root="$(git rev-parse --show-toplevel)"
if [[ -n "$(git -C "$project_root" status --porcelain=v1 --untracked-files=all)" ]]; then
    printf 'Debian source matrix requires a clean commit.\n' >&2
    exit 2
fi

temporary="$(mktemp -d)"
trap 'rm -rf -- "$temporary"' EXIT HUP INT TERM
archive="$temporary/source.tar"
git -C "$project_root" archive --format=tar HEAD >"$archive"

images=(
    "debian:12-slim"
    "ubuntu:22.04"
    "ubuntu:24.04"
)

for image in "${images[@]}"; do
    printf '==> source build on %s\n' "$image"
    docker run --rm \
        --mount "type=bind,src=$archive,dst=/tmp/source.tar,readonly" \
        "$image" \
        sh -eu -c '
            export DEBIAN_FRONTEND=noninteractive
            apt-get update
            apt-get install -y --no-install-recommends \
                build-essential debhelper dpkg-dev lintian python3
            mkdir -p /tmp/source
            tar -xf /tmp/source.tar -C /tmp/source
            cd /tmp/source
            dpkg-buildpackage -b -us -uc
            package="$(find /tmp -maxdepth 1 -name "ai-presence-monitor_*_all.deb" -print -quit)"
            test -n "$package"
            lintian "$package"
            apt-get install -y --no-install-recommends "$package"
            test "$(dpkg-query -W -f="\${Status}" ai-presence-monitor)" = "install ok installed"
            package_version="$(dpkg-query -W -f="\${Version}" ai-presence-monitor)"
            upstream_version="${package_version%%-*}"
            test "$(ai-presence --version)" = "ai-presence $upstream_version"
            autopkgtest_home="$(mktemp -d)"
            export HOME="$autopkgtest_home"
            export XDG_CONFIG_HOME="$HOME/.config"
            export XDG_STATE_HOME="$HOME/.local/state"
            mkdir -p "$XDG_CONFIG_HOME/ai-presence-monitor"
            cp /usr/share/ai-presence-monitor/.env.example \
                "$XDG_CONFIG_HOME/ai-presence-monitor/.env"
            chmod 600 "$XDG_CONFIG_HOME/ai-presence-monitor/.env"
            ai-presence init
            ai-presence schema-status --json >/tmp/schema.json
            python3 -c "import json; data=json.load(open(\"/tmp/schema.json\")); assert data[\"healthy\"]"
            apt-get remove -y ai-presence-monitor
            test ! -e /usr/bin/ai-presence
            test ! -e /usr/lib/python3/dist-packages/ai_presence_monitor
        '
done

printf 'Debian source package matrix passed: %s\n' "${images[*]}"
