# Architecture

## Visao Geral

O AI Presence Monitor tem cinco blocos:

- **Producers**: CLI manual, menu interativo e observers.
- **Input Transports**: `codex queue` para sessoes exatas e X11/Win32 como
  fallback GUI explicito.
- **Event Store**: SQLite local via `PresenceStore`.
- **Rule Engine**: protocolos e limiares em `protocols.py`, janela de expediente em `work_window.py` e avaliacao em `cli._check_once`.
- **Notifiers**: Discord, Telegram e escalonamento vermelho.

## Encrypted cross-device chat boundary

Task 074 adds an opt-in synchronization boundary for the explicit agent chat.
It does not synchronize the live SQLite file or the Codex repository. Each
logical record is sealed separately for one approved recipient with an
ephemeral X25519 agreement, HKDF-SHA256, ChaCha20-Poly1305 and an Ed25519 sender
signature. Protocol version, sender, recipient, record identifier, timestamp
and ephemeral key are authenticated associated data.

The future relay receives ciphertext and minimum routing metadata only. Local
authorization remains independent: decrypting a record does not authorize
`codex queue`, continuation, GUI input or activity synchronization. Device key
storage, pairing, revocation, relay and import ledgers are subsequent phases;
the first phase has no network or database side effects.

Session 02 persists the private device identity only in a dedicated
passphrase-encrypted file. scrypt derives an AES-256-GCM key from the
passphrase, and the cleartext header is authenticated. Creation is
non-destructive and atomic; existing identities, symlinks and group/world
readable files fail closed. Approved peer public keys live in a separate
revocable registry. Neither file is SQLite data or application configuration,
and neither is created until a future explicit setup command requests it.

Session 03 defines the side-effect-free one-time pairing artifacts. Device A
signs a short-lived invitation containing a random 256-bit bearer secret;
Device B verifies it, compares a derived safety code through an independent
channel and signs an HMAC-bound acceptance. The inviter verifies both the
proof and Device B's signature before either side may persist trust. A private
replay ledger can consume pairing identifiers, but the future setup
coordinator must serialize peer approval and replay consumption. No pairing
artifact grants synchronization or AI-input permission by itself.

Session 04 projects each explicit chat message into one canonical immutable
record. Its deterministic ID binds the origin device and local message ID;
mutable delivery state is deliberately excluded. A dedicated mode-`0600`
SQLite journal stores only recipient-specific encrypted envelopes and bounded
transport metadata. Outbox rows are idempotent per record and recipient;
inbox rows are idempotent per record and are decrypted only when an approved
sender and the recipient key are available. The operational `presence.db` is
neither migrated nor copied. Discord external IDs require a separate immutable
provenance-event type because adding them later must not alter a base record.

Session 05 adds a relay service port, not a network server. An outer adapter
must authenticate a device before calling the service. The service binds
uploads to that sender, scopes pulls and acknowledgements to the recipient,
and enforces bounded envelope size, future-clock tolerance, atomic per-recipient
quota, retention and cursor pagination. The repository port requires quota
check plus insertion to be atomic. Its in-memory implementation is a
deterministic reference for tests and is not durable production storage.

Session 06 connects the local journal and relay through ports with at-least-once
delivery. Outbound retry is safe because relay upload and local outbox evidence
are idempotent. Inbound ordering is strict: verify and durably store the
encrypted inbox row, then acknowledge the relay. If acknowledgement is
uncertain, the next pull observes a local duplicate and retries only the ack.
The engine returns newly decrypted immutable records to a future read-model
merger; it still does not modify operational chat tables.

Session 07 adds the explicit merge boundary. Schema 5 introduces
`agent_sync_imports`, an additive provenance map from immutable record IDs to
new local message rows. The merger reuses the local worker/agent/session
conversation, inserts remote content with transport `sync` and state
`received`, and never updates an existing message. Source correlation stays in
the provenance row; the local correlation is `sync_record:<record_id>` for
idempotency. A conflicting payload for the same record ID fails closed.

Session 08 closes the restart gap between relay acknowledgement and local chat
projection. Sync-journal schema 2 adds nullable `merged_at_ms` evidence. The
application service first drains already-durable unmerged records, then runs
bounded push and pull, and finally drains newly imported records. It marks a
record merged only after the idempotent chat transaction succeeds. A crash or
uncertain marker write can therefore repeat the merge without duplicating a
message, while a relay failure cannot block recovery of an older local
backlog. This coordinator remains an explicitly invoked application service;
no timer, network server or background synchronization is enabled yet.

Session 09 coordinates the local commit of an already verified pairing. A
Linux advisory lock serializes mutations, and a private pending-intent file
records only the pairing ID, role, verified public identity, display name and
approval time. Peer approval is written before replay consumption. If either
later write is uncertain, explicit recovery repeats the idempotent approval,
repairs replay evidence and clears the intent. The coordinator rejects wrong
local identities, self-pairing, completed replay, revoked identities and unsafe
lock or state files. It does not transport pairing artifacts or enable sync.

