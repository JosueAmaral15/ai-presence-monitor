# AI Presence Monitor

[Portuguese documentation](README.pt-BR.md)

AI Presence Monitor is a local worker-presence monitor for AI coding agents.
It records lifecycle and activity evidence in SQLite, evaluates configurable
inactivity protocols, and sends alerts through Discord and optionally Telegram.

The project also provides:

- passive Codex activity observation through hooks;
- bounded Codex diagnostic evidence from recognized hooks and sanitized
  account-limit polling, without changing presence clocks;
- bounded Linux process, local-route, resume-gap, and user-service evidence
  through an explicit read-only observer;
- deterministic cause diagnosis with confidence and one correlated incident
  per worker, without notification or recovery side effects;
- one-shot, semantically deduplicated Discord notifications for diagnostic
  incidents, isolated from alarms, input, and recovery;
- an explicitly authorized, local native-only, one-shot recovery command for
  narrowly eligible closed or crashed Codex incidents;
- per-project and per-session worker identities;
- work-hour alert policies;
- remote Discord questions routed to the originating Codex session, with
  store-only and guarded GUI alternatives;
- direct Codex session input through `codex queue`, without taking over the
  user's mouse or keyboard;
- an optional system tray for automation permissions, local/remote input, and
  opt-in deduplicated desktop notifications;
- persistent per-worker prompt rules based on arming, last activity, canonical
  yellow/orange/red inactivity, optional Codex usage availability and bounded
  repetition through native Codex input;
- immediate `continue` input with native-first transport and guarded GUI fallback;
- one-shot red alerts with a bounded local alarm;
- stable Linux operational adapters, with preserved Windows adapters behind an
  explicit experimental opt-in.
- transactional local-wheel upgrades with a private manifest, SQLite snapshot,
  service-state preservation, and deterministic rollback.

## Presence Protocols

### Protocol 1: periodic public check-in

The AI worker must publicly signal that it is still working every five minutes.
The point channel receives these heartbeat messages.

Alert thresholds:

- yellow: 7 minutes without a new signal;
- orange: 15 minutes without a new signal;
- red: 30 minutes without a new signal.

### Protocol 2: lifecycle plus observed activity

The AI worker publicly signals only when work starts and finishes. During the
task, silent `touch` events or Codex hooks update the local activity clock
without posting to the point channel.

Alert thresholds:

- yellow: 5 minutes without activity;
- orange: 10 minutes without activity;
- red: 15 minutes without activity.

Yellow and orange alerts may repeat at a configured interval. A red alert is
sent only once per continuous inactivity episode. A valid `start`, `heartbeat`,
`touch`, or Codex observation rearms red alerts for a future episode.

## Documentation

Operational documentation includes an English first-run guide and detailed
Portuguese references:

- [Documentation index](docs/INDEX.md)
- [Getting started on Linux](docs/GETTING-STARTED.md)
- [Tool usage for humans and AI workers](docs/USO-COMO-FERRAMENTA.md)
- [Environment setup](docs/CONFIGURANDO-ENV.md)
- [Environment and architecture guide](docs/ENVIRONMENT-GUIDE.md)
- [Integrated Codex continue command](docs/CONTINUE-CODEX.md)
- [System tray and native Codex input](docs/SYSTEM-TRAY-NATIVE-INPUT.md)
- [AI worker command protocol](docs/AI-WORKER-COMMAND-PROTOCOL.md)
- [Codex App Server probe and account-limit observer](docs/CODEX-APP-SERVER-PROBE.md)
- [Portability](docs/PORTABILIDADE.md)
- [Remote Discord responses](docs/RESPOSTAS-REMOTAS-DISCORD-CODEX.md)
- [Security checklist](docs/security/SECURITY.md)
- [Rollback procedures](docs/rollback/ROLLBACK.md)
- [Transactional upgrade and rollback](docs/TRANSACTIONAL-UPGRADE.md)
- [Linux installation and multi-project use](docs/INSTALL-LINUX.md)
- [Support and compatibility](docs/SUPPORT.md)
- [Private release process](docs/RELEASING.md)

