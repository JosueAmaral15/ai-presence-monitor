# Security Checklist

## Task 074 - Operational synchronization CLI, Phase 17

- [x] Queueing requires an exact project, session, message and active recipients.
- [x] Real queue and network cycles require one-invocation authorization.
- [x] Dry-run does not unlock secrets, create journal state or access the relay.
- [x] Passphrases use non-echoing prompts and never enter arguments or output.
- [x] Output contains counts and identifiers, not content or envelopes.
- [x] Imported synchronization messages cannot be forwarded again.
- [x] Queueing is idempotent per local message and recipient.
- [x] No timer, daemon or automatic network access is enabled.
- [ ] Real two-device interruption, duplicate and revocation E2E remains pending.

### Residual risk

The commands cannot prove that a remote endpoint is the intended physical
computer; that assurance depends on mutual pairing-code comparison and correct
TLS relay provisioning. A relay acknowledgement proves durable transfer only,
not that a human or AI processed the synchronized message.

## Task 074 - Bounded Discord backfill, Phase 16

- [x] A real backfill requires explicit one-invocation authorization.
- [x] Project, exact target session and source worker marker are explicit.
- [x] Reads are limited to 1,000 recent messages in the configured channel.
- [x] Monitor records require the exact configured webhook ID and marker grammar.
- [x] Human records require an allowlisted direct reply to a marked question.
- [x] Edited content, attachments, embeds, bots and foreign webhooks are ignored.
- [x] Discord message IDs provide immutable idempotent correlation.
- [x] Imported replies are stored only and never dispatched automatically.
- [x] One explicitly authorized real bounded Discord read was inspected without
      displaying content or dispatching recovered input to Codex.

### Residual risk

Discord is not an authenticated archive of the original local database. A
holder of the configured webhook credential can publish syntactically valid
markers, and deleted channel history cannot be recovered. The explicit source
worker and exact local session reduce accidental cross-session import but still
depend on the operator selecting the intended scope. End-to-end encrypted
device synchronization remains the canonical cross-device path; backfill is a
bounded recovery aid.

## Task 074 - Operational mutual pairing, Phase 15

- [x] Device identities are encrypted and initialized once without replacement.
- [x] Invitation and acceptance artifacts are bounded and mode `0600`.
- [x] Artifact creation grants no trusted-peer state.
- [x] Each device requires interactive matching-code confirmation before commit.
- [x] Replay and interrupted commits use the existing durable coordinator.
- [x] Peer listing omits public keys and revocation requires explicit intent.
- [x] Pairing grants no automation, session-input or remote-control permission.
- [ ] QR/device transport and real physical-device pairing remain pending.

### Residual risk

The invitation is a short-lived bearer artifact. A compromised transfer channel
can copy it, although signatures, acceptance proof and the human-compared code
prevent silent key substitution when the comparison is performed correctly.
The CLI cannot prove that a user read the code from the other physical device;
operators must use an independent visual or verbal comparison. Local revocation
must be paired with relay credential revocation when a relay is operational.

## Task 074 - Secure relay provisioning, Phase 14

- [x] The complete relay profile is encrypted with scrypt and AES-256-GCM.
- [x] Credentials and passphrases are accepted only through non-echoing prompts.
- [x] No secret is accepted in arguments, environment files or JSON output.
- [x] Profile writes are atomic and private paths fail closed.
- [x] Replacement and removal require explicit invocation-level intent.
- [x] Runtime construction rejects a relay profile for another device identity.
- [x] Building the runtime performs no network request or background activation.
- [ ] OS credential-store integration and managed provisioning remain pending.

### Residual risk

The encrypted profile passphrase must be supplied to a future active process,
which can hold the decrypted bearer credential in memory. A process running as
the same OS user can delete the profile and may inspect process memory. Local
removal cannot revoke the server-side credential, so lost-device response must
rotate or revoke it at the relay. Automatic scheduling remains prohibited until
unlock, lifecycle and real two-device behavior have separate validation.

## Task 074 - Bounded HTTPS relay client, Phase 13

- [x] Base configuration accepts HTTPS origins only and rejects user info.
- [x] The configured local device ID must match every transport invocation.
- [x] Standard CA verification remains enabled and redirects are rejected.
- [x] Timeouts, response bytes, page items and response schemas are bounded.
- [x] Remote errors expose only a bounded code, status and retryability flag.
- [x] Credentials do not appear in raised errors or response parsing.
- [x] Requests are attempted once; uncertain upload retries remain outbox-owned.
- [ ] Secure credential provisioning and hosted certificate policy remain pending.

### Residual risk

The bearer credential remains available to the running client process and its
memory. Host compromise can therefore impersonate that device until revocation.
System CA verification protects the configured HTTPS origin, but certificate
pinning and proxy policy are not implemented. The adapter deliberately avoids
automatic retries; operators and future schedulers must preserve that boundary
so an uncertain network result does not become unbounded duplicate traffic.

## Task 074 - Authenticated HTTP relay boundary, Phase 12

- [x] Non-HTTPS WSGI requests fail before authentication and body parsing.
- [x] Bearer authentication resolves exactly one active device credential.
- [x] Upload, pull and acknowledgement delegate under that device identity.
- [x] JSON bodies, query strings, authorization headers and pagination are bounded.
- [x] Pull and acknowledgement reject unexpected request bodies.
- [x] Durable per-device/per-operation limits are atomic across processes.
- [x] Error responses omit credentials, ciphertext and internal exception text.
- [x] Responses disable caching and MIME sniffing.
- [ ] A production TLS listener, reverse-proxy policy and HTTP client remain pending.

### Residual risk

The WSGI server and TLS terminator are outside this module. A deployment must
set `wsgi.url_scheme` from a trusted connection boundary and must not let an
untrusted client override it; the adapter deliberately ignores forwarded
headers. Fixed-window limits reduce request abuse but do not replace edge
connection limits, bandwidth limits, monitoring, credential rotation or host
isolation. No route should be exposed until those deployment controls and a
real two-device E2E have passed.

Session 18 provides a private-state application factory and explicitly
authorized credential administration. Issued bearer credentials are written
only to a new mode-`0600` file in a private directory and are never printed.
This does not supply or validate a public listener, TLS terminator, firewall,
host backup or certificate policy. Ubuntu-on-Termux state must remain in its
private Linux home and never in Android shared storage.

## Task 074 - Relay device credentials, Phase 11

- [x] Tokens contain 256 random bits under a versioned prefix.
- [x] Persistent storage receives only a domain-separated token hash.
- [x] Authentication failures do not distinguish malformed, unknown or revoked.
- [x] One active credential per device is enforced transactionally.
- [x] Rotation revokes the old token and inserts the replacement atomically.
- [x] Revocation and authentication persist across process restart.
- [x] Schema, partial-index predicate and private path are validated.
- [x] The application HTTP boundary authenticates and rate-limits requests.
- [ ] TLS termination and production listener configuration remain pending.

### Residual risk

A bearer token authorizes whoever possesses it as one relay device, so secure
out-of-band provisioning and rotation remain operator responsibilities. Token
hashes resist offline recovery only because tokens have high random entropy.
An authenticated device can still attempt quota abuse or malformed ciphertext;
the future HTTP boundary needs durable rate limits, bounded bodies, sanitized
auditing and TLS before network exposure.

## Task 074 - Durable ciphertext relay repository, Phase 10

- [x] The dedicated relay database and directory require private permissions.
- [x] Symlinks, unsupported versions and malformed schemas fail closed.
- [x] Duplicate lookup, recipient quota and insertion share one write lock.
- [x] Sequence pagination remains monotonic across restart and purge.
- [x] Stored routing columns are checked against each signed envelope.
- [x] Acknowledgement and retention preserve relay-service semantics.
- [x] Plaintext fixtures do not reach the durable database.
- [ ] HTTP authentication, TLS, rate limits and deployment remain pending.

### Residual risk

The relay database intentionally reveals opaque device and record IDs, timing,
sizes, acknowledgement state and traffic volume. SQLite is durable on one
host, not replicated or backed up by this phase. A process with relay-account
filesystem access can delete or alter ciphertext; altered routing metadata is
detected on read, while deletion is an availability failure. Network exposure
is prohibited until the authenticated HTTP layer and deployment controls pass.