Session 10 implements the durable relay repository behind the existing port.
A dedicated private SQLite database stores envelope JSON and minimum routing,
sequence, retention and acknowledgement metadata. `BEGIN IMMEDIATE` encloses
duplicate lookup, active-recipient quota and insertion, so independent relay
processes cannot both exceed one recipient's limit. Every read reconstructs
the signed envelope and verifies that its sender, recipient and record ID match
the indexed columns. This adapter is durable storage only; no HTTP listener,
device authentication, TLS endpoint or production path is configured.

Session 11 adds the relay's device-credential registry as another dedicated
private SQLite boundary. A versioned bearer token contains 256 random bits and
is returned only at issue or rotation time. The registry stores a
domain-separated SHA-256 hash, credential ID, opaque device ID, label and
lifecycle timestamps. A partial unique index enforces one active credential
per device; immediate transactions make issue, rotation and revocation atomic
across processes. Credential authentication identifies a relay caller only and
does not approve a peer, enable synchronization or authorize AI input.

Session 12 adds a framework-neutral WSGI boundary around those ports. It
accepts only HTTPS requests according to `wsgi.url_scheme`, authenticates one
device bearer credential, charges a durable per-device and per-operation
fixed-window limit, and delegates to the existing upload, pull and acknowledge
service methods. The adapter ignores forwarded-protocol headers, bounds JSON
bodies and query strings, rejects request bodies on pull/ack routes and emits
sanitized JSON errors with `no-store`. Ciphertext, credential hashes and rate
state remain in three separate private SQLite stores. This is an application
boundary only: no listener, TLS certificate, HTTP client or process-manager
configuration is enabled by the module.

Session 13 implements the matching local HTTPS transport. It accepts one
validated HTTPS origin, device ID and bearer token, uses the platform CA trust
store, rejects redirects and sets explicit timeout/response bounds. Responses
are converted back into the relay domain types only after exact schema checks.
The transport does not retry: an interrupted upload is uncertain and remains
in the existing encrypted outbox for a later idempotent sync cycle. Both HTTP
ends enforce a ten-envelope page ceiling, keeping one response below the
client's default five-megabyte bound under the default relay envelope policy.
The client credential is held in process memory only; secure provisioning and
runtime configuration remain a later phase.

Session 18 adds the operational relay composition root without changing the
relay protocol. One factory wires the three private SQLite stores into the WSGI
application; a no-argument environment factory lets a production WSGI server
load it from an explicit absolute state path. Separate administration commands
initialize stores and issue or revoke credentials with per-invocation
authorization. A new token is written only to an exclusive mode-`0600` file and
is never printed. The device preflight classifies Ubuntu-on-Termux as suitable
for bounded encrypted transport while explicitly excluding desktop, systemd,
`.deb` and Codex GUI guarantees.

## Observer Architecture

Observers nao decidem alertas. Eles apenas registram evidencias de atividade.

```text
Codex lifecycle hook
        |
        v
python absoluto -m ai_presence_monitor.codex_hook
        +-----------------------------+
        |                             |
        v                             v
PresenceStore.record_observation()  DiagnosticStore.record_evidence()
        |                             |
        +---------------+-------------+
                        |
                        v
              SQLite workers/events/diagnostics
        |
        v
monitor -> protocolos -> notificadores
```

## Cause-aware Diagnostic Foundation

Task 022 extends the observer boundary without changing the existing presence
protocols:

```text
source observers -> diagnostic evidence -> diagnosis engine
                                             |
                                             v
                                      incident lifecycle
                                             |
                                             v
                                      notification policy
                                             |
                                             v
                              explicit recovery coordinator
```

Observers remain fact producers. They do not choose severity, notify Discord or
trigger recovery. `DiagnosticStore` persists four separate concepts:

- `DiagnosticEvidence`: a bounded fact, source, state, worker, optional exact
  session, observation time and optional expiry;
- `Diagnosis`: a typed interpretation with confidence and immutable ordered
  links to one or more evidence records;
- `DiagnosticIncident`: one open episode per worker, with current diagnosis,
  severity, notification timestamp and resolution state.
- `DiagnosticRecovery`: one reserved action per incident/action pair, with
  bounded transport state and failure code.

Evidence and diagnoses are append-only. An open incident can change its current
diagnosis as stronger evidence arrives, preventing parallel observers from
creating contradictory user notifications. Each downstream stage remains an
explicit consumer: evidence collection cannot diagnose, diagnosis cannot
notify, and notification cannot invoke recovery.