The Portuguese version of this README is preserved in
[README.pt-BR.md](README.pt-BR.md).

## Requirements

- Python 3.10, 3.11, or 3.12;
- Linux for the supported runtime in this release;
- on Linux: `/proc`, GNU `timeout`, and optionally systemd/X11/`xdotool`/`xclip`;
- Windows adapters remain in the package but are experimental and disabled by
  default through `PRESENCE_EXPERIMENTAL_WINDOWS_ENABLED=false`.

Linux has no third-party runtime Python dependency. Experimental Windows
installations include the platform-neutral `tzdata` package because the
standard library does not ship the IANA time-zone database there.

The system tray is optional on both platforms and uses PySide6. Native Codex
input requires an installed Codex CLI that provides `codex queue`.

The tray's **Enable desktop notifications** action is disabled by default and
persists globally. When enabled, it reports new task lifecycle events, Codex
turn-end hooks, inactivity alerts, Discord question/reply states, and prompt
rule outcomes. Durable SQLite cursors prevent restart replay. Transport start
is never described as proof that Codex interpreted a message.

## Installation

Ubuntu 22.04/24.04 and compatible Linux Mint releases can install the verified
stable package from the project-maintained Launchpad PPA:

```bash
sudo add-apt-repository ppa:josueamaral15/ai-presence-monitor
sudo apt update
sudo apt install ai-presence-monitor
ai-presence --version
```

The stable PPA is verified on Jammy and Noble and provides normal APT update
discovery. It is maintained by this project and is not an official Ubuntu or
Debian archive package. See the [Debian and PPA guide](docs/INSTALL-DEB.md).

AI Presence Monitor 0.15.10 is prepared as a checksummed Linux release
bundle. Verify the archive sidecar and extracted bundle before installation:

```bash
sha256sum -c SHA256SUMS
python3 verify_release.py .
./install-linux.sh --wheel ./ai_presence_monitor-0.15.10-py3-none-any.whl
ai-presence --version
```

The installer creates a dedicated per-user virtual environment, preserves an
existing private configuration, initializes SQLite, and does not silently
install services, hooks, tray startup, or automation permissions. See the
[Linux installation guide](docs/INSTALL-LINUX.md) for prerequisites,
multi-project use, optional components, and upgrade procedures.

The same bundle includes an `Architecture: all` Debian package for Debian 12,
Ubuntu 22.04/24.04 and compatible Linux Mint releases:

```bash
sha256sum -c ai-presence-monitor_0.15.10-1_all.deb.sha256
sudo apt install ./ai-presence-monitor_0.15.10-1_all.deb
/usr/bin/ai-presence --version
```

It does not create user configuration, enable services, install hooks or grant
automation permissions. The standalone package remains the Debian 12 and
offline installation path.

Install PySide6 into the dedicated environment from a trusted source when the
optional desktop controls are needed:

```bash
"$HOME/.local/share/ai-presence-monitor/venv/bin/pip" install PySide6
"$HOME/.local/share/ai-presence-monitor/venv/bin/ai-presence" tray --check
"$HOME/.local/share/ai-presence-monitor/venv/bin/ai-presence" tray
```

From an extracted 0.10.4-or-newer Linux bundle or a source checkout on Linux
Mint, the executable root launcher starts the icon in the current graphical
session without keeping a terminal open:

```bash
./start-tray.sh
```

It is safe to run again: an existing launcher-managed or direct tray process
is detected instead of starting a duplicate. A desktop notification reports
the result when `notify-send` is available.

Verify the installed product and inspect local health without printing secret
values or modifying the database:

```bash
ai-presence --version
ai-presence schema-status
ai-presence doctor
ai-presence doctor --json
ai-presence doctor --strict
```

`schema-status` opens an existing SQLite database read-only. `doctor` checks
the runtime, configuration permissions, schema/integrity, controls, Codex
hooks and queue support, Linux user services, and tray autostart. Warnings are
informational by default; `--strict` returns a nonzero status for warnings.

