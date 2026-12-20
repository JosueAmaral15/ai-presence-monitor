# Decisions

## 2026-12-20 - Preserve live data instead of rehearsing a destructive rollback

**Decision**: do not restore the December 18 database snapshot solely to
rehearse the 0.15.5 release rollback. Preserve the healthy installed 0.15.5
runtime and all operational records created after that snapshot.

**Reason**: the authenticated rollback wheel, database snapshot, manifest and
checksums are present, and the read-only preflight returned `would_rollback`
from 0.15.5 to 0.15.4. A real rehearsal would nevertheless replace the live
database with an older snapshot and discard newer records. The owner explicitly
requires preserving current improvements and data, and prefers diagnosis and
repair with an explicit request for help before rollback.

**Limit**: this decision is a data-preservation exception for the private Linux
0.15.5 main promotion. It does not claim that a real manual rollback passed,
does not weaken the two acknowledgements required by `rollback-upgrade`, and
does not authorize rollback in a future incident. A future release may satisfy
the recovery gate in an isolated operational environment with representative
data and no live-record loss.

## 2026-12-20 - Private Linux 0.15.5 may use a version-specific hosted-CI exception

**Decision**: permit the private Linux 0.15.5 candidate to advance from
`develop` to `main` only after the exact committed candidate passes the full
local quality gate, Python 3.10/3.11/3.12 matrix, clean release verification,
Debian checks and required operational gates.

