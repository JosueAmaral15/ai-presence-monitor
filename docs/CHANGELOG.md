# Changelog

## 2026-12-31 - v0.15.10

- Add current-project `agent-control` tools to configure and toggle prompt
  rules, unified availability recovery and mouse/keyboard preferences without
  granting global or transport permissions or executing physical input.
- Require explicit `-m/--message` for task finish and automation stop commands.
  Attempt Discord reporting before local stop; delivery failure returns an
  error while preserving the local stop, with no automatic retry.

## 2026-12-30 - v0.15.9

- Enforce the global task automation gate across existing project profiles,
  prompt rules, availability recovery, delayed CLI continue and physical-input
  schedules without erasing saved settings. Show effective automation status
  in the GUI and CLI; global pause cannot be bypassed by one-shot continue.

## 2026-12-29 - v0.15.8

- Added event triggers and bounded, exact-session-confirmed repeats to Mouse
  and keyboard controls, with per-project persisted settings and live progress.

## 2026-12-29 - v0.15.7

- Declared the synchronization library in the tray extra, matching the desktop
  module imports and preventing missing-dependency failures on fresh installs.

- Added a separate Mouse and keyboard tab with per-project saved position,
  target, delay, click, message and Enter options. Execution is one-shot,
  explicitly confirmed and cancellable; saving does not schedule input.
- Added fail-closed target/focus checks and sanitized status for these settings.

## 2026-12-28 - v0.15.6

- Replaced the logo's green marks with white in the application and offline
  documentation, retaining its dark background and yellow accent.

- Made Agent Chat message text independent of the desktop theme. Human, agent
  and selected rows now use explicit foreground/background pairs that meet the
  WCAG AA contrast requirement for normal text.
- Added a conditional **Stop alarm** tray action. It is visible only while the
  identity-checked local inactivity alarm process is running, stops playback on
  a worker thread and disappears after stop or natural completion.
- Added a read-only Codex session subject/observer that combines sanitized
  current-account metadata with recent verified hook activity.
- Added **Synchronize devices...** to the Linux tray for one explicitly
  user-triggered, bounded encrypted push/pull/merge cycle. Passphrases stay in
  password-mode fields, are cleared before work starts and are never persisted.
- Made repeated Prompt Rule states show the most recent confirmed dispatch and
  send count instead of making a later usage gate look like a missed threshold.

## 2026-12-20 - v0.15.5

- Paused Availability Recovery after `finish` while preserving the user's
  provider, exact session, message and enabled checkbox.
- Required an active worker with an accepted task label before provider polling
  or recovery dispatch, preventing late hooks from reviving completed work.
- Added the persisted `paused_idle` state and required a new task plus a new
  unavailable-to-available cycle before continuation.

## 2026-12-16 - v0.15.4

- Added a packaged AI Presence Monitor icon and standard minimize, maximize and
  close controls to the Preferences and Agent Chat windows.
- Added explicit `start-task`, metadata-only `set-task` and read-only
  `task-status` commands so agents can register and verify the Automation
  Controls label without fabricating activity.
- Aligned the candidate version with schema 5 so it cannot be confused with the
  installed schema-4 v0.15.2 runtime.
- Preserved task labels explicitly registered by `start-task` across ordinary
  Codex hook observations; a configured `CODEX_TASK` remains authoritative.

## 2026-11-29 - v0.15.2

- Added explicitly authorized `enqueue-sync-message` and `sync-once` commands
  for exact-message encrypted outbox creation and one bounded push/pull/merge
  cycle, with sanitized output and no automatic background activation.
- Prevented synchronized imports from being forwarded again and retained
  idempotence across repeated queue and transfer attempts.

- Added an explicitly authorized, bounded Discord chat backfill command that
  imports only strict monitor webhook markers and allowlisted direct replies
  into one exact local conversation, idempotently by Discord message ID.
- Kept Discord recovery separate from live Codex input: dry-run performs no
  network or database access, and recovered human replies are never dispatched
  automatically.

- Added policy-oriented Debian source metadata, deterministic unsigned source
  artifacts and a clean source-built package path for Launchpad PPA staging.
- Added an APT/PPA runbook covering Ubuntu and Linux Mint series, OpenPGP
  boundaries, staging upgrades and immutable-version rollback.
- Added hosted and disposable source-package build gates while retaining the
  validated standalone `.deb` path.

- Added Prompt Rule triggers for last activity and canonical yellow and orange
  inactivity while preserving arming and red-inactivity triggers.
- Added zero-minute delay for event-based rules and deadline recalculation
  after new canonical activity.

- Kept the continuous automation observer alive when the Codex App Server
  temporarily rejects or cannot complete a rate-limit read. The cycle remains
  fail-closed, records unknown availability and sends no prompt.