For a future Linux package upgrade, preserve the currently installed
wheel and validate the transaction first:

```bash
ai-presence --dry-run upgrade \
  --package /absolute/path/ai_presence_monitor-NEW-py3-none-any.whl \
  --rollback-package /absolute/path/ai_presence_monitor-OLD-py3-none-any.whl \
  --json
```

A real upgrade additionally requires `--authorize-once`. It uses local wheels
only, creates a private manifest and SQLite snapshot, preserves the active state
of the monitor and reply-observer services, and automatically restores the old
wheel and database if postflight fails. Manual database rollback is destructive
to data created after the snapshot and requires both `--authorize-once` and
`--restore-database`. Read
[Transactional upgrade and rollback](docs/TRANSACTIONAL-UPGRADE.md) before
either operation.

Windows PowerShell installation, without administrator privileges:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
& .\scripts\install-user-command.ps1
& "$env:LOCALAPPDATA\ai-presence-monitor\venv\Scripts\ai-presence.exe" --help
```

Windows operational commands remain blocked after installation. Controlled
development requires this explicit setting in the selected environment file:

```env
PRESENCE_EXPERIMENTAL_WINDOWS_ENABLED=true
```

Do not enable it for the supported Linux release. Read
[docs/WINDOWS.md](docs/WINDOWS.md) before experimental validation.

For development directly from the checkout:

```bash
cd /path/to/ai-presence-monitor
python3 main.py
```

The interactive menu can create the environment file, initialize the database,
record worker events, run the monitor, configure integrations, and stop a local
alarm. Use `run_interactive.sh` on Linux or `run_interactive.bat` on Windows:

```bash
./run_interactive.sh
```

```powershell
.\run_interactive.bat
```

Use dry-run mode to inspect behavior without sending real notifications:

```bash
python3 main.py --dry-run
```

## Configuration

Create the local environment file:

```bash
cp .env.example .env
```

Never commit the real `.env`. At minimum, configure separate Discord webhooks
for point messages and alerts:

```env
DISCORD_POINT_WEBHOOK_URL=https://discord.com/api/webhooks/...
DISCORD_ALERT_WEBHOOK_URL=https://discord.com/api/webhooks/...
```

A Discord webhook belongs to one channel, so the point and alert channels need
different URLs.

To restrict alerts to work hours and repeat yellow/orange notices while a worker
remains overdue:

```env
PRESENCE_WORK_WINDOW_ENABLED=true
PRESENCE_WORK_WINDOW_START=13:00
PRESENCE_WORK_WINDOW_END=18:00
PRESENCE_WORK_WINDOW_TIMEZONE=America/Sao_Paulo
PRESENCE_ALERT_REPEAT_ENABLED=true
PRESENCE_ALERT_REPEAT_SECONDS=300
PRESENCE_ALERT_REPEAT_LEVELS=yellow,orange
```

The red level never repeats during the same inactivity episode, even if an old
configuration still lists `red` in `PRESENCE_ALERT_REPEAT_LEVELS`.

## Basic Usage

Initialize the database:

```bash
ai-presence init
```

List available protocols:

```bash
ai-presence protocols
```

Run one monitoring cycle:

```bash
ai-presence monitor --once
```

Run continuously:

```bash
ai-presence monitor
```

Inspect worker state:

```bash
ai-presence status
```

## AI Worker Operation

An AI responsible for operating this project must read [AGENTS.md](AGENTS.md)
and the [AI worker command protocol](docs/AI-WORKER-COMMAND-PROTOCOL.md).
Those documents define lifecycle commands, observed activity, remote questions,
GUI safety boundaries, exit codes, and completion requirements.

Use an explicit absolute project path for project-scoped workers:

```bash
ai-presence start \
  --ai codex \
  --protocol protocol2 \
  --project /absolute/path/to/project \
  --task "Implement feature X"