## Task 074 - Restart-safe pairing coordinator, Phase 9

- [x] Invitation, acceptance, safety code and local role are verified first.
- [x] Pairing mutations are serialized by a private Linux advisory lock.
- [x] Pending state contains public identity metadata but no bearer secret.
- [x] Peer approval is durable before replay evidence is consumed.
- [x] Interrupted replay or intent cleanup recovers idempotently.
- [x] Completed replay, wrong local identity and self-pairing fail closed.
- [x] A revoked identity cannot be silently approved again.
- [ ] Artifact transport, CLI/GUI exposure and physical-device E2E remain gated.

### Residual risk

The recovery intent is protected by filesystem ownership and mode `0600`, not
by an additional signature. A process under the same OS account can already
replace the peer and replay registries and remains inside the local threat
boundary. The lock adapter is intentionally Linux-specific while this product
target remains Linux; unsupported platforms fail rather than run unlocked.
Pairing artifacts are still exchanged out of band by a future workflow.

## Task 074 - Restart-safe sync application service, Phase 8

- [x] Sync-journal schema 1 migrates additively to schema 2.
- [x] Imported ciphertext remains durable until local projection is evidenced.
- [x] Existing local backlog is merged before relay work can fail.
- [x] Newly pulled records are merged after durable import and relay ack.
- [x] Projection evidence is written only after the chat transaction succeeds.
- [x] Retry repairs uncertain evidence without duplicating a chat message.
- [x] Coordinator calls are bounded and remain disabled operationally.
- [ ] Poison-envelope quarantine and production scheduling remain pending.

### Residual risk

The coordinator has no distributed transaction across relay, sync journal and
chat database. It relies on immutable identifiers and idempotent retry. A
process crash after chat merge but before `merged_at_ms` writes causes one safe
repeat. Corruption or deletion of either local database remains outside this
transaction boundary. No production relay, automatic scheduler or physical
two-device E2E is enabled by this phase.

## Task 074 - Local chat read-model merge, Phase 7

- [x] Schema 5 is additive and preserves schema-4 chat rows.
- [x] One immutable record maps to one new local message.
- [x] Duplicate merge returns the existing projection without mutation.
- [x] Conflicting content under one record ID fails closed.
- [x] Source device, IDs, transport and correlation remain auditable.
- [x] Imported messages use `sync`/`received`, not native delivery evidence.
- [x] Remote correlation does not grant dispatch or continuation permission.
- [x] A restart-safe engine-to-merger application coordinator exists.
- [x] Automatic/background execution remains disabled.

### Residual risk

Decrypted chat content is stored in the normal local presence database and has
the same at-rest protection as existing local chat. A process with access to
that database can read or alter projections; later duplicate verification will
detect alteration of mapped immutable fields. User-facing deletion, retention
and backup policy for synchronized copies still require product decisions.

## Task 074 - At-least-once synchronization engine, Phase 6

- [x] Outbound dequeue rechecks the active recipient registry.
- [x] Relay upload can be retried after uncertain local evidence.
- [x] Inbound signature/trust validation precedes durable local import.
- [x] Durable local import precedes relay acknowledgement.
- [x] Duplicate import after uncertain ack retries only acknowledgement.
- [x] Revoked senders remain unacknowledged for operator review or expiry.
- [ ] Poison-envelope quarantine and bounded retry telemetry remain pending.
- [ ] A durable HTTP relay adapter and real two-computer E2E remain gates.

### Residual risk

This engine has no distributed transaction with the relay; it relies on
idempotency and retry. A process crash can leave an uploaded envelope marked
pending or an imported envelope unacknowledged, both of which recover safely
on retry. Repeated malformed or revoked envelopes can block a page until a
future quarantine policy handles them without hiding the incident.

## Task 074 - Ciphertext relay contract, Phase 5

- [x] Upload sender must equal the authenticated device identity.
- [x] Pull and acknowledgement are scoped to the authenticated recipient.
- [x] Duplicate ciphertext is idempotent and conflicting ciphertext fails.
- [x] Size, future-clock, page, retention and recipient-quota bounds exist.
- [x] Quota check and insertion are one atomic repository operation.
- [x] Expired records are purged before normal service operations.
- [x] Service-core fixtures prove the relay repository receives no chat text.
- [x] A durable SQLite repository preserves ciphertext across restart.
- [x] High-entropy device credentials have durable issue/rotation/revocation.
- [ ] A production adapter must provide authenticated HTTP and TLS.
- [ ] Rate limits, audit redaction and hosted E2E remain gates.

### Residual risk

The service trusts the outer adapter's authenticated device ID. Until that
adapter and credential lifecycle exist, the contract is not remotely usable.
The relay necessarily sees sender/recipient IDs, record IDs, envelope size and
timing. An authenticated malicious sender can still send invalid ciphertext or
consume a recipient's quota; rate limits, sender blocking and recipient-side
cryptographic rejection remain required defense layers.

## Task 074 - Local encrypted sync journal, Phase 4

- [x] Base records are canonical, versioned and bound to deterministic IDs.
- [x] Mutable local delivery state cannot change a base record payload.
- [x] Outbound envelopes require a fresh active-peer registry lookup.
- [x] Inbound envelopes require a fresh active trusted-sender lookup.
- [x] Duplicate outbox and inbox records are idempotent or fail closed.
- [x] The dedicated journal is mode `0600` and stores ciphertext, not chat text.
- [x] Revocation blocks new traffic without making imported history unreadable.
- [ ] Relay authentication, retention and quota controls remain a later phase.
- [x] Import into the cross-device chat read model has a merge coordinator.

### Residual risk

The journal is not a secret-key store, but its routing metadata reveals device
IDs, record IDs and local timing. A process under the same OS account can read,
replace or delete it. SQLite rollback files can briefly contain the same
ciphertext metadata. There is no remote durability, acknowledgement protocol,
multi-device relay or production backup in this phase.

## Task 074 - One-time mutual pairing, Phase 3

- [x] Invitations expire, are signed and contain a random 256-bit bearer secret.
- [x] Acceptances are bound to the invitation by HMAC and signed by the receiver.
- [x] A human-compared safety code covers the secret and both public identities.
- [x] Modified, expired, mismatched and malformed artifacts fail closed.
- [x] Used pairing identifiers persist in a private mode-`0600` replay ledger.
- [x] Pairing grants neither synchronization nor AI-session input permission.
- [x] A coordinator serializes peer approval and replay consumption.
- [ ] Pairing transport and explicit CLI/GUI confirmation remain required.
- [ ] A real two-device pairing E2E and revocation test remain release gates.

### Residual risk

The invitation is a bearer credential. Anyone who obtains it before expiry can
attempt enrollment; users must compare the safety code through an independent
channel and approve the displayed device on both ends. The current replay file
prevents sequential reuse but is not a multi-process transaction with the peer
registry. The future coordinator must permit only one pairing mutation at a
time and recover conservatively from a crash between those writes.

## Task 074 - Encrypted device identity, Phase 2

- [x] Private keys are encrypted with AES-256-GCM under a scrypt-derived key.
- [x] Production scrypt parameters follow a documented OWASP minimum profile.
- [x] Salt and nonce are random and cleartext metadata is authenticated.
- [x] Creation refuses replacement and uses an atomic non-overwriting operation.
- [x] Symlinks and group/world-readable identity or peer files fail closed.
- [x] Untrusted KDF parameters have explicit memory and parallelism bounds.
- [x] Peer key substitution and silent reapproval after revocation are rejected.
- [x] Repository ignore rules cover the default identity filenames.

### Residual risk

The encrypted file protects keys at rest but not after the user unlocks them.
The passphrase quality remains the operator's responsibility, and a process
running as the same OS user can replace the registry or inspect unlocked
process memory. Background unlock, recovery and hardware-backed storage are not
implemented in this phase. One-time pairing primitives are implemented
separately in Phase 3, but are not exposed operationally.