- Added English and Portuguese first-run guides to the repository, canonical
  Linux bundle and Debian package.
- Updated release and Debian installation examples for the current artifacts.

## 2026-11-15 - v0.15.0

- Added schema 4 with an append-only, sanitized audit trail for automatic
  Prompt Rule and Availability Recovery transport attempts.
- Added exact-session confirmation reconciliation from later canonical hooks;
  preliminary transport states remain distinct from confirmed processing.
- Added the read-only `dispatch-audit` CLI with bounded profile and
  confirmation filters. Records contain fingerprints, not raw session IDs or
  prompt text.

## 2026-11-15 - v0.14.0

- Replaced separate five-hour and weekly recovery controls with one provider-
  neutral **Availability recovery** policy while retaining compatible legacy
  loading.
- Added a provider strategy and abstract factory. Codex is the first concrete
  family; unavailable Gemini and Claude adapters fail closed.
- Added a fresh read-only exact-session check before delayed Prompt Rule and
  Availability Recovery transport. Unreadable sessions remain armed in
  `waiting_for_session` instead of emitting uncertain input.

- Made the background observer the sole scheduler for every modern Prompt Rule,
  including ordinary rules while the tray is closed.
- Kept local rule timers on the monitor cadence while token-account reads stay
  on their slower cadence.
- Allowed an explicitly armed red-duration rule to continue from the last real
  activity after `finish`, including the reported 15 + 271 minute case.
- Added the original separate quota observer UI and sanitized observer state;
  its provider-specific controls are superseded by Availability Recovery.

## 2026-11-05 - v0.13.0

- Replaced the untraceable optional MP3 with an original deterministic WAV,
  its standard-library generator, recorded provenance and byte-for-byte test.
- Licensed project-owned source and generated assets under Apache-2.0 and
  aligned Python, Debian and Linux bundle metadata.
- Added third-party notices for optional dependencies without vendoring or
  relicensing them.
- Fixed usage-gated red-inactivity Prompt Rules that could remain indefinitely
  in `waiting_for_event`: the background observer now owns their timing phase
  and defers the Codex account read until the post-red delay is due.
- Added a checksummed Debian package for Debian, Ubuntu and Linux Mint with an
  offline verifier and disposable compatibility tests.
- Kept package installation non-interactive: user configuration, databases,
  services, hooks and automation permissions remain explicit post-install
  operations.
- Added a narrowly scoped removal script that clears only package-owned Python
  bytecode caches and preserves all user state.
- Validated real APT install, schema health and clean removal in Debian 12,
  Ubuntu 22.04 and Ubuntu 24.04 containers.

## 2026-11-04 - v0.12.0

- Added bidirectional Discord mirroring for explicit agent-chat messages when
  remote questions are enabled: tray messages reach the exact Codex session
  and the configured Discord channel, while explicit AI-worker publications
  appear locally and on Discord.
- Upgraded the SQLite contract to schema 3 with independent Discord channel,
  message, state and error metadata for each logical chat message.
- Kept Discord-to-Codex input fail-closed through the existing correlated
  `ask-user` reply flow; arbitrary channel messages remain non-actionable.
- Added a monitor-generated question-ID envelope to native and GUI answer
  delivery so exact-session E2E evidence cannot be confused with human-typed
  answer text.
- Exposed Discord mirror status in the tray, message listings and conversation
  exports, including rejected and uncertain writes without automatic retry.
- Prevented duplicate Linux tray instances when the launcher command and an
  existing process refer to the same installed executable through different
  symlink paths.

## 2026-11-03 - v0.11.3

- Prevented the Linux alarm controller from persisting a transient pre-`exec`
  command fingerprint immediately after spawning GNU `timeout`.
- Added deterministic regression coverage for the fork-to-exec transition.
- Published the alarm stabilization under a distinct patch version so the
  installed runtime and canonical bundle cannot be confused with 0.11.2.

## 2026-11-02 - CI correction after v0.11.2

- Kept PySide6 as an optional tray dependency while allowing clean
  development-only environments to type-check the delayed Qt imports.
- Preserved strict missing-import checks for every non-Qt module.
- Declared the setuptools build backend in the development extra so
  no-isolation package builds do not depend on runner-specific venv contents.

## 2026-11-02 - v0.11.2

- Reused the configured absolute Codex executable for both App Server usage
  observation and `codex queue` transport inside the prompt-rule observer.
- Added regression coverage proving that a systemd-compatible executable path
  reaches the queue client instead of falling back to the manager's PATH.

## 2026-11-02 - v0.11.1

- Resolved the Codex executable to an absolute path when installing the
  prompt-rule observer, so systemd does not depend on an interactive NVM PATH.
- Added an explicit `--codex-executable` installer option for portable Linux
  installations.