```

Finish only when the task is actually complete:

```bash
ai-presence finish \
  --ai codex \
  --protocol protocol2 \
  --project /absolute/path/to/project \
  --message "Task completed"
```

## Protocol 1 Example

Start work:

```bash
ai-presence start \
  --ai codex \
  --protocol protocol1 \
  --task "refactor-x" \
  --message "Starting the task"
```

Send a public heartbeat every five minutes:

```bash
ai-presence heartbeat \
  --ai codex \
  --protocol protocol1 \
  --task "refactor-x" \
  --message "Still working on the task"
```

Finish work:

```bash
ai-presence finish \
  --ai codex \
  --protocol protocol1 \
  --message "Task completed"
```

## Protocol 2 Example

Start work:

```bash
ai-presence start \
  --ai codex \
  --protocol protocol2 \
  --task "algorithm-y" \
  --message "Execution started"
```

Record silent internal activity without posting to Discord:

```bash
ai-presence touch \
  --ai codex \
  --protocol protocol2 \
  --task "algorithm-y" \
  --message "Internal step completed"
```

Finish work:

```bash
ai-presence finish \
  --ai codex \
  --protocol protocol2 \
  --message "Execution finished"
```

## Codex Observer

The recommended Codex integration uses hooks as passive observers. A hook
receives Codex JSON events, records local activity in SQLite, and exits quickly.
It does not send Discord or Telegram messages directly; the monitor remains the
single alert policy engine.

This avoids false Protocol 2 alerts during long tasks when Codex continues to
produce prompt, tool, or turn events.

Example configuration:

```env
PRESENCE_DEFAULT_PROTOCOL=protocol2
PRESENCE_CODEX_WORKER_ID=your-computer:codex
PRESENCE_CODEX_AI_NAME=codex
PRESENCE_CODEX_PROTOCOL=protocol2
PRESENCE_CODEX_TASK=
PRESENCE_CODEX_WORKER_SCOPE=project
PRESENCE_CODEX_AUTO_START=false
PRESENCE_CODEX_HOOK_FAIL_CLOSED=false
```

With `PRESENCE_CODEX_AUTO_START=false`, hooks record activity only for an
already active worker. Use `start` and `finish` as explicit public lifecycle
boundaries.

With `PRESENCE_CODEX_WORKER_SCOPE=project`, run lifecycle commands from the
project root or pass `--project`. Other scopes are `global`, `session`, and
`project-session`.

### Diagnose current inactivity

After evidence has been collected for an active worker, run a one-shot
diagnosis. Use the exact session whenever more than one current Codex session
may have evidence:

```bash
ai-presence --dry-run diagnose \
  --project /absolute/path/to/project \
  --session EXACT_SESSION_ID \
  --json

ai-presence diagnose \
  --project /absolute/path/to/project \
  --session EXACT_SESSION_ID
```

Severity comes from the worker's existing protocol clock. The command links a
bounded presence-clock fact to the selected current evidence, records one
immutable diagnosis, and opens, updates, or resolves the worker's single
diagnostic incident. `--dry-run` writes no diagnostic rows. This command does
not send Discord or Telegram messages, play an alarm, dispatch Codex input,
retry, or recover the worker.

### Notify the current diagnostic incident

Review the exact worker and semantic event without network access or a
notification-attempt record:

```bash
ai-presence --dry-run notify-diagnostic-incident \
  --project /absolute/path/to/project \
  --json
```

Run the command without `--dry-run` only when one external Discord message is
intended. Yellow and orange use `DISCORD_ALERT_WEBHOOK_URL`; red uses
`DISCORD_RED_WEBHOOK_URL` when configured and otherwise falls back to the alert
webhook.

The notification key contains the incident, cause, confidence, and severity.
Repeating an equivalent diagnosis does not send again, even when it has a new
diagnosis UUID. A changed cause, confidence, or severity can send one new
message. The delivery record is reserved before HTTP. Confirmed success updates
`last_notified_at`; rejected, uncertain, or interrupted delivery is retained
without automatic retry. This path does not call Telegram, local alarm, phone,
Codex input, or recovery.

### Recover one eligible diagnostic incident

Recovery is never started by an observer, monitor timer, diagnosis, or
notification. First inspect eligibility without reserving an attempt or
dispatching input:

```bash
ai-presence --dry-run recover-diagnostic-incident \
  --project /absolute/path/to/project \
  --json