## Task 074 - Encrypted cross-device chat synchronization, Phase 1

- [x] Only explicit monitor chat records are in scope; live SQLite and `.codex`
      data are excluded.
- [x] Encryption uses maintained library primitives rather than custom crypto.
- [x] Each envelope targets one device and uses a fresh ephemeral key and nonce.
- [x] Routing metadata is authenticated and sender signatures are mandatory.
- [x] Wrong recipient, unapproved sender, tampering, replay and unknown versions
      fail closed.
- [x] Synchronization remains an optional dependency with no implicit network or
      database behavior.
- [x] GUI session observation excludes previews and turns, and derives live
      state only from bounded app-server metadata plus recent exact-session
      hooks.
- [x] GUI synchronization requires a human button click for one bounded cycle;
      password-mode fields are cleared before network work and are not stored.
- [x] Opening the GUI does not enable daemon remote control, background sync,
      pairing, message enqueueing or Codex input.
- [x] Private key storage and pairing primitives have separate threat-model
      reviews and remain disabled operationally.
- [ ] Recovery and the user-facing revocation workflow require later reviews
      before synchronization can be enabled.

### Residual risk

Phase 1 keeps private key bytes only in memory and does not define production
key persistence. A process with access to a future unlocked private key can
decrypt or impersonate that device. Relay routing metadata will reveal that two
opaque device identifiers exchanged records and when; content and logical
session metadata remain encrypted. Cryptographic authenticity does not grant
permission to affect an AI session.

## Task 073 - APT and PPA distribution

- [x] Source artifacts are generated only from a clean tracked commit.
- [x] Tracked `.env`, control state and runtime database names fail closed.
- [x] Package builds require no package-index or runtime network access.
- [x] Ordinary removal touches package bytecode only and preserves user state.
- [x] Generated artifacts are unsigned until an operator reviews and signs them.
- [x] Private keys and passphrases are excluded from scripts, configuration and
      publication documentation.
- [x] Staging and stable PPA uploads remain separate external authorizations.

### Residual risk

An OpenPGP signature proves control of the configured signing key, not package
correctness. Launchpad account compromise, key compromise or a malicious source
commit can still publish harmful packages. Stable publication therefore needs
branch protection, exact-commit review, staging installation and upgrade E2E,
and independent verification of the published package metadata.

## Task 072 - Inactivity Prompt Rule triggers

- [x] Trigger names are allowlisted and unknown values fail closed.
- [x] Last-activity, yellow, orange and red events use only the worker's
      protocol and canonical monitored clock.
- [x] Zero delay is accepted only for event-based triggers; repetition
      intervals remain positive and bounded.
- [x] New activity before dispatch recalculates the deadline and cannot consume
      an occurrence by itself.
- [x] Existing native-input, task-automation, exact-session, usage and
      confirmation gates remain mandatory.

### Residual risk

An immediate event rule may become due as soon as the user saves it when the
worker already has a valid activity clock. Saving the enabled rule is the human
authorization for that configured profile; transport remains preliminary and
does not prove that the agent processed the message.

## Task 071 - Provider-read resilience

- [x] A temporary Codex App Server account-read failure terminates neither the
      automation cycle nor the continuous observer process.
- [x] Prompt Rules remain armed with `unknown` usage evidence and emit no
      native input while the provider read is unavailable.
- [x] Availability Recovery retains its persisted transition state and emits
      no native input while availability is unknown.
- [x] A later healthy provider read resumes ordinary evaluation without
      synthetically changing presence clocks or fabricating a recovery event.
- [x] Provider exception text, account payloads, balances and session IDs are
      not persisted by this failure path.

### Residual risk

Repeated provider failures can delay both usage-gated Prompt Rules and genuine
availability recovery. The observer remains alive, but it cannot distinguish a
temporary App Server defect from an unavailable account until a later healthy
read. Operators must inspect the service journal when the state remains
`unknown`; no automatic input is a safer result than an unverified dispatch.

## Task 069 - Persistent automatic-dispatch audit

- [x] The audit row is claimed before automatic native transport.
- [x] Prompt Rules and Availability Recovery use explicit source values.
- [x] Raw session IDs and prompt text are excluded from the audit table.
- [x] Session correlation uses a worker-scoped SHA-256 fingerprint.
- [x] `dispatch_started` and `input_emitted` remain pending until a later
      canonical hook from the exact worker and session.
- [x] Failed or uncertain transport is terminal and cannot be confirmed.
- [x] The bounded CLI is read-only and cannot mutate or rearm a rule.

### Residual risk

The fingerprint is a correlation identifier, not a secret or authentication
boundary. A process running as the same OS user can still modify the SQLite
database. Canonical hooks prove later session activity, not that a particular
model response was correct or useful.

## Task 063 - Prompt observer ownership and token recovery

- [x] The background observer is the only dispatcher for modern Prompt Rules;
      the tray edits and displays them without running a competing scheduler.
- [x] Local timer cycles perform no Codex account read.
- [x] Token reads remain on a separate slower cadence and one sanitized
      snapshot is shared by due usage-gated rules and token recovery.
- [x] An idle worker can advance only an already armed red-duration rule from
      its last real protocol clock; missing workers and clocks fail closed.
- [x] `finish` is a real activity event and therefore restarts the red-duration
      clock instead of causing immediate dispatch.
- [x] Token recovery still requires an observed exhausted-to-available
      transition, exact session, task automation and native input.
- [x] CLI status omits token-recovery prompt text and session identifiers.
- [x] Claim-before-dispatch, no retry after uncertainty and later exact-session
      evidence remain unchanged.

### Residual risk

The observer runs as the same local user as the tray and control file. Suspend,
service downtime or account-read failure can delay evaluation until the next
healthy cycle. Transport start remains preliminary and does not prove that the
target session processed the prompt.

## Task 066 - Generic availability recovery and delayed sessions

- [x] Provider-specific quota windows are hidden behind a normalized
      availability strategy.
- [x] The abstract factory installs only the Codex provider family; unsupported
      provider identifiers fail closed.
- [x] Initial availability cannot dispatch; a persisted unavailable state must
      precede availability.
- [x] Availability Recovery and Prompt Rules remain separate state machines.
- [x] A fresh read-only exact-session lookup runs immediately before delayed
      native transport in the background observer.
- [x] Missing or unreadable sessions stay armed in `waiting_for_session` and
      emit no input.
- [x] Legacy five-hour and weekly controls are read compatibly; conflicting
      destinations are disabled for human review during unification.

### Residual risk

A successful metadata lookup proves that the provider resolves the exact
session at that instant; it does not prove the graphical view is open or that a
later queue process will complete. Only a returned unique marker and later
canonical hooks provide E2E processing evidence.

## Task 081 - Availability Recovery task lifecycle gate

- [x] Capacity polling requires an active worker with a non-empty accepted task.
- [x] `finish` preserves user configuration but clears the pending recovery
      cycle and persists `paused_idle`.
- [x] A late hook without a task label cannot re-enable provider polling or
      native transport.
- [x] A new `start-task` rearms the rule without treating initial availability
      as a recovery transition.
- [x] Worker eligibility is checked again immediately before dispatch.

### Residual risk

Worker state and native transport are separate processes, so an operating-system
scheduling race can still exist if `finish` and an already-started transport
occur at the same instant. The observer checks eligibility before provider
polling and again before claiming dispatch; audit records remain necessary for
post-event diagnosis.

## Task 060 - Usage-gated red Prompt Rule ownership

- [x] The background observer advances only rules that require Codex usage;
      non-usage rules remain tray-owned to avoid competing dispatchers.
- [x] Canonical red timing is evaluated without an account read before the
      configured post-red delay becomes due.
- [x] Account evidence still requires the exact worker/session, post-due
      observation time and valid TTL.
- [x] Missing, inactive or malformed workers fail closed without synthetic red
      activity or input.
- [x] Claim-before-dispatch and no-retry-on-uncertainty remain unchanged.

### Residual risk

The continuous behavior depends on the installed prompt-rule observer using
the same database and control file as the tray. A process running as the same
local user can alter those files, and a started queue transport remains
preliminary until later exact-session evidence is recorded.