- Applied bounded restart policy to the prompt-rule observer to prevent an
  unending five-second restart loop when a dependency cannot start.

## 2026-11-02 - v0.11.0

- Added persistent local conversations scoped by exact worker, agent and Codex
  session, with append-only messages and schema-2 migration.
- Replaced the one-shot tray response form with an incrementally refreshed
  transcript, bounded history loading and a persistent composer.
- Persisted human messages before native dispatch and confirmed them only from
  later exact-session hooks.
- Projected correlated Discord questions and answers idempotently into the
  local transcript without treating hooks as message content.
- Added project-scoped agent publication, conversation/message listing,
  redacted JSON export and non-destructive archiving commands.
- Added a 52-minute usage-gated prompt-rule regression covering an idle worker,
  tray/observer ownership and exactly one dispatch after usage recovery.
- Documented the 2026-11-02 missed-dispatch incident: the installed 0.10.7
  runtime had no prompt-rule observer, so the enabled rule correctly remained
  fail-closed in `waiting_for_usage` without starting transport.
- Fixed transactional preflight to validate the minimum tables for the
  database's current schema version, allowing a healthy schema-1 database to
  migrate to schema 2 while still rejecting corruption.

## 2026-11-02 - v0.10.8

- Added a durable prompt-rule observer that waits for fresh Codex usage
  availability and can resume an exact authorized session after its worker has
  become inactive.
- Kept the observer idle until an enabled usage-gated rule is due, and kept
  blocked, unknown or missing availability fail-closed.
- Split rule scheduling so the tray handles ordinary rules and the observer
  exclusively handles usage-gated rules, preventing duplicate schedulers.
- Added Linux user-service, upgrade/rollback, doctor and portable service
  definitions for the prompt-rule observer.
- Recorded the staged persistent agent-chat plan and the prompt-rule audit.

## 2026-10-15 - v0.10.7

- Added a persistent, opt-in **Enable desktop notifications** tray action above
  the manual response action.
- Added deduplicated desktop notices for task lifecycle, Codex `Stop` hooks,
  inactivity alerts, Discord question/reply states and prompt-rule outcomes.
- Persisted event, alert and question cursors without replaying old history or
  exposing question, answer or prompt contents in notification text.
- Kept transport states explicitly preliminary: desktop notices do not claim
  that Codex interpreted input without later session evidence.

## 2026-10-15 - v0.10.6

- Added an opt-in per-rule Codex usage-availability condition in the system
  tray.
- Required fresh, unexpired, exact-worker and exact-session sanitized account
  evidence observed after a prompt rule becomes due before dispatching it.
- Kept blocked, unknown, missing and expired usage states fail-closed without
  consuming an occurrence, disabling the rule or retrying input.

## 2026-10-14 - v0.10.5

- Added `disable-current-prompt-rules` so an AI worker can disable every prompt
  rule belonging to its derived current profile without mutating another
  worker, global automation permission or saved rule configuration.

## 2026-10-14 - v0.10.4

- Added the executable root `start-tray.sh` launcher for starting the Linux
  Mint system tray without keeping a terminal open or creating duplicates.
- Included the launcher in the canonical Linux release bundle and made release
  verification require its owner-executable mode and valid Bash syntax.

## 2026-10-13 - v0.10.3

- Changed the default prompt-rule delay from 210 to 270 minutes.
- Made re-enabling a rule or changing any configurable field start a clean
  cycle while unchanged saves preserve the current due time.
- Prevented a rearmed red-inactivity rule from reusing an older red event and
  cancel its initial due time when valid activity resumes before dispatch.
- Persisted an additive arm timestamp while remaining compatible with existing
  version-1 control files.
- Installed the candidate transactionally and validated one isolated
  exact-session rearm E2E with a unique marker and no retry or fallback.

## 2026-10-11 - v0.10.2

- Classified connection-level Discord read failures, including remote closes
  and connection resets, as transient so the observer keeps bounded backoff
  instead of exhausting the systemd restart limit.

## 2026-10-09 - v0.10.1

- Added a bounded SQLite busy timeout to tolerate normal writer contention.
- Kept the Discord reply observer alive across retryable read-only network
  failures with capped exponential backoff and reset after successful polling.
- Kept configuration errors and permanent HTTP failures fail-closed.
- Preserved the no-retry contract for Discord guidance, Codex answer delivery
  and any uncertain input state.

## 2026-10-09 - v0.10.0

- Replaced the single tray scheduler editor with up to 20 persistent prompt
  rules per worker profile, each with its own session, trigger, delay and text.
- Added one-shot or bounded repetition with configurable interval and maximum
  occurrence count; every repeat waits for later exact-session hook evidence.