**Reason**: hosted Quality run
[`50278537179`](https://github.com/JosueAmaral15/ai-presence-monitor/actions/runs/50278537179)
targeted `develop` commit `59e7fc2`, but its three Linux jobs and Debian-source
job each executed zero steps. GitHub annotated the jobs with an account-level
billing lock, so the run is an external failure and supplies no test evidence.
The owner explicitly requested completion of the private `develop` to `main`
promotion while that account condition remains unresolved.

**Limit**: the exception is limited to this private Linux 0.15.5 main
promotion. It does not mark hosted CI as passed and does not authorize a tag,
GitHub Release, public artifact publication, PPA upload, Windows production
support or an exception for another version. Roadmap features that remain
disabled, such as hosted encrypted synchronization, are not claimed as
production-ready by this promotion.

## 2026-11-30 - Merge remote chat as an additive local projection

**Decision**: validated remote records create new local `sync` messages and a
schema-5 provenance mapping. They never overwrite local messages, inherit
native delivery state or reuse source correlation as a local dispatch key.

**Reason**:

- a synchronized copy must appear in the existing chat UI and history;
- source Discord/Codex evidence belongs to the origin device and may be stale;
- one record ID must map to one immutable local projection;
- preserving source provenance separately supports audit without granting
  execution authority.

**Consequence**: schema downgrade is unsupported and destructive rollback is
forbidden. Disabling synchronization leaves imported chat copies intact. A
future service will call the merger for newly imported records, but it must not
turn those records into AI input without a separate human-authorized action.

## 2026-11-30 - Import encrypted records before relay acknowledgement

**Decision**: inbound synchronization commits the encrypted inbox envelope
before acknowledging the relay. A duplicate local import after an uncertain
ack is durable evidence that the engine may retry acknowledgement without
decrypting or importing the message again.

**Reason**:

- acknowledging first can permanently lose a message after a local crash;
- retrying an uncertain upload or ack is unavoidable on real networks;
- record and recipient idempotency already make at-least-once delivery safe;
- transport completion must stay distinct from chat merge and AI processing.

**Consequence**: the engine may return no newly imported record while still
acknowledging one duplicate after recovery. A future service must persist its
pagination progress conservatively and surface poison envelopes without
automatically acknowledging them.

## 2026-11-30 - Keep relay policy independent from hosting provider

**Decision**: the ciphertext relay is a policy service behind a repository
protocol. HTTP/TLS authentication supplies a verified device ID; durable
storage atomically enforces recipient quota and insertion. The core exposes
upload, recipient-scoped pull, acknowledgement and retention purge only.

**Reason**:

- Vercel, another serverless platform or a conventional service may require
  different durable databases;
- authorization and quota rules must remain identical across adapters;
- an untrusted relay does not need decryption keys or chat schema knowledge;
- atomic capacity enforcement prevents concurrent uploads from bypassing
  recipient quota.

**Consequence**: the in-memory repository is test-only. Production still
requires a TLS HTTP adapter, high-entropy credential issuance, a transactional
managed repository, abuse controls, observability without payload logging and
deployment validation. Relay acknowledgement remains transport evidence only.

## 2026-11-30 - Keep synchronization state in a ciphertext journal

**Decision**: synchronization uses a dedicated private SQLite journal rather
than adding outbox/inbox state to the operational presence database. The base
chat record contains immutable message data, source transport and correlation;
mutable delivery status and Discord external IDs are excluded.

**Reason**:

- copying or coupling the live presence database would increase corruption and
  migration risk;
- deterministic record IDs require one canonical payload for the lifetime of a
  message;
- Discord and Codex delivery evidence can change after message creation;
- storing envelopes instead of imported plaintext preserves the E2EE boundary
  in offline queues.

**Consequence**: the future merge coordinator decrypts validated inbox records
and projects them into a local read model idempotently. Discord links and other
mutable provenance become separate immutable event types. Journal upload state
is transport evidence only and does not prove remote import or AI processing.

## 2026-11-30 - Pair devices through explicit mutual approval

**Decision**: device enrollment uses a short-lived signed bearer invitation,
a human-compared safety code and a receiver-signed acceptance bound to the
invitation secret. Pairing identifiers are consumed in a private replay
ledger. Pairing does not inherit continuation or remote-input authorization.

**Reason**:

- a shared long-lived password cannot identify or revoke individual devices;
- a self-signature proves artifact integrity but not the identity of a new
  device, so an independent safety-code comparison remains mandatory;
- a signed acceptance proves control of the receiver identity while the HMAC
  proves possession of the invitation;
- replay state must survive process restarts.

**Consequence**: this phase exposes pure artifacts and persistence primitives,
not a user-facing pairing command. The future coordinator must obtain explicit
approval on both devices and serialize trusted-peer and replay-ledger writes.
Until that coordinator and a two-device E2E pass exist, pairing is not an
operational product feature.

## 2026-11-30 - Encrypt device identity separately from chat and configuration

**Decision**: private synchronization keys use a dedicated, versioned,
passphrase-encrypted file with atomic creation and mode `0600`. Approved peer
public keys use a separate revocable registry. Neither belongs in SQLite,
`.env`, `control.json` or the repository.

**Reason**:

- the chat database is routinely backed up and inspected and must not become a
  credential store;
- a passphrase-encrypted export is portable across the currently supported
  Linux computers without making a desktop keyring mandatory;
- public peer identity, approval and revocation need independent lifecycle and
  audit semantics;
- refusing replacement protects encrypted history from accidental key loss.

**Consequence**: unattended background synchronization will require an
explicit unlock strategy in a later phase. The current component does not read
passphrases from environment variables or command arguments, and no runtime
service uses the keystore yet.

## 2026-11-30 - Synchronize explicit chat records, not live application data

**Decision**: cross-device chat uses immutable, recipient-specific,
end-to-end-encrypted envelopes. Local SQLite remains a cache and delivery
ledger. An untrusted relay may route ciphertext but cannot receive message,
project, worker or session plaintext. Discord is a bounded recovery adapter for
monitor-owned markers, not the canonical database.

**Reason**:

- copying SQLite or `.codex` risks corruption, conflicts and credential leaks;
- a second computer must recover messages created while it was offline;
- one shared password does not provide device revocation or sender authenticity;
- mobile clients need the same conversation contract without pretending they
  can execute desktop automation locally.

**Consequence**:

Every device requires an approved encryption and signing identity. Messages
are append-only and idempotent. Pairing, relay deployment and mobile clients
are separate gates. Phase 1 proves only the cryptographic contract; it does not
claim a hosted or two-device E2E service.

## 2026-11-15 - Recovery observes provider capacity, not quota window names

**Decision**: expose one Availability Recovery policy per worker profile.
Provider-specific quota windows are interpreted by a Strategy created through
an Abstract Factory. Prompt Rules remain an independent feature. Before either
mechanism emits delayed native input, its provider validates the exact session
through a fresh metadata-only read.

**Reason**:

- the operator wants to resume work when capacity returns, regardless of which
  provider-specific window caused the interruption;
- separate five-hour and weekly controls leak Codex implementation details and
  do not generalize to Gemini or Claude;
- a destination selected 271 minutes, five hours or one week earlier can no
  longer be assumed readable;
- a failed session lookup is safer as a durable waiting state than as an
  uncertain transport attempt.

**Consequence**:

The Codex adapter is the only installed provider family. Legacy five-hour and
weekly rules remain readable and compatible configurations are unified;
conflicting destinations are disabled for human review. Unsupported providers
fail closed. `waiting_for_session` retries only the read-only validation and
does not consume an occurrence or emit input.

## 2026-10-15 - Private Linux 0.10.7 may use a version-specific local CI exception

**Decision**: permit the private Linux 0.10.7 candidate to advance from
`develop` to `main` after the owner requested the necessary promotion work and
the complete local, supported-Python, clean-release and transactional runtime
gates pass.

**Reason**: hosted Quality run
[`38748215221`](https://github.com/JosueAmaral15/ai-presence-monitor/actions/runs/38748215221)
created Python 3.10, 3.11 and 3.12 Linux jobs, but every Linux job ran zero
steps. GitHub annotated each job with an account-level billing lock, so the run
supplies no code-test evidence. The owner has stated that this external lock
cannot currently be resolved. The candidate instead passed 342 tests with 86%
coverage, Ruff, mypy and package checks; the same 342 tests passed on all three
supported Python versions; and the clean bundle passed isolated verification.
The real runtime also completed upgrade, database-restoring rollback and final
upgrade, with strict health, preserved controls/hooks and a stable tray.

**Limit**: this exception applies only to private Linux version 0.10.7 and this
main promotion. Hosted CI remains failed, not passed. The exception does not
authorize a tag, GitHub release, public artifact, Windows production support
or a future version. A real hosted Linux run remains required when the billing
lock is removed.

## 2026-10-14 - Private Linux 0.10.4 may use a version-specific local CI exception

**Decision**: permit the private Linux 0.10.4 candidate to advance from
`develop` to `main` after the owner requested the necessary promotion work and
the complete local, supported-Python, clean-release and live tray gates passed.

**Reason**: hosted Quality run
[`38525962759`](https://github.com/JosueAmaral15/ai-presence-monitor/actions/runs/38525962759)
created Python 3.10, 3.11 and 3.12 Linux jobs, but every Linux job ran zero
steps. GitHub annotated each job with an account-level billing lock, so the run
supplies no code-test evidence. Candidate `1ff2c21` instead passed 331 tests and
86% coverage, Ruff, mypy and package checks; the same 331 tests passed on all
three supported Python versions; and its clean 0.10.4 bundle passed isolated
installation and project-isolation verification. The bundled launcher is mode
0755, hash-identical to source, and the existing real tray instance remained
active alongside both managed services.

**Limit**: this exception applies only to private Linux version 0.10.4 and this
main promotion. Hosted CI remains failed, not passed. The exception does not
authorize a runtime upgrade, tag, GitHub release, public artifact, Windows
support or a future version. A real hosted Linux run remains required when the
billing lock is removed.

## 2026-10-13 - Private Linux 0.10.3 may use a version-specific local CI exception

**Decision**: permit the private Linux 0.10.3 candidate to advance from
`develop` to `main` after the owner authorized the operational next step, the
complete local and release gates passed, the transactional installation
completed and the exact-session prompt-rule rearm E2E succeeded.

**Reason**: hosted Quality run
[`38460625672`](https://github.com/JosueAmaral15/ai-presence-monitor/actions/runs/38460625672)
created Python 3.10, 3.11 and 3.12 Linux jobs, but every job ran zero steps and
GitHub annotated the account-level billing lock. It supplies no test evidence.
The exact source passed 325 tests with 86% coverage and the full supported
Python matrix, its clean bundle was verified, runtime 0.10.3 passed strict
doctor, and one isolated one-shot E2E proved the corrected 210-to-270-minute
rearm path in the intended Codex session.

**Limit**: this exception applies only to private Linux version 0.10.3. Hosted
CI remains failed, not passed. The exception does not authorize a tag, GitHub
release, public artifact, Windows support or a future version, and does not
remove the obligation to obtain a real hosted Linux run when billing is
unblocked.

## 2026-10-13 - Rearmamento explicito de regras de prompt

**Decisao**: usar 270 minutos como novo atraso padrao e persistir o instante de
armamento de cada regra. Salvar sem mudancas preserva o prazo atual; reabilitar
ou alterar qualquer campo zera estado de tentativa, ocorrencias e vencimento.
Para o gatilho vermelho, um episodio anterior ao armamento nao antecipa o novo
prazo, e atividade valida antes do primeiro envio cancela o vencimento pendente.

**Motivo**: uma regra desabilitada por falha ou incerteza precisa poder ser
reiniciada conscientemente pelo usuario. Reutilizar o instante de um vermelho
antigo podia provocar envio imediato depois de mudar 210 para 270 minutos, em
vez de iniciar a nova contagem solicitada.

**Consequencia**: o campo aditivo `armed_at` permanece compativel com documentos
de controle antigos. Regras antigas sem esse campo mantem o prazo persistido;
um novo armamento passa a usar a semantica corrigida.

## 2026-10-08 - Regras persistentes e desativacao limitada ao worker corrente

**Decisao**: substituir o editor unico por ate 20 regras persistentes em cada
perfil. Cada regra pode ser one-shot ou repetir de forma limitada, com default
de tres e maximo de 100 envios. Repeticao exige evidencia de hook posterior da
mesma sessao. Um agente pode apenas executar `disable-current-automation`, que
deriva o worker do contexto local e nao aceita alvo arbitrario.

**Motivo**: projetos precisam de prazos e mensagens diferentes sem perder
estado ao fechar a interface. Repeticao ilimitada ou baseada apenas em timer
poderia continuar enviando input sem evidencia de atividade. Permitir
`control disable --profile` a um agente tambem deixaria uma troca acidental de
ID interferir em outro projeto.

**Consequencias**: checkboxes, campos e runtime ficam no `control.json`; a
bandeja continua necessaria para avaliar prazos. `task-automation` suspende as
regras sem apaga-las. Perfis explicitos sao somente leitura pela CLI e editados
por humanos na bandeja. A protecao e logica e nao resiste a um processo
malicioso com acesso ao mesmo usuario e arquivo.

## 2026-10-08 - Controles por worker e gate vermelho adicional

**Decisao**: persistir cada conjunto completo de controles sob o `worker_id` e
tratar o checkbox de inatividade vermelha como uma condicao adicional ao atraso
do prompt temporizado.

O documento mantem `settings` como defaults globais e adiciona `profiles` sem
alterar a versao do formato. No Protocolo 1, vermelho significa 30 minutos desde
`last_signal_at`; no Protocolo 2, 15 minutos desde `last_activity_at`.

**Motivo**: projetos e agentes diferentes nao devem compartilhar autorizacoes,
destinos ou timers por acidente. Manter o atraso como prazo minimo preserva a
utilidade do campo de 210 minutos e evita que marcar o novo checkbox transforme
o scheduler em um simples disparo aos 15/30 minutos.

**Alternativas consideradas**:

- arquivo separado por projeto: rejeitado por multiplicar caminhos e tornar a
  bandeja incapaz de observar todos os perfis de uma vez;
- chave por sessao: rejeitada porque uma nova sessao perderia as preferencias do
  projeto/agente;
- substituir o atraso pelo limiar vermelho: rejeitado porque tornaria o campo de
  minutos enganoso;
- usar `last_alert_level`: rejeitado porque notificacao e elegibilidade de input
  devem permanecer independentes.

**Consequencia**: o isolamento segue o escopo do worker. Com escopo `project`,
Clarify e Ethos Agenda possuem perfis distintos; com escopo global, compartilham
o mesmo worker. A bandeja precisa continuar ativa para avaliar os perfis.

## 2026-10-08 - Prompt temporizado e one-shot, nao heartbeat periodico

**Decisao**: permitir que o usuario programe pela bandeja uma unica mensagem
nativa para uma sessao Codex exata. O checkbox e a autorizacao explicita dessa
tentativa futura; os defaults sao 210 minutos e `continue`.

O scheduler e separado de `task-automation`, usa somente destino local nativo e
desarma o registro antes de iniciar o transporte. Nao existe retry automatico,
fallback GUI/remoto, sincronizacao direta de presenca ou repeticao periodica.

**Motivo**: o usuario precisa deixar uma instrucao futura sem manter um turno
ou ocupar mouse e teclado. Congelar sessao e vencimento evita enviar para a
tarefa errada; claim-before-dispatch evita duplicacao depois de queda ou
resultado incerto.

**Alternativas consideradas**:

- timer periodico: rejeitado porque pode simular atividade e repetir comandos;
- usar o monitor principal: rejeitado para nao misturar observacao e input;
- inferir a sessao no vencimento: rejeitado porque o alvo pode mudar;
- retry apos falha: rejeitado porque o transporte pode ter sido aceito.

**Consequencia**: a bandeja precisa estar executando. Se ela iniciar depois do
vencimento, processa a tentativa armada uma vez. Um hook posterior continua
sendo a unica evidencia de atividade da sessao.

## 2026-09-24 - Version 0.9.0 is a private Linux product bundle

**Decision**: distribute version 0.9.0 as a checksummed private Linux bundle
for CPython 3.10, 3.11 and 3.12. A clean Git commit produces the wheel, sdist,
installer, configuration template, offline verifier, manifest and
`SHA256SUMS`. Fresh installation is per-user and offline. Existing runtimes
must use the transactional updater with an authentic rollback wheel.

Windows modules remain packaged to prevent code loss, but Windows execution is
disabled by default and is outside the 0.9.0 support and release gates. The
bundle is not a public package-index release, hosted service or multi-user
security boundary.

**Reason**: another Linux computer must be able to verify, install and operate
the product without importing from the source checkout or bypassing rollback
protections. A manifest bound to one clean source commit and an isolated
installed-runtime smoke make that contract auditable.

The final `develop` Quality run `36033763903` failed all required Ubuntu jobs
before executing any steps because the GitHub account was billing-locked. It
is external non-pass evidence, not successful CI. After the complete local
gate, Python matrix, isolated release verification and authorized live
upgrade/rollback/re-upgrade passed, the owner explicitly approved a private
Linux 0.9.0 exception.

This exception is version-specific. It does not call hosted CI successful, does
not cover public distribution or Windows, and does not waive restoration of
hosted Linux execution before any future public release.

GitHub renames a leading-dot file uploaded individually, so the canonical
hosted artifact is the checksummed Linux archive that preserves
`.env.example`. Individual assets are supplementary and do not replace the
archive-level and internal checksum checks.

## 2026-09-20 - Upgrades are local, transactional and Linux-only

**Decision**: accept only a target wheel and exact installed-version rollback
wheel from local paths. Before mutation, preserve both wheels, a consistent
SQLite snapshot, hashes and original managed-service state in a private atomic
manifest. Require explicit one-operation authorization for upgrade and both
authorization plus database-restoration acknowledgement for manual rollback.

The updater uses `pip --no-index --no-deps`, fixed argument vectors and a clean
child Python environment. A failed postflight receives one automatic rollback;
an uncertain rollback is not retried. Partial stop/start sequences are reversed
before package/database restoration. The tray remains outside the transaction.

**Reason**: this bounds network, dependency, service and data risks while
making recovery auditable. Restoring an old database may discard valid newer
events and therefore cannot be implicit. Windows remains unsupported for this
operation until it has an equivalent native lifecycle and real E2E.

## 2026-09-20 - Product preflight is read-only and schema-versioned

**Decision**: use SQLite `PRAGMA user_version` as the explicit database schema
contract and expose product health through read-only `schema-status` and
`doctor` commands.

Legacy databases at version 0 are migrated additively to version 1 during
normal initialization. A newer database fails closed before DDL. Inspection
uses read-only SQLite mode and does not initialize a missing database.

Doctor reports only bounded states. It may execute local `codex queue --help`
and fixed `systemctl --user show` commands, but it does not access Discord,
Telegram or another network endpoint and cannot send input, notify, alarm,
recover, migrate or restart services.

## 2026-09-20 - Persistent permission covers ordinary native continuation only

**Decision**: a user-enabled `task-automation` control is sufficient
authorization for an AI-worker to invoke ordinary native `continue` after the
normative continuation checks pass. `--authorize-once` remains the alternative
when persistent automation is disabled.

This permission does not extend to `recover-diagnostic-incident`,
`dispatch-answer`, GUI automation or a failed/uncertain retry. Those actions
retain explicit one-invocation authorization. A persistent grant starts no
timer and no observer-driven dispatch by itself.

The installed Linux 0.8.0 runtime was validated with one exact-session,
zero-delay detached marker. Its later same-session hook proved subsequent
activity; the preliminary `dispatch_started` state alone did not. The test did
not create synthetic automation activity and did not use fallback transport.

## 2026-09-20 - Private Linux 0.8.0 may use local gates while CI is billing-locked

**Decision**: allow the private Linux 0.8.0 release to proceed to `main` after
the authorized recovery E2E, complete local Python 3.10/3.11/3.12 matrix,
package build, isolated installation and Linux smokes passed. Treat GitHub run
`35514873721` as externally blocked, not as a successful CI run.

**Reason**:

- all three required Ubuntu jobs ended in about two seconds with zero steps;
- GitHub annotated each job with `account is locked due to a billing issue`;
- the exact `develop` candidate passed 271 tests on all three supported Python
  versions locally, 88% coverage, Ruff, mypy, build and diff checks;
- the 0.8.0 wheel passed a fresh isolated installation and no-input Linux
  runtime smokes;
- the release is private, Linux-only and explicitly authorized by the user.

**Limit**:

This exception applies only to private Linux version 0.8.0. It does not call
the hosted jobs successful, does not cover public publication, Windows enablement
or another release, and must be reconsidered when the billing lock changes.
The final `main` Quality run `35515010277` showed the same zero-step billing
rejection and is covered by this exact exception.

## 2026-09-20 - Release 0.8.0 defers shared-endpoint live observation

**Decision**: release the completed cause-aware diagnostic pipeline and
one-shot recovery coordinator for the private supported Linux runtime as
version 0.8.0. Keep the shared-endpoint App Server event adapter disabled and
move it to a separate future task.

**Reason**:

- the existing child-process probe cannot observe an already GUI-owned Codex
  session;
- same-session hooks, sanitized account-limit polling and Linux observers
  already provide bounded evidence without changing session ownership;
- changing how Codex sessions are hosted is an independent architecture and
  security project, not a safe incremental release requirement;
- recovery now has one authorized exact-session E2E with a unique marker,
  one dispatch, unchanged presence clock and later hook evidence.

**Consequence**:

Version 0.8.0 does not claim shared-daemon live event support. The adapter
remains unreachable until endpoint authentication, ownership, isolation and a
separate exact-session E2E pass. This deferral is not a Linux release blocker.

## 2026-09-20 - Diagnostic recovery is explicit, local and one-shot

**Decision**: expose one recovery coordinator only through the explicit
`recover-diagnostic-incident` command. It may reserve and dispatch one local
native `continue` for an eligible incident, and every real invocation requires
`--authorize-once` even when persistent task automation is enabled.

**Reason**:

- inactivity does not itself authorize input;
- closed and crashed Codex states are the only current causes for which one
  local continuation attempt has a bounded interpretation;
- confirmed notification ensures the human-visible incident precedes recovery;
- reservation before transport prevents concurrent or uncertainty-driven
  duplicate input;
- presence synchronization would turn attempted recovery into false evidence
  of work.

**Consequence**:

The ledger permits one `native_continue` reservation per incident. Pending,
detached, emitted, uncertain and interrupted attempts all suppress another
dispatch. No observer or background service calls the coordinator. GUI,
remote input, delay, alarms, Telegram and phone paths are absent. Transport
does not resolve the incident; same-session hook evidence and a later diagnosis
must establish recovery. A real recovery E2E requires separate authorization.

Task 023 later consumed that separate authorization and validated one isolated
dispatch with marker
`[AI-PRESENCE-RECOVERY-E2E:d0f7c884-428c-49bd-a903-0989a5616a10] continue`.

## 2026-09-20 - Diagnostic Discord delivery is reserved and one-shot

**Decision**: add one explicit diagnostic notification policy that reserves a
semantic event before sending exactly one Discord request. The unique boundary
is incident plus cause, confidence, severity and channel, not diagnosis UUID.

**Reason**:

- a new immutable diagnosis may carry the same meaning and must not duplicate
  a user notification;
- reservation before network access closes concurrent and crash ambiguity;
- a timeout cannot prove whether Discord accepted the request, so retrying it
  automatically risks duplicate external messages;
- the existing general notifier also invokes Telegram and red escalation,
  which is outside this phase's narrow Discord contract.

**Consequence**:

Confirmed webhook success marks the ledger row delivered and updates the
incident notification timestamp atomically. Rejected, uncertain and pending
attempts remain terminal for that semantic key. Dry-run reserves no attempt and
makes no network request; missing configuration fails before reservation. A
changed semantic diagnosis or a new incident can create one new attempt.
Telegram, alarms, phone, Codex input, recovery and live E2E remain separate.

## 2026-09-20 - Diagnosis severity belongs to the protocol clock

**Decision**: run diagnosis as a one-shot correlation step. Reduce current
evidence to the newest batch per source and kind, fail closed on ambiguous
Codex sessions, and derive incident severity only from the worker's Protocol 1
or Protocol 2 clock.

**Reason**:

- observers know facts but do not own user-facing severity;
- simultaneous service observations must remain together while an older sample
  of the same kind must not remain authoritative;
- local route, process and power facts have different certainty and cannot be
  promoted to proven causes by one generic rule;
- an immutable threshold fact makes each incident diagnosis auditable even if
  the mutable worker clock later advances;
- resolving and updating one incident prevents parallel contradictory episodes.

**Consequence**:

`diagnose` writes one bounded presence fact and one immutable diagnosis, then
opens, updates or resolves at most one incident. Insufficient evidence becomes
`unexplained_inactivity`. Dry-run writes nothing. Notification timestamps,
Discord, Telegram, alarms, Codex input, retry and recovery remain untouched.

## 2026-09-20 - Linux system observers report local facts only

**Decision**: implement process, network, power and user-service collection as
independent read-only sources behind one Linux-only `observe-linux-state`
command. Enable local network and power sampling by default; require explicit
PID and service targets. Do not add a background-service installer in Phase 4.

**Reason**:

- local route/link state is useful evidence but cannot prove Internet or DNS;
- an observer cannot execute while suspended, but two clocks can prove a resume
  gap after execution continues;
- process-name discovery is ambiguous across concurrent Codex sessions, while
  explicit PID plus expected `comm` and start ticks is bounded and auditable;
- optional systemd units must not be treated as required without operator
  selection;
- one explicit watcher is enough to validate collection before adding daemon
  lifecycle and diagnosis policies.

**Consequence**:

The observer is one-shot by default and writes only expiring diagnostic facts
for an active exact worker. `--watch` preserves process and power baselines and
stops after `finish`. No collector updates presence, calls external networks,
reads sensitive process payloads, diagnoses a cause, notifies or recovers.

## 2026-09-14 - Diagnostic evidence never extends presence

**Decision**: recognized Codex hooks may produce both their existing presence
observation and a separate expiring diagnostic fact. Account-limit polling
produces only diagnostic evidence. Persisting either diagnostic record must not
update protocol clocks, worker lifecycle, alert rearming or public heartbeat.

**Reason**:

- a hook is direct evidence of session activity and already owns a presence
  observation, while its diagnostic interpretation has a separate lifetime;
- an account limit is context about a possible interruption, not proof that the
  worker performed useful work;
- coupling observer polling to `last_activity_at` would hide genuine Protocol 2
  inactivity indefinitely;
- diagnosis, notification and recovery still need correlation and dedicated
  policies in later phases.

**Consequence**:

Hook diagnostic evidence uses constant allowlisted mappings and a configured
TTL. `observe-codex-limits` is one-shot by default; explicit `--watch` rechecks
the exact worker and stops after `finish`. Neither path can subscribe to live
thread events, notify, alarm, send input or recover a session.

## 2026-09-14 - App Server polling and live observation are separate adapters

**Decision**: use a dedicated stdio App Server only for bounded persisted
thread and account-limit reads. Do not treat it as a live observer for a Codex
GUI/CLI session owned by another process. Keep a shared-endpoint live adapter
disabled until its session topology and exact-thread events pass E2E.

**Reason**:

- metadata-only `thread/read` and `account/rateLimits/read` succeeded locally;
- the child reported the current GUI-owned thread as `notLoaded`;
- explicit `thread/resume(excludeTurns=true)` was rejected with JSON-RPC
  `-32600`, classified without raw text as `thread_already_active`;
- connection-scoped event subscriptions cannot prove activity in an
  independently owned GUI session;
- existing same-session hooks already provide authoritative lifecycle evidence
  without taking ownership of the session.

**Consequence**:

Task 022 Phase 3 may combine Codex hooks with sanitized account-limit polling.
It must not infer `codex_closed` from the child-local `notLoaded` state. Live
App Server events require sessions intentionally hosted by a managed or
multiplexed endpoint, and no failed attach may trigger retry or recovery.

## 2026-09-13 - Evidence observers do not diagnose or recover

**Decision**: diagnostic observers will persist bounded facts. A separate
diagnosis engine will correlate evidence, and a separate incident state machine
will own notification lifecycle. Recovery remains an optional downstream
component that is disabled by default.

**Reason**:

- process, network and Codex signals can coexist or contradict one another;
- inactivity alone cannot prove why an AI-worker stopped producing evidence;
- one policy owner is required to deduplicate Discord notifications;
- collection must remain safe even when a notification or recovery integration
  is unavailable;
- recovery needs stricter authorization and E2E evidence than observation.

**Alternatives considered**:

- let each observer send its own alert: rejected because it creates duplicate
  and contradictory incidents;
- encode the final cause directly in protocol alerts: rejected because presence
  severity and interruption cause are independent concerns;
- retry `continue` whenever hooks stop: rejected because network failure,
  pending user input, sleep and usage limits require different actions.

**Consequence**:

Task 022 first adds an unused additive persistence foundation. Live observers,
classification, Discord messages and recovery require later phases and their
own validation. At most one diagnostic incident may remain open for a worker,
while immutable diagnoses preserve why that incident changed over time.

## 2026-09-13 - Excecao de CI para release Linux privada 0.7.0

**Decisao**: permitir a promocao da versao 0.7.0 para `main` sem uma execucao
GitHub-hosted da CI, exclusivamente para o uso privado e Linux autorizado pelo
usuario nesta release.

**Motivo**:

- a conta GitHub continua impedindo que os jobs iniciem por uma restricao de
  cobranca, nao por falha observada do codigo;
- a matriz local executa os 171 testes em Python 3.10, 3.11 e 3.12;
- cobertura, Ruff, mypy, build e verificacao de diff passam localmente;
- o E2E real Discord-observer-Codex comprova a integracao externa critica;
- Windows permanece experimental e desabilitado por padrao.

**Limite**:

Esta e uma excecao explicita e revogavel para a release privada 0.7.0. Ela nao
transforma CI remota indisponivel em sucesso, nao autoriza publicacao publica e
nao comprova o runtime Windows. Uma release publica ou a habilitacao Windows
deve restaurar os gates externos correspondentes.

**Consequencia**:

Depois do E2E e da estabilizacao do observer, o trabalho pode seguir de uma
branch de tarefa para `develop` e entao para `main`, preservando a evidencia
local e a limitacao da release nos documentos.

## 2026-09-12 - Linux estavel e Windows com opt-in experimental

**Decisao**: publicar a versao 0.6.2 com Linux habilitado e suportado por
padrao, preservando integralmente os adaptadores Windows atras de
`PRESENCE_EXPERIMENTAL_WINDOWS_ENABLED=true`.

**Motivo**:

- a implementacao Windows existe, mas o gate externo real ainda nao foi
  executado por bloqueio da conta GitHub;
- remover o codigo perderia trabalho reutilizavel e dificultaria a validacao
  futura;
- permitir o runtime por padrao faria a release prometer um suporte ainda nao
  comprovado;
- um gate central e reversivel evita condicionais espalhadas nos casos de uso.

**Alternativas consideradas**:

- apagar Windows: rejeitado porque o problema e de maturidade, nao de desenho;
- manter Windows como gate obrigatorio: rejeitado para esta release porque
  impediria a publicacao Linux por uma integracao externa nao validada;
- tratar `--dry-run` como excecao: rejeitado porque comandos historicos podem
  criar estado local mesmo sem rede ou GUI.

**Consequencia**:

A Abstract Factory continua contendo as familias Linux e Windows. O guard
central bloqueia efeitos operacionais no Windows, enquanto ajuda, diagnostico,
`finish`, `stop-alarm`, desabilitacao de controles e desinstaladores permanecem
disponiveis. A CI Linux e obrigatoria; a matriz Windows permanece manual,
experimental e nao bloqueante.

## 2026-09-11 - Despacho destacado para a propria sessao Codex

**Decisao**: detectar quando o alvo de `codex queue` e a sessao do processo
chamador e iniciar o CLI em segundo plano, retornando `dispatch_started` sem
sincronizar presenca.

**Motivo**:

- o E2E demonstrou que a chamada sincrona pode esperar pelo turno que ela
  propria precisa encerrar;
- timeout e um resultado incerto: a mensagem chegou depois do limite e nao
  poderia ser reenviada com seguranca;
- criar atividade no momento do spawn produziria falso positivo no Protocolo 2;
- a bandeja nao pode bloquear seu event loop aguardando uma sessao ocupada.

**Alternativas consideradas**:

- aumentar o timeout: descartado porque nao remove a dependencia circular;
- marcar `input_emitted` no spawn: rejeitado porque criacao de processo nao
  prova aceite ou processamento;
- retry depois do timeout: rejeitado por risco de duplicacao;
- sempre executar sincronicamente: preservado apenas via `--no-detach` para
  diagnosticos que nao rodem dentro do proprio alvo.

**Consequencia**:

`CODEX_SESSION_ID` e `CODEX_THREAD_ID` ativam o modo automaticamente. POSIX usa
uma nova sessao de processo e Windows usa um novo grupo sem janela. O hook
posterior e evidencia de atividade e atualiza o monitor normalmente, mas um
teste de mensagem exige marcador exclusivo para atribuir a origem.

## 2026-09-11 - Entrada nativa antes do fallback GUI

**Decisao**: usar `codex queue` como transporte preferencial para mensagens de
continuidade e composicao manual. Manter X11/Win32 como fallback opt-in.

**Motivo**:

- a entrada nativa nao ocupa mouse, teclado ou clipboard do usuario;
- uma sessao UUID/nome exato e um alvo mais estavel que coordenadas visuais;
- o mesmo comando funciona no Linux e Windows quando o Codex CLI esta presente;
- `--remote` permite direcionar um app-server autenticado no computador cliente.

**Alternativas consideradas**:

- PyAutoGUI global: descartado por interferir no desktop e depender de foco;
- acessibilidade/seletores graficos: mantidos fora desta fase porque a interface
  do Codex nao publica um contrato estavel de elementos para terceiros;
- timer periodico de `continue`: rejeitado porque pode simular trabalho e
  esconder inatividade real;
- fallback automatico depois de falha nativa: rejeitado por risco de duplicar
  uma entrada cujo resultado e incerto.

**Consequencia**:

`auto` usa nativo quando existe sessao do mesmo worker e somente considera GUI
quando o usuario habilita o fallback. `input_emitted` ainda exige hook posterior
para confirmar processamento. Como `queue`/`app-server` sao experimentais no
Codex CLI atual, a integracao deve ser revalidada apos atualizacoes.

## 2026-09-11 - Bandeja como painel de autorizacao

**Decisao**: compartilhar um `control.json` entre CLI e bandeja e manter PySide6
como extra opcional.

**Motivo**:

- o usuario precisa alterar permissoes sem editar `.env` ou reiniciar o app;
- outro AI-worker precisa consultar exatamente as mesmas decisoes pela CLI;
- a instalacao base nao deve carregar toolkit grafico em servidores;
- tokens nao devem ser duplicados em estado de interface.

**Consequencia**:

O arquivo e atomico, privado em POSIX e guarda flags, sessao, endpoint e nome da
variavel de token. A bandeja nao inicia automaticamente no login e nao agenda
mensagens por tempo; esses limites permanecem explicitos.

## 2026-08-11 - Abstract Factory para integracoes Linux e Windows

**Decisao**: selecionar dispatcher GUI, backend de alarme e gerenciador de
execucao continua por uma Abstract Factory de plataforma.

**Motivo**:

- agora existem duas familias concretas com os mesmos tres produtos;
- `continue`, respostas remotas e alarme nao devem conhecer APIs nativas;
- Windows precisa de Win32, Task Scheduler e identidade de processo propria;
- condicionais `if sys.platform` nos casos de uso aumentariam acoplamento.

**Alternativas consideradas**:

- apenas documentar o launcher `.exe`: rejeitado porque nao oferece GUI, alarme
  controlado nem execucao continua;
- adicionar condicionais em cada modulo: rejeitado por duplicar selecao;
- usar `pyautogui` e `psutil`: rejeitado para manter zero dependencias Python de
  runtime e usar garantias nativas.

**Consequencia**:

Linux preserva X11, `/proc`, GNU `timeout` e systemd. Windows usa Win32 via
`ctypes`, runner Python, `taskkill` e Task Scheduler. Wayland e macOS continuam
fora do escopo. O schema SQLite e o `.env` permanecem compativeis.

## 2026-08-01 - Duracao maxima obrigatoria do alarme local

**Decisao**: executar `RED_ALERT_COMMAND` sob GNU `timeout`, com limite padrao
de 15 segundos configurado por `RED_ALERT_MAX_DURATION_SECONDS`.

**Motivo**:

- um alerta vermelho deve produzir um disparo audivel, nao som permanente;
- comandos existentes podem conter `ffplay -loop 0`;
- uma thread no monitor perderia o temporizador se o servico reiniciasse;
- o limite externo sobrevive independentemente do processo pai.

**Consequencia**:

Todo alarme termina automaticamente. `stop-alarm` permanece como interrupcao
manual antecipada. Sem GNU `timeout` ou com duracao invalida, o sistema falha
fechado antes de iniciar o som.

## 2026-08-01 - Vermelho unico por episodio de inatividade

**Decisao**: o alerta vermelho nao participa da repeticao periodica. Depois do
primeiro vermelho, Discord, Telegram e escalada externa permanecem silenciosos
ate uma atividade valida rearmar o worker.

**Motivo**:

- repeticao a cada cinco minutos gera ruido sem acrescentar informacao;
- o primeiro vermelho ja comunica a severidade maxima;
- atividade real separa um episodio antigo de uma nova inatividade.

**Alternativas consideradas**:

- aumentar apenas o intervalo do vermelho: descartado porque ainda repetiria;
- controlar somente alarme/telefonia: descartado porque Discord e Telegram
  continuariam ruidosos;
- adicionar coluna ao SQLite: desnecessario, pois atividade ja limpa
  `last_alert_level` e `last_alert_at`.

**Consequencia**:

Amarelo e laranja continuam configuraveis. Configuracoes antigas que listem
`red` permanecem legiveis, mas o motor ignora esse nivel para repeticao.

## 2026-07-16 - Observer passivo para hooks do Codex

**Decisao**: implementar hooks do Codex como observer passivo que grava atividade no SQLite, sem enviar notificacoes diretamente.

**Motivo**:

- O hook roda dentro do ciclo do Codex; ele deve ser rapido e confiavel.
- Postar em Discord/Telegram dentro do hook aumentaria risco de lentidao, falha de rede ou ruido.
- O monitor ja existe e e o lugar correto para aplicar regras de atraso e escalonamento.

**Alternativas consideradas**:

- Enviar Discord diretamente no hook: descartado por acoplamento e risco operacional.
- Detectar atividade por CPU/processo: fraco, pois processo vivo nao prova progresso real.
- Exigir `touch` manual: funciona, mas causa falsos alertas em tarefas longas quando a IA esta ativa.

**Consequencia**:

O Protocolo 2 passa a poder ser observado automaticamente para Codex quando os hooks estiverem configurados.

## 2026-07-26 - Expediente como politica do monitor

**Decisao**: implementar janela de expediente e repeticao de alertas como politica do monitor, nao como parte do Protocolo 2.

**Motivo**:

- O Protocolo 1 e o Protocolo 2 definem o que conta como atraso.
- O expediente define quando esse atraso deve ser cobrado.
- Separar as duas regras evita duplicacao e permite reutilizar a mesma janela nos dois protocolos.

**Alternativas consideradas**:

- Embutir expediente no Protocolo 2: descartado porque deixaria o Protocolo 1 sem a mesma capacidade.
- Repetir alertas sem guardar timestamp: descartado porque nao haveria controle confiavel de intervalo.

**Consequencia**:

O monitor passa a considerar `PRESENCE_WORK_WINDOW_*` antes de enviar alertas e usa `last_alert_at` para repetir o mesmo nivel somente depois do intervalo configurado.

## 2026-07-27 - Pacote instalado e identidade por escopo

**Decisao**: distribuir a versao 0.2 como wheel e derivar workers por escopo sem
alterar o esquema SQLite.

**Motivo**:

- hooks ligados a um caminho de checkout quebram quando o projeto e movido;
- um worker global mistura projetos simultaneos;
- manter o `worker_id` como chave permite evoluir sem migracao destrutiva.

**Alternativas consideradas**:

- copiar o wrapper para cada projeto: descartado por duplicacao e manutencao;
- criar tabela nova de projetos/sessoes: adiado porque o ID composto atende ao
  requisito atual com menor risco;
- tornar `project` obrigatorio: descartado para preservar compatibilidade.

**Consequencia**:

O modo `global` continua disponivel, enquanto `project`, `session` e
`project-session` oferecem isolamento. O hook usa o Python absoluto da
instalacao e o servico systemd e gerado pela CLI.

## 2026-07-29 - Resposta Discord por polling e fallback GUI

**Decisao**: usar polling autenticado da API REST do Discord e entrega X11
opcional, em processo separado.

**Motivo**:

- o projeto continua sem dependencia externa;
- polling de um canal dedicado dispensa Gateway e servidor HTTP publico;
- resposta direta, ID de usuario e ID da mensagem oferecem correlacao explicita;
- a GUI e fallback local enquanto nao existe entrada nativa integrada.

**Alternativas consideradas**:

- Discord Gateway: adiado por dependencia e lifecycle adicionais;
- aceitar qualquer mensagem no canal: descartado por ambiguidade;
- escolher a primeira janela por titulo: descartado por risco de envio incorreto;
- reenvio automatico em falha: descartado por possivel efeito parcial;
- unir o observer ao monitor de alertas: descartado para isolar falhas.

**Consequencia**:

O recurso exige bot, `MESSAGE_CONTENT`, allowlist e canal dedicado. A entrega
GUI permanece desativada por padrao e o proximo hook do worker confirma a
atividade posterior.

## 2026-07-29 - Continue integrado com sincronizacao limitada

**Decisao**: integrar o envio de `continue` ao monitor e registrar uma
observacao somente depois de uma emissao GUI bem-sucedida para um worker ja
ativo.

**Motivo**:

- executar a automacao sem atualizar o Protocolo 2 pode gerar alerta de
  inatividade enquanto o Codex recebe a nova entrada;
- atualizar no agendamento ou antes do Enter registraria atividade que ainda nao
  ocorreu;
- auto-start esconderia erro de identidade ou ciclo de tarefa;
- o Protocolo 1 exige sinal publico e nao pode aceitar a automacao como
  heartbeat.

**Alternativas consideradas**:

- atualizar `last_activity_at` ao iniciar o delay: descartado por evidenciar uma
  acao ainda nao emitida;
- aguardar somente hook posterior: mantido como confirmacao, mas insuficiente
  para evitar alerta durante o processamento inicial;
- criar tabela nova: descartado porque `events` e `record_observation` atendem
  ao requisito sem migracao;
- incorporar PyAutoGUI: descartado pela arvore de dependencias e pelo fallback
  global de coordenadas;
- escolher a primeira janela encontrada: descartado por ambiguidade.

**Consequencia**:

`observation:automation:continue` atualiza `last_activity_at`, preserva
`last_signal_at` e fica auditavel. Se nenhum hook ou outra atividade ocorrer, o
Protocolo 2 volta a alertar depois dos limites normais.

## 2026-07-29 - Layout `src/`

**Decisao**: mover o pacote instalavel para `src/ai_presence_monitor`.

**Motivo**:

- separar fonte importavel de artefatos na raiz;
- testar o pacote em condicoes mais proximas da instalacao;
- impedir que um diretorio antigo masque falhas de empacotamento.

**Consequencia**:

Comandos de desenvolvimento usam instalacao editavel ou `PYTHONPATH=src`.
Wrappers locais explicitam `src/`, e o wheel continua expondo o mesmo namespace
e os mesmos entrypoints.

## 2026-07-29 - Comando estavel para AI-workers

**Decisao**: usar o console script `ai-presence` como contrato de automacao e
documentar uma maquina de estados para AI-workers.

**Motivo**:

- aliases dependem de configuracao de shell interativo;
- hooks, CI, subprocessos e servicos precisam de um caminho executavel estavel;
- `pip` gera launchers adequados para Linux e Windows;
- a identidade por projeto e mais confiavel que o titulo visual de uma aba.

**Alternativas consideradas**:

- alias Bash: descartado como contrato principal por nao ser portatil nem
  carregado de forma consistente;
- controlar uma aba por seu rotulo: descartado porque uma aba do terminal pode
  nao ser uma janela X11;
- Abstract Factory imediata: foi adiada nesta decisao; a versao 0.5.0 passou a
  usa-la depois da implementacao dos adaptadores Windows concretos.

**Consequencia**:

`AGENTS.md` e `docs/AI-WORKER-COMMAND-PROTOCOL.md` definem os comandos. Esta
lacuna foi fechada na versao 0.5.0 com Task Scheduler e dispatcher Win32.

## 2026-07-30 - Alarme local controlado por PID

**Decisao**: iniciar o alarme em grupo proprio, persistir identidade minima do
processo e oferecer `stop-alarm`.

**Motivo**:

- comandos como `ffplay -loop 0` nao terminam sozinhos;
- `Popen` sem `wait()` pode deixar processo zumbi;
- buscar e matar qualquer `ffplay` pode interromper audio nao relacionado;
- alertas repetidos nao devem acumular processos de som.

**Consequencia**:

O estado usa permissao `600` e nao guarda o comando em texto. A parada valida
PID, fingerprint e token de inicio antes de `SIGTERM`; `SIGKILL` e fallback
configuravel.

## 2026-09-08 - Limite de reinicio exclusivo do reply observer

**Decisao**: manter a recuperacao rapida do monitor principal e aplicar ao
reply observer Linux tres tentativas em cinco minutos, com espera de 30
segundos e reinicio somente em falha.

**Motivo**:

- um `403` persistente produziu reinicios a cada cinco segundos;
- o observer depende de rede e permissoes externas, ao contrario do nucleo do
  monitor;
- Windows ja limita reinicios da tarefa a tres falhas;
- interromper o ciclo protege recursos e torna o erro observavel.

**Alternativas consideradas**:

- alterar o monitor e o observer juntos: descartado porque reduziria a
  resiliencia do monitor;
- retry infinito com backoff dentro do Python: adiado por adicionar estado e
  complexidade sem necessidade atual;
- manter cinco segundos sem limite: descartado depois do ciclo real de `403`.

**Consequencia**:

Depois de atingir o limite, o operador corrige a causa, executa `systemctl
--user reset-failed ai-presence-reply-observer.service` e inicia a unidade. A
definicao continua sem segredos e usa o mesmo Python instalado.

## 2026-09-09 - Orientar resposta Discord invalida sem relaxar a correlacao

**Decisao**: enquanto houver pergunta pendente no canal, publicar uma
orientacao para cada mensagem invalida de usuario autorizado.

**Motivo**:

- rejeitar silenciosamente nao ensina o usuario a usar **Responder**;
- texto vazio pode indicar `Message Content Intent` desativado;
- a allowlist permite direcionar a orientacao sem notificar terceiros;
- o E2E real demonstrou a lacuna sem provocar entrada GUI indevida.

**Alternativas consideradas**:

- aceitar mensagem solta mais recente: descartado por remover correlacao;
- orientar qualquer autor: descartado por ruido e divulgacao do fluxo;
- repetir aviso ate obter sucesso: descartado porque timeout de webhook tem
  resultado incerto e pode duplicar mensagens;
- persistir nova tabela de avisos: descartado porque o cursor existente ja
  fornece uma tentativa por mensagem e nao ha requisito de consulta historica.

**Consequencia**:

Ausencia de referencia, referencia sem pergunta pendente ou texto vazio gera
uma tentativa de orientacao e contadores no log. A mensagem invalida nao vira
resposta, nao toca a GUI e nao altera o estado da pergunta.

## 2026-09-13 - Vincular resposta Discord a sessao Codex imutavel

**Decisao**: selecionar `native`, `gui` ou `store` quando a pergunta e criada e
persistir o identificador exato da sessao para entrega nativa por `codex queue`.

**Motivo**:

- a janela em foco nao identifica de forma estavel a tarefa que perguntou;
- o projeto ja possui um cliente nativo sem shell e um E2E aprovado;
- varias sessoes podem compartilhar o mesmo worker com escopo de projeto;
- correlacao de confirmacao precisa incluir a sessao, nao apenas o worker;
- a escolha antecipada impede fallback silencioso depois de resultado incerto.

**Alternativas consideradas**:

- manter somente GUI: rejeitado por depender de foco, desktop e coordenadas;
- selecionar a sessao no momento da resposta: rejeitado porque o alvo poderia
  mudar durante a espera humana;
- fallback GUI automatico depois de timeout nativo: rejeitado por risco de
  duplicacao;
- exigir App Server direto nesta fase: adiado; `codex queue` ja oferece o
  contrato necessario e fica isolado pela Strategy de transporte.

**Consequencia**:

`ask-user` falha antes da publicacao quando um alvo nativo nao pode ser
determinado sem ambiguidade. O observer entrega uma vez ao alvo salvo e um hook
so confirma nativo quando pertence a mesma sessao. GUI continua disponivel por
opt-in e `store` desativa entrega preservando a resposta no SQLite.