The diagnostic tables are additive to the same SQLite database and do not
modify `workers.last_activity_at`, `workers.last_signal_at`, protocol alerts or
remote-question delivery. They store concise summaries rather than raw Codex
events or transcripts.

### Codex App Server feasibility boundary

The Task 022 Phase 2 probe uses a dedicated `codex app-server --stdio` child
with a hard method allowlist. Metadata-only `thread/read` and structured
`account/rateLimits/read` work from that process. An active GUI-owned thread is
`notLoaded` in the child, and `thread/resume` is rejected as
`thread_already_active`; therefore the child cannot receive the live event
stream for that existing session.

The supported near-term Codex evidence path is existing same-session hooks plus
safe account-limit polling. A live event adapter requires the Codex session to
be hosted through the same managed/multiplexed App Server boundary and remains
disabled until that topology passes its own E2E. The probe never records
evidence, updates presence clocks, sends notifications or performs recovery.

### Codex evidence observers

Phase 3 maps only recognized lifecycle hooks to constant diagnostic states.
These facts have a configured TTL and contain neither raw hook payloads nor
prompt, message, command or tool text. The legacy presence observation remains
separate and continues to update Protocol 2 activity only when the worker was
explicitly started.

The account-limit observer uses a fresh dedicated App Server child per poll and
calls only `account/rateLimits/read`. It stores an allowlisted account state as
diagnostic evidence for an exact active worker. The default mode performs one
poll; `--watch` revalidates the worker before every poll and stops after
`finish`.

```text
observe-codex-limits -> account/rateLimits/read -> sanitize/classify
                                                   |
                                                   v
                                      diagnostic_evidence only
```

Neither source updates `last_activity_at` or `last_signal_at` through its
diagnostic record. The limit observer does not subscribe to thread events,
diagnose a cause, create an incident, notify Discord, play an alarm or send
Codex input.

An opt-in prompt-rule usage gate consumes this evidence without changing that
producer boundary. Once the primary trigger is due, the scheduler requires the
latest exact-worker and exact-session account-limit evidence to be
`usage_available`, unexpired and observed no earlier than the due time. Every
other state is fail-closed as `waiting_for_usage`; it neither claims dispatch
nor consumes an occurrence. The scheduler never reads raw balances or calls
the App Server itself, so polling cadence and input remain separate concerns.

### Availability recovery and delayed session validation

Availability Recovery is an independent consumer, not a Prompt Rule subtype.
Its durable observer reacts to a normalized `unavailable -> available`
transition and never treats initial availability as recovery.

```text
provider factory
      |
      +--> capacity strategy ----> normalized availability
      +--> session validator ----> available | unknown
      +--> native dispatcher ----> preliminary transport state
                                      |
                                      v
                            later canonical hooks
```

The Codex family interprets the account-level usage permission and uses known
rate-limit windows only as a fail-closed fallback. Five-hour and weekly limits
remain adapter details. Unsupported provider families are not constructed.

The shared automation observer treats a temporary Codex App Server read error
as an unknown provider observation rather than a process failure. In that
cycle, Prompt Rules retain their preliminary local state, Availability
Recovery retains its persisted transition state, and neither consumer may
dispatch. A later successful read re-enters the same state machines normally;
the error path does not create presence activity or synthesize an
`unavailable -> available` transition.

Immediately before delayed Availability Recovery or Prompt Rule transport, the
Codex validator performs `thread/read` with `includeTurns=false` and checks the
returned exact ID. An unreadable target remains armed as
`waiting_for_session`; it does not trigger GUI fallback. This metadata check
proves addressability only at that instant. E2E processing still requires a
unique returned marker and later same-session hooks.

### Persistent automatic-dispatch audit

Schema 4 adds one append-only audit row immediately before each automatic
native transport. Prompt Rules and Availability Recovery share the store but
retain distinct `source` and `trigger` values.

```text
rule claim -> audit dispatching -> native transport -> preliminary state
                                             |
later exact-session hook -> fingerprint match + later timestamp -> confirmed
```

The session fingerprint is SHA-256 over the worker ID and exact session ID.
The database does not store the raw session ID, prompt text, account payload,
token, percentage or transport exception. A failed or uncertain transport is
terminal and cannot later become confirmed. Reconciliation is idempotent and
uses only a canonical hook observed after the attempt for the same worker and
fingerprint.

### Linux system evidence observers

Phase 4 adds `linux_evidence.py` and the Linux-only
`observe-linux-state` command. Four collectors remain independent:

```text
explicit PID -> /proc/PID/comm + stat --------> process evidence
/proc/net/route + /sys/class/net -------------> network evidence
CLOCK_BOOTTIME - monotonic elapsed gap --------> power evidence
explicit unit -> systemctl --user show --------> service evidence
                                                      |
                                                      v
                                           diagnostic_evidence only
```