- Added canonical red-inactivity triggers whose configured delay begins after
  the Protocol 1 or Protocol 2 red threshold.
- Added `disable-current-automation`, which derives the current worker without
  accepting cross-project identity overrides.
- Made explicit profile mutation read-only in the CLI and kept human profile
  editing in the tray.
- Made `task-automation` suspend both prompt rules and the legacy scheduler
  without deleting persisted fields.

- Added a disabled-by-default tray checkbox for one scheduled prompt to an
  exact Codex session.
- Added configurable delay and text fields with defaults of 210 minutes and
  `continue`.
- Persisted the exact session, due time and bounded status in `control.json`
  while keeping the prompt out of `control show` and doctor output.
- Added claim-before-dispatch semantics: each schedule is disarmed before one
  detached local `codex queue` attempt and is never retried automatically.
- Preserved existing `control.json` files through additive defaults without a
  control-format or SQLite-schema migration.
- Added full control profiles keyed by worker so projects and agents can retain
  independent permissions, targets, scheduled delays, prompt text and states.
- Added an optional red-inactivity gate that dispatches only after both the
  configured delay and the canonical 30-minute Protocol 1 or 15-minute
  Protocol 2 red threshold have been reached.
- Made continuation, Discord question/reply delivery, manual answer retry and
  diagnostic recovery resolve the matching worker profile.
- Added a bundled Linux upgrade bootstrap that runs the updater from the exact
  target wheel while mutating only the dedicated installed runtime.
- Made release and transactional postflight checks require intrinsic package
  health without treating pre-existing host service, hook, Codex or tray state
  as a package failure.
- Published the public Linux prerelease with a canonical checksummed archive,
  corrected portable sidecar and successful post-download verification.

## 2026-09-24 - v0.9.0

- Defined a private Linux product contract for CPython 3.10, 3.11 and 3.12,
  with Windows code preserved but disabled and unsupported for this release.
- Added a fresh per-user Linux installer that consumes a local wheel, preserves
  existing configuration and leaves services, hooks and permissions opt-in.
- Added clean-source release bundle generation with wheel, sdist, installer,
  configuration template, manifest and SHA-256 checksums.
- Added offline artifact verification, isolated installed-runtime health checks
  and two-project identity isolation.
- Added explicit installation, support and release-process documentation.
- Extended local quality checks to release scripts and shell syntax.
- Completed a real upgrade, manual database-restoring rollback and final
  re-upgrade while preserving managed services, controls and Codex hooks.
- Published the private tagged prerelease with a canonical checksummed Linux
  archive verified again after download from GitHub.

### Included Task 025 product diagnostics

- Added deterministic `ai-presence --version` output independent of checkout
  metadata and invocation style.
- Added SQLite schema version 1 through `PRAGMA user_version`, additive legacy
  migration and fail-closed rejection of newer schemas.
- Added read-only `schema-status` with migration, integrity and required-table
  state in text or sanitized JSON.
- Added read-only `doctor` checks for runtime, configuration permissions,
  SQLite, controls, hooks, Codex queue, Linux services and tray autostart.
- Added strict warning exit status without adding network access, input,
  notifications, alarms or state mutation.
- Added Linux-only local-wheel `upgrade` with private wheel copies, SQLite
  snapshot, SHA-256 manifest and preservation of active managed services.
- Added one-attempt automatic package/database rollback for failed postflight,
  including recovery from partial service stops and starts.
- Added explicit `rollback-upgrade` with managed-manifest and checksum
  validation, a pre-rollback database snapshot, one-attempt recovery and
  separate authorization for destructive database restoration.
- Documented dry-run, AI-worker authorization boundaries, tray restart,
  support limits and transaction states.

## 2026-09-20 - v0.8.0

- Added typed evidence, diagnosis, confidence, severity and incident models.
- Added additive SQLite tables for diagnostic evidence, immutable diagnosis
  links and one open incident per worker.
- Added validation that prevents cross-worker and cross-session diagnoses.
- Added incident notification timestamps and explicit resolution state.
- Kept observers, cause classification, Discord notifications and automatic
  recovery disabled until later Task 022 phases.
- Added a hard-allowlisted `probe-codex-app-server` command for metadata-only
  thread reads, structured rate-limit reads and explicit subscription tests.
- Sanitized App Server output to bounded status, error and aggregate usage
  fields without retaining prompts, transcript, commands, account IDs or raw
  errors.
- Verified that a separate stdio App Server sees the active GUI thread as
  `notLoaded` and cannot resume it; live shared-session observation therefore
  remains disabled pending a managed-endpoint E2E.
- Added bounded, expiring diagnostic evidence for recognized same-session Codex
  hooks without changing their existing presence observations.
- Added `observe-codex-limits` for one-shot or explicit continuous sanitized
  `account/rateLimits/read` evidence tied to an exact active worker.
