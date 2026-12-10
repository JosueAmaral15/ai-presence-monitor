# Ubuntu-on-Termux Encrypted Sync E2E

## Purpose

An Android phone running Ubuntu inside Termux can act as the second independent
physical Linux-capable device for AI Presence Monitor encrypted synchronization.
It can validate device identity, pairing, HTTPS relay transport, encrypted chat
merge, restart recovery, duplicate retry and peer or relay-credential
revocation.

It does **not** validate the desktop tray, systemd user services, `.deb`
installation, Codex GUI control or desktop notifications. Those remain desktop
Linux gates.

## Security Boundaries

- Keep identity, peer, relay-profile and journal files inside Ubuntu's private
  home. Never place them under `/sdcard`, `/storage/emulated` or another Android
  shared-storage path.
- Do not send passphrases, invitations or relay bearer credentials through
  Discord or paste them into issue reports.
- Use a trusted HTTPS relay. The relay stores ciphertext and minimal routing
  metadata, but TLS termination, host hardening and backups are deployment
  responsibilities.
- Treat a pairing invitation and a newly issued relay credential as temporary
  bearer secrets. Remove their transfer files after both ends are configured;
  revoke credentials when a device is lost or retired.

## Phone Preparation

Inside the Ubuntu environment, install a supported Python and build support:

```bash
apt update
apt install python3 python3-venv python3-pip git build-essential libffi-dev
```

Clone or transfer the same reviewed AI Presence Monitor revision used by the
PC. Create an isolated environment and install the synchronization extra:

```bash
python3 -m venv "$HOME/.venvs/ai-presence-monitor"
"$HOME/.venvs/ai-presence-monitor/bin/pip" install --upgrade pip
"$HOME/.venvs/ai-presence-monitor/bin/pip" install '.[sync]'
```

Run the read-only preflight:

```bash
ai-presence sync-device-preflight --json
```

Proceed only when `one_shot_sync_supported` is `true`, `blockers` is empty and
`private_state_path` is inside the private Ubuntu home. Termux limitations in
the report are expected and must not be interpreted as desktop validation.

## Relay Operator Preparation

The repository provides the WSGI application and private state stores, not a
public listener or TLS terminator. On the trusted relay host, initialize an
absolute private state path:

```bash
ai-presence init-sync-relay-server \
  --relay-state-dir /srv/ai-presence-relay \
  --authorize-once
```

Set `AI_PRESENCE_RELAY_STATE_DIR` to that same absolute path and deploy
`ai_presence_monitor.sync_relay_server.create_relay_application_from_environment()`
as the application factory behind a production WSGI server and trusted HTTPS
boundary. The proxy must set
`wsgi.url_scheme=https` from the trusted connection and must not trust a
client-supplied forwarded scheme. Apply host firewalling, process isolation,
request limits, monitoring and backups before using real credentials.

For each already-created device identity, issue one credential to a new private
file. This command never prints the token:

```bash
ai-presence issue-sync-relay-credential \
  --relay-state-dir /srv/ai-presence-relay \
  --device-id DEVICE_ID \
  --label 'Josue phone' \
  --output /root/private-transfer/phone-relay.token \
  --authorize-once
```

Enter the token through the non-echoing prompt of `configure-sync-relay` on the
matching device. Do not pass it as an argument. After configuration is verified,
remove the temporary transfer file. Removing a client profile does not revoke
the server credential.

## Bounded Physical E2E

1. Run the preflight on the PC and phone and retain sanitized reports.
2. Create one identity per device and exchange one-time pairing artifacts over
   an independently verified private channel.
3. Compare the pairing code on both physical screens before approving trust.
4. Configure one distinct relay credential and encrypted relay profile per
   device.
5. Enqueue one unique marker from the exact PC project and Codex session.
6. Run one authorized `sync-once` cycle on each device and inspect only the
   resulting local conversation metadata and expected marker.
7. Interrupt one transfer, retry it, and prove that the merge remains
   idempotent with no duplicate message.
8. Revoke the phone peer locally and its relay credential on the relay. Prove a
   later transfer is rejected.

The E2E is complete only when all eight steps have recorded evidence. A relay
upload acknowledgement proves transport, not that Codex processed an input.

## Revocation

Revoke the server credential with its sanitized credential ID:

```bash
ai-presence revoke-sync-relay-credential \
  --relay-state-dir /srv/ai-presence-relay \
  --credential-id CREDENTIAL_ID \
  --authorize-once
```

Then revoke the peer locally on every remaining trusted device. Preserve the
relay and journal databases for audit; do not delete active SQLite files to
simulate revocation.