The process collector binds an explicit positive PID to an optional expected
Linux process name and remembers kernel start ticks during one observer run.
This distinguishes missing, zombie, dead, mismatched and replaced processes
without reading command lines, environment variables or open files.

The network collector sends no packet. A default route or up link describes
only local kernel state and does not prove DNS or Internet reachability. The
power collector cannot run while the machine is suspended; in watch mode it
detects a resume afterward when `CLOCK_BOOTTIME` advanced farther than the
monotonic clock. The service collector accepts only bounded `.service` unit
names and parses allowlisted fields from `systemctl --user show` invoked without
a shell.

Network and power are enabled by default. Process and service targets are
explicit. The default command is one-shot; `--watch` checks the worker before
and after every sample, then stops after `finish`. Dry-run performs one local
sample without SQLite. Persisted facts expire and cannot update protocol
clocks, classify a cause, create incidents, notify or recover.

### Diagnosis engine and incident transitions

Phase 5 adds `diagnosis_engine.py` and the one-shot `diagnose` command:

```text
worker protocol clock + current diagnostic_evidence
                        |
                        v
       newest batch per source/kind + exact session filter
                        |
                        v
       deterministic cause + confidence + bounded summary
                        |
                        v
        immutable diagnosis -> one incident transition
```

The engine records a short workspace evidence fact for whether the worker is
inside or beyond its current protocol threshold. An overdue cause diagnosis
links both the cause fact and this threshold fact. Severity is not inferred by
an observer; it is the selected Protocol 1 or Protocol 2 threshold.

Multiple current session IDs fail closed unless the caller specifies one.
Session-neutral facts may support the selected session. Facts from another
session are excluded, and the persistence layer rejects any remaining
cross-session link. A healthy diagnosis resolves an existing incident;
non-healthy overdue diagnoses open or update the worker's one incident.

This phase does not call notification, alarm, Codex input or recovery code.
`last_notified_at` is preserved during updates for the Phase 6 notification
policy. `--dry-run` computes the same assessment and transition without adding
evidence, diagnosis or incident rows.

## Diagnostic Notification Policy

Phase 6 adds `diagnostic_notifications.py` as the only owner of cause-aware
Discord delivery:

```text
open diagnostic incident + current diagnosis
                    |
                    v
 semantic key(kind, confidence, severity)
                    |
                    v
 reserve diagnostic_notifications row
                    |
                    v
 one Discord POST -> delivered | rejected | uncertain
```

The database uniqueness boundary combines `incident_id`, semantic event key
and channel. It therefore ignores diagnosis UUID churn but rearms for a changed
cause, confidence, severity, or a new incident. Reservation happens before
network access, so concurrent commands and interrupted processes cannot create
an automatic duplicate. Existing `pending`, `rejected`, `uncertain` and
`delivered` rows are terminal for automatic dispatch of that event key.

Only confirmed delivery atomically updates both the ledger row and the
incident's `last_notified_at`. HTTP rejection and transport uncertainty retain
bounded status/failure codes without raw response bodies. Dry-run constructs
the same bounded payload but neither reserves a row nor accesses the network.
Missing webhook configuration fails before reservation.

This policy uses the existing alert webhook, with the configured red webhook
preferred for red severity. It does not call the general multi-channel
notifier, Telegram, alarm, phone, Codex input or recovery paths.

## One-Shot Recovery Coordinator

Phase 8 adds `recovery_coordinator.py` as an explicitly invoked consumer. It is
not called by observers, the diagnosis engine, notification delivery, the
monitor loop, or a background service:

```text
active worker + eligible current diagnosis + exact session
                         +
        delivered semantic Discord notification
                         |
                         v
       reserve diagnostic_recoveries(incident, native_continue)
                         |
                         v
        one local codex queue dispatch -> transport state
```

Eligibility is intentionally narrow: `codex_closed` at medium/high confidence
or `codex_crashed` at high confidence, with an unexpired diagnosis and matching
incident/diagnosis session. Real execution also requires the one-invocation
`--authorize-once` flag; persistent task automation is not authorization.

The unique boundary is `(incident_id, action)`. Reservation precedes transport,
so a concurrent invocation, interruption, detached dispatch, success, or
uncertain result cannot cause a second dispatch for that incident. Dry-run
evaluates the same domain gates without checking the Codex executable,
reserving a row, or sending input.

Only local native input is reachable. GUI, remote input, delay, Telegram,
alarm, phone and chained recovery are absent. A recovery attempt never mutates
presence clocks or resolves the incident. `dispatch_started` and
`input_emitted` remain transport evidence; a later same-session hook plus a new
diagnosis transition is required to establish resumed work.

## Tipos de Sinal