- Kept live subscriptions, cause diagnosis, incidents, notifications, alarms,
  input and recovery disabled while later Task 022 phases remain pending.
- Added Linux-only `observe-linux-state` with bounded process, local-route,
  resume-gap and explicit user-systemd service evidence.
- Added PID name/start-time safeguards, local-only network reads, clock-based
  resume detection and shell-free allowlisted systemd parsing.
- Added one-shot and watch modes with exact-worker rechecks, expiring evidence,
  dry-run isolation and no presence-clock mutation.
- Added deterministic diagnosis precedence and confidence over current,
  same-worker evidence with explicit session disambiguation.
- Added bounded protocol-threshold evidence and one-shot `diagnose` dry-run or
  persisted incident transitions.
- Preserved one incident per worker and its notification timestamp across
  cause and severity updates; healthy evidence resolves the episode.
- Kept Discord/Telegram notifications, alarms, Codex input, retry and recovery
  outside the diagnosis engine.
- Added a diagnostic-only Discord policy with an additive attempt ledger and
  semantic deduplication across equivalent diagnosis UUIDs.
- Reserved each incident/cause/confidence/severity/channel event before one
  bounded POST; confirmed delivery alone updates `last_notified_at`.
- Retained rejected, uncertain and interrupted attempts without automatic
  retry, and kept Telegram, alarm, phone, Codex input and recovery disconnected.
- Added `notify-diagnostic-incident` with exact worker selection, JSON output
  and a network-free, ledger-write-free dry run using existing alert webhooks.
- Validated one authorized yellow `usage_limit_exceeded` Discord notification
  end to end: confirmed delivery, one-row semantic deduplication and exactly
  one user-confirmed marker in the configured alert channel.
- Confirmed through local fault injection that HTTP rejection, raw timeout,
  transport uncertainty and interruption do not trigger an automatic retry.
- Added `recover-diagnostic-incident` as an explicitly authorized, local
  native-only, one-shot recovery for narrowly eligible closed/crashed Codex
  incidents.
- Added an additive recovery ledger reserved before transport, with permanent
  per-incident deduplication across success, detached dispatch, uncertainty and
  interruption.
- Required an active worker, current unexpired diagnosis, exact session and
  delivered semantic Discord notification while keeping persistent automation
  permission insufficient for real dispatch.
- Kept recovery disconnected from observers and services, excluded GUI/remote
  fallback and presence synchronization.
- Validated one authorized isolated recovery E2E with a unique marker: one
  Discord diagnostic delivery, one local native dispatch to the exact current
  session, one `dispatch_started` ledger row, unchanged isolated presence
  activity and later same-session hook evidence.
- Deferred the shared-endpoint App Server event adapter as a separate future
  task because a child process cannot observe an already GUI-owned session.

## 2026-09-13 - v0.7.0

- Cada pergunta passa a salvar transporte, sessao e destino antes da
  publicacao no Discord.
- `native` devolve a resposta para a sessao exata com `codex queue`; `gui` e
  `store` permanecem alternativas explicitas.
- Sessao nativa ausente, antiga ou ambigua falha fechada antes da publicacao.
- Falha nativa nao aciona GUI nem retry automatico.
- Confirmacao nativa exige hook posterior do mesmo worker e da mesma sessao.
- Banco SQLite existente recebe migracao aditiva sem perda das perguntas
  legadas.
- CLI, `.env.example`, arquitetura, seguranca e guias operacionais foram
  atualizados.
- O configurador interativo preserva os controles nativos existentes e coleta
  transporte, sessao e destino para novas perguntas.
- O E2E real confirmou uma resposta Discord aceita uma vez, entregue sem GUI
  para a sessao Codex congelada e seguida por confirmacao do mesmo alvo.
- O runtime Linux instalado e o observer systemd foram atualizados e
  recuperados antes da validacao.

## 2026-09-12 - v0.6.2

- Linux passa a ser o runtime suportado por padrao nesta release.
- Todo o codigo, arquitetura e testes Windows foram preservados.
- Operacoes Windows agora exigem
  `PRESENCE_EXPERIMENTAL_WINDOWS_ENABLED=true` para validacao controlada.
- Diagnostico, encerramento, parada de alarme e desinstalacao continuam
  acessiveis com o runtime experimental desabilitado.
- Hooks desabilitados falham abertos sem registrar atividade artificial.
- A CI obrigatoria cobre Linux em Python 3.10, 3.11 e 3.12; Windows permanece
  manual, experimental e nao bloqueante.

## 2026-09-12 - E2E nativo do Codex concluido

- Validada uma unica execucao autorizada de `codex queue` para a propria
  sessao, em processo destacado e com atraso zero.