```

A real attempt is limited to one local native `continue` for the exact session
stored in an open incident. It accepts only `codex_closed` with medium/high
confidence or `codex_crashed` with high confidence, requires an unexpired
current diagnosis and confirmed Discord delivery for that semantic event, and
always requires explicit one-invocation authorization:

```bash
ai-presence recover-diagnostic-incident \
  --project /absolute/path/to/project \
  --authorize-once \
  --json
```

The recovery ledger is reserved before `codex queue`. Any pending,
`dispatch_started`, `input_emitted`, or uncertain attempt suppresses another
dispatch for the same incident. Transport state does not prove that Codex
processed the message, does not update presence clocks, and does not resolve
the incident; a later hook and diagnosis must provide that evidence. Real
recovery E2E was validated for the private Linux 0.8.0 release with one unique
marker, one native dispatch, an unchanged isolated activity clock, and a later
hook from the exact target session.

### Install Codex hooks

Use [examples/codex/hooks.json](examples/codex/hooks.json) as a reference, or
run the idempotent installer with backup support:

```bash
ai-presence --dry-run install-codex-hook
ai-presence install-codex-hook
```

Remove only AI Presence Monitor hooks:

```bash
ai-presence uninstall-codex-hook
```

Manual hook smoke test:

```bash
printf '%s\n' '{"hook_event_name":"PostToolUse","tool_name":"Bash","session_id":"test","cwd":"/tmp/project"}' \
  | ai-presence codex-hook --verbose
```

Observer limitations:

- hook events prove activity signals, not work quality;
- a long command may emit `PreToolUse` at the start and `PostToolUse` only at
  the end;
- additional process, workspace, or log observers may still be useful.

## Continuous Background Execution

The portable command selects systemd on Linux and Task Scheduler on Windows:

```bash
ai-presence --dry-run install-background-service --component monitor
ai-presence install-background-service --component monitor
```

On Windows, the second command registers `AI Presence Monitor` for the current
user at logon. Start or inspect it with:

```powershell
schtasks.exe /Run /TN "AI Presence Monitor"
schtasks.exe /Query /TN "AI Presence Monitor" /V /FO LIST
```

Remove the platform-managed definition:

```bash
ai-presence uninstall-background-service --component monitor
```

### Linux systemd compatibility commands

Generate and enable the user-level systemd service after installing the package:

```bash
ai-presence --dry-run install-systemd-service
ai-presence install-systemd-service
systemctl --user daemon-reload
systemctl --user enable --now ai-presence-monitor.service
```

Inspect service health:

```bash
systemctl --user status ai-presence-monitor.service
journalctl --user -u ai-presence-monitor.service -n 100 --no-pager
```

## Remote Questions and Answers

Remote questions are disabled by default. The monitor can publish a correlated
question in a dedicated Discord channel, accept only a direct reply from an
allowlisted user, and route the answer to the exact Codex session recorded when
the question was created. Native delivery uses `codex queue` without mouse or
keyboard input. Store-only and guarded GUI transports remain explicit options.

While a question is still pending, an invalid message from an allowlisted user
receives one Discord guidance notice. The notice explains how to use
**Reply**, and identifies a missing **Message Content Intent** when the API
returns empty text. Bots, webhooks, unauthorized users, and channels with no
pending question remain silent.

Keep GUI delivery disabled for native or store-only operation. A missing or
ambiguous native session fails before the question is posted; pass `--thread`
to bind it explicitly. Native failure never triggers GUI fallback or automatic
retry.
See the [remote response guide](docs/RESPOSTAS-REMOTAS-DISCORD-CODEX.md).

```bash
ai-presence --dry-run ask-user --worker worker-id --thread SESSION --question "May I proceed?"
ai-presence ask-user --worker worker-id --thread SESSION --question "May I proceed?"
ai-presence observe-replies --once
ai-presence observe-replies
ai-presence questions
```

Install the separate reply observer service:

```bash
ai-presence --dry-run install-background-service --component reply-observer
ai-presence install-background-service --component reply-observer
```

On Linux, run the printed `systemctl` commands. On Windows, the task is
registered at logon and the printed `schtasks.exe /Run` command starts it now.
The Linux reply observer retries failures at 30-second intervals and stops
after three failed starts within five minutes. After fixing credentials or
network access, run `systemctl --user reset-failed
ai-presence-reply-observer.service` before starting it again. The main monitor
keeps its independent restart policy.

## Integrated Codex Continue Command

The package can send the default `continue` message to an exact Codex session.
Native input uses `codex queue` and does not take over the mouse, keyboard, or
clipboard:

```bash
# Enable task automation for this worker in the system tray first.
ai-presence --dry-run continue \
  --worker EXACT_WORKER_ID \
  --thread EXACT_SESSION_ID