## Task 052 - Bidirectional Discord chat synchronization

- [x] Local persistence occurs before any Discord network request.
- [x] The configured question channel is verified from the webhook response.
- [x] Discord mentions are disabled for mirrored human and agent content.
- [x] Native delivery and Discord mirror states remain independent.
- [x] Rejected and uncertain writes are recorded without automatic retry.
- [x] Discord-to-Codex input still requires allowlist, direct reply correlation,
      an active question and an exact frozen destination.
- [x] Webhook and bot-authored transcript mirrors are ignored by the observer.
- [x] No webhook URL, bot token or remote authentication value is persisted.

### Residual risk

Discord webhook delivery and native Codex delivery are not an atomic
transaction. A timeout may leave the external write uncertain, so an operator
must inspect the channel before any manual resend. Explicit content published
through the chat is intentionally copied to the configured Discord channel and
therefore inherits that channel's retention and access policy.

## Task 041 - Desktop event notifications

- [x] The feature is opt-in and defaults to disabled for existing controls.
- [x] Durable cursors prevent replay after tray restart and rebasing suppresses
      events accumulated while notifications are disabled.
- [x] Notification text excludes prompt, question and answer contents.
- [x] Only persisted event types are mapped; arbitrary GUI contents are not
      inspected.
- [x] `dispatch_started` and `input_emitted` remain transport evidence and are
      not presented as successful AI interpretation.
- [x] The observer performs no network call, input dispatch or presence update.

### Residual risk

Desktop notifications are best-effort and depend on the graphical session and
desktop notification implementation. A local process running as the same user
can alter SQLite or `control.json`. The Codex `Stop` hook identifies a turn-end
event but does not contain or authenticate the response content. Platforms
without a persistent adapter are not observed.

## Task 040 - Prompt-rule Codex usage gate

- [x] The condition is opt-in and defaults to disabled for existing controls.
- [x] Dispatch requires sanitized `usage_available` evidence from the exact
      worker and session, observed after the rule became due and still valid.
- [x] Missing, expired, unknown and blocked states fail closed without input.
- [x] Waiting does not disable the rule, consume an occurrence or claim an
      uncertain dispatch.
- [x] The control file stores only the checkbox; balances, percentages,
      account identity and raw App Server payloads remain excluded.

### Residual risk

The gate depends on the separate Codex-limit observer remaining active. It is
a recent point-in-time account decision, not a reservation: availability may
change between observation and dispatch. The exact-session correlation avoids
cross-project evidence reuse but does not create an OS-level trust boundary.

## Task 058 - Independent quota recovery observer

- [x] Five-hour and weekly recovery are opt-in, disabled for legacy controls
      and persisted independently per worker profile.
- [x] Windows are selected by sanitized duration rather than primary/secondary
      position.
- [x] Dispatch requires a previously observed exhausted state followed by an
      available state; initial availability and unknown data fail closed.
- [x] State is claimed before native transport and one cycle cannot retry an
      uncertain result.
- [x] The observer never uses GUI input, Discord, synthetic activity, account
      identity, balances or persisted percentage values.
- [x] Prompt Rules retain their existing timers and usage-gate semantics.

### Residual risk

Codex may change its App Server field names or window durations. Such changes
produce `unknown` and suppress dispatch until the adapter is reviewed. A local
process running as the same user can still alter `control.json`, and a native
queue start remains preliminary until later session evidence is recorded.

## Task 056 - Codex repository inventory boundary

- [x] Inventory is read-only and never opens file content.
- [x] Reports aggregate category counts, not session filenames or the absolute
      home path.
- [x] Symlinks are skipped and unreadable paths fail closed.
- [x] Conversation JSONL is marked for schema review only, never export-ready.
- [x] Credentials, configuration, active databases, locks, runtime state,
      installation content, private auxiliary data and unknown paths are
      blocked.

### Residual risk

Filename-based classification cannot establish that a conversation candidate
is safe or compatible. No export, pairing, encryption or merge is enabled until
the event schema and redaction rules pass independent tests.

## Task 038 - AI-worker prompt-rule shutdown

- [x] The command derives one current worker from cwd, configured scope and the
      required session environment; it accepts no identity override.
- [x] Every rule in that profile is disabled before any future scheduler cycle.
- [x] Pending due time, attempt, dispatch and confirmation state are cleared.
- [x] Session, trigger, delay, text, repetition and occurrence limit are kept.
- [x] Global automation permission and every other profile remain unchanged.
- [x] Dry-run reports the affected enabled-rule count without persisting.
- [x] Re-enabling and editing remain human tray operations.

### Residual risk

The worker identity boundary prevents accidental cross-project mutation but is
not OS-level authorization. A process running as the same local user can change
cwd, session environment or the control file. Disabling is intentionally
one-way for AI workers; only the human tray can rearm the preserved rules.

## Task 036 - Linux tray launcher release

- [x] The release manifest and `SHA256SUMS` bind the launcher contents.
- [x] Verification requires an owner-executable launcher with valid Bash syntax.
- [x] The launcher accepts fixed executable and environment-file paths without
      evaluating their contents in a shell.
- [x] It uses only a per-user transient unit and never invokes `sudo`.
- [x] It performs tray preflight and duplicate detection before starting.
- [x] It does not enable automation, send input or mutate the presence database.

### Residual risk

The launcher relies on the integrity of the selected installed `ai-presence`
binary and environment-file path. Desktop notifications are best-effort, and a
graphical-session or optional PySide6 failure still requires terminal or journal
diagnosis. Checksum verification proves bundle integrity, not publisher identity.

## Task 034 - Prompt-rule rearming

- [x] An unchanged save preserves the active due time and cannot silently
      postpone an authorized prompt.
- [x] Re-enabling or editing a rule clears prior attempts, occurrence count,
      confirmation state and due time before arming a new cycle.
- [x] A red event older than the new arm time cannot make the rule immediately
      due.
- [x] Valid activity before the first red-triggered dispatch cancels that due
      time and requires a new red threshold.
- [x] Existing control documents without `armed_at` remain readable.
- [x] No retry, fallback, presence update or cross-profile mutation was added.

### Residual risk

The scheduler still depends on accurate hooks or heartbeats and on the tray
remaining active. Re-enabling a rule is an explicit new authorization for that
rule, but transport start remains preliminary and does not prove that Codex
processed the prompt.

## Task 031 - Reply observer resilience

- [x] SQLite contention waits for a bounded busy timeout instead of spinning.
- [x] Automatic retry is limited to read polling that failed before messages
      were returned for processing.
- [x] Backoff is exponential, capped and reset after a successful poll.
- [x] Configuration errors and permanent HTTP failures remain fail-closed.
- [x] Discord guidance, Codex delivery and uncertain input are never replayed
      by the observer loop.
- [x] Logs contain bounded status descriptions and no token, webhook, prompt or
      answer content.

### Residual risk

A process interruption can still occur after external input starts. Existing
question states intentionally suppress automatic replay in that case. Extended
SQLite locks or permanent Discord rejection still need operator diagnosis.

## Task 026 - Private Linux release bundle

- [x] Release construction refuses a dirty worktree by default and records the
      exact source commit and dirty state in a bounded manifest.
- [x] Every distributed artifact is bound by both manifest metadata and
      `SHA256SUMS`; the verifier rejects missing, extra, changed or traversing
      artifact names.
- [x] Installed-runtime verification uses a temporary home, scrubbed product
      environment and `pip --no-index --no-deps`.
- [x] The fresh installer accepts only a local wheel, rejects unsupported
      Python and unsafe root-like installation targets, and preserves an
      existing configuration.
- [x] Services, Codex hooks, tray startup, Discord integration and automation
      permissions remain explicit post-install actions.
- [x] The wheel retains Windows modules while the operational Windows runtime
      remains disabled and unsupported by default.

### Residual risk

SHA-256 proves bundle integrity after publication but not publisher identity;
private transfer must still use a trusted channel. Wheel installation executes
package build artifacts owned by the local user. The base bundle intentionally
does not vendor optional PySide6, system packages or Codex CLI. A clean bundle
and isolated smoke do not replace the authorized live upgrade, rollback and
service-state gate.