- O marcador exclusivo apareceu exatamente uma vez como mensagem de usuario e
  foi seguido por `UserPromptSubmit` da mesma sessao.
- Nao houve digitacao humana do marcador, retry automatico, atualizacao falsa
  de atividade em `dispatch_started` ou processo de fila remanescente.
- O gate E2E nativo foi concluido. A versao 0.6.2 reclassificou a CI Windows
  pendente como experimental e nao bloqueante para a publicacao Linux.

## 2026-09-11 - Guia de uso e correcao da evidencia E2E

- Adicionado guia operacional para seres humanos e AI-workers utilizarem o
  monitor como ferramenta por CLI, bandeja, hooks e Discord.
- Definida a convencao de uso humano `prossiga` e automacao `continue`, sem
  tratar essa convencao como substituta de correlacao tecnica.
- O proximo E2E nativo deve usar marcador exclusivo, alvo exato, uma unica
  tentativa e confirmacao por mensagem identificavel mais hook posterior.
- Reclassificada como inconclusiva a tentativa nativa anterior: o usuario
  informou que digitou manualmente o `continue` observado, portanto os hooks
  seguintes nao comprovam entrega por `codex queue`.

## 2026-09-11 - v0.6.1

- Corrigido o bloqueio de `codex queue` quando um AI-worker envia entrada para
  a propria sessao Codex ainda em execucao.
- A propria sessao agora e detectada por `CODEX_SESSION_ID` ou
  `CODEX_THREAD_ID` e despachada em processo destacado no Linux e Windows.
- Adicionado o estado `dispatch_started`: ele confirma somente a criacao do
  processo e nao atualiza `last_activity_at`; um hook posterior e a evidencia
  de que o Codex processou a entrada.
- A bandeja sempre usa despacho destacado para nao congelar a interface.
- Adicionados `--detach` e `--no-detach` para diagnostico e controle explicito,
  sem retry automatico depois de resultado incerto.
- Uma tentativa nativa autorizada atingiu timeout sincrono sem retry e motivou
  esta correcao. A entrega permaneceu inconclusiva porque o `continue` visivel
  foi enviado manualmente pelo usuario; um novo E2E correlacionado e necessario.

## 2026-09-11 - v0.6.0

- Adicionado transporte nativo por `codex queue`, sem controle de mouse,
  teclado ou clipboard.
- `continue` agora suporta `auto`, `native` e `gui`, com sessao explicita ou
  inferida do hook do mesmo worker.
- Adicionado `control.json` atomico para autorizacoes compartilhadas entre CLI
  e bandeja.
- Adicionados comandos `control`, `send-input` e `tray`.
- Adicionada bandeja PySide6 opcional com habilitacao de automacao, compositor
  local/remoto, preferencias e saida.
- Mantido fallback X11/Win32 como opt-in, sem retry depois de resultado incerto.
- Versao de pacote elevada para 0.6.0 e documentacao operacional atualizada.

## 2026-09-11 - Verificacao E2E do comando continue

- Validado o comando instalado com uma unica janela X11 `ChatGPT`, mensagem
  padrao `continue` e delay padrao de 60 segundos.
- Confirmados `input_emitted`, sincronizacao de atividade e aparecimento da
  mensagem como nova entrada no Codex GUI.
- Confirmado um hook `UserPromptSubmit` um segundo depois da observacao
  `automation:continue`, sem retry automatico.

## 2026-09-10 - Verificacao operacional da v0.5.2

- Confirmado `Message Content Intent` pela flag da aplicacao
  `GATEWAY_MESSAGE_CONTENT_LIMITED` (`524288`).
- Concluido o fluxo real do Discord ao Codex GUI ate `delivery_confirmed`.
- Verificado que uma resposta com referencia incorreta recebe orientacao sem
  entrada GUI, enquanto a resposta valida seguinte e entregue uma unica vez.
- Mantidos ativos os workers historicos de AmaralAgenda e Vinterholm conforme
  a resposta autorizada `MANTER AMBOS`.

## 2026-09-09 - v0.5.2

- Adicionada orientacao no Discord para mensagem invalida de usuario
  autorizado enquanto houver pergunta pendente.
- O aviso ensina a usar **Responder** e diagnostica texto vazio por ausencia de
  `Message Content Intent`.
- Mencoes ficam restritas ao autor validado pela allowlist.
- Bots, webhooks, usuarios nao autorizados e ausencia de pergunta pendente nao
  geram orientacao.
- Cada mensagem causa no maximo uma tentativa, inclusive depois de timeout
  incerto, sem entrada GUI ou retry automatico.
- Adicionados contadores operacionais e testes de regressao.

## 2026-09-08 - v0.5.1