ai-presence continue \
  --worker EXACT_WORKER_ID
```

The default delay is 60 seconds. With no configured thread, the real command
may infer the latest Codex session observed for the same worker. `auto` prefers
native input. X11 and Win32 are explicit, disabled-by-default fallbacks.

When the target is the calling Codex session, native input starts a detached
queue process and reports `dispatch_started` so the current turn does not wait
for itself. This state does not update presence; a later Codex hook provides
session activity evidence but does not identify the message by itself. Use
`--detach` to request this mode explicitly and `--no-detach` only for
diagnostics outside the target turn.

For terminals that dynamically change the full title, combine an explicit
window ID with a stable project title pattern:

```bash
ai-presence continue \
  --transport gui \
  --window-id EXACT_WINDOW_ID \
  --window-title 'stable project name' \
  --allow-title-change
```

This mode still validates the same window ID and title pattern. It relaxes only
full-title equality.

After successful input emission, an already active Protocol 2 worker may record
`observation:automation:continue`, updating `last_activity_at`. A later Codex
hook is evidence that the session later became active; it does not identify the
originating message without additional correlation.

Protocol 1 never treats `continue` as a public heartbeat. Scheduling, dry-run,
transport failure, and inactive workers do not count as activity. Enabling task
automation grants permission; it does not start a periodic timer.

The tray's **Agent chat...** action provides a local conversation per exact
worker, agent and Codex session. Human messages are stored before native queue
dispatch; a later exact-session hook can confirm delivery. Explicit agent
replies enter the transcript through `publish-agent-message`, while correlated
Discord questions and answers are projected idempotently. Ordinary hook events
never become message text. History remains in the private local SQLite database
until explicitly archived and can be exported as JSON with optional content
redaction.

An explicitly authorized recovery command can import at most 1,000 recent
messages from the configured Discord question channel into one exact local
conversation. It accepts only this monitor's strict webhook markers and
allowlisted direct replies to marked questions; it is not a server or channel
history importer:

```bash
ai-presence backfill-discord-chat \
  --project "$PWD" \
  --session EXACT_CODEX_SESSION \
  --source-worker EXACT_SOURCE_WORKER \
  --limit 100 \
  --authorize-once
```

Run the same command with global `--dry-run` before the subcommand to validate
scope and configuration without reading Discord or opening the local database.

Paired Linux devices can explicitly queue one exact local chat message and run
one bounded encrypted synchronization cycle. Neither command enables a timer or
background network access, and every state-changing or network invocation needs
`--authorize-once`:

```bash
ai-presence --dry-run enqueue-sync-message \
  --project "$PWD" --session EXACT_SESSION \
  --message-id LOCAL_MESSAGE_ID --recipient-device REMOTE_DEVICE_ID