Private Linux releases use a canonical archive plus an external SHA-256
sidecar because GitHub renames `.env.example` when uploaded individually. Each
published archive must be downloaded again and pass its sidecar, all internal
checksums and the full isolated verifier. Supplementary individual assets are
not a substitute for that canonical path.

## Task 054 - Debian package

- [x] The package is built from the exact release wheel and records its source
      commit, dirty state, upstream version and wheel checksum.
- [x] The offline verifier checks package metadata, checksums, file modes,
      fixed command paths, maintainer script and isolated CLI/schema behavior.
- [x] Installation performs no network operation, user configuration, service
      activation, hook installation or automation authorization.
- [x] The removal script is fixed to the package's Python namespace and removes
      only generated `__pycache__` directories; it never accesses user state.
- [x] Disposable Debian 12 and Ubuntu 22.04/24.04 installs prove package
      installation, schema health and complete package-file removal.

### Residual risk

The `.deb` uses SHA-256 but is not signed by an APT repository key. Root trusts
the locally supplied artifact at installation. Container evidence does not
cover graphical tray behavior, desktop sessions, user systemd, Codex GUI or
suspend/resume. Those remain full-VM or physical-host validation work.

## Task 025 - Product diagnostics

- [x] `--version` uses the package constant and does not inspect distribution
      metadata from the current directory.
- [x] Schema inspection uses SQLite read-only mode and does not create a
      missing database.
- [x] Initialization migrates legacy schema 0 additively and rejects a schema
      newer than the runtime before applying DDL.
- [x] Doctor serializes bounded states only and excludes `.env` values, tokens,
      webhooks, alarm commands, prompts and session IDs.
- [x] Codex probing is limited to the local `queue --help` argument vector.
- [x] Service probing reuses fixed `systemctl --user show` calls without shell.
- [x] Doctor does not send input, notify, alarm, recover, migrate or restart.
- [x] JSON strict mode is suitable for preflight without changing state.

### Residual risk

Health checks are a point-in-time local observation. A service may fail after
the report, `codex queue --help` does not prove a later delivery, and SQLite
`quick_check` does not replace backups. A future updater must rerun preflight
around installation and preserve a rollback manifest.

## Task 025 - Transactional upgrade

- [x] Upgrade accepts only local `ai-presence-monitor` wheels and installs with
      `--no-index --no-deps`.
- [x] The rollback wheel version must match the installed runtime before any
      package mutation.
- [x] Database preflight rejects missing, corrupt, incomplete or newer schema.
- [x] Target wheel, rollback wheel and SQLite snapshot are private artifacts
      with SHA-256 values in an atomically replaced mode-0600 manifest.
- [x] Commands use fixed argument vectors and a sanitized child Python
      environment without shell execution.
- [x] Partial service stop is reversed before package installation.
- [x] Services started under a failed target package are stopped before
      package/database restoration.
- [x] Real upgrade requires `--authorize-once`; manual rollback additionally
      requires `--restore-database`.
- [x] Manual rollback accepts only a completed manifest inside the managed
      backup root and validates every artifact checksum.
- [x] Failure and uncertainty are persisted and never trigger an unbounded or
      silent retry.

### Residual risk

The updater trusts the local user who owns the private backup directory and
does not provide cryptographic publisher signatures. A valid but malicious
wheel can execute code during import or service startup. Manual rollback
intentionally discards database writes made after the pre-upgrade snapshot.
The tray is not stopped automatically and must be restarted separately. A
failed rollback or service restoration requires manual inspection before any
new transaction.

## Task 025 - Immediate product activation

- [x] Persistent `task-automation` authorizes only ordinary continuation after
      normative checks; it does not authorize recovery, answer dispatch or GUI
      automation.
- [x] Native input remains enabled while GUI and remote input remain disabled.
- [x] The Cinnamon autostart entry stores only executable and `.env` paths, not
      configuration values, and has mode `600`.
- [x] The post-upgrade E2E used one unique marker, exact worker/session, local
      native transport, zero delay and detached dispatch.
- [x] A later exact-session hook followed the marker; no synthetic automation
      event, retry, fallback, recovery, Discord message or alarm occurred.

### Residual risk

Persistent authorization permits future compliant AI-workers to invoke
ordinary native continuation without asking again. Operators must disable
`task-automation` when that standing permission is no longer intended. A
later hook proves session activity but still does not make an arbitrary
unmarked input attributable to one dispatch.

## Task 022 - Diagnostic foundation

- [x] Diagnostic tables are additive and do not alter presence clocks.
- [x] Evidence stores typed state and a bounded summary, not raw observer
      payloads, prompts or transcripts.
- [x] Worker, session and state identifiers reject empty, multiline, NUL and
      oversized values.
- [x] A diagnosis requires persisted evidence from the same worker and cannot
      combine conflicting Codex sessions.
- [x] Foreign keys protect diagnosis-evidence and incident-diagnosis links.
- [x] A partial unique index permits at most one open incident per worker.
- [x] Phase 1 contains no network calls, notifications, Codex input, retry or
      recovery execution.

### Residual risk

Future observers must map external payloads to the existing bounded vocabulary
instead of persisting them verbatim. A concise summary can still contain a
secret if a producer violates that contract, so observer implementations need
source-specific allowlists and tests before live activation.

## Task 022 - Codex App Server feasibility probe

- [x] Requests use an argument vector and dedicated stdio child without a
      shell, remote listener or inherited input transport.
- [x] `turn/start`, `turn/steer`, item injection, queue and GUI input have no
      allowed request path.
- [x] `thread/read` forces `includeTurns=false`; rate-limit reads exclude reset
      credit details.
- [x] Message, reasoning, command, patch, plan, transcript and audio deltas are
      opted out; unknown notifications are dropped.
- [x] Output uses typed allowlisted fields and excludes account ID, balances,
      titles, previews, items, raw errors and arbitrary server messages.
- [x] Metadata must match the requested thread, and cross-thread events are
      discarded.
- [x] The probe does not write SQLite, update activity, notify, alarm or recover.
- [x] A failed subscription is not retried automatically.

### Residual risk

`thread/resume` is observational but still loads or rejoins a thread inside the
child App Server. Keep positive `--subscribe-seconds` values limited to explicit
development tests. A future shared-daemon adapter needs authentication, local
socket permissions, client isolation and exact-session E2E before activation.

## Task 022 - Codex evidence observers

- [x] Recognized hooks map to constant evidence states and summaries; raw hook
      payloads, prompts, messages, commands and tool names are not persisted.
- [x] Unknown hooks do not create diagnostic evidence.
- [x] Hook and account-limit evidence use positive configurable TTLs.
- [x] The account observer exposes only `account/rateLimits/read` through the
      existing hard allowlist and discards raw App Server payloads.
- [x] The observer requires the exact active worker and rechecks it before each
      continuous poll.
- [x] Dry-run performs no SQLite write, and an idle or missing worker fails
      before a persisted read.
- [x] Diagnostic evidence does not modify presence clocks or worker state.
- [x] Phase 3 has no thread subscription, notification, alarm, Codex input,
      automatic retry, diagnosis or recovery path.

### Residual risk

Account-limit fields and classifications may evolve in future Codex versions.
Unknown documented values are collapsed into bounded fallback states instead
of being persisted verbatim. The diagnosis engine must still correlate this
evidence with independent observers before notifying the user.

## Task 022 - Linux system evidence observers

- [x] Linux-only runtime guard fails before collector execution on other
      platforms, including experimental Windows.
- [x] Process observation reads only `comm` and `stat` for an explicit positive
      PID; it does not read command lines, environments or open files.
- [x] Expected process names and systemd units use bounded allowlists.
- [x] PID start ticks detect replacement during one watcher lifetime.
- [x] Network observation reads only local route and link state and sends no
      DNS, HTTP, ICMP or other network traffic.
- [x] Boot IDs, actual process names, stderr and raw systemd output are never
      persisted or printed.
- [x] `systemctl` uses a fixed argument vector without a shell and parses only
      `LoadState`, `ActiveState` and `Result`.