- Limitado o reply observer Linux a tres falhas em cinco minutos.
- Aumentado para 30 segundos o intervalo de reinicio do observer e usado
  `Restart=on-failure`.
- Preservada a politica `Restart=always` do monitor principal.
- Corrigido o gate global de Ruff em `scripts/quality_check.py`.
- Adicionados plano operacional, testes, seguranca, rollback e troubleshooting
  para falhas persistentes e HTTP 403.

## 2026-08-12 - Protocolo normativo de continuidade

- Incorporadas ao guia integrado as condicoes de acionamento do antigo
  `prosseguir_tarefas.py`.
- Definidas pre-condicoes, situacoes proibidas, sequencia operacional e regras
  de encerramento para AI-workers em Linux e Windows.
- Preservada a falha fechada para janelas ambiguas; a janela ativa nao e usada
  como desempate.
- Explicitado que `continue` nao pode simular presenca, substituir sinais dos
  protocolos nem ser reenviado automaticamente depois de resultado incerto.

## 2026-08-11 - v0.5.0

- Adicionada Abstract Factory para familias operacionais Linux e Windows.
- Adicionado dispatcher Win32 com captura/revalidacao de `HWND`, clique,
  Unicode `SendInput` e falha fechada quando foreground e negado.
- Adicionado alarme Windows com runner limitado, identidade nativa e parada de
  arvore por `taskkill`.
- Adicionados Task Scheduler e comandos `install-background-service` e
  `uninstall-background-service` para monitor e observer de respostas.
- Configuracao Windows passa a usar `%APPDATA%`; estado usa `%LOCALAPPDATA%`.
- Windows instala `tzdata`, e sessoes SQLite passam a ser fechadas
  deterministicamente para permitir remocao segura dos arquivos.
- Adicionados instalador PowerShell, gate de qualidade Python portatil e CI em
  Ubuntu/Windows para Python 3.10, 3.11 e 3.12.
- Suite ampliada de 88 para 117 testes, mantendo 86% de cobertura local.

## 2026-08-02 - Documentacao internacional

- README raiz internacionalizado em ingles, com a versao portuguesa preservada
  em `README.pt-BR.md`.

## 2026-08-01 - v0.4.3

- Adicionada duracao maxima obrigatoria para o alarme local.
- Novo `RED_ALERT_MAX_DURATION_SECONDS`, com padrao de 15 segundos.
- Comandos em loop sao supervisionados por GNU `timeout` e terminam sozinhos.
- `stop-alarm`, deduplicacao, identidade do processo e reap permanecem ativos.
- Duracao invalida ou ausencia de `timeout` falha antes de iniciar o som.

## 2026-08-01 - v0.4.2

- Alerta vermelho passa a ser enviado uma unica vez por episodio continuo de
  inatividade.
- Discord, Telegram, alarme e telefonia deixam de repetir o vermelho.
- Nova atividade valida rearma um futuro alerta vermelho.
- Repeticao configuravel permanece disponivel para amarelo e laranja.
- Configuracoes antigas que listem `red` continuam aceitas, mas o nivel e
  ignorado para repeticao.

## 2026-07-30 - v0.4.1

- Adicionado controlador persistente do processo de alarme local.
- Adicionado comando `ai-presence stop-alarm` e opcao 19 no menu.
- Alarmes duplicados sao recusados enquanto o processo registrado estiver
  ativo.
- Processo filho passa a ser coletado para evitar estado zumbi.
- Parada valida PID, fingerprint e token de inicio antes de enviar sinal.

## 2026-07-29 - Operacao por AI-worker

- Adicionados `AGENTS.md` e protocolo de comandos para outra IA.
- Documentados ciclo `start`/hooks/`touch`/`finish` e codigos de saida.
- Adicionado instalador Linux para expor `ai-presence` em `~/.local/bin`.
- Documentados launcher Windows e limites atuais de systemd/X11.
- Registrada a decisao de adiar Abstract Factory ate existir um segundo
  adaptador concreto.

## 2026-07-29 - v0.4.0

- Integrado o antigo fluxo de `prosseguir_tarefas.py` ao AI Presence Monitor.
- Adicionados comandos `continue` e `continue-task`.
- Mensagem padrao definida como `continue` e delay padrao como 60 segundos.
- Extraido despacho textual X11 reutilizavel com alvo exato e clipboard
  restaurado.
- Emissao bem-sucedida pode registrar
  `observation:automation:continue` para worker ativo.
- Protocolo 2 reinicia `last_activity_at`; Protocolo 1 preserva
  `last_signal_at`.
- Falha, cancelamento, `dry-run` e worker inativo nao sincronizam atividade.
- Adicionada opcao 18 ao menu interativo.
- Pacote migrado para layout `src/`.
- Adicionados guia de continuidade, indice documental, gate local e workflow
  de qualidade.
