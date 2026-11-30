#!/usr/bin/env bash
set -euo pipefail

channel="${1:-}"
expected_version="${2:-}"

case "$channel" in
    stable)
        ppa="ppa:josueamaral15/ai-presence-monitor"
        ;;
    staging)
        ppa="ppa:josueamaral15/ai-presence-monitor-staging"
        ;;
    *)
        printf 'Usage: %s {stable|staging} EXPECTED_DEBIAN_VERSION\n' "$0" >&2
        exit 2
        ;;
esac

if [[ ! "$expected_version" =~ ^[0-9A-Za-z.+:~_-]+$ ]]; then
    printf 'Invalid expected Debian version: %s\n' "$expected_version" >&2
    exit 2
fi

if [[ "$(id -u)" -ne 0 ]]; then
    printf 'This smoke test must run as root inside a disposable runner.\n' >&2
    exit 2
fi

. /etc/os-release
case "${VERSION_CODENAME:-}" in
    jammy|noble) ;;
    *)
        printf 'Unsupported Ubuntu series: %s\n' "${VERSION_CODENAME:-unknown}" >&2
        exit 2
        ;;
esac

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install --yes --no-install-recommends ca-certificates software-properties-common
add-apt-repository --yes "$ppa"
apt-get update

candidate="$(apt-cache policy ai-presence-monitor | awk '/Candidate:/{print $2}')"
if [[ "$candidate" != "$expected_version" ]]; then
    printf 'Expected candidate %s, found %s in %s (%s).\n' \
        "$expected_version" "$candidate" "$ppa" "$VERSION_CODENAME" >&2
    exit 1
fi

apt-get install --yes --no-install-recommends \
    "ai-presence-monitor=$expected_version"
installed="$(dpkg-query -W -f='${Version}' ai-presence-monitor)"
test "$installed" = "$expected_version"

upstream_version="${installed%%-*}"
cli_version="$(ai-presence --version)"
printf 'Installed revision: %s; CLI: %s\n' "$installed" "$cli_version"
test "$cli_version" = "ai-presence $upstream_version"

test_root="$(mktemp -d)"
test_home="$test_root/home"
config_home="$test_home/.config"
state_home="$test_home/.local/state"
install -d -m 0755 "$test_home" "$config_home" "$state_home"
chown -R nobody:nogroup "$test_root"

run_as_fresh_user() {
    runuser -u nobody -- env \
        HOME="$test_home" \
        XDG_CONFIG_HOME="$config_home" \
        XDG_STATE_HOME="$state_home" \
        PRESENCE_ENV_FILE="$config_home/ai-presence-monitor/.env" \
        "$@"
}

schema_status=0
run_as_fresh_user ai-presence schema-status --json >"$test_root/schema.json" || \
    schema_status=$?
doctor_status=0
run_as_fresh_user ai-presence doctor --json >"$test_root/doctor.json" || \
    doctor_status=$?
printf 'Fresh diagnostic exits: schema=%s doctor=%s\n' \
    "$schema_status" "$doctor_status"
test "$schema_status" -eq 1
test "$doctor_status" -eq 0

python3 - "$test_root/schema.json" "$test_root/doctor.json" <<'PY'
import json
import sys

schema = json.load(open(sys.argv[1], encoding="utf-8"))
doctor = json.load(open(sys.argv[2], encoding="utf-8"))
assert schema["database_exists"] is False, schema
assert schema["migration_status"] == "missing", schema
assert schema["healthy"] is False, schema
assert doctor["version"], doctor
PY
printf 'Fresh diagnostics are structured and read-only.\n'

test ! -e "$config_home/ai-presence-monitor/.env"
test ! -e "$config_home/ai-presence-monitor/presence.db"
test ! -e "$state_home/ai-presence-monitor/presence.db"
test ! -e "$test_home/.codex/config.toml"

apt-get remove --yes ai-presence-monitor
test ! -e /usr/bin/ai-presence
test ! -e /usr/lib/python3/dist-packages/ai_presence_monitor

printf 'PPA smoke passed: %s %s from %s\n' \
    "$VERSION_CODENAME" "$expected_version" "$ppa"