- [x] Every fact has a positive TTL; dry-run writes no SQLite; idle or missing
      workers fail before persistence.
- [x] Phase 4 does not update presence, diagnose, notify, alarm, retry input or
      recover a worker.

### Residual risk

PID identity before the first successful sample can still be stale; provide an
expected process name. A local default route does not prove upstream or DNS
availability. Suspend detection occurs only after resume and can be lost if the
watcher is terminated. Service inactivity is not a fault unless a later policy
knows that the selected unit was required.

## Task 022 - Diagnosis engine

- [x] Only non-expired evidence is considered.
- [x] Newest-batch reduction prevents an older fact of the same source/kind
      from overriding its replacement while retaining simultaneous services.
- [x] Ambiguous current Codex sessions fail before diagnostic writes.
- [x] Direct account and interaction states use bounded allowlists.
- [x] Local network degradation is limited to low or medium confidence and
      never claims that an upstream Internet probe succeeded or failed.
- [x] Positive process, route, power, service and account facts do not prove
      worker activity by themselves.
- [x] Every persisted diagnosis links evidence; overdue causes also link a
      bounded protocol-threshold fact.
- [x] Dry-run does not add evidence, diagnosis or incident rows.
- [x] Incident updates preserve `last_notified_at` and one-open-per-worker.
- [x] Phase 5 has no notification, alarm, input, retry or recovery call path.

### Residual risk

The diagnosis is limited to the observers that were actually running and may
remain `unexplained_inactivity`. A local route cannot distinguish DNS, proxy,
firewall or upstream service failures. A required service must be selected
intentionally; selecting an optional service makes its inactivity eligible as
observer-health evidence. Phase 6 must preserve confidence and deduplicate from
the incident state instead of notifying from raw evidence.

## Task 022 - Diagnostic Discord notifications

- [x] Only one explicit policy module can consume an open incident for
      cause-aware delivery; observers and the diagnosis engine do not send.
- [x] A unique incident/event/channel row is reserved before network access.
- [x] Equivalent diagnoses deduplicate by bounded semantics instead of UUID.
- [x] The payload is bounded, replaces display backticks and disables Discord
      mention parsing.
- [x] The transport performs one POST, reads a bounded response and has no
      automatic retry or channel fallback.
- [x] HTTP rejection and transport uncertainty persist only bounded codes, not
      response bodies, URLs or raw exceptions.
- [x] Only confirmed delivery updates the incident notification timestamp.
- [x] Dry-run performs no network request or notification-row write; a missing
      webhook fails before reservation.
- [x] Telegram, local alarm, phone, Codex input and recovery are unreachable
      from this notification path.

### Residual risk

A timeout can occur after Discord accepted the message. The corresponding
`uncertain` row intentionally suppresses automatic retry, so an operator may
need to inspect Discord. A process interruption after reservation leaves
`pending` with the same suppression. Real Discord behavior remains a Phase 7
E2E gate and requires explicit authorization for the external message.

## Task 022 - Diagnostic Discord E2E

- [x] The user explicitly authorized one real diagnostic Discord message.
- [x] The E2E used a temporary isolated database and did not modify operational
      worker, evidence, incident or notification rows.
- [x] Dry-run reserved no attempt; the real invocation delivered once; the
      equivalent invocation returned `deduplicated` with one row.
- [x] The user confirmed exactly one unique marker in the intended alert
      channel.
- [x] Rejection, timeout, uncertainty and interruption fault injection made no
      second transport call.
- [x] No Telegram, alarm, phone, Codex input, recovery or permission change was
      used as fallback.

### Residual risk

The Discord bot cannot list messages in the alert channel and returned HTTP
403 during one read-only verification attempt. It was not retried. External
visibility therefore depends on webhook delivery plus explicit human channel
confirmation until the bot is intentionally granted read access or webhook
delivery is changed to return and persist a bounded Discord message ID.

## Task 022 - One-shot diagnostic recovery

- [x] Recovery has no observer, monitor-loop, diagnosis, notification or
      background-service trigger.
- [x] Eligibility is allowlisted by cause/confidence and requires a current,
      unexpired diagnosis for an active worker and open incident.
- [x] Incident and diagnosis must carry the same exact persisted Codex session.
- [x] A delivered Discord notification for the current semantic event is a
      prerequisite, not authorization.
- [x] Every real invocation requires `--authorize-once`; persistent automation
      permission is intentionally insufficient.
- [x] One incident/action row is reserved before native transport and prevents
      concurrent or later duplicate dispatch.
- [x] Uncertain transport stores only a bounded failure code; interruption
      leaves `pending`, and neither state is retried automatically.
- [x] Dry-run does not check the executable, reserve a row, send input or
      mutate worker state.
- [x] Only local `codex queue` is reachable; GUI, remote, delay, Telegram,
      alarm, phone and fallback paths are absent.
- [x] Recovery does not update presence clocks or resolve the incident.

### Residual risk

`dispatch_started` and `input_emitted` do not prove that Codex accepted or
processed the message. An interruption after the child starts may leave only a
`pending` row. Both outcomes deliberately block another automatic attempt and
require operator inspection plus later same-session hook/diagnosis evidence.
The private Linux 0.8.0 E2E used a noncritical exact session, a unique marker
the human did not type, and separate explicit authorization for one dispatch.
It produced one delivered Discord notification, one `dispatch_started`
recovery row, no presence-clock change and later same-session hooks. This does
not change the residual rule: transport state alone is insufficient, and no
uncertain or interrupted attempt may be retried.

## Task 001 - Codex Hook Observer

### 1. Injection

- [x] Nao usa SQL dinamico com interpolacao; operacoes SQLite usam parametros.
- [x] Nao usa `eval()` ou `exec()`.
- [x] O hook nao executa comandos vindos do JSON do Codex.

### 2. Dados Sensiveis

- [x] Webhooks e tokens continuam no `.env`, que esta no `.gitignore`.
- [x] Hook nao imprime payload por padrao.
- [x] Metadata gravada deve ser curta e nao incluir transcript completo.

### 3. Controle de Acesso

- [x] O hook grava apenas no banco configurado.
- [x] Hook gerado usa Python e `.env` absolutos para evitar ambiguidade.

### 4. Configuracoes Inseguras

- [x] Sem dependencia externa nova.
- [x] Sem rede dentro do hook.
- [x] Erros recuperaveis nao interrompem Codex por padrao.

### 5. Logs/Monitoring

- [x] Eventos de observer ficam no SQLite para auditoria local.
- [x] Notificacoes continuam centralizadas no monitor.

## Limites

- A instalacao do hook em `~/.codex/hooks.json` exige confianca/revisao no Codex via `/hooks`.
- O observer prova atividade de lifecycle do Codex, nao qualidade do trabalho produzido.

## Task 003 - Janela de expediente e repeticao

- [x] Repeticao de alerta usa intervalo minimo configurado por `PRESENCE_ALERT_REPEAT_SECONDS`.
- [x] Fora do expediente, `suppress_alerts` evita novos alertas quando a janela esta ativa.
- [x] Vermelho nao repete mensagem nem escalada externa no mesmo episodio de inatividade.
- [x] Somente nova atividade valida rearma um futuro alerta vermelho.
- [x] Comandos locais continuam restritos ao valor explicito de `RED_ALERT_COMMAND` no `.env`.
- [x] Estado do alarme nao armazena o comando em texto e usa permissao `600`.
- [x] `stop-alarm` valida PID, fingerprint e inicio antes de sinalizar.
- [x] GNU `timeout` limita todo alarme local, inclusive comandos em loop.
- [x] Windows limita o alarme em runner dedicado e encerra somente sua arvore.
- [x] Windows revalida PID, horario nativo de criacao e executavel antes da parada.

## Task 004 - Portabilidade

- [x] Wheel inclui somente o pacote `ai_presence_monitor`.
- [x] Hook recebe apenas caminho de Python e `.env` definidos localmente.
- [x] Instaladores de hook e systemd criam backup antes de substituir.
- [x] Desinstalacao do systemd cria backup recuperavel antes de remover.
- [x] `.env`, banco, build e metadata de pacote ficam ignorados pelo Git.
- [x] Escopo usa hash de caminho, sem gravar conteudo dos arquivos do projeto.