- `.env.example` recebeu os campos `PRESENCE_CONTINUE_*`; o `.env` real nao foi
  alterado.
- Suite ampliada para 74 testes, aprovada em Python 3.10, 3.11 e 3.12.
- Cobertura total validada em 86%; lint, tipagem e build aprovados.
- Wheel 0.4.0 instalado no ambiente dedicado. SHA-256:
  `543477a9218aaff6578aaaade0dd0c5f7b50332633f97a8649719763f4ea9968`.
- Copia do banco e banco real preservados; servicos permaneceram inativos.

## 2026-07-16

- Criado planejamento da Task 001 para observer de hooks do Codex.
- Documentadas decisoes, arquitetura, seguranca e rollback antes da implementacao.
- Implementado `ai_presence_monitor.codex_hook`.
- Adicionado subcomando `codex-hook`.
- Adicionado wrapper `hooks/codex_presence_hook.py`.
- Adicionado exemplo `examples/codex/hooks.json`.
- Adicionados testes unitarios para parsing, auto-start e registro de atividade.
- Implementado instalador/desinstalador seguro de hooks do Codex com backup e dry-run.
- Instalado hook real em `/home/josue/.codex/hooks.json` com 5 eventos configurados.
- Criado `docs/ENVIRONMENT-GUIDE.md` com explicacao detalhada do `.env`, webhooks, Codex, fluxo interno, protocolos e possibilidades de uso.
- Atualizado `.env.example` com defaults recomendados para Codex/Protocolo 2 e criado `docs/CONFIGURANDO-ENV.md` com checklist de preenchimento do `.env`.
- Implementada janela de expediente via `.env` e repeticao configuravel de alertas enquanto o worker continuar atrasado.

## 2026-07-27 - v0.2.0

- Corrigida descoberta de pacotes e validada geracao de wheel.
- Adicionada resolucao portatil de `.env` e banco relativo ao arquivo.
- Adicionados escopos de worker `global`, `project`, `session` e
  `project-session`.
- Hook passou a usar o Python absoluto com `-m ai_presence_monitor.codex_hook`.
- Mantida remocao de hooks legados baseados em `codex_presence_hook.py`.
- Adicionado gerador idempotente de servico systemd de usuario com backup.
- Menu interativo passou a preservar expediente e repeticao ao regravar `.env`.
- Criado `docs/PORTABILIDADE.md`.
- Configuracao local migrada para o diretorio XDG do usuario, mantendo link
  simbolico no checkout para compatibilidade.
- Corrigida compatibilidade com Python 3.10 substituindo `datetime.UTC` por
  `timezone.utc`; a incompatibilidade foi encontrada no teste do wheel em tres
  versoes do Python.
- Adicionado `scripts/test-python-matrix.sh` para validar sequencialmente Python
  3.10, 3.11 e 3.12.
- Adicionados testes do transporte HTTP e persistencia completa do `.env`
  gerado pelo menu interativo.
- Auditoria final: 33 testes em cada uma das tres versoes do Python, lint e
  tipagem sem erros, 82% de cobertura no nucleo e smoke real do systemd.
- Cobertura total elevada de 61% para 89%, sem excluir CLI ou menu da medicao.
- Suite ampliada para 46 testes, aprovada em Python 3.10, 3.11 e 3.12.
- Adicionado gate permanente de cobertura total em 80% no `pyproject.toml`.

## 2026-07-29 - v0.3.0

- Adicionadas perguntas e respostas correlacionadas pelo Discord.
- Implementado polling REST com bot, allowlist e resposta direta obrigatoria.
- Adicionadas tabelas `remote_questions` e `observer_state`.
- Implementado fallback X11 com `xdotool`, `xclip` e restauracao do clipboard.
- Entrega exige o mesmo ID e titulo de janela capturados.
- Adicionados estados `input_emitted` e `delivery_confirmed` pelo hook do Codex.
- Falhas GUI ficam em `dispatch_failed` sem retry automatico.
- Adicionados comandos `ask-user`, `observe-replies`, `questions` e
  `dispatch-answer`.
- Adicionado gerador de unidade `ai-presence-reply-observer.service`.
- Menu e `.env.example` atualizados; recurso permanece desativado por padrao.
- Criado `docs/RESPOSTAS-REMOTAS-DISCORD-CODEX.md`.
- Suite ampliada para 62 testes, aprovada em Python 3.10, 3.11 e 3.12.
- Cobertura total validada em 86%; lint, tipagem e scripts aprovados.
- Wheel 0.3.0 instalado no ambiente dedicado. SHA-256:
  `220f651cf3c6567f40378c02b6f935f6fdf028db2d36e934420786a387d6ac17`.
- Migração validada em copia do banco real, sem alterar contagens anteriores.