- `start`, `heartbeat`, `finish`: sinais publicos, podem postar no canal de ponto.
- `touch`: atividade silenciosa manual.
- `observation`: atividade silenciosa automatica de observer.
- `observation:automation:continue`: entrada de continuidade emitida com
  sucesso para um worker ja ativo.

No Protocolo 2, o relogio monitorado e `last_activity_at`. Portanto `touch` e `observation` evitam falsos alertas enquanto houver evidencia recente de atividade.

O evento de continuidade concede uma nova janela normal de inatividade, mas nao
mantem o worker ativo indefinidamente. Um hook posterior continua sendo a
evidencia de atividade subsequente do Codex. No Protocolo 1, observacoes
preservam `last_signal_at` e nao substituem heartbeat.

## Work Window Policy

A janela de expediente e uma politica do monitor, nao dos protocolos.

```text
monitor
  |
  v
work_window.py -> dentro do expediente?
  |
  v
protocolos -> thresholds -> repeticao/escalada -> notificadores
```

Com `PRESENCE_WORK_WINDOW_ENABLED=true`, o monitor pode suprimir alertas fora
do horario configurado. Dentro do expediente,
`PRESENCE_ALERT_REPEAT_ENABLED=true` permite reenviar amarelo e laranja depois
de `PRESENCE_ALERT_REPEAT_SECONDS`, enquanto o worker continuar ativo e
atrasado. Vermelho e one-shot por episodio de inatividade e so e rearmado por
atividade valida.

## CodexHookObserver

`ai_presence_monitor.codex_hook` implementa o observer do Codex. Ele:

- le JSON de hook via `stdin`;
- aceita `hook_event_name` e `hookEventName`;
- extrai metadata segura e curta;
- grava `observation:codex:<evento>` no SQLite;
- para hooks reconhecidos, grava tambem evidencia diagnostica curta e com TTL;
- nao envia notificacoes nem faz chamadas de rede.

Por padrao, `PRESENCE_CODEX_AUTO_START=false`. Assim, o observer nao cria ou reativa worker sozinho. Isso preserva o Protocolo 2: `start` e `finish` continuam sendo os sinais publicos de ciclo de tarefa.

## Portabilidade

`config.resolve_env_path` seleciona o `.env` explicito, local ou da configuracao
do usuario. Caminhos relativos de dados sao resolvidos contra o diretorio desse
arquivo.

`identity.scoped_worker_id` acrescenta projeto e/ou sessao a identidade base sem
alterar o esquema SQLite. O modo `global` preserva IDs da versao 0.1.

O instalador de hooks e o gerador systemd usam `sys.executable`. Assim, a
integracao aponta para o ambiente Python onde o pacote foi instalado, e nao para
o checkout do codigo-fonte.

## Remote Question Observer

O fluxo de respostas remotas e separado do monitor de presenca:

```text
ask-user -> webhook Discord -> remote_questions
                                  |
Discord REST polling -> validacao-+-> resposta autorizada
                                  |
                +-----------------+------------------+
                | native          | gui              | store
                v                 v                  v
    NativeCodexAnswerDispatcher   GuiQuestion...     SQLite
                |                 /        \
          codex queue           X11       Win32
                |                 |
                +--------+--------+
                         v
          input_emitted -> hook correlacionado -> delivery_confirmed
```

`discord_questions.py` encapsula HTTP. `remote_questions.py` aplica correlacao,
allowlist, resolucao imutavel do alvo e estados. `answer_dispatch.py` define a
Strategy de entrega. O nativo usa a sessao exata salva na pergunta; o GUI atua
somente no ID capturado e revalidado da janela da plataforma. Uma falha nativa
nunca seleciona a GUI nem gera retry automatico.

O alvo nativo e resolvido antes da publicacao pela ordem: argumento explicito,
ambiente Codex, controle persistido ou uma unica sessao recente do mesmo
worker. Endpoint remoto e nome da variavel de token podem ser persistidos, mas
o token continua somente no ambiente. Hooks confirmam entrega nativa apenas
quando `worker_id` e `session_id` correspondem ao registro da pergunta. Registros
GUI anteriores a esta estrategia preservam a confirmacao por worker.

O polling possui unidade systemd ou tarefa agendada separada. Assim, falha de
Discord ou da GUI nao interrompe o monitor de atrasos nem o hook passivo.
Uma falha transitoria de leitura anterior ao processamento usa backoff
exponencial limitado dentro do processo; uma leitura bem-sucedida restaura o
intervalo normal. O `PresenceStore` aplica espera SQLite limitada para absorver
contencao curta entre os processos locais.
Mensagens humanas de usuarios permitidos passam por classificacao antes da
aceitacao. Se ainda houver pergunta pendente, ausencia de referencia,
referencia sem correspondencia ou conteudo vazio gera uma unica tentativa de
orientacao pelo webhook. O cursor avanca mesmo se o aviso falhar, evitando
duplicacao depois de timeout incerto. Bots, webhooks e autores fora da
allowlist nao recebem feedback.