## Task 006 - Respostas remotas

- [x] Recurso remoto e entrega GUI desativados por padrao.
- [x] Token do bot e webhook permanecem somente no `.env`.
- [x] Bot usa allowlist de IDs numericos.
- [x] Somente resposta com `message_reference.message_id` e aceita.
- [x] Mensagens de bot, respostas vazias e canal diferente sao ignorados.
- [x] `allowed_mentions` impede mencoes disparadas pela pergunta.
- [x] Texto da resposta nao e executado por shell.
- [x] X11 e Win32 exigem ID e titulo capturados, revalidados antes da entrega.
- [x] No Linux, o clipboard anterior e restaurado; no Windows, ele nao e usado.
- [x] Falha GUI nao causa retry automatico.
- [x] Estados e erro ficam auditaveis no SQLite.
- [x] `--dry-run` nao acessa rede, banco nem GUI nos comandos de resposta.

### Risco residual

Um usuario autorizado controla texto que sera enviado ao Codex. Conta Discord
comprometida ou allowlist incorreta pode alterar o trabalho da IA. O mecanismo
nao substitui revisao de permissoes, isolamento do canal e validacao humana para
acoes destrutivas.

## Task 007 - Continue integrado

- [x] Texto e enviado por clipboard no Linux ou `SendInput` no Windows, sem shell.
- [x] Uma unica janela deve corresponder ao titulo.
- [x] ID e titulo sao revalidados depois do delay.
- [x] No Linux, o clipboard anterior e restaurado; no Windows, ele nao e usado.
- [x] `--dry-run` nao espera, nao acessa GUI e nao grava banco.
- [x] Falha GUI nao atualiza atividade.
- [x] Sincronizacao exige worker existente e ativo.
- [x] Sincronizacao preserva `last_signal_at` do Protocolo 1.
- [x] Evento diferencia automacao de hook posterior.
- [x] Nao existe retry automatico.
- [x] Configuracao real e segredos nao foram modificados.

### Risco residual

Uma emissao bem-sucedida prova que o sistema operacional aceitou os eventos de
entrada, nao que o Codex interpretou ou executou a mensagem. Por isso a
observacao reinicia apenas a janela normal do Protocolo 2; ausencia posterior de
hooks volta a produzir alerta.

## Task 012 - Windows

- [x] Win32 e acessado por argumentos tipados de `ctypes`, sem shell.
- [x] Texto remoto e enviado como Unicode por `SendInput`, nao como comando.
- [x] Falha de foreground impede clique e digitacao.
- [x] Tarefas usam `InteractiveToken` e `LeastPrivilege`, nao `SYSTEM`.
- [x] XML do Task Scheduler guarda caminhos, nao valores secretos do `.env`.
- [x] Desinstalacao remove somente os dois nomes de tarefa administrados.
- [x] `--dry-run` nao registra tarefa, nao escreve definicao e nao usa GUI.

### Risco residual Windows

Qualquer automacao de teclado pode influenciar a aplicacao alvo. A revalidacao
reduz selecao incorreta, mas nao substitui sessao desbloqueada, titulo especifico
e revisao humana antes de comandos destrutivos. O Windows tambem pode negar
foreground; o sistema falha fechado nessa situacao.

## Task 013 - Hardening operacional do observer

- [x] Limite de reinicio e aplicado somente ao observer de respostas.
- [x] Tres falhas em cinco minutos bloqueiam uma tempestade de reinicios.
- [x] O intervalo entre tentativas sobe de cinco para 30 segundos.
- [x] O monitor principal preserva sua politica independente.
- [x] Recuperacao exige corrigir a causa e executar `reset-failed`.
- [x] Nenhum token, webhook ou conteudo do `.env` entra na unidade.

### Risco residual

O limite interrompe recuperacao automatica depois de falhas persistentes. Essa
escolha evita carga e ruido indefinidos; depois de corrigir rede, canal ou
credenciais, o operador precisa liberar e iniciar a unidade explicitamente.

## Task 014 - Orientacao para respostas Discord invalidas

- [x] Orientacao exige pergunta pendente no mesmo canal.
- [x] Somente autor humano presente na allowlist pode receber o aviso.
- [x] Mensagens de bot e webhook nao geram resposta, evitando ciclo.
- [x] Mencao usa `parse=[]` e lista explicita com somente o autor validado.
- [x] Mensagem invalida nunca e persistida como resposta nem enviada a GUI.
- [x] Cursor avanca depois de uma tentativa de aviso, inclusive em timeout
      incerto, para impedir duplicacao automatica.
- [x] Nenhum token, webhook ou conteudo invalido e incluido no log.

### Risco residual

Um usuario permitido que converse normalmente no canal dedicado enquanto
existir pergunta pendente recebera orientacao. O canal deve permanecer dedicado
ao fluxo de perguntas. Falha do webhook pode impedir um aviso; por seguranca,
o sistema nao repete uma entrega cujo resultado externo seja incerto.

## Task 027 - Prompt temporizado one-shot

- [x] Desabilitado por default e habilitado somente por checkbox humano.
- [x] Sessao, vencimento e identificador sao congelados ao armar.
- [x] Destino e somente local nativo; nao existe fallback GUI ou remoto.
- [x] O estado e desarmado e salvo antes do transporte.
- [x] Falha, incerteza e estados preliminares nunca causam retry automatico.
- [x] Timer e transporte nao alteram relogios de presenca.
- [x] `control show` e doctor nao imprimem o texto programado.
- [x] Arquivo antigo recebe defaults aditivos sem migracao destrutiva.

### Risco residual

O prompt fica no `control.json` privado e aparece temporariamente nos
argumentos locais de `codex queue`; nao use segredos. Se a bandeja estiver
fechada ou o computador suspenso, a tentativa vencida ocorre na proxima
execucao. `dispatch_started` nao confirma processamento e nao autoriza retry.

## Task 028 - Perfis e gate de inatividade vermelha

- [x] Perfis usam o `worker_id` limitado e rejeitam vazio, quebra de linha, NUL
      ou tamanho excessivo.
- [x] O formato mantem defaults globais e adiciona perfis sem migracao
      destrutiva; uma gravacao preserva os demais perfis.
- [x] O seletor de perfil filtra sessoes observadas do mesmo worker.
- [x] O gate usa somente status ativo, relogio monitorado e threshold vermelho
      definidos pelo protocolo; nao usa estado de notificacao como autorizacao.
- [x] Worker ausente, idle, protocolo desconhecido ou relogio ausente falha
      fechado e nao envia input.
- [x] O prazo configurado continua obrigatorio e o claim one-shot ocorre antes
      do transporte, sem retry ou fallback.
- [x] Texto do prompt continua omitido da saida de `control show`.

### Risco residual

O `worker_id` e uma fronteira logica dentro da conta local, nao autenticacao
contra outro processo do mesmo usuario. Um perfil com gate vermelho depende de
hooks/heartbeats corretos; evidencia ausente pode tornar o worker vermelho mesmo
durante trabalho real. O envio continua sendo um input previamente autorizado,
nao prova processamento nem progresso, e requer hook posterior para atividade.

## Task 029 - Regras persistentes e limite por projeto

- [x] Cada regra possui ID unico, sessao exata, gatilho, atraso, texto,
      repeticao limitada e estado persistente.
- [x] Um perfil aceita no maximo 20 regras e cada repeticao no maximo 100
      ocorrencias.
- [x] Claim persistido ocorre antes de qualquer transporte.
- [x] Falha ou incerteza desabilita a regra sem retry.
- [x] Repeticao exige hook posterior do mesmo worker e da mesma sessao.
- [x] `task-automation` suspende regras e scheduler legado sem apagar campos.
- [x] `disable-current-automation` nao aceita overrides de identidade.
- [x] Mutacao de perfil explicito pela CLI e rejeitada; consulta permanece
      sanitizada e nao imprime os textos das regras.

### Risco residual

