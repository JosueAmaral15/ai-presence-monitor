# AI Presence Monitor

<img src="assets/ai-presence-monitor.png" alt="AI Presence Monitor icon" width="96" height="96">

AI Presence Monitor is a local, project-scoped supervisor for AI coding workers.
It records meaningful activity, applies bounded inactivity protocols, sends alerts,
and can perform explicitly authorized continuation or human-answer delivery.

The product is Linux-first. Windows code remains present but disabled for production
use until its native integration passes the same validation gates.

## Start here

- [First-run guide](GETTING-STARTED.md)
- [Linux installation](INSTALL-LINUX.md)
- [Debian, Ubuntu, and Linux Mint package](INSTALL-DEB.md)
- [Environment configuration](ENVIRONMENT-GUIDE.md)
- [Portuguese first-run guide](PRIMEIROS-PASSOS.md)

## Operate an AI worker

- [AI-worker command protocol](AI-WORKER-COMMAND-PROTOCOL.md)
- [Use the monitor as a project tool](USO-COMO-FERRAMENTA.md)
- [System tray and native input](SYSTEM-TRAY-NATIVE-INPUT.md)
- [Discord questions and replies](RESPOSTAS-REMOTAS-DISCORD-CODEX.md)
- [Transactional upgrades](TRANSACTIONAL-UPGRADE.md)

## Synchronization and mobile clients

- [Termux encrypted-sync validation](TERMUX-SYNC-E2E.md)

Encrypted synchronization is intentionally bounded and requires explicit peer trust.
Do not expose the local database, `.env`, device credentials, or Codex data directory
through an untrusted shared folder or public endpoint.

## Security and support

- [Security policy](security/SECURITY.md)
- [Support and feedback](SUPPORT.md)

The monitor treats transport dispatch as preliminary evidence. A later hook from the
exact agent session is required before an automated prompt is considered processed.