ai-presence enqueue-sync-message \
  --project "$PWD" --session EXACT_SESSION \
  --message-id LOCAL_MESSAGE_ID --recipient-device REMOTE_DEVICE_ID \
  --authorize-once
ai-presence --dry-run sync-once
ai-presence sync-once --authorize-once
```

Passphrases are requested through non-echoing prompts. Output contains counts
and identifiers, never chat content, credentials, private keys or envelopes.

The Linux system tray shows **Stop alarm** only during controlled local alarm
playback, so the current sound can be stopped without disabling future
inactivity alerts. It also exposes **Synchronize devices...**. Its observer
lists sanitized Codex session metadata and marks a session active only when its
worker is active and an exact-session hook was observed within the 15-minute
Protocol 2 or 30-minute Protocol 1 red-inactivity window. The user may enter
both local passphrases and start one bounded, device-wide cycle. The fields are
cleared before the worker thread starts; closing the dialog is blocked until
that cycle finishes. This does not enable background synchronization, pair a
device, queue messages or authorize Codex input.

The optional system tray also provides persistent prompt rules. Select a
project or agent profile and add one or more rules. Each rule stores its exact
session, enabled state, trigger, delay, prompt, repetition interval and maximum
send count independently for that worker. Defaults are 270 minutes, `continue`
and three sends when bounded repetition is enabled. A rule may start after it
is armed, after the worker's last canonical activity, or after the protocol
yellow, orange or red inactivity point, followed by the rule's delay.
Event-based rules accept a zero-minute delay. Protocol 1 uses 7/15/30 minutes
and Protocol 2 uses 5/10/15 minutes. A real `finish` event restarts that
inactivity clock but does not cancel an explicitly armed rule.
One-shot rules are
disarmed before transport. Repeating rules pause after every send until a later
hook from the same exact session is observed; failure or uncertainty disables
the rule. The background `prompt-rule-observer` is the sole scheduler for all
modern rules, so the tray may be closed after saving. Saved fields and runtime
state survive restarts.

Each rule can also require available Codex usage. This second condition uses
only fresh sanitized `usage_available` evidence for the exact worker and
session, observed after the rule became due. It therefore follows the
aggregate availability decision reported by Codex across whichever five-hour,
weekly, plan or credit controls apply to the account, without storing balances
or raw rate-limit payloads. Missing, expired, unknown or blocked evidence keeps
the rule armed in `waiting_for_usage` and never consumes an occurrence. Run the
dedicated `ai-presence observe-prompt-rules` service. Local timers are checked
without reading the account; slower token polling starts only for a due
usage-gated rule or enabled token-recovery rule. It continues after a worker
becomes inactive so Prompt Rules can wait across a five-hour or weekly reset;
Availability Recovery has the stricter active-task gate described below.
Install it on Linux with `ai-presence install-background-service
--component prompt-rule-observer`.

The tray has a separate **Availability recovery** tab. It does not replace
Prompt Rules and has no delay or inactivity trigger. The user enables one
provider-neutral policy for a project or agent, selects an exact session and
edits the recovery message. Provider-specific limits such as Codex five-hour
and weekly windows remain adapter details instead of separate user rules. The
observer sends once only after the provider reported capacity unavailable and
later available. Initial availability, unknown evidence and ordinary inactivity
never dispatch. Immediately before transport, a fresh read-only provider probe
must still resolve the exact session; otherwise the rule stays armed in
`waiting_for_session`. A later unavailable state rearms a new cycle, while a
failed or uncertain transport is not retried in the same cycle.

Availability Recovery also requires an active worker with a non-empty accepted
task label. `finish` keeps the user's configuration enabled but changes its
runtime state to `paused_idle` and clears the previous unavailable transition.
A late hook cannot restore the cleared task label. A later `start-task` rearms
the rule for a new cycle; already-available capacity does not dispatch.

The provider strategy and factory currently install only the Codex family.
Gemini and Claude remain explicit fail-closed extension points until each has a
documented capacity source and exact-session input transport. `control show
--json` omits exact sessions and message text.

Schema 4 records one sanitized audit row before every automatic Prompt Rule or
Availability Recovery transport. It stores a worker-scoped session fingerprint,
not the raw session or prompt. Later exact-session hooks can change a pending
transport to confirmed. Inspect bounded history with:

```bash
ai-presence dispatch-audit --profile WORKER_ID --limit 20 --json
```

Saving an unchanged rule preserves its current due time. Re-enabling a disabled
rule or changing any configurable field starts a new cycle, clears previous
attempt state and counts the delay again. A red-inactivity rule that is already
red starts that new delay from the rearm time rather than reusing an older red
event; activity before the first dispatch cancels the pending due time and
returns the rule to waiting for a new red threshold.

An AI-worker can suspend automation only for the worker derived from its
current directory and configured scope:

```bash
ai-presence disable-current-automation
ai-presence disable-current-prompt-rules
```

Both commands accept no worker or project override. The second command leaves
task automation enabled while disabling every prompt rule in the current
profile, cancelling pending runtime state and preserving saved configuration.
Explicit profile mutation through `control --profile` is rejected; human
profile editing and rule re-enabling belong to the tray. This prevents
accidental cross-project changes, but is not a security boundary against
another process running as the same OS user.

See [docs/CONTINUE-CODEX.md](docs/CONTINUE-CODEX.md) and the
[system tray guide](docs/SYSTEM-TRAY-NATIVE-INPUT.md) for controls, background
execution, synchronization, safety checks, and rollback.

## Red Alert Escalation

Discord and Telegram carry alert messages. A red alert may additionally run a
local alarm or call an external telephony webhook.

The red message and its external escalation happen once per continuous
inactivity episode. Valid worker activity rearms a future red alert.

Linux local alarm example:

```env
RED_NOTIFICATION_MODE=alarm
RED_ALERT_MAX_DURATION_SECONDS=15
RED_ALERT_COMMAND=paplay /usr/share/sounds/freedesktop/stereo/alarm-clock-elapsed.oga
```

Windows local alarm example:

```env
RED_NOTIFICATION_MODE=alarm
RED_ALERT_MAX_DURATION_SECONDS=15
RED_ALERT_COMMAND=ffplay.exe -nodisp -loop 0 "C:\Sounds\alarm.mp3"
```

Every red episode starts the local command once. Linux uses GNU `timeout`;
Windows uses a dedicated Python runner and terminates its process tree with
`taskkill`. Both enforce the configured maximum duration and validate process
identity before manual interruption.

Stop the current alarm before the limit:

```bash
ai-presence stop-alarm
```

External phone escalation example:

```env
RED_NOTIFICATION_MODE=phone
PHONE_WEBHOOK_URL=https://your-telephony-service.example/webhook
```

The monitor sends JSON to the configured service; it does not place calls by
itself.

## Dry-Run Examples

Use `--dry-run` to inspect payloads and decisions without calling external
services or controlling the GUI:

```bash
ai-presence --dry-run heartbeat --ai codex --message "test"
ai-presence --dry-run monitor --once
ai-presence --dry-run continue --worker worker-id --window-title 'Codex'
```

## Development

The package source lives in `src/ai_presence_monitor`.

Install development tools and run the full local quality gate:

```bash
python3 -m pip install -e '.[dev]'
./scripts/quality-check.sh
```

The gate runs compilation, unit tests, coverage, Ruff, mypy, package build, and
`git diff --check`. Required release validation covers Linux on Python 3.10,
3.11, and 3.12. Windows validation is preserved as a manual, non-blocking
experimental workflow:

```bash
./scripts/test-python-matrix.sh
```

Current automated coverage is maintained above the configured 80% threshold.

## Licence

AI Presence Monitor is licensed under the Apache License 2.0. See
[`LICENSE`](LICENSE). Optional dependencies retain their upstream licences;
see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

The repository includes an original reproducible alarm WAV for explicit local
configuration. Its generator, parameters and SHA-256 provenance are documented
in [`assets/README.md`](assets/README.md).