O limite de projeto evita erros de selecao, mas nao e uma fronteira de
seguranca do sistema operacional. Um processo sob o mesmo usuario pode mudar o
diretorio de trabalho ou editar `control.json`. Textos persistidos e argumentos
locais de `codex queue` nao devem conter segredos. Um hook posterior comprova
atividade da sessao, nao que o prompt especifico foi compreendido.

## Task 016 - Bandeja e entrada nativa

- [x] `codex queue` recebe lista de argumentos e nunca usa shell.
- [x] Sessao, endpoint e nomes de variavel rejeitam quebras de linha e NUL.
- [x] Endpoint remoto aceita somente `ws://`, `wss://` ou `unix://`.
- [x] Entrada remota exige nome de variavel e token presente no ambiente.
- [x] Valor do token nao entra em argumentos, `control.json` ou logs.
- [x] `control.json` usa gravacao atomica e modo `600` em POSIX.
- [x] Automacao de tarefas, entrada nativa, fallback GUI, destino remoto e sync
      possuem gates independentes.
- [x] Uma falha nativa nao inicia fallback nem retry automatico.
- [x] Sessao inferida vem somente de hook do mesmo worker.
- [x] PySide6 e importado somente quando a bandeja e iniciada.

### Risco residual

Quem controla a sessao local do usuario pode alterar `control.json` ou a
variavel de token. O app-server remoto do Codex e experimental e precisa de
TLS/tunel, autenticacao, firewall e revisao depois de atualizacoes. Habilitar
automacao e uma autorizacao persistente: desabilite-a ao terminar a cadeia de
tarefas.

O texto de `--message` e um argumento do processo `codex queue` e pode ficar
temporariamente visivel a ferramentas locais de inspecao de processos. Nao use
esse transporte para enviar senhas, tokens ou outros segredos.

## Task 017 - Despacho destacado na propria sessao

- [x] A deteccao compara somente o alvo exato com `CODEX_SESSION_ID` e
      `CODEX_THREAD_ID`.
- [x] O subprocesso continua usando lista de argumentos e nunca usa shell.
- [x] Entrada e saidas do processo destacado sao isoladas em `DEVNULL`.
- [x] POSIX cria nova sessao; Windows cria novo grupo sem janela.
- [x] `dispatch_started` nao grava atividade nem simula trabalho no Protocolo 2.
- [x] Falha ao criar o processo e reportada sem retry.
- [x] Falha posterior, ausencia de hook ou resultado incerto nao causa retry.
- [x] A bandeja sempre usa despacho destacado e permanece responsiva.
- [x] Hook isolado nao e tratado como prova da autoria de uma mensagem.
- [x] E2E nativo exige marcador exclusivo e confirmacao de que o humano nao o
      digitou.

### Risco residual

Depois que o processo destacado e criado, seu erro de saida nao retorna ao
chamador. Isso e intencional para romper a espera circular. A ausencia de hook
mantem o relogio de atividade inalterado e permite que o monitor alerte; o
operador deve diagnosticar antes de autorizar um novo envio.

A convencao humana `prossiga` versus automacao `continue` reduz ambiguidades,
mas nao constitui controle de acesso nem correlacao criptografica. Um teste
formal continua dependendo de marcador unico e trilha de auditoria.

## Task 019 - Gate do runtime Windows

- [x] Windows fica desabilitado por default seguro.
- [x] O opt-in e um booleano explicito e nao contem segredo.
- [x] O bloqueio ocorre antes de banco, rede, GUI ou instalacao operacional.
- [x] `--dry-run` nao contorna o gate.
- [x] Hooks Windows desabilitados falham abertos sem criar atividade falsa.
- [x] Parada de alarme, encerramento e desinstalacao permanecem acessiveis.
- [x] Nenhum backend, teste ou fonte Windows foi removido.

### Risco residual

Definir `PRESENCE_EXPERIMENTAL_WINDOWS_ENABLED=true` libera uma integracao que
ainda nao passou pelo gate externo real desta release. O operador deve usar uma
maquina de teste, desktop desbloqueado e dados nao sensiveis. O opt-in nao deve
ser distribuido em configuracoes Linux ou tratado como garantia de suporte.

## Task 020 - Entrega nativa de respostas Discord

- [x] Transporte e sessao sao congelados antes de publicar a pergunta.
- [x] Sessao ausente, antiga ou ambigua falha antes de acessar o Discord.
- [x] `codex queue` recebe lista de argumentos e nunca usa shell.
- [x] Resposta Discord nunca e interpretada como comando do sistema.
- [x] Falha nativa nao ativa fallback GUI nem retry automatico.
- [x] O observer aceita cada resposta correlacionada no maximo uma vez.
- [x] Hook de outra sessao nao confirma entrega nativa.
- [x] Destino remoto exige gate, endpoint e nome de variavel de token.
- [x] O valor do token remoto nao entra no SQLite, argumentos ou logs.
- [x] Bancos existentes recebem somente colunas nullable e preservam dados.
- [x] Modo `store` permite desativar entrega sem perder respostas autorizadas.

### Risco residual

O texto autorizado e passado como argumento de `codex queue` e pode ficar
temporariamente visivel a ferramentas locais de inspecao de processos. Nao use
o canal para senhas ou tokens. `input_emitted` comprova somente conclusao do
transporte; mesmo um hook posterior da sessao correta nao prova que o agente
interpretou corretamente a resposta. Timeout ou rejeicao permanecem incertos e
exigem verificacao humana antes de um retry manual.

## Task 087 - Explicit Mouse and Keyboard GUI Action

- Disabled by default, with per-project private settings and independent GUI
  permission. Save/load never arms an execution; each Run once needs human
  confirmation. No native prompt-rule or recovery observer invokes this path.
- Linux X11 only. Target title/ID are captured before waiting and validated
  again afterward. Foreground is checked before each keyboard event.
- Wait is cancellable. Profile changes, dialog completion and GUI-permission
  revocation request cancellation. Already emitted events cannot be undone.
- Each external X11 command has a five-second timeout; cancellation is checked
  between commands. A timeout is uncertain and never retried automatically.
- No shell interpolation, no automatic retry, no synthetic presence updates.
  Clipboard restoration runs even on cancellation or failure.
- CLI status omits saved message, title and window ID. No secrets should be
  entered into the saved message. Same-user processes remain trusted.
- Tests use mocked transport; real desktop input E2E remains separately gated.

## Task 089 - Bounded Physical-Input Schedules

Task 093 adds agent-scoped feature editing. The tool derives the current
project worker, rejects identity overrides, checks observed same-worker native
sessions, and permits only configuration fields. It cannot grant parent global,
task or transport permissions or emit physical input. Configure/enable requires
an active labeled task. Stop reasons are mandatory; Discord notification is
attempted first, but delivery failure must not prevent a local stop. Exit status
2 exposes that failure without automatic retry. These are trusted-user logical
boundaries, not OS-level isolation. Codex lifecycle Stop remains separate.

Task 091 adds a global AND project permission gate across automation. Saved
profile flags never override a disabled global flag. The CLI cannot bypass the
global pause with one-shot continuation authorization, and delayed CLI input
rechecks before dispatch. GUI pending actions cancel on live permission
revocation. Already emitted input cannot be recalled; manual chat, monitoring
and alerts remain independent. Tests use isolated state and mocked transport.

- One human confirmation authorizes one bounded schedule with a frozen target,
  trigger, message and send limit. Save/restart never starts or resumes input.
- Event/repeat schedules require a selected project with an active accepted
  task and saved task-automation/GUI permissions. The observer checks these
  before each scheduling decision; task completion or revocation stops it.
- Event clocks reuse the native prompt-rule timing helpers. Repetition requires
  a later observation of the exact selected session in the same project, then
  a positive interval. Maximum sends is bounded to 100 including the first.
- Pending state is transient. Cancellation, input uncertainty or transport
  failure terminates without replay. The process lock covers the whole schedule.
- Physical input cannot prove agent receipt or bind a visible window to a Codex
  session. The human must choose both correctly. A later hook proves session
  activity, not semantic acceptance; independent automation can still interfere.