No Linux, a unidade do observer usa `Restart=on-failure`, espera 30 segundos e
aceita no maximo tres inicios com falha em cinco minutos. O monitor principal
continua com `Restart=always` e espera de cinco segundos. Erro de configuracao,
HTTP permanente ou falha inesperada ainda termina o observer e aciona essa
protecao. No Windows, o Task Scheduler ja limita a tres reinicializacoes em
falha.

## Agent Chat and Discord Synchronization

`agent_conversations` is scoped by worker, agent and exact Codex session.
`agent_messages` stores one logical message and two independent delivery
surfaces: the primary native/local state and the Discord mirror metadata. The
schema-3 migration adds nullable channel ID, external message ID, state and a
bounded error code without rewriting existing transcripts.

When remote questions are enabled, tray-composed human messages are persisted,
sent to the exact Codex session and then mirrored through the configured
question webhook. `publish-agent-message` persists an explicit agent response
and mirrors it through the same verified channel. Network uncertainty is
recorded and never retried automatically, because the webhook may have accepted
the request before the connection failed.

The reverse direction is intentionally narrower. Discord content becomes
Codex input only through `ask-user`: the reply observer requires the configured
channel, an allowed human author, a direct reference to an unexpired pending
question and its frozen exact-session destination. Webhook and bot messages are
ignored by the input classifier, so transcript mirrors cannot feed themselves
back into Codex.

The bounded backfill adapter is a separate recovery path. The operator supplies
an exact local project/session and the source worker marker. The adapter reads
at most 1,000 recent messages, accepts only the configured channel and webhook,
parses the monitor's exact immutable marker grammar and imports allowlisted
human text only when it directly references a valid marked question in that
same bounded result. Imported rows use Discord message IDs as idempotent
correlations and remain `transport=discord`; they are never dispatched to
Codex. Dry-run performs no network or database access, and every real run
requires `--authorize-once`.

The operational synchronization CLI is intentionally single-cycle. An exact
local message is transformed into an immutable `SyncChatRecord`, encrypted once
per explicitly selected active peer and persisted in the private outbox before
network use. `sync-once` unlocks the local identity and relay profile, merges any
durable inbox backlog, pushes pending envelopes, pulls a bounded page, records
the inbox before acknowledgement and projects it idempotently into agent chat.
Imported `sync_record` messages cannot be enqueued again, preventing forwarding
loops. Both real commands require invocation-level authorization and no command
enables background execution.

The Linux tray adds a manual application layer over the same service. A
`CodexSessionSubject` reads allowlisted `thread/list` metadata and overlays it
with exact-session hooks from `PresenceStore`. It notifies GUI observers only
when the sanitized snapshot changes. A worker must still be active and its
session hook must remain inside that worker protocol's red-inactivity window
(30 minutes for Protocol 1 and 15 for Protocol 2) before the GUI labels that
session active. This avoids treating standalone app-server `notLoaded` history
or stale workers as live execution.

`SynchronizationDialog` is an observer, not a scheduler. Its explicit button
builds `SyncApplicationService` for one bounded cycle on a worker thread. The
session list does not scope that cycle: synchronization remains device-wide for
already queued encrypted chat records. Password fields are cleared before the
thread starts and the dialog cannot close until the cycle returns. No background
sync, daemon remote control or implicit authorization is introduced.
Session refresh runs on a separate read-only worker thread and reaches Qt only
through queued signals, so an app-server timeout does not freeze the interface.

## Continue Integrado

```text
CLI/bandeja -> ControlStore -> resolve sessao/alvo -> delay
                                      |
                     +----------------+----------------+
                     |                                 |
                     v                                 v
       CodexQueueClient (`codex queue`)      dispatcher GUI opt-in
              |                  |                      |
      propria sessao       outra sessao                |
              |                  |                      |
              v                  +----------+-----------+
     dispatch_started                       |
              |                             v
              |                      input_emitted
              |                             |
              |          worker active? ---+--- nao -> sem sync
              |                 |
              |                 v
              |  observation:automation:continue -> last_activity_at
              |                 |
              +-----------------+----------------+
                                                 |
                                                 v
                                      hook posterior do Codex
```

`continue_task.py` coordena o caso de uso. `codex_input.py` encapsula o
subprocesso nativo sem shell e o destino local/remoto. `gui_answer.py` permanece
como fallback de despacho textual. A propria sessao e detectada pelas variaveis
do ambiente Codex e usa processo destacado. `dispatch_started` nao altera o
SQLite; somente o hook posterior registra atividade. Emissoes sincronas podem
sincronizar o worker depois do sucesso. Falha ou cancelamento nunca alteram o
SQLite.

## Bandeja e Politica de Automacao

`control.py` persiste `ControlSettings` em JSON por substituicao atomica. O
objeto `settings` continua sendo o default global compativel; o mapa aditivo
`profiles` guarda uma copia completa por `worker_id`. Um perfil ausente herda as
preferencias globais sem escrita, mas nao herda tentativa armada, sessao,
vencimento ou UUID; a primeira gravacao cria seu snapshot independente.
Salvar um perfil preserva todos os demais. Por padrao, o arquivo fica na area de
estado do usuario, fora do checkout, e nao armazena token, somente o nome da
variavel de ambiente. CLI e `tray.py` leem o mesmo arquivo.

`tray.py` importa PySide6 apenas ao iniciar a interface. Isso mantem a camada
grafica fora da dependencia base e permite executar monitor/hooks em ambientes
sem desktop. O menu oferece quatro comandos; o dialogo de preferencias edita as
flags e o compositor chama o mesmo `send_native_message` usado pela CLI.

### Observador de notificacoes do desktop

`desktop_notifications.py` e uma camada pura entre o SQLite e a apresentacao
Qt. Ela le somente fatos persistidos, traduz eventos aceitos para mensagens
curtas e mantem cursores em `observer_state`:

```text
events -------+
alerts -------+--> DesktopNotificationObserver --> QSystemTrayIcon.showMessage
questions ----+                 |
                                +--> observer_state cursors
prompt rules ----------------------> result notification under the same gate
```

O primeiro poll ancora eventos e alertas no maior ID atual, evitando replay de
historico. Perguntas pendentes existentes ainda sao acionaveis e recebem um
aviso uma unica vez. Mudancas posteriores de estado sao deduplicadas por
`question_id` e status. Desabilitar o recurso reconhece o estado corrente para
que a reativacao nao produza backlog.

O observer nao acessa rede, nao envia input e nao atualiza relogios de presenca.
Ele distingue `Stop`, `input_emitted` e `delivery_confirmed` segundo a evidencia
real de cada estado. Somente adapters que persistem fatos no banco entram nesse
fluxo; leitura generica de texto de outras interfaces graficas fica fora do
contrato atual.

A permissao `task_automation_enabled` e um gate, nao um scheduler. A decisao de
executar `continue` continua pertencendo ao AI-worker e as pre-condicoes
normativas da tarefa.

`scheduled_prompt.py` implementa um scheduler diferente e explicitamente
humano: uma unica mensagem, sessao local exata e vencimento absoluto por perfil.
A bandeja consulta todos os perfis com `QTimer`, mas o nucleo e independente de
Qt. O gate opcional consulta o worker exato no `PresenceStore`, usa
`last_signal_at`/30 minutos no Protocolo 1 e `last_activity_at`/15 minutos no
Protocolo 2. O prazo configurado e o minimo: depois dele, um worker ainda nao
vermelho permanece armado. Worker ausente ou idle falha fechado. Antes de chamar
`codex queue`, o scheduler grava o agendamento como desabilitado e
`dispatching`; conclusao, falha ou incerteza apenas atualizam o estado e nunca
rearmam a tentativa. Um UUID impede que a conclusao de uma tentativa antiga
sobrescreva um novo agendamento criado concorrentemente.

`prompt_rules.py` generaliza esse contrato sem remover a compatibilidade
legada. Cada perfil possui uma colecao limitada de regras com ID estavel,
gatilho por ativacao, ultima atividade ou inatividade amarela, laranja e
vermelha, atraso, texto e repeticao limitada. O estado
de cada regra vive no mesmo `control.json`, portanto reiniciar a bandeja nao
perde checkboxes, campos, vencimentos ou espera de confirmacao. O scheduler
persiste tambem o instante de armamento. Configuracao inalterada preserva o
prazo; reabilitacao ou mudanca de campo cria um ciclo limpo. No primeiro envio
com gatilho por evento, o vencimento usa o maior valor entre o evento canonico
e o armamento atual, evitando reaproveitar um episodio antigo. Nova atividade
antes do envio recalcula o vencimento pelo relogio e threshold escolhidos. O
scheduler processa no maximo um transporte por perfil em cada ciclo, faz claim antes do
input e desabilita a regra em falha ou incerteza.

Depois de um envio repetitivo, a regra permanece em
`waiting_for_confirmation`. Somente uma observacao posterior do mesmo
`worker_id` e da mesma sessao exata cria o proximo vencimento. Isso evita que um
timer isolado simule continuidade indefinida. `task_automation_enabled` e o
interruptor superior tanto das regras quanto do scheduler legado.

`disable-current-automation` e `disable-current-prompt-rules` derivam o perfil
do diretorio atual, escopo configurado e ID de sessao no ambiente, sem
argumentos de identidade. O primeiro suspende o interruptor superior; o segundo
desarma apenas as regras, limpa estado transitorio e preserva configuracao.
Mutacoes de `control --profile` sao rejeitadas; a bandeja e a superficie humana
de edicao e reativacao. Essa separacao e uma barreira contra erro acidental, nao
autenticacao contra processos executados pelo mesmo usuario local.

## Source Layout

O pacote instalavel fica em `src/ai_presence_monitor`. Testes usam
`PYTHONPATH=src` ou uma instalacao editavel. `main.py` e o wrapper de hook
adicionam `src/` explicitamente somente para preservar os entrypoints locais de
compatibilidade.

## Product Health and Schema Contract

`store.py` owns `SCHEMA_VERSION` and records it in SQLite `PRAGMA user_version`
after the idempotent schema initialization succeeds. Runtime initialization
accepts legacy versions, applies additive migrations and records the current
version.
It rejects a database newer than the runtime before applying DDL.

`inspect_schema` opens existing databases with SQLite `mode=ro`, runs
`quick_check`, compares required tables and never creates a missing file.
`schema-status` exposes only bounded status fields.

`product_health.py` composes read-only checks for runtime, platform,
configuration permissions, SQLite, controls, hooks, `codex queue`, user
services and tray autostart. It receives sanitized states from existing
adapters and never serializes `.env` values, webhook URLs, tokens, prompts or
session IDs. Default exit status fails errors; strict mode also fails warnings.

## Transactional Package Lifecycle

`updater.py` implements the supported Linux package transaction around the
dedicated runtime interpreter. It accepts only local wheels, validates the
rollback version against the installed module from a clean child process, and
uses fixed argument vectors without a shell. Package installation uses
`--no-index --no-deps`.

Before mutation it copies target and rollback wheels, creates a SQLite backup
through the backup API, computes SHA-256 values and writes an atomic mode-0600
manifest under the user state directory. The transaction records which managed
services were active. Partial service stops are reversed before installation;
partial postflight starts are stopped before package/database rollback.

The postflight initializes additive migrations, verifies the installed version
and requires every intrinsic `doctor` check to be healthy. Host-dependent
service, hook, Codex and tray observations do not mask package health; original
active services are tracked and restored by the transaction itself. Manual
rollback validates the managed manifest and all checksums, snapshots the current
upgraded database, then requires explicit acknowledgement before restoring the
older snapshot.
The tray is a desktop process rather than a managed service and remains outside
this transaction.

## Fronteira de Plataforma

O entrypoint `ai-presence` e gerado pelo empacotamento Python no Linux e no
Windows. Alias de shell nao faz parte do contrato porque hooks, subprocessos e
servicos podem executar sem carregar configuracao interativa do shell.

O nucleo de configuracao, identidade, protocolos e SQLite e independente da
plataforma. `platform_integration.py` implementa Abstract Factory e cria tres
produtos coerentes:

Desde a versao 0.6.2, `ensure_runtime_enabled` atua antes da criacao desses
produtos: Linux e habilitado por padrao, enquanto a familia Windows preservada exige
`PRESENCE_EXPERIMENTAL_WINDOWS_ENABLED=true`. O gate altera disponibilidade,
nao a estrutura das implementacoes concretas.

```text
PlatformIntegrationFactory
  +-- LinuxPlatformFactory
  |     +-- X11GuiAnswerDispatcher
  |     +-- LinuxAlarmProcessBackend
  |     `-- LinuxBackgroundServiceManager
  `-- WindowsPlatformFactory
        +-- Win32GuiAnswerDispatcher
        +-- WindowsAlarmProcessBackend
        `-- WindowsTaskSchedulerService
```

`continue_task.py`, `remote_questions.py`, `alarm.py` e a CLI dependem dos
contratos, nao da implementacao nativa. Imports de Win32 sao tardios para que o
pacote continue importavel no Linux.

## Controle do Alarme Local

`alarm.py` inicia o comando vermelho em uma nova sessao de processo e persiste
somente PID, fingerprint e token de inicio. Antes de iniciar outro alarme, o
controlador confirma que o processo registrado ainda e o mesmo.

No Linux, o comando e envolvido por GNU `timeout` e a identidade e lida em
`/proc`. No Windows, `CommandLineToArgvW` interpreta o comando, um runner Python
aplica o limite e `GetProcessTimes` mais `QueryFullProcessImageNameW` fornecem a
identidade. `taskkill /T /F` encerra somente a arvore do runner revalidado.

Uma thread chama `wait()` para coletar corretamente o filho e remover o estado
quando o som termina. `stop-alarm` revalida PID, fingerprint e token antes de
sinalizar o grupo, evitando encerrar um processo reutilizado por engano.
