# Tasks - AI Presence Monitor

## Estado atual e tarefas recentes

### Task 095 - Diagnose Discord reply observer access

**Plan**: `docs/planning/TASK-095-discord-observer-diagnosis.md`

- [x] Confirm failed service and sanitized HTTP 403 history.
- [x] Check current bot/channel access with bounded read-only requests.
- [x] Record a repair or the exact required human action.
- [x] Perform one authorized reset/start and validate sustained service health.
- [x] Authorize and publish one fresh unique-marker reply-delivery E2E question.
- [ ] Receive the correlated Discord answer in the exact Codex session and verify hooks.

**Result**: bot identity, channel metadata and one-message read returned HTTP
200. One authorized reset/start restored the observer; nearly five hours later
it remains active with zero restarts. Strict doctor passes. Eight transient
polling failures recovered; no replies were accepted or delivered during the
observed period. End-to-end reply delivery remains unverified; main is unchanged.

### Task 094 - Authorized runtime upgrade 0.15.10

**Plan**: `docs/planning/TASK-094-runtime-upgrade-01510.md`

- [x] Verify source/runtime state and service health; record authorization.
- [x] Restore sufficient free space and repeat preflight.
- [x] Version, validate, commit and verify the clean release bundle.
- [x] Execute one authorized transaction and validate installed tools and tray.

**Completed**: installed 0.15.10 from clean candidate `e19e8ae`; transaction
completed without rollback. 615 tests, 87% coverage, verified wheel/Debian bundle,
eight installed-package regression tests and isolated GUI smoke passed. Monitor,
prompt observer and tray are running; schema 5 and five hooks are healthy.
Task 095 subsequently restored Discord observer health. Fresh reply-delivery E2E
and remaining release gates still apply before main promotion.

### Task 093 - Agent controls and mandatory stop reports

**Plan**: `docs/planning/TASK-093-agent-controls-stop-messages.md`

- [x] Provide scoped enable/disable/configure tools for all three features.
- [x] Require stop messages and attempt Discord notification before stopping.
- [x] Validate isolation, permissions, notification failures and documentation.

**Evidence**: 614 tests, 87% coverage, Ruff, mypy (86 files), strict MkDocs,
shell checks and package builds passed. Agent guide: `docs/AGENT-AUTOMATION-TOOLS.md`.
Deployed in 0.15.10 through Task 094; live reply-delivery E2E remains separate.

### Task 092 - Authorized runtime upgrade 0.15.9

**Plan**: `docs/planning/TASK-092-runtime-upgrade-0159.md`

- [x] Review storage and runtime preflight; isolate existing Discord 403 failure.
- [x] Validate and build clean 0.15.9 candidate.
- [x] Execute authorized transaction and restart tray.
- [x] Validate installed global gate and preserve task state.

**Result**: installed 0.15.9; core health, schema 5, hooks, dependencies and
isolated global gate/GUI passed. Monitor, prompt observer and tray active with
zero restarts. The prompt observer had failed during an intervening disk-full
episode; diagnosed reset/start restored it. Discord reply observer remains
failed after HTTP 403, so overall strict doctor is not green. Main is unchanged.


### Task 091 - Global automation gate

**Plan**: `docs/planning/TASK-091-global-automation-gate.md`

- [x] Diagnose global default versus saved profile behavior.
- [x] Enforce a shared global AND project gate without erasing profile settings.
- [x] Cover scheduled/native/physical automation and cancellation with tests.
- [x] Document boundaries and validate.

**Evidence**: full quality gate passed; final coverage run includes 606 tests,
87% coverage. Ruff, mypy (85 files), strict docs, shell and package builds pass.
Isolated GUI render inspected. Runtime 0.15.8 is unchanged; deployment remains
a separate upgrade. No real input or production configuration changes occurred.

### Task 090 - Authorized runtime upgrade 0.15.8

**Plan**: `docs/planning/TASK-090-runtime-upgrade-0158.md`

- [x] Verify current runtime health and prepare version metadata.
- [x] Validate and package a clean candidate.
- [x] Execute the newly authorized transaction and restart the tray.
- [x] Verify installed scheduling fields, services, hooks and task preservation.

**Checkpoint**: bundle 0.15.8 verified at `b7bf7b3`. The authorized transaction
failed on the Discord observer systemd start limit; automatic rollback restored
0.15.7 and the database snapshot but failed at the same service restart. A
bounded reset/start restored all services; strict doctor and tray checks pass.
No automatic transaction retry was made. The user subsequently authorized one
new attempt, which completed successfully; installed runtime is now 0.15.8.
Strict doctor, dependencies, installed GUI smoke test, task-label preservation
and tray health passed. No physical input was sent.
Investigate updater phase-aware recovery so a service start-limit failure does
not unnecessarily reinstall the old package and restore the database.


### Task 089 - Mouse and keyboard scheduling features

**Plan**: `docs/planning/TASK-089-mouse-keyboard-scheduling.md`

- [x] Add last-activity and yellow/orange/red triggers.
- [x] Add bounded repeats, repeat interval, maximum sends and exact-session confirmation.
- [x] Persist fields per project; preserve cancellation and explicit human authorization.
- [x] Validate scheduling, GUI and documentation without real input.

**Evidence**: 601 tests, 87% coverage, Ruff, mypy (85 files), strict MkDocs,
shell syntax and package builds passed. Isolated GUI rendering shows every new
field. Runtime deployment completed in Task 090; real input E2E remains separate.

### Task 088 - Authorized runtime upgrade 0.15.7

**Plan**: `docs/planning/TASK-088-runtime-upgrade-0157.md`

- [x] Verify installed runtime and retained recovery artifact.
- [x] Validate and build clean 0.15.7 artifacts.
- [x] Complete transactional upgrade and restart the tray.
- [x] Verify installed tab, services, hooks and schema; record evidence.

**Result**: installed 0.15.7, healthy schema 5, three active services and a
running tray with zero restarts. Installed Mouse and keyboard tab verified
offscreen; no physical input was sent. The tray dependency packaging follow-up
from Task 086 is resolved. Real integration E2E/publication gates remain open.

### Task 087 - Mouse and keyboard GUI controls

**Plan**: `docs/planning/TASK-087-mouse-keyboard-controls.md`

- [x] Add validated per-project preferences and backward-compatible persistence.
- [x] Add a separate tab with target, position, delay, click, text and Enter.
- [x] Add one-shot confirmation, cancellation and fail-closed X11 execution.
- [x] Test persistence, isolation, cancellation, transport and Qt construction.
- [x] Document behavior and validate; keep real desktop E2E separate.

**Evidence**: 593 tests passed with 87% coverage; Ruff, mypy, strict MkDocs,
shell checks, sdist/wheel builds and isolated Qt rendering passed. Implemented
on `codex/mouse-keyboard-controls`; installed 0.15.6 is unchanged. Deployment
and a real physical-input E2E remain separate authorized operations.

### Task 086 - White logo and runtime upgrade 0.15.6

**Status**: completed and validated locally; publication gates remain separate.
**Plan**: `docs/planning/TASK-086-white-logo-runtime-upgrade.md`

- [x] Replace green logo marks with white in packaged and documentation assets.
- [x] Prepare and validate version 0.15.6 with Tasks 083-085.
- [x] Execute transactional upgrade and restart the tray.
- [x] Validate installed runtime, schema, services, hooks and desktop changes.
- [x] Record upgrade evidence and separate remaining publication gates.

Publication follow-ups: run the separately authorized real encrypted GUI sync
E2E; reconcile tray packaging with its new synchronization dependency so fresh
tray-only installations include the required library or defer its import.

### Task 085 - Contraste acessivel no Agent Chat

**Prioridade**: Alta
**Status**: concluida e validada na branch `codex/FIX-agent-chat-contrast`
**Plano**: `docs/planning/TASK-085-agent-chat-accessible-contrast.md`
**Objetivo**: impedir que temas escuros do sistema produzam texto branco sobre
os fundos claros das mensagens do Agent Chat e manter cada estado legivel.

- [x] Definir pares explicitos de primeiro plano e fundo para usuario e agente.
- [x] Definir cores explicitas e acessiveis para a mensagem selecionada.
- [x] Exigir contraste WCAG AA minimo de 4,5:1 em testes automatizados.
- [x] Preservar alinhamento, historico, selecao e estados de entrega existentes.
- [x] Renderizar e inspecionar o dialogo Agent Chat em modo offscreen.
- [x] Atualizar changelog, guia da bandeja e documentacao de acessibilidade.
- [x] Executar os gates locais e registrar a evidencia.

**Evidencia (2026-12-28)**: os pares agente, usuario e selecao atingiram,
respectivamente, 13,58:1, 10,40:1 e 6,39:1. A captura Qt isolada de 796x796
exibiu as duas mensagens sem sobreposicao ou corte; a verificacao de pixels
encontrou os quatro valores exatos de primeiro plano e fundo. O gate completo
passou 576 testes com cobertura global de 87%. Ruff, mypy, MkDocs estrito,
sdist, wheel e `git diff --check` passaram. Nenhum chat real foi lido ou
alterado durante a verificacao visual.

### Task 084 - Parada condicional do alarme pela bandeja

**Prioridade**: Alta
**Status**: concluida e validada na branch `codex/FIX-tray-stop-active-alarm`
**Plano**: `docs/planning/TASK-084-conditional-tray-alarm-stop.md`
**Objetivo**: mostrar **Stop alarm** no menu de contexto somente enquanto o
alarme local controlado estiver realmente em execucao e permitir interrompe-lo
sem abrir um terminal.

- [x] Expor uma consulta read-only de atividade no controlador do alarme.
- [x] Adicionar a acao condicional ao menu da bandeja.
- [x] Atualizar a visibilidade ao abrir o menu e durante o ciclo da bandeja.
- [x] Executar a parada fora da thread da GUI e reutilizar a identidade segura
      do processo ja aplicada por `stop-alarm`.
- [x] Cobrir alarme ativo, inativo, termino natural, parada e falha.
- [x] Atualizar o guia da bandeja e o changelog.
- [x] Executar os gates locais e registrar a evidencia.

**Evidencia (2026-12-28)**: 574 testes passaram com cobertura global de 87%.
Os testes focados cobriram processo ativo, parada, termino limitado, estado
ausente e estado obsoleto,
alem da projecao visivel, oculta e desabilitada durante a parada. Ruff, mypy,
MkDocs estrito, sdist, wheel e `git diff --check` passaram. O smoke Qt headless
confirmou que o backend offscreen nao oferece uma bandeja nativa; por isso o
menu real depende da sessao grafica Linux e sua logica foi validada
separadamente. Nenhum alarme real do usuario foi iniciado ou interrompido
durante os testes.

### Task 083 - Prompt Rule auditavel e sincronizacao manual na GUI

**Prioridade**: Critica
**Status**: concluida e validada na branch `FIX-prompt-usage-gui-sync-observer`
**Plano**: `docs/planning/TASK-083-prompt-usage-gui-sync-observer.md`
**Objetivo**: distinguir prazo, disponibilidade, despacho e confirmacao de uma
Prompt Rule repetitiva e permitir que o usuario observe sessoes Codex atuais e
inicie um ciclo limitado de sincronizacao pela bandeja.

- [x] Reproduzir e auditar o estado exibido na captura de 2026-12-27.
- [x] Confirmar se o prazo foi atingido, se houve despacho e se a sessao exata
      confirmou o recebimento.
- [x] Exibir ultimo despacho confirmado e contador de envios durante os estados
      de espera de uma regra repetitiva.
- [x] Adicionar um Subject/Observer read-only para sessoes Codex atuais, sem ler
      turnos, previews ou conteudo de conversas.
- [x] Adicionar dialogo de sincronizacao manual na bandeja, com autorizacao pelo
      clique, senhas nao persistidas e limites explicitos.
- [x] Cobrir allowlist do app-server, observer, ciclo da GUI e estados da regra.
- [x] Atualizar arquitetura, seguranca e instrucoes operacionais.
- [x] Executar os gates locais possiveis sem apagar dados para liberar espaco.

**Evidencia inicial (2026-12-27)**: a regra selecionada atingiu o prazo e
produziu tres despachos (`dispatch_started`) posteriormente confirmados por
atividade da sessao exata. A captura foi feita entre repeticoes, quando a regra
ja tinha um envio confirmado e aguardava nova evidencia de disponibilidade.
O texto da GUI ocultava esse historico. O observer tambem reiniciou duas vezes
com `sqlite3.OperationalError: database or disk is full`; a particao raiz tinha
1,3 GiB livres e aparecia com 100% de uso, portanto capacidade de disco e
semantica da regra devem ser reportadas separadamente.

**Evidencia de implementacao (2026-12-27)**: o observer combinado encontrou 48
sessoes locais e classificou como ativas somente as duas com worker ativo e
hook exato recente: esta tarefa e a tarefa UICLAP. A janela Qt de sincronizacao
passou smoke offscreen maximizado, com campos de senha mascarados, limite e
escopo explicito. O ciclo de sincronizacao ficou em thread propria e o refresh
de sessoes em outra thread, com sinais Qt para nao bloquear a GUI. O conjunto
completo de 571 testes passou; cobertura global ficou em 87%. Ruff, mypy,
sintaxe shell, MkDocs estrito, sdist, wheel e `git diff --check` passaram. Um
ciclo real criptografado nao foi executado, pois exige autorizacao separada e
nao e necessario para validar a observacao read-only ou o contrato da GUI.

### Task 082 - Promocao privada Linux 0.15.5 para `main`

**Prioridade**: Critica
**Status**: concluida; 0.15.5 promovida para `develop` e `main`
**Plano**: `docs/planning/TASK-082-release-0155-main-promotion.md`
**Objetivo**: validar o commit exato da versao instalada 0.15.5 e promover
`develop` para `main` por fast-forward, sem tag ou publicacao externa.

- [x] Alinhar README, changelog e guias standalone com 0.15.5.
- [x] Registrar excecao privada especifica para o CI bloqueado por cobranca.
- [x] Passar quality gate, matriz Python e bundle limpo no commit exato.
- [x] Passar verificacao Debian, lintian e matrizes binarias e de fonte.
- [x] Confirmar runtime, schema, hooks, servicos e bandeja.
- [x] Validar artefatos e preflight de rollback sem restaurar o snapshot antigo;
      preservar dados atuais por decisao explicita do proprietario.
- [x] Promover o mesmo commit por fast-forward para `develop` e `main`.
- [x] Validar o estado remoto e registrar a evidencia final.

**Evidencia pre-promocao (2026-12-20)**: 561 testes diretos e 561 com cobertura
passaram, com cobertura global de 87%; Ruff, mypy, sintaxe shell, MkDocs
estrito, sdist, wheel, `git diff --check` e Python 3.10/3.11/3.12 passaram. Os
pacotes Debian binario e de fonte passaram verificacao, `lintian`, checksums e
instalacao isolada em Debian 12, Ubuntu 22.04 e Ubuntu 24.04. O runtime 0.15.5,
schema 5, cinco hooks, fila Codex, tres observers e bandeja estao saudaveis. O
preflight autenticado retornou `would_rollback`; o rollback destrutivo nao foi
executado para nao descartar registros posteriores ao snapshot de 18 de
dezembro. O CI hospedado continua como falha externa de zero etapas, coberta
somente pela excecao privada e especifica desta versao.

**Promocao (2026-12-20)**: a branch de tarefa, `develop` e `main` foram
publicadas por fast-forward em `cd44f74`, o mesmo commit aprovado pelo release
gate e pelas matrizes Debian. Os tres refs remotos foram lidos novamente e
coincidiram exatamente. Nenhuma tag, GitHub Release, publicacao de artefato ou
rollback foi executado. Os novos workflows hospedados foram disparados, mas
continuam sujeitos ao bloqueio externo documentado e nao substituem a evidencia
local.

### Task 081 - Pausar Availability Recovery depois de `finish`

**Prioridade**: Critica
**Status**: concluida e instalada em 0.15.5
**Plano**: `docs/planning/TASK-081-availability-recovery-finished-task.md`
**Objetivo**: impedir que a volta de capacidade envie uma continuacao para uma
tarefa que o usuario ja encerrou explicitamente.

- [x] Exigir worker ativo com rotulo de tarefa aceito antes de observar ou enviar.
- [x] Persistir `paused_idle` e limpar a transicao pendente no `finish`.
- [x] Rearmar somente quando uma nova tarefa for iniciada explicitamente.
- [x] Cobrir hooks tardios, polling desnecessario e novo ciclo de recuperacao.
- [x] Atualizar documentacao e executar o gate completo.

**Evidencia (2026-12-17)**: 561 testes passaram com cobertura global de 87%;
Ruff, mypy, sintaxe shell, MkDocs estrito, sdist, wheel e
`git diff --check` passaram. O candidato Debian isolado `0.15.5-1` passou na
verificacao completa, incluindo smoke de comando e schema. A janela Qt de
preferencias renderizou corretamente.

**Upgrade (2026-12-18)**: o bundle limpo do commit `f622852` passou na
verificacao completa. O preflight retornou `would_upgrade` e uma unica
transacao autorizada concluiu `0.15.4 -> 0.15.5`, com manifesto e rollback no
diretorio privado gerenciado. O postflight confirmou schema 5 integro, cinco
hooks Codex, Codex queue, os tres servicos ativos e a bandeja reiniciada em
`0.15.5`. Nenhum dispatch real ou publicacao foi executado.

### Task 080 - Produto de documentacao e atualizacao Agensi

**Prioridade**: Alta
**Status**: concluida localmente; publicacao externa nao executada
**Plano**: `docs/planning/TASK-080-documentation-product-and-agensi-refresh.md`
**Objetivo**: usar o Markdown versionado como fonte unica para documentacao
offline e website, disponibiliza-la pela bandeja e atualizar o pacote textual
Agensi para o contrato 0.15.4 sem publicar externamente.

- [x] Criar home inglesa, navegacao MkDocs e build estatico estrito.
- [x] Empacotar a documentacao offline no wheel, `.deb` e bundle Linux.
- [x] Adicionar **Open documentation** na bandeja com visualizador local.
- [x] Atualizar e revalidar as tres skills Agensi para uso local.
- [x] Registrar que a dependencia de runtime local bloqueia submissao Agensi.
- [x] Executar gate completo e registrar evidencia.

**Evidencia (2026-12-17)**: 557 testes passaram com cobertura global de 87%;
Ruff, mypy, sintaxe shell, build MkDocs estrito, wheel, sdist e
`git diff --check` passaram. O visualizador Qt maximizado abriu o indice offline
com icone e links. Playwright validou 1440x1000 e 390x844 sem erro de console
ou overflow horizontal. Um candidato Debian `0.15.4-1` sujo e isolado passou no
verificador completo, incluindo smoke de instalacao. As tres skills passaram
no `quick_validate.py`; cinco arquivos texto passaram sem URL externa nem link
local quebrado. Nenhum deploy, upload ou publicacao foi executado.

### Task 079 - Desktop, fluxo de tarefas e alinhamento do runtime

**Prioridade**: Critica
**Status**: concluida em 0.15.4; runtime e comportamento validados
**Plano**: `docs/planning/TASK-079-desktop-task-runtime-alignment.md`
**Objetivo**: tornar as janelas maximizaveis e identificadas por um icone real,
impedir rotulos antigos no seletor Automation Controls e alinhar CLI, hooks,
bandeja e servicos no mesmo runtime schema 5.

- [x] Empacotar e aplicar o icone do aplicativo na bandeja e janelas.
- [x] Habilitar minimizar/maximizar/fechar em Preferences e Agent Chat.
- [x] Adicionar `start-task`, `set-task` e `task-status` com escopo de projeto.
- [x] Corrigir rotulo sem produzir atividade artificial ou alterar relogios.
- [x] Atualizar protocolo de comandos para humanos e AI-workers.
- [x] Gerar e verificar candidato 0.15.3 sem colisao com o runtime schema 4.
- [x] Executar upgrade transacional autorizado e remover override temporario.
- [x] Validar CLI, hooks, monitor, prompt observer, reply observer e bandeja.
- [x] Preservar o rotulo explicito durante atividade posterior dos hooks.
- [x] Validar e instalar a correcao 0.15.4 com nova autorizacao transacional.

### Task 078 - Escalonamento de bloqueio autonomo para conversa humana

**Prioridade**: Alta
**Status**: planejada; depende da Task 074 para sincronizacao entre dispositivos
**Objetivo**: quando uma sessao nao puder continuar com ferramentas autonomas,
registrar um evento correlacionado, notificar o canal Discord do usuario uma
unica vez e encaminhar a resposta autorizada para a sessao exata.

- [ ] Definir o evento tipado `human_attention_required` e causas permitidas.
- [ ] Persistir o incidente antes de qualquer notificacao externa.
- [ ] Deduplicar por episodio e rearmar somente depois de resolucao ou atividade.
- [ ] Publicar uma mensagem Discord sem segredos, prompts integrais ou IDs brutos.
- [ ] Correlacionar a resposta autorizada com projeto, agente e sessao exata.
- [ ] Distinguir transporte iniciado, input emitido e confirmacao posterior.
- [ ] Cobrir falta de autorizacao, cota, sessao ambigua e falha de ferramenta.

### Task 077 - Feedback do produto e secao About

**Prioridade**: Media
**Status**: implementacao local concluida; deploy e URLs por versao pendentes
**Objetivo**: oferecer informacoes verificaveis do produto e um canal seguro de
feedback que notifique o mantenedor sem embutir credenciais no aplicativo.

- [ ] Adicionar **About** com versao, licenca, repositorio, documentacao,
      privacidade, canal de atualizacao e diagnostico sanitizado.
- [ ] Adicionar feedback categorizado em sugestao, defeito, documentacao e
      seguranca.
- [ ] Enviar feedback pelo backend autenticado e aplicar rate limit e anti-spam.
- [ ] Notificar o mantenedor sem expor email, webhook ou token no cliente.
- [ ] Permitir exportar uma previa sanitizada antes do envio.
- [ ] Documentar retencao, consentimento, privacidade e resposta a abuso.

### Task 076 - Documentacao offline e website publico

**Prioridade**: Alta
**Status**: planejada
**Objetivo**: fornecer a mesma documentacao versionada dentro do pacote e em
um website pesquisavel, acessivel pelo aplicativo e implantavel na Vercel.

- [x] Definir uma unica fonte Markdown para evitar divergencia entre canais.
- [x] Gerar indice, busca e paginas de primeiros passos.
- [ ] Adicionar URLs por versao depois do primeiro deploy publico validado.
- [x] Incluir documentacao offline no wheel, `.deb` e bundle Linux.
- [x] Adicionar **Open documentation** na bandeja, com fallback offline.
- [x] Preparar website responsivo e acessivel para deploy na Vercel.
- [x] Validar links, build limpo, navegacao responsiva e modo offline.

### Task 075 - Cliente PWA para tablets e smartphones

**Prioridade**: Alta
**Status**: planejada; depende do contrato e do relay da Task 074
**Objetivo**: permitir que dispositivos pequenos consultem conversas, respondam
perguntas, recebam notificacoes e solicitem acoes sem assumir que podem executar
`codex queue` ou automacao de desktop local.

- [ ] Criar PWA responsiva com cache offline e instalacao no dispositivo.
- [ ] Exibir projetos, agentes, sessoes, mensagens e estados de entrega.
- [ ] Permitir respostas correlacionadas e controles remotos explicitamente
      autorizados.
- [ ] Manter execucao local de Codex no computador que hospeda a sessao.
- [ ] Implementar notificacoes opt-in sem incluir conteudo sensivel na tela
      bloqueada.
- [ ] Cobrir perda de rede, revogacao, dispositivo perdido e fila offline.

### Task 074 - Sincronizacao criptografada do chat entre dispositivos

**Prioridade**: Critica
**Status**: em andamento; sessao 18 concluida em codigo, E2E fisico pendente
**Plano**: `docs/planning/TASK-074-secure-cross-device-chat-sync.md`
**Plano da sessao**:
`docs/planning/TASK-074-session-01-encrypted-sync-foundation.md`
**Objetivo**: fazer as conversas explicitas e correlacionadas do AI Presence
Monitor aparecerem em computadores pareados, inclusive mensagens anteriores do
Discord pertencentes ao monitor, sem sincronizar bancos ativos, `.codex`,
credenciais ou conversas alheias.

- [x] Registrar escopo, fases, ameacas, gates e rollback antes do codigo.
- [x] Definir identidade de dispositivo e envelope imutavel versionado.
- [x] Implementar o contrato criptografico ponto a ponto autenticado e rejeicao
      de replay conhecido; persistencia do replay pertence a fase de inbox.
- [x] Implementar keystore local criptografado e registro revogavel de chaves
      publicas, ainda sem habilitar servico ou rede.
- [x] Implementar primitivas de pareamento de uso unico, aprovacao mutua e
      revogacao; coordenador operacional e UI continuam pendentes.
- [x] Definir o nucleo do relay que armazena somente ciphertext e metadados
      minimos; adaptador HTTP duravel continua pendente.
- [x] Implementar journal, engine e merge append-only com fila offline,
      idempotencia e recuperacao local apos reinicio.
- [x] Implementar o adaptador limitado que aceita do Discord somente marcadores
      do monitor e respostas autorizadas.
- [x] Executar um backfill real isolado com autorizacao explicita e conferir a
      conversa local resultante sem entregar respostas recuperadas ao Codex.
- [ ] Validar dois dispositivos fisicos Linux-capable independentes,
      interrupcao, duplicata e dispositivo revogado. Ubuntu-on-Termux vale para
      transporte/criptografia, mas nao valida integracao desktop.
- [ ] Manter o relay incapaz de ler conteudo, sessao, prompt ou resposta.

**Limite da sessao 1**: o contrato criptografico e os testes locais nao
constituem um servico hospedado, pareamento real nem sincronizacao E2E entre
dois computadores. Nenhum endpoint externo sera criado ou acessado nesta fase.

**Evidencia da sessao 1 (2026-11-30)**: seis testes criptograficos e doze testes
de chat passaram. O gate completo passou 424 testes com 87% de cobertura,
Ruff, mypy, sintaxe shell, build de sdist/wheel e diff. A implementacao usa
X25519, HKDF-SHA256, ChaCha20-Poly1305 e Ed25519 do `cryptography` como extra
opcional; nenhuma chave foi persistida e nenhuma rede ou migracao foi ativada.

**Sessao 2 em andamento**:
`docs/planning/TASK-074-session-02-device-keystore.md` implementa identidade
local criptografada e registro revogavel de pares publicos. O handshake de
pareamento de uso unico e uma sessao posterior, evitando misturar persistencia
de chaves com protocolo de rede.

**Evidencia da sessao 2 (2026-11-30)**: sete testes de identidade e 25 testes
focados combinados passaram. O gate completo passou 431 testes com 87% de
cobertura, Ruff, mypy, sintaxe shell, build e diff. Arquivos privados usam
criacao atomica, modo `0600`, scrypt e AES-256-GCM; nenhum arquivo real ou
segredo foi criado durante os testes.

**Sessao 3 em andamento**:
`docs/planning/TASK-074-session-03-one-time-pairing.md` implementa convite
curto, aceite assinado, comparacao humana e ledger persistente de replay. O
coordenador transacional, a CLI/GUI e o E2E entre dois dispositivos continuam
pendentes; esta sessao ainda nao habilita relay ou sincronizacao automatica.

**Evidencia da sessao 3 (2026-11-30)**: 38 testes focados de sincronizacao,
chat, CLI e adaptador Discord passaram. O gate completo passou 437 testes com
87% de cobertura, Ruff, mypy em 58 arquivos-fonte, sintaxe shell, build de
sdist/wheel e diff. Convites expiram e sao assinados; aceites usam HMAC e
assinatura Ed25519; nenhum endpoint, identidade ou pareamento real foi criado.

**Sessao 4 em andamento**:
`docs/planning/TASK-074-session-04-local-sync-journal.md` define registros de
chat imutaveis e um journal separado de outbox/inbox. A sessao nao migra o
banco operacional, nao contata relay e nao habilita sincronizacao em segundo
plano.

**Evidencia da sessao 4 (2026-11-30)**: seis testes de record/journal e 44
testes combinados passaram. O gate completo passou 443 testes com 87% de
cobertura, Ruff, mypy em 60 arquivos-fonte, sintaxe shell, build de sdist/wheel
e diff. Dois journals locais isolados preservaram fila, importacao e
idempotencia apos reinicio; nenhuma rede ou base operacional foi alterada.

**Sessao 5 em andamento**:
`docs/planning/TASK-074-session-05-relay-contract.md` define o port do relay e
o nucleo de politicas para ciphertext autenticado, com quotas, retencao e
paginacao. Nenhum servidor ou recurso externo sera iniciado nesta sessao.

**Evidencia da sessao 5 (2026-11-30)**: seis testes do relay e 50 testes
combinados passaram. O gate completo passou 449 testes com 87% de cobertura,
Ruff, mypy em 61 arquivos-fonte, sintaxe shell, build de sdist/wheel e diff. O
relay de referencia nao recebeu o texto sentinela; nenhum servidor, credencial
ou recurso hospedado foi criado.

**Sessao 6 em andamento**:
`docs/planning/TASK-074-session-06-sync-engine.md` coordena journal e relay com
importacao duravel antes do ack e retry idempotente. O E2E desta sessao e local
e em memoria, nao hospedado nem entre computadores reais.

**Evidencia da sessao 6 (2026-11-30)**: quatro testes do engine e 54 testes
combinados passaram. O gate completo passou 453 testes com 87% de cobertura,
Ruff, mypy em 62 arquivos-fonte, sintaxe shell, build de sdist/wheel e diff. O
E2E usou dois journals temporarios e relay em memoria, nao rede ou maquinas
fisicas distintas.

**Sessao 7 em andamento**:
`docs/planning/TASK-074-session-07-chat-read-model-merge.md` adiciona migracao
aditiva para projetar registros remotos no chat local sem substituir mensagens
ou evidencias locais. Rollback destrutivo de schema e proibido.

**Evidencia da sessao 7 (2026-11-30)**: quatro testes de merge e 69 testes de
migracao/chat/sincronizacao passaram. O gate completo passou 457 testes com 87%
de cobertura, Ruff, mypy em 63 arquivos-fonte, sintaxe shell, build de
sdist/wheel e diff. Apenas bancos temporarios foram migrados; o runtime
instalado e o banco operacional permaneceram intactos.

**Sessao 8 concluida**:
`docs/planning/TASK-074-session-08-restart-safe-sync-service.md` registra backlog
de inbox ainda nao projetado e coordena push/pull/merge com recuperacao apos
reinicio. Nenhum timer ou servico sera habilitado nesta sessao.

**Evidencia da sessao 8 (2026-11-30)**: oito testes focados de journal/servico
e 53 testes combinados de sincronizacao/chat passaram. O gate completo passou
462 testes com 87% de cobertura, Ruff, mypy em 64 arquivos-fonte, sintaxe
shell, build de sdist/wheel e diff. A migracao do journal 1 para 2 preserva o
backlog; relay indisponivel e escrita incerta do marcador nao duplicam nem
perdem a projecao. Nenhum runtime, timer, endpoint ou banco operacional foi
alterado.

**Sessao 9 concluida**:
`docs/planning/TASK-074-session-09-pairing-coordinator.md` serializa a aprovacao
local de um artefato de pareamento ja verificado, persiste uma intencao minima
de recuperacao e consome o convite somente depois de a chave publica confiavel
estar duravel. CLI, GUI e transporte dos artefatos continuam desabilitados.

**Evidencia da sessao 9 (2026-11-30)**: 21 testes focados de coordenador,
pareamento e identidade passaram. O gate completo passou 470 testes com 87%
de cobertura, Ruff, mypy em 65 arquivos-fonte, sintaxe shell, build de
sdist/wheel e diff. Falhas injetadas antes e depois da evidencia de replay
foram recuperadas sem trocar chaves ou reativar identidade revogada. Nenhum
dispositivo real, endpoint ou runtime foi alterado.

**Sessao 10 concluida**:
`docs/planning/TASK-074-session-10-durable-relay-repository.md` implementa o
adaptador SQLite duravel do port do relay, com quota atomica, retencao,
reinicio e validacao fail-closed. HTTP, TLS e credenciais de dispositivo
continuam em uma camada posterior.

**Evidencia da sessao 10 (2026-11-30)**: seis testes do repositorio duravel e
20 testes combinados de relay/engine/servico passaram. O gate completo passou
476 testes com 87% de cobertura, Ruff, mypy em 66 arquivos-fonte, sintaxe
shell, build de sdist/wheel e diff. Duas instancias SQLite concorrentes
respeitaram quota um; reinicio, ack, retencao e deteccao de adulteracao foram
validados somente em bancos temporarios privados.

**Sessao 11 concluida**:
`docs/planning/TASK-074-session-11-relay-device-credentials.md` adiciona o
registro duravel de credenciais bearer aleatorias por dispositivo, sem
armazenar tokens em texto claro. O adaptador HTTP continua desabilitado.

**Evidencia da sessao 11 (2026-11-30)**: seis testes focados de credenciais e
18 testes combinados de credenciais/relay passaram. O gate completo passou 482
testes com 87% de cobertura, Ruff, mypy em 67 arquivos-fonte, sintaxe shell,
build de sdist/wheel e diff. Emissao concorrente preservou uma unica credencial
ativa; autenticacao, rotacao, revogacao, reinicio e adulteracao foram validados
somente em bancos temporarios privados. Nenhum token de producao, listener ou
recurso externo foi criado.

**Sessao 12 concluida**:
`docs/planning/TASK-074-session-12-authenticated-http-relay.md` adiciona uma
aplicacao WSGI pequena, autenticacao bearer, JSON limitado e rate limits
duraveis por dispositivo. Nenhum listener, certificado, endpoint hospedado ou
credencial real sera criado nesta sessao.

**Evidencia da sessao 12 (2026-11-30)**: seis testes focados de HTTP/rate limit
e 24 testes combinados do relay passaram. O gate completo passou 488 testes
com 87% de cobertura, Ruff, mypy em 69 arquivos-fonte, sintaxe shell, build de
sdist/wheel e diff. O E2E WSGI em processo usou apenas bancos e identidades
temporarios; nenhum socket, endpoint, credencial real ou requisicao externa foi
criado.

**Sessao 13 concluida**:
`docs/planning/TASK-074-session-13-https-relay-client.md` implementa o transport
HTTPS local com CA do sistema, redirects proibidos, respostas limitadas e
schemas estritos. O E2E sera em processo e nao acessara rede externa.

**Evidencia da sessao 13 (2026-11-30)**: seis testes focados do cliente e 20
testes combinados de HTTP/engine/servico passaram. O gate completo passou 494
testes com 87% de cobertura, Ruff, mypy em 70 arquivos-fonte, sintaxe shell,
build de sdist/wheel e diff. O E2E cliente-WSGI usou bridge em processo e bancos
temporarios privados; nenhuma consulta DNS ou requisicao de rede foi realizada.

**Sessao 14 concluida**:
`docs/planning/TASK-074-session-14-secure-relay-provisioning.md` adiciona um
perfil de relay local criptografado, provisionamento humano por CLI e uma
factory que monta os componentes existentes sem executar rede. Sincronizacao
automatica, endpoint real e credenciais de producao continuam desabilitados.

**Evidencia da sessao 14 (2026-12-10)**: 14 testes focados e 62 testes
combinados passaram. O gate completo passou 508 testes com 87% de cobertura,
Ruff, mypy em 73 arquivos-fonte, sintaxe shell, build de sdist/wheel e diff. O
CLI base foi importado em subprocesso com `cryptography` bloqueado; somente
caminhos temporarios e credenciais sinteticas foram usados, sem rede ou runtime
operacional.

**Sessao 15 concluida**:
`docs/planning/TASK-074-session-15-operational-pairing-cli.md` expoe identidade,
convite, aceite, comparacao humana, aprovacao mutua, recuperacao e revogacao
local por uma CLI offline. Criar artefatos nao concede confianca, e nenhum
transporte ou sincronizacao automatica sera habilitado nesta sessao.

**Evidencia da sessao 15 (2026-12-10)**: 30 testes focados passaram, incluindo
um fluxo CLI com duas identidades temporarias, codigo incorreto sem confianca,
aprovacao mutua, listagem sanitizada e revogacao local. O gate completo passou
514 testes com 87% de cobertura, Ruff, mypy em 74 arquivos-fonte, sintaxe
shell, build de sdist/wheel e diff. Nenhuma rede ou base operacional foi usada.

**Sessao 16 concluida em codigo; E2E real pendente**:
`docs/planning/TASK-074-session-16-bounded-discord-backfill.md` implementa uma
recuperacao opt-in de ate 1.000 mensagens recentes. O parser aceita somente o
canal, webhook, worker, agente e gramaticas exatas do monitor; respostas humanas
precisam ser permitidas, diretas e posteriores a uma pergunta marcada. A
execucao real exige `--authorize-once` e nunca despacha a resposta ao Codex.

**Evidencia da sessao 16 (2026-12-10)**: 44 testes focados e seis subtestes
passaram. O gate completo passou 521 testes com 87% de cobertura, Ruff, mypy em
75 arquivos-fonte, sintaxe shell, build de sdist/wheel e diff. A matriz isolada
passou os mesmos 521 testes em Python 3.10, 3.11 e 3.12 com as dependencias
declaradas. Somente fixtures, bancos temporarios e clientes simulados foram
usados; nenhuma leitura Discord ou escrita no banco operacional foi executada.
Depois do commit funcional `9b3e550`, o bundle canonico `0.15.2` foi construido
em arvore limpa e verificado contra o mesmo commit. O artefato permaneceu em
diretorio temporario local e nao foi publicado nem instalado.

**Evidencia E2E real da sessao 16 (2026-12-10)**: depois de autorizacao
explicita, o dry-run confirmou projeto, worker de origem, agente e sessao Codex
exata sem acessar Discord ou SQLite. A unica leitura autorizada examinou 18
mensagens recentes: uma satisfez todas as fronteiras e foi importada; 17 foram
ignoradas. A inspecao SQLite em modo somente leitura confirmou `quick_check`
integro, conversa vinculada ao worker e sessao exatos e uma nova mensagem de
agente com `transport=discord`, `state=received`, correlacao
`discord_backfill`, `discord_state=received` e IDs externos presentes. O texto
nao foi exibido e nenhuma resposta recuperada foi entregue ao Codex.

**Sessao 17 em andamento**:
`docs/planning/TASK-074-session-17-operational-sync-cli.md` expoe o enfileiramento
de uma mensagem exata e um ciclo limitado de push/pull/merge. As operacoes reais
exigirao autorizacao por invocacao e nao habilitarao servico em segundo plano.

**Evidencia da sessao 17 (2026-12-10)**: 23 testes focados de operacoes, CLI,
runtime, servico, pareamento e relay passaram; o subconjunto final de 15 testes
passou depois dos ultimos ajustes. O gate completo passou 529 testes com 87% de
cobertura, Ruff, mypy em 76 arquivos-fonte, sintaxe shell, build de sdist/wheel
e diff. O dry-run no runtime real confirmou, sem rede ou escrita, que identidade,
peers, perfil do relay e journal ainda nao foram provisionados neste computador.
O E2E fisico depende desses artefatos, de um segundo Linux e de um relay TLS.
Depois do commit funcional `da862a3`, o bundle canonico `0.15.2` foi construido
em arvore limpa e verificado contra o mesmo commit. O artefato permaneceu em
diretorio temporario local e nao foi publicado nem instalado.

**Sessao 18 concluida em codigo; E2E fisico pendente**:
`docs/planning/TASK-074-session-18-termux-relay-readiness.md` reconhece
Ubuntu-on-Termux como segundo dispositivo fisico Linux-capable apenas para os
gates de identidade, pareamento, transporte criptografado, reinicio, duplicata
e revogacao. A sessao adiciona preflight sanitizado, factory WSGI e
administracao limitada das credenciais; listener, TLS e o E2E fisico continuam
gates externos separados.

**Evidencia da sessao 18 (2026-12-10)**: 14 testes focados passaram. O gate
completo passou 543 testes com 87% de cobertura, Ruff, mypy em 79 arquivos de
fonte, sintaxe shell, build de sdist/wheel e diff. O preflight real confirmou
que o Python de desenvolvimento deste Linux Mint suporta sincronizacao; o
runtime instalado 0.15.2 ainda reporta `cryptography_missing` e precisa receber
o extra `sync` antes do E2E. Nenhuma identidade, peer, credencial de producao,
listener, endpoint ou requisicao de rede foi criada.

A matriz local passou os 543 testes no Python 3.10; o Python 3.11 do host nao
possuia o extra opcional `cryptography`, mas uma venv isolada com as
dependencias `dev` declaradas passou os mesmos 543 testes. O gate completo em
Python 3.12 tambem passou. Portanto, a falha inicial da matriz foi classificada
como dependencia ausente no interpretador do host, nao regressao do codigo.

### Task 073 - Distribuicao APT e PPA

**Prioridade**: Alta
**Status**: PPA de staging, upgrade APT e PPA estavel validados
**Plano**: `docs/planning/TASK-073-apt-ppa-distribution.md`
**Objetivo**: transformar o `.deb` standalone validado em pacote-fonte Debian
reproduzivel e pronto para um PPA de staging, permitindo instalacao e upgrades
normais pelo APT em Ubuntu e Linux Mint compativel.

- [x] Registrar fases, gates, rollback e limite de publicacao externa.
- [x] Adicionar metadata Debian, wrappers, documentacao e autopkgtest.
- [x] Construir pacote-fonte deterministico a partir de commit limpo.
- [x] Validar build binario independente, lintian e testes estaticos.
- [x] Executar matriz de pacote-fonte em Debian 12 e Ubuntu 22.04/24.04.
- [x] Documentar assinatura, upload, instalacao, upgrade e rollback no PPA.
- [x] Executar E2E em PPA de staging somente apos configuracao e autorizacao.
- [x] Confirmar publicacao e instalacao do PPA estavel apos a copia autorizada.
- [x] Automatizar smoke E2E manual do PPA em runners Ubuntu 22.04/24.04.
- [ ] Tratar PyPI, Debian oficial, COPR/RPM, AUR e Snap como canais posteriores
      independentes.

**Limite atual**: conta Launchpad, envio da chave publica, criacao de PPA,
assinatura e upload representam o operador perante um terceiro. A preparacao
local nao autoriza nenhuma dessas operacoes externas e nunca deve acessar a
chave privada ou sua senha.

**Evidencia local (2026-11-29)**: o quality gate passou 417 testes diretos e
com cobertura, 87% total, Ruff, mypy, sintaxe shell, sdist/wheel e diff. Depois
do teste adicional do filtro seguro de tar, a matriz Python 3.10, 3.11 e 3.12
passou 418 testes em cada versao. O builder limpo produziu `.orig.tar.gz`,
`.debian.tar.xz`, `.dsc`, build-info e source changes unsigned ligados ao
commit; checksums passaram. O pacote extraido reconstruiu pelo
`dpkg-buildpackage` e `lintian` ficou sem achados com o baseline suportado.
Containers Debian 12, Ubuntu 22.04 e Ubuntu 24.04 construiram da metadata
Debian, instalaram via APT, inicializaram schema 4 e removeram o pacote sem
residuos de programa. Nenhuma instalacao do host foi substituida.

**Evidencia hospedada (2026-11-29)**: o GitHub Actions run
[`46252138428`](https://github.com/JosueAmaral15/ai-presence-monitor/actions/runs/46252138428)
passou no commit `28dd3ef574ab2671bc2585302f5c7dc62b208286`, incluindo Python
3.10/3.11/3.12 e build e inspecao independentes do pacote Debian. O job Windows
experimental permaneceu desabilitado conforme a politica Linux-only atual.

**Pendente externo**: criar ou confirmar conta, chave publica e PPAs no
Launchpad; preparar revisoes especificas `jammy` e `noble`; assinar e enviar
cada source changes; esperar builds publicados; provar instalacao e upgrade
por APT em VMs Ubuntu/Linux Mint. Esses itens nao impedem integrar a preparacao
local em `develop`, mas impedem declarar um PPA existente, estavel ou pronto.

**Auditoria Launchpad (2026-11-29)**: a API publica confirmou a conta
[`~josueamaral15`](https://launchpad.net/~josueamaral15), sem chaves OpenPGP e
sem PPAs associados. A estacao local tambem nao possui chave publica ou privada
e ainda nao tem `devscripts` nem `dput`. O proximo checkpoint exige que o
operador instale essas ferramentas com `sudo` interativo, crie uma chave
protegida por senha, envie somente a chave publica ao Launchpad e crie os PPAs
`ai-presence-monitor-staging` e `ai-presence-monitor`. A chave privada e a senha
nunca devem ser compartilhadas com o agente.

**Publicacao de staging (2026-11-29)**: o operador concluiu o onboarding; a
chave publica e os PPAs de staging e estavel foram verificados. Os candidatos
Jammy `0.15.2-2~jammy1` e Noble `0.15.2-2~noble1` passaram checksums,
manifesto, `lintian` e verificacao GPG direta. O Jammy foi aceito e o build
Launchpad [`34033724`](https://launchpad.net/~josueamaral15/+archive/ubuntu/ai-presence-monitor-staging/+build/34033724)
terminou com sucesso e esta `Published`. O primeiro envio Noble foi rejeitado
porque o `.dsc` referenciava um `.orig.tar.gz` diferente daquele ja aceito para
o mesmo upstream `0.15.2`; timestamps distintos tornaram os tarballs
byte-a-byte diferentes, apesar das arvores de origem serem iguais. O Noble foi
reconstruido em modo diff-only contra o tarball canonico do Jammy (SHA-256
`1cc85a82689201d86e76febd85506fe8dd8b7fadc95823104be1de0a094d8446`),
assinado, verificado e aceito como source publication
[`18993003`](https://launchpad.net/~josueamaral15/+archive/ubuntu/ai-presence-monitor-staging/+sourcepub/18993003).
O build Noble
[`34034051`](https://launchpad.net/~josueamaral15/+archive/ubuntu/ai-presence-monitor-staging/+build/34034051)
terminou com sucesso e foi publicado. Instalacao, diagnostico e remocao reais
do PPA de staging passaram em containers Ubuntu 22.04 e 24.04 sem criar
configuracao, banco ou hooks implicitamente. As revisoes de validacao
`0.15.2-3~jammy1` e `0.15.2-3~noble1` foram construidas e publicadas pelos
builds [`34034211`](https://launchpad.net/~josueamaral15/+archive/ubuntu/ai-presence-monitor-staging/+build/34034211)
e [`34034212`](https://launchpad.net/~josueamaral15/+archive/ubuntu/ai-presence-monitor-staging/+build/34034212).
O upgrade APT real de `-2` para `-3` passou nas duas series e preservou os
hashes dos arquivos de configuracao e banco do usuario. O Launchpad aceitou a
copia dos binarios testados ao PPA estavel como source publications
[`18993234`](https://launchpad.net/~josueamaral15/+archive/ubuntu/ai-presence-monitor/+sourcepub/18993234)
e [`18993235`](https://launchpad.net/~josueamaral15/+archive/ubuntu/ai-presence-monitor/+sourcepub/18993235),
ainda `Pending` durante a observacao. Em 2026-11-30, ambas continuavam
`Pending`, apesar de os binarios copiados estarem construidos com sucesso; o
tempo excedeu a janela usual documentada pelo Launchpad. A rota desta estacao
para `launchpad.net`, `api.launchpad.net` e `ppa.launchpadcontent.net` tambem
passou a expirar, enquanto o status geral da Canonical permanecia operacional.
A instalacao pelo PPA estavel e a promocao desta evidencia para `main`
dependiam da publicacao externa. Um smoke E2E no GitHub Actions foi adicionado
para distinguir indisponibilidade da rota local de publicacao real.

**Publicacao estavel validada (2026-11-30)**: os indices APT do PPA estavel
passaram a expor as revisoes exatas `0.15.2-3~jammy1` e
`0.15.2-3~noble1`. O workflow hospedado `PPA smoke`
[`46407075583`](https://github.com/JosueAmaral15/ai-presence-monitor/actions/runs/46407075583)
instalou ambas em runners Ubuntu 22.04/24.04 limpos, confirmou versao da CLI,
diagnostico read-only sem criar `.env`, banco ou hooks e removeu o pacote. As
instrucoes estaveis foram liberadas como PPA mantido pelo projeto, sem alegar
inclusao nos arquivos oficiais Ubuntu ou Debian.

### Task 072 - Gatilhos de inatividade para Prompt Rules

**Prioridade**: Alta
**Status**: concluida na versao 0.15.2
**Plano**: `docs/planning/TASK-072-inactivity-prompt-triggers.md`
**Objetivo**: permitir prompts baseados no ultimo relogio real de atividade e
nos pontos canonicos amarelo e laranja, preservando o gatilho vermelho e as
regras existentes.

- [x] Adicionar gatilhos por ultima atividade, amarelo e laranja.
- [x] Permitir atraso zero para despacho imediato apos o evento escolhido.
- [x] Generalizar o scheduler sem alterar repeticao, confirmacao ou usage gate.
- [x] Expor os gatilhos na bandeja com estados compreensiveis.
- [x] Preservar leitura e persistencia das regras existentes.
- [x] Cobrir Protocolos 1 e 2, rearmamento por nova atividade e despacho.
- [x] Atualizar documentacao, changelog e versao; artefatos ainda pendentes.
- [x] Executar matrizes, CI hospedado e gates dos pacotes candidatos.
- [x] Executar upgrade transacional unico autorizado e validar o runtime.
- [x] Promover para `develop` e `main` somente apos validacao operacional.

**Evidencia local (2026-11-27)**: o quality gate passou 411 testes duas vezes,
cobertura total de 87%, Ruff, mypy, sintaxe shell, build de sdist/wheel e
`git diff --check`. A construcao Qt offscreen verificou os cinco valores exatos
do seletor e o atraso minimo zero para regras baseadas em evento. Matrizes,
pacotes, CI hospedado e validacao do runtime instalado ainda sao gates
pendentes, portanto esta evidencia nao promove a versao por si so.

**Evidencia de pacote e CI (2026-11-27)**: a matriz repetiu os 411 testes em
Python 3.10, 3.11 e 3.12. O CI hospedado `Quality` concluiu com sucesso para o
commit candidato `30fa774`. O release gate verificou o bundle e seus checksums;
o `.deb` `0.15.2-1` passou `lintian` e instalacao, schema 4, integridade e
remocao em Debian 12, Ubuntu 22.04 e Ubuntu 24.04. O bundle final sera
reconstruido a partir do commit documental exato antes do upgrade.

**Evidencia operacional (2026-11-27)**: a unica transacao autorizada
`0.15.0 -> 0.15.2` terminou com manifesto `completed`. O runtime reportou
`0.15.2`; schema 4 e integridade passaram; `doctor --strict` terminou `ok`; o
smoke Qt construiu as preferencias. Monitor, observer de respostas, observer de
Prompt Rules e bandeja permaneceram ativos com zero reinicios apos observacao.
O observer de Prompt Rules, que estava `failed` antes do upgrade, foi iniciado
uma vez no novo runtime e permaneceu ativo.

**Promocao final (2026-11-29)**: `develop` e `main` apontaram para o commit
validado `bec5915`; o CI hospedado de `main` passou em Python 3.10, 3.11 e
3.12; e a tag `v0.15.2` foi publicada nesse commit. O arquivo Linux canonico
foi extraido e verificado com checksums internos e SHA-256 externo
`dbb651fdd8dcb769bcda2d1445b75e3a28ad4c92dac7ce44831dbf9651dccf64`.
O upload para uma GitHub Release permanece uma operacao externa separada e nao
foi executado nesta tarefa.

### Task 071 - Release 0.15.1, pacote Debian e onboarding

**Prioridade**: Critica
**Status**: candidato 0.15.1 validado e supersedido pela Task 072
**Plano**: `docs/planning/TASK-071-release-0151-onboarding.md`
**Objetivo**: corrigir a falha do observer continuo, produzir uma release Linux
verificavel com `.deb` atualizado e tornar instalacao e primeiro uso claros
para pessoas sem experiencia previa com o projeto.

- [x] Tratar falha temporaria do Codex App Server sem encerrar o observer.
- [x] Cobrir a recuperacao fail-closed e sem despacho por testes.
- [x] Criar guias bilíngues de primeiros passos e solucao de problemas.
- [x] Atualizar referencias de versao, instalacao Linux e pacote Debian.
- [x] Incluir onboarding no bundle e no `.deb` sem incluir estado privado.
- [x] Executar quality gate, matriz Python, lintian e matriz Debian/Ubuntu.
- [ ] Construir e verificar bundle, arquivo canonico e sidecars limpos.
- [ ] Validar upgrade operacional `0.15.0 -> 0.15.1` e servicos.
- [ ] Obter CI hospedado verde no commit candidato.
- [ ] Promover `develop` para `main`, criar tag e preparar assets de upload.

O candidato `0.15.1` nao foi instalado, promovido para `main` nem publicado. A
Task 072 incorpora suas correcoes e onboarding na versao `0.15.2`; os gates
operacionais e de publicacao passam a pertencer ao novo candidato.

**Evidencia candidata (2026-11-27)**: o quality gate passou 406 testes duas
vezes, cobertura total de 87%, Ruff, mypy, sintaxe shell, build e diff limpo.
A matriz local repetiu os 406 testes em Python 3.10, 3.11 e 3.12. O bundle
limpo ligado ao commit `80f26eb` passou o verificador offline e todos os
checksums internos. O `.deb` `0.15.1-1` passou o verificador, `lintian` e
instalacao, schema 4, diagnostico e remocao em Debian 12, Ubuntu 22.04 e Ubuntu
24.04. Esse bundle ainda e candidato: o arquivo canonico final deve ser
reconstruido depois do ultimo commit documental e o runtime instalado continua
em `0.15.0` ate uma transacao explicitamente autorizada.

### Task 070 - Recuperacao operacional e upgrade para 0.15.0

**Prioridade**: Critica
**Status**: concluida; runtime, schema, servicos e bandeja validados
**Plano**: `docs/planning/TASK-070-runtime-upgrade-0150.md`
**Objetivo**: recuperar a compatibilidade depois da migracao antecipada do
banco para schema 4 e instalar uma unica vez o runtime `0.15.0` autorizado.

- [x] Conter os servicos `0.14.0` incompativeis sem rebaixar o banco.
- [x] Verificar wheel candidato, rollback `0.14.0`, integridade e espaco.
- [x] Executar uma unica transacao autorizada `0.14.0 -> 0.15.0`.
- [x] Confirmar manifesto `completed`, runtime `0.15.0` e schema 4 integro.
- [x] Reiniciar monitor, observers e uma unica instancia da bandeja.
- [x] Observar zero reinicios e executar `doctor --strict` com estado `ok`.
- [x] Documentar a causa e o isolamento correto para testes futuros.

**Evidencia (2026-11-15)**: a transacao terminou em `completed` e criou o
manifesto privado
`~/.local/state/ai-presence-monitor/backups/upgrade-0.14.0-to-0.15.0-20261115-195149-c70e2e4c/manifest.json`.
O runtime instalado reportou `0.15.0`; schema 4 e integridade SQLite passaram.
Monitor, observer Discord, observer de Prompt Rules e bandeja permaneceram
`active/running`, com zero reinicios e uma unica instancia da bandeja. Um
primeiro probe de `codex queue` excedeu cinco segundos; a verificacao direta
respondeu em 1,32 s e o `doctor --strict` seguinte terminou integralmente `ok`.
Uma leitura posterior de `schema-status` encontrou contencao SQLite transitoria
e retornou `unreadable` uma vez. A repeticao apos tres segundos e uma conexao
direta somente leitura confirmaram schema 4 e `integrity=ok`; os servicos nao
reiniciaram. Isso nao foi classificado como corrupcao de dados.

### Task 069 - Auditoria persistente de despachos automaticos

**Prioridade**: Alta
**Status**: concluida; runtime 0.15.0 instalado na Task 070
**Plano**: `docs/planning/TASK-069-persistent-dispatch-audit.md`
**Objetivo**: registrar proveniencia sanitizada e confirmacao posterior de cada
tentativa de Prompt Rule ou Availability Recovery sem armazenar texto, token ou
identificador bruto da sessao.

- [x] Criar schema 4 com tabela e indices de auditoria.
- [x] Gravar a tentativa antes do transporte e seu resultado depois dele.
- [x] Confirmar posteriormente por hook da sessao exata.
- [x] Diferenciar `prompt_rule` de `availability_recovery`.
- [x] Expor consulta CLI sanitizada e limitada por perfil.
- [x] Cobrir migracao, falha, confirmacao e ausencia de dados sensiveis.
- [x] Atualizar arquitetura, seguranca e operacao.
- [x] Executar gates completos e preparar candidato de upgrade.

**Evidencia (2026-11-15)**: 403 testes passaram e a cobertura ficou em 87%;
Ruff, mypy, sintaxe shell, build e `git diff --check` passaram. O wheel foi
instalado em ambiente isolado, reportou `0.15.0`, criou schema 4 integro e
retornou uma consulta `dispatch-audit` vazia e sanitizada. O dry-run
transacional retornou `would_upgrade` de `0.14.0` para `0.15.0`.

**Correcao operacional**: o smoke test usou por engano `DB_PATH`, nome que o
produto nao reconhece, em vez de `PRESENCE_DB_PATH` ou um `--env-file`
temporario. O carregamento do `.env` do projeto migrou antecipadamente o banco
operacional para schema 4. Os servicos `0.14.0` foram parados assim que a
incompatibilidade foi detectada; nao houve downgrade manual. A Task 070
registra o upgrade autorizado e a restauracao integral do runtime.

### Task 068 - Proveniencia do despacho automatico observado

**Prioridade**: Alta
**Status**: concluida; melhoria de auditoria entregue na Task 069
**Plano**: `docs/planning/TASK-068-automatic-dispatch-provenance.md`
**Objetivo**: correlacionar o prompt recebido durante a ausencia do operador
com a regra, o perfil, a fila Codex e os hooks posteriores, sem confundir
Prompt Rules condicionadas a uso com Availability Recovery.

- [x] Correlacionar journal, controle persistido, historico Codex e eventos.
- [x] Confirmar que o prompt das 11:28 foi automatico e processado.
- [x] Identificar a regra, o perfil e a segunda condicao de disponibilidade.
- [x] Separar o despacho das 11:23, pertencente ao projeto `clarify`.
- [x] Confirmar que nenhuma Availability Recovery rule estava configurada.
- [x] Persistir auditoria por despacho com perfil, regra, origem e resultado.

**Conclusao (2026-11-15)**: o observer iniciou o despacho para
`ai-presence-monitor` as 11:28:44/45. A sessao exata iniciou a tarefa as
11:28:51, recebeu `continue with what you were doing.` as 11:28:54, respondeu
as 11:29:00 e concluiu as 11:51:39. Hooks canonicos confirmam
`UserPromptSubmit` e atividade de ferramentas. A origem foi uma Prompt Rule de
inatividade vermelha, repetitiva, com atraso de 271 minutos e
`require_usage_available=true`; nao foi Availability Recovery. O perfil tinha
zero regras de Availability Recovery, e o observer registrava
`quota_targets=0` e `quota_recovery=none`.

### Task 067 - Upgrade transacional do runtime 0.14.0

**Prioridade**: Critica
**Status**: concluida; runtime, servicos e bandeja validados
**Plano**: `docs/planning/TASK-067-runtime-upgrade-0140.md`
**Objetivo**: instalar uma unica vez o candidato validado `0.14.0`, preservar
rollback para `0.13.1` e confirmar o funcionamento do host grafico real.

- [x] Confirmar wheel, hash, rollback, espaco e saude pre-upgrade.
- [x] Executar uma unica transacao autorizada `0.13.1 -> 0.14.0`.
- [x] Validar versao instalada, schema 3, integridade e doctor estrito.
- [x] Reiniciar e validar os tres servicos gerenciados.
- [x] Reiniciar a bandeja e confirmar uma unica instancia ativa.
- [x] Construir as preferencias da bandeja com o runtime instalado.

**Evidencia (2026-11-15)**: a transacao terminou em `completed` e preservou o
manifesto privado em
`~/.local/state/ai-presence-monitor/backups/upgrade-0.13.1-to-0.14.0-20261115-124035-1f3cf04b/manifest.json`.
O runtime reportou `0.14.0`; schema 3, integridade SQLite e `doctor --strict`
passaram. Monitor, observer Discord e observer de automacao ficaram
`active/running`, com zero reinicios desde o upgrade. A bandeja foi recarregada
em uma unidade transitoria, permaneceu `active/running` e possui exatamente um
processo. O check offscreen construiu **Controls**, **Prompt rules** e
**Availability recovery**.

### Task 066 - Recuperacao generica de disponibilidade e sessao tardia

**Prioridade**: Critica
**Status**: implementada e instalada; E2E natural pendente
**Plano**: `docs/planning/TASK-066-generic-availability-recovery.md`
**Objetivo**: substituir as opcoes expostas de cinco horas e semanal por uma
politica unica de retomada quando o provedor voltar a aceitar trabalho, com
arquitetura extensivel e validacao da sessao antes de envios tardios.

- [x] Definir responsabilidades com Strategy, Abstract Factory, Observer e
  principios GRASP.
- [x] Criar contrato polimorfico de disponibilidade e sessao por provedor.
- [x] Implementar a familia Codex sem expor janelas na interface.
- [x] Migrar configuracoes legadas sem despacho prematuro ou duplicado.
- [x] Unificar checkbox, sessao e texto na bandeja.
- [x] Validar sessao exata antes de Availability Recovery e Prompt Rules.
- [x] Cobrir atraso de 271 minutos e sessao ausente/invalida.
- [x] Documentar Gemini e Claude como adapters futuros, desabilitados ate
  existir observacao e transporte confiaveis.
- [x] Executar gate local completo e construir wheel/sdist.
- [x] Instalar o wheel `0.14.0` isoladamente e validar a bandeja.
- [x] Executar dry-run transacional `0.13.1 -> 0.14.0` com rollback valido.
- [x] Atualizar transacionalmente o runtime candidato `0.14.0`.
- [ ] Executar E2E real autorizado separadamente.

**Relacao com Prompt Rules**: Availability Recovery e uma alternativa
independente orientada a transicao de capacidade. Ela nao substitui timers,
gatilhos vermelhos, repeticao nem demais condicoes das Prompt Rules.

**Evidencia local (2026-11-15)**: 398 testes passaram com 87% de cobertura.
Ruff, mypy em 53 arquivos, sintaxe shell, wheel/sdist, verificacao offscreen da
bandeja e `git diff --check` passaram. Um teste deterministico manteve uma
Prompt Rule de 271 minutos em `waiting_for_session` sem input e a despachou
somente depois que a mesma sessao voltou a ser validada. Uma leitura real
read-only da sessao atual retornou o identificador exato, com estado filho
`notLoaded`; isso prova resolucao de metadados agora, nao estabilidade por 271
minutos nem processamento futuro. O wheel `0.14.0` reportou a versao correta,
carregou a factory Codex e construiu a nova aba em instalacao isolada. O
upgrade instalado em `--dry-run` retornou `would_upgrade` de `0.13.1` para
`0.14.0` com o rollback preservado de `0.13.1`.

**Runtime real (2026-11-15)**: a Task 067 concluiu o upgrade para `0.14.0` e
validou schema, banco, servicos e bandeja. O relato do operador confirma uma
volta natural de 1% para 100% de quota entre prompts humanos. Como a politica
`0.14.0` ainda nao estava instalada e armada durante essa transicao, o relato
comprova disponibilidade natural do provedor, mas nao um despacho automatico.

### Task 065 - E2E natural de Availability Recovery

**Prioridade**: Critica
**Status**: runtime 0.14.0 instalado; aguardando opt-in humano e proxima
transicao natural de capacidade
**Plano**: `docs/planning/TASK-065-natural-token-recovery-e2e.md`
**Objetivo**: comprovar que uma cota Codex realmente esgotada e posteriormente
disponivel dispara uma unica mensagem para a sessao exata, sem consumo
artificial de tokens e sem confundir disponibilidade inicial com recuperacao.

- [x] Validar runtime, banco, controles e servicos instalados.
- [x] Iniciar o worker exato do projeto em Protocolo 2.
- [x] Registrar leitura sanitizada `usage_available` sem expor percentuais,
  conta, prompt ou identificador da sessao.
- [x] Confirmar que o perfil corrente ainda possui zero regras de recuperacao
  configuradas ou habilitadas no runtime instalado.
- [x] Atualizar o runtime para a politica agregada da Task 066.
- [ ] Operador habilitar na bandeja uma regra para a sessao Codex exata.
- [ ] Observar naturalmente o provedor ficar indisponivel.
- [ ] Observar o mesmo provedor voltar a ficar disponivel.
- [ ] Receber marcador exclusivo na sessao exata e confirmar hooks posteriores.

**Limite atual (2026-11-15)**: o runtime candidato foi instalado e a conta esta
disponivel. A transicao natural relatada de 1% para 100% ocorreu antes do
upgrade e nao pode ser atribuida ao observer. O AI-worker nao pode habilitar,
rearmar ou redirecionar a regra; o E2E depende do opt-in humano e de uma futura
transicao natural indisponivel -> disponivel.

**Distincao confirmada pela Task 068**: o prompt automatico recebido as 11:28
nao satisfaz este E2E. Ele veio de uma Prompt Rule com disponibilidade como
segunda condicao. Naquele ciclo, o observer registrou `quota_targets=0`; a aba
Availability Recovery nao possuia regra configurada ou habilitada.

### Task 064 - Recuperacao de armazenamento e estabilidade dos servicos

**Prioridade**: Critica
**Status**: concluida; host operacional, capacidade ainda deve ser monitorada
**Plano**: `docs/planning/TASK-064-host-storage-stability.md`
**Objetivo**: remover a condicao `database or disk is full` sem apagar dados,
projetos, ambientes ativos ou artefatos de rollback, e comprovar que os
servicos deixaram o ciclo de reinicio.

- [x] Mapear caches grandes e processos com arquivos abertos.
- [x] Preservar runtime primario Codex e virtualenvs Poetry.
- [x] Remover somente caches e staging regeneraveis autorizados.
- [x] Validar schema, integridade SQLite e `doctor --strict`.
- [x] Observar seis amostras em cinco minutos sem novos reinicios.
- [x] Confirmar `codex queue` depois de um aviso transitorio do probe.

**Evidencia (2026-11-15)**: o volume raiz passou de 629 MB livres e 100% de
uso para 7,1 GB livres e 97%. Foram removidos 1,9 GB de artefatos Poetry, 1,3
GB de navegadores Playwright inativos e aproximadamente 3,4 GB de diretorios
temporarios `codex-runtime-install-*`. Projetos, bancos, configuracao,
virtualenvs, `codex-primary-runtime` e manifestos de rollback foram preservados.
Schema 3 e integridade permaneceram saudaveis. Monitor, observer Discord e
observer de Prompt Rules ficaram `active/running`; os contadores historicos
permaneceram em `49/19/0` durante seis amostras ao longo de cinco minutos.

### Task 063 - Confiabilidade das Prompt Rules e observer de tokens explicito

**Prioridade**: Critica
**Status**: implementada; runtime, Prompt Rule E2E e estabilidade do host
validados, recuperacao real de tokens pendente
**Plano**: `docs/planning/TASK-063-prompt-observer-reliability.md`
**Objetivo**: impedir regras vermelhas habilitadas de permanecerem sem prazo
quando a bandeja fecha ou o worker termina, e tornar a retomada por tokens uma
funcionalidade observer explicita e independente.

- [x] Reproduzir o estado persistido `waiting_for_event` sem `next_due_at`.
- [x] Identificar ownership dividido entre bandeja e observer.
- [x] Tornar o observer proprietario de todas as Prompt Rules modernas.
- [x] Separar polling local de timers do polling de disponibilidade de tokens.
- [x] Continuar a contagem vermelha autorizada a partir da ultima atividade
  real mesmo depois de `finish`.
- [x] Expor **Token recovery** explicitamente na GUI e no status sanitizado.
- [x] Cobrir atraso de 271 minutos, worker idle, tray fechada e no-retry.
- [x] Validar runtime candidato sem realizar envio real nao autorizado.
- [x] Atualizar transacionalmente o runtime instalado para `0.13.1`.
- [x] Validar um despacho one-shot isolado na sessao Codex exata.
- [x] Observar hooks posteriores da mesma sessao sem fabricar atividade.
- [x] Liberar espaco operacional no volume raiz e observar os servicos sem
  novos reinicios por falta de disco.
- [ ] Validar **Token recovery** quando uma cota naturalmente esgotada voltar a
  ficar disponivel.

**Causa raiz**: a bandeja era proprietaria das regras comuns, enquanto o
servico em segundo plano processava apenas regras condicionadas a tokens. Com a
bandeja fechada, regras comuns paravam. Alem disso, uma regra vermelha armada
deixava de calcular o evento quando o worker passava para `idle`, e o intervalo
de cinco minutos do polling de tokens tambem atrasava timers locais.

**Evidencia local (2026-11-12)**: o observer em segundo plano tornou-se o unico
agendador de Prompt Rules modernas; timers locais usam cadencia independente e
nao leem a conta Codex. Um teste deterministico cobre `finish`, 15 minutos de
inatividade vermelha, mais 271 minutos de atraso e um unico disparo. O gate
completo passou com 389 testes, 86% de cobertura, Ruff, mypy em 52 arquivos,
sintaxe shell, wheel/sdist e `git diff --check`. O wheel `0.13.1` foi instalado
em ambiente isolado, reportou a versao correta e passou em `tray --check`; o
upgrade transacional instalado reportou `would_upgrade` em `--dry-run`. Nenhum
prompt real foi enviado e nenhum servico instalado foi reiniciado.

**Evidencia real (2026-11-13)**: o upgrade transacional `0.13.0 -> 0.13.1`
terminou em `completed` e preservou o manifesto de rollback. Schema 3,
integridade, `doctor --strict`, monitor, observer Discord e observer de Prompt
Rules passaram; no pos-upgrade imediato, os tres servicos ficaram
`active/running` com `NRestarts=0`.
Uma regra `after_delay` one-shot em armazenamento temporario foi processada
pelo observer instalado, registrou uma ocorrencia `dispatch_started`,
desabilitou-se e enviou o marcador exclusivo
`AI-PRESENCE-PROMPT-RULE-E2E:8268cb7d-cc85-4545-9439-c2ad545988b4` para a
sessao atual. O marcador retornou como a entrada seguinte. O banco canonico
registrou `prompt_submitted` e hooks posteriores `tool_started` e
`tool_completed` para o mesmo worker e sessao. O armazenamento temporario foi
removido e nenhuma Prompt Rule pessoal foi alterada. O E2E de **Token
recovery** permanece separado porque exige observar uma cota naturalmente
esgotada voltar a ficar disponivel.

**Risco operacional observado**: minutos depois do pos-upgrade, o volume raiz
chegou a 100% e SQLite retornou `database or disk is full`. Monitor e observer
Discord reiniciaram duas vezes; o Prompt Rule observer nao reiniciou. Depois da
remocao do ambiente temporario criado por este E2E, os tres voltaram a
`active/running` e `doctor --strict` confirmou schema e integridade, mas o
volume continua criticamente cheio. Uma observacao adicional de 65 segundos
nao registrou novos reinicios e o doctor continuou saudavel, mas isso nao e
uma margem operacional suficiente. O risco bloqueia promocao para `main` ate o
operador liberar espaco e uma janela mais longa confirmar estabilidade.

**Recuperacao (2026-11-15)**: a Task 064 liberou aproximadamente 6,5 GB sem
remover dados persistentes. Seis amostras em cinco minutos mantiveram os tres
servicos ativos e os contadores de reinicio inalterados; schema, integridade e
fila Codex passaram. O bloqueio de armazenamento foi removido, embora o volume
em 97% ainda exija acompanhamento.

### Task 062 - Backlog sem pre-requisitos e skill pack Agensi

**Prioridade**: Media
**Status**: concluida localmente; nenhuma publicacao externa executada
**Plano**: `docs/planning/TASK-062-low-prerequisite-backlog.md`
**Objetivo**: concluir trabalho independente de sessoes novas, esgotamento real
de cotas, segundo computador ou credenciais de marketplace, corrigindo a
evidencia atual e preparando um pacote de skills estritamente textual.

- [x] Separar os limites externos que nao podem ser simulados.
- [x] Atualizar a evidencia de integridade do banco Codex sem muta-lo.
- [x] Separar lifecycle, human loop e continuacao protegida em skills focadas.
- [x] Validar estrutura, seguranca, conteudo e diff do pacote.

**Evidencia local (2026-11-11)**: os tres `SKILL.md` passaram no
`quick_validate.py`; um ZIP temporario com README, tres skills e uma referencia
compartilhada passou no teste de integridade. Todos os cinco arquivos do pacote
sao texto puro e a varredura nao encontrou caminho pessoal, credencial,
webhook, comando perigoso ou frase de prompt injection. A ficha comercial foi
mantida fora do pacote para preservar o frontmatter portavel.

### Task 061 - Confirmacao posterior por lifecycle hook do Codex

**Prioridade**: Alta
**Status**: concluida com evidencia real na sessao corrente
**Plano**: `docs/planning/TASK-061-codex-hook-confirmation.md`
**Objetivo**: garantir que uma entrega nativa confirmada visualmente tambem
produza a evidencia posterior de atividade exigida pelo monitor, sem fabricar
`touch` ou executar manualmente um hook real.

- [x] Confirmar que a configuracao instalada usa eventos e matchers suportados.
- [x] Validar o comando do hook em dry-run, sem gravar atividade.
- [x] Recarregar ou iniciar uma sessao Codex que tenha revisado e confiado nos
  hooks atuais.
- [x] Observar `UserPromptSubmit` e pelo menos um evento posterior da mesma
  sessao no banco canonico.
- [x] Reavaliar o gate de promocao somente depois dessa evidencia.

**Evidencia (2026-11-05 e 2026-11-11)**: o marcador exclusivo da Prompt Rule
chegou a sessao correta e iniciou um novo turno, mas nenhum lifecycle hook
posterior foi persistido. `~/.codex/hooks.json` contem os cinco eventos
esperados; o matcher `*` e suportado pela documentacao oficial atual; o executavel instalado
processou um payload equivalente com `--dry-run --verbose`. A ausencia esta,
portanto, no carregamento, confianca ou execucao de hooks pela sessao Codex, e
nao no transporte da Prompt Rule. Em 2026-11-05, `codex doctor` e um
`PRAGMA quick_check` somente leitura reportaram corrupcao estrutural em
`~/.codex/logs_2.sqlite`. Em 2026-11-11, o mesmo `quick_check` somente leitura
retornou `ok` enquanto processos Codex mantinham o banco e WAL/SHM abertos.
Logo, a falha historica nao deve ser descrita como corrupcao atual nem motivar
reparo destrutivo; pouco espaco em disco continua sendo um risco correlato.

**Resolucao (2026-11-13)**: depois do upgrade para `0.13.1`, um novo marcador
exclusivo enviado pela Prompt Rule retornou como a proxima entrada da sessao.
O banco canonico registrou `prompt_submitted` e, em seguida, varios eventos
reais `tool_started` e `tool_completed` do mesmo worker e sessao. Nenhum hook
foi executado manualmente, nenhum `touch` foi usado e nao houve reenvio do
marcador. Isso satisfaz o gate de lifecycle da tarefa sem atribuir a um hook
isolado a autoria da mensagem.

### Task 060 - Prompt Rule presa aguardando inatividade vermelha

**Prioridade**: Critica
**Status**: corrigida; runtime e entrega exata validados, confirmacao por hook
acompanhada na Task 061
**Plano**: `docs/planning/TASK-060-red-prompt-rule-stall.md`
**Objetivo**: impedir que uma regra habilitada com gatilho vermelho permaneça
indefinidamente em `Waiting for canonical red inactivity, then the configured
delay.` depois que a inatividade vermelha canônica já ocorreu.

- [x] Reproduzir com estado persistido e relógio do protocolo correspondente.
- [x] Distinguir falha de identidade, worker inativo, evento vermelho ausente e
  scheduler sem proprietário contínuo.
- [x] Fazer o observer contínuo avançar regras vermelhas sem depender da GUI.
- [x] Preservar gate de tokens, atraso posterior ao vermelho e no-retry incerto.
- [x] Validar tray fechada, Protocolo 1/2 e isolamento entre perfis.
- [x] Concluir o E2E real isolado com transporte exato e evidencia posterior
  por hook acompanhada na Task 061.

**Causa raiz**: a bandeja excluía deliberadamente regras condicionadas ao uso,
enquanto o observer contínuo só selecionava essas regras depois que
`next_due_at` já estivesse preenchido. Assim, nenhum dos dois executores
processava a transição inicial do vermelho canônico para o atraso configurado.

**Evidência local (2026-11-04)**: o observer agora avança somente as regras
condicionadas ao uso, sem consultar a conta antes do vencimento. Testes
determinísticos cobrem Protocolos 1 e 2, bandeja fechada, ausência de leitura
prematura da conta, disparo único no vencimento e preservação da propriedade da
bandeja sobre regras sem gate de uso. O gate completo passou com 386 testes,
86% de cobertura, Ruff, mypy em 52 arquivos, sintaxe shell, wheel/sdist e
`git diff --check`.

**Evidência real (2026-11-05)**: o upgrade transacional instalou `0.13.0`,
preservou rollback e manteve schema 3, hooks, monitor, reply observer e prompt
rule observer saudaveis segundo `doctor`. Uma regra temporaria isolada no
Protocolo 2 permaneceu em `waiting_for_event`, avancou para `waiting` somente
depois de 15 minutos reais de inatividade vermelha, respeitou mais um minuto de
atraso e registrou uma unica ocorrencia `dispatch_started`. O marcador
exclusivo retornou como a proxima mensagem da sessao Codex exata. Nao houve
reenvio. A evidencia posterior por lifecycle hook nao apareceu e foi separada
na Task 061, sem reclassificar `dispatch_started` como confirmacao do hook.

**Fechamento de hook (2026-11-13)**: um novo E2E no runtime `0.13.1` entregou
um marcador exclusivo a sessao exata e persistiu `prompt_submitted`,
`tool_started` e `tool_completed` posteriores no banco canonico. A Task 061
registra a evidencia e fecha a limitacao observada no teste anterior.

### Task 059 - Alarme reproduzivel e licenciamento publico

**Prioridade**: Alta
**Status**: implementada; gates locais e CI remoto aprovados
**Plano**: `docs/planning/TASK-059-documented-alarm-asset.md`
**Objetivo**: substituir o MP3 sem procedencia por um WAV original e
reproduzivel, documentar sua origem e alinhar os metadados Apache-2.0 antes da
distribuicao publica.

- [x] Remover o MP3 sem origem do codigo-fonte atual.
- [x] Gerar e documentar um WAV original sem amostras de terceiros.
- [x] Provar reproducao byte a byte e SHA-256 por teste automatizado.
- [x] Alinhar licenca do repositorio, pacote Python e pacote Debian.
- [x] Incluir licenca, ativo e proveniencia no bundle Linux verificavel.
- [x] Executar gates locais e remotos antes da promocao.

**Evidencia local (2026-11-04)**: 384 testes passaram com 86% de cobertura;
compilacao, Ruff, mypy em 52 arquivos, sintaxe shell, wheel/sdist e
`git diff --check` passaram. O gerador reproduziu o SHA-256 documentado e o
verificador offline rejeita qualquer WAV diferente do resultado gerado. O
wheel declarou `License-Expression: Apache-2.0` e incluiu `LICENSE` e
`THIRD_PARTY_NOTICES.md`.

**Evidência remota (2026-11-04)**: workflow `Quality` aprovado no commit
`8ff8e6e3f979ae59fe4c217db95591fec108f5ba`.

### Task 058 - Observer independente de recuperacao de cotas Codex

**Prioridade**: Critica
**Status**: implementada e validada localmente; E2E real pendente para release
**Plano**: `docs/planning/TASK-058-codex-quota-recovery-observer.md`
**Objetivo**: avisar uma sessao Codex exata, mediante habilitacao humana por
perfil, quando a janela de 5 horas ou a cota semanal passar de esgotada para
disponivel, sem substituir nem depender de Prompt Rules.

- [x] Persistir configuracao independente por projeto/agente.
- [x] Expor checkboxes separados para janela de 5 horas e semanal.
- [x] Exigir transicao comprovada `esgotada -> disponivel` em cada janela.
- [x] Enviar mensagem explicita uma vez por ciclo de esgotamento.
- [x] Manter estados incertos sem repeticao automatica.
- [x] Validar isolamento, reinicio, transporte e regressao de Prompt Rules.

**Evidencia local (2026-11-04)**: 381 testes passaram com cobertura global de
86%; compilacao, Ruff, mypy, sintaxe shell, build de wheel/sdist e
`git diff --check` passaram. O teste visual Qt isolado construiu as abas
**Controls**, **Prompt rules** e **Token recovery**. Fixtures provaram uma unica
leitura de conta por ciclo, identificacao das janelas pela duracao, ausencia de
envio na disponibilidade inicial, um envio por transicao, rearmamento por novo
esgotamento, ausencia de retry incerto e isolamento persistente entre perfis.
O E2E real sera executado somente quando uma cota efetivamente esgotada voltar a
ficar disponivel; a validacao nao consumira tokens deliberadamente.

### Task 057 - Avaliacao e pacote de skill para Agensi

**Prioridade**: Media
**Status**: skill pack local validado; submissao bloqueada pela politica atual
**Plano**: `docs/planning/TASK-057-agensi-skill-assessment.md`
**Objetivo**: verificar a proposta comercial recebida e preparar, se aprovada,
uma skill portavel que ensine agentes a operar uma instalacao existente do AI
Presence Monitor sem incluir segredos nem substituir o runtime.

- [x] Comparar a mensagem recebida com termos e documentacao publicos.
- [x] Definir o limite entre a skill de integracao e o produto executavel.
- [x] Preparar pacote local e executar validacoes de seguranca.
- [x] Separar lifecycle, human loop e continuacao protegida em tres skills.
- [x] Preparar ficha de listagem fora do ZIP portavel.
- [x] Reavaliar os requisitos publicos vigentes do marketplace.
- [ ] Aguardar suporte da Agensi a skills dependentes de runtime local ou
      redesenhar uma oferta que funcione sem o AI Presence Monitor instalado.
- [ ] Criar a listagem somente depois de remover o bloqueio de elegibilidade.
- [ ] Revisar compatibilidade, preco, licenca, suporte e texto comercial.
- [ ] Submeter ou publicar somente mediante aprovacao externa especifica.

**Evidencia local (2026-11-11)**: o candidato em
`marketplace/agensi/ai-presence-monitor/` contem tres skills, README e uma
referencia compartilhada. Cada skill passou no `quick_validate.py` do Codex; o
ZIP temporario passou no teste de integridade e contem somente texto, sem
executavel, segredo, caminho pessoal ou leitor de ambiente. O frontmatter
portavel permanece limitado a `name` e `description`; a ficha comercial esta
em `marketplace/agensi/LISTING-DRAFT.md`, fora do pacote.

**Limite externo**: acesso autenticado, cadastro de criador, configuracao de
pagamentos, upload e publicacao representam o operador perante um terceiro.
Devem ser executados em uma sessao propria e somente depois de autorizacao
explicita para a acao externa correspondente; o pacote local pronto nao
equivale a uma listagem criada ou publicada.

**Reavaliacao (2026-12-17)**: a documentacao publica atual aceita packs com
2-50 arquivos `SKILL.md`, mas informa que itens dependentes de plugin, hook ou
runtime local separado ainda nao podem ser vendidos por esse canal MCP. O pack
foi atualizado para o CLI 0.15.4 e continua util localmente, porem nao sera
empacotado nem submetido enquanto essa incompatibilidade existir. A ficha local
removeu URL externa e registra explicitamente o bloqueio.

### Task 056 - Sincronizacao segura de historico Codex entre computadores

**Prioridade**: Alta
**Status**: fase 1 implementada; exportacao, pareamento e merge pendentes
**Plano**: `docs/planning/TASK-056-secure-codex-history-sync.md`
**Objetivo**: permitir pareamento entre dispositivos e mesclagem automatica de
historicos de conversa exportaveis, preservando proveniencia e sem copiar
credenciais, configuracoes privadas, locks ou bancos ativos de `~/.codex`.

- [x] Inventariar formatos e classificar candidatos e dados proibidos.
- [ ] Definir identidade de dispositivo e pareamento autenticado de uso unico.
- [ ] Implementar exportacao sanitizada e mesclagem append-only local.
- [ ] Criptografar transporte e armazenamento fora do dispositivo de origem.
- [ ] Validar conflitos, duplicatas, interrupcoes e dois computadores reais.
- [ ] Nunca modificar uma pasta `.codex` ativa sem adaptador oficial validado.

**Evidencia local (2026-11-04)**: `inspect-codex-repository` percorreu o
repositorio real sem abrir conteudo e agregou oito categorias, omitindo IDs de
sessao e o caminho pessoal. Apenas JSONL sob raizes conhecidas foi marcado como
`schema-review-only`; bancos SQLite/WAL/SHM, credenciais/configuracao, locks,
runtime, instalacoes, dados auxiliares privados e desconhecidos ficaram
bloqueados. Testes cobrem segredo no conteudo, nome privado de sessao, raiz
invalida e fail-closed para formatos inesperados.

### Task 055 - Distribuicao publica e gerenciadores de pacotes

**Prioridade**: Alta
**Status**: bloqueio de licenca resolvido; preparacao de canais pendente
**Plano**: `docs/planning/TASK-055-public-package-distribution.md`
**Objetivo**: transformar os artefatos Linux validados em distribuicoes
publicas verificaveis, com licenca, metadados e canais adequados para GitHub,
PyPI, Snap e APT/PPA.

- [x] Auditar titularidade, dependencias e licencas antes de escolher a licenca.
- [x] Remover marcadores de pacote privado apos a decisao de licenca.
- [ ] Reconstruir artefatos canonicos a partir do commit atual.
- [ ] Preparar Snap com justificativa de confinamento e revisao manual.
- [ ] Preparar PyPI e APT/PPA sem publicar ou reservar nomes implicitamente.
- [ ] Publicar cada canal somente com aprovacao explicita no limite externo.

**Resolucao do bloqueio (2026-11-04)**:
o titular autorizou remover `assets/alarm-four2.mp3`. O substituto e sintetizado
por script rastreavel, possui autoria, parametros, Apache-2.0 e SHA-256
documentados e passa por reproducao byte a byte. Python, Debian e bundle Linux
agora usam metadados de licenca consistentes. Publicacao externa continua
dependente de artefato limpo, gates e autorizacao especifica por canal.

### Task 054 - Pacote Debian e matriz de compatibilidade Linux

**Prioridade**: Alta
**Status**: concluida e validada; pronta para promocao
**Plano**: `docs/planning/TASK-054-debian-package.md`
**Objetivo**: distribuir um `.deb` verificavel para Debian, Ubuntu e Linux Mint
e comprovar instalacao descartavel sem alterar o runtime atual do usuario.

- [x] Implementar builder, sidecar SHA-256 e verificador offline do `.deb`.
- [x] Integrar o pacote ao bundle Linux e aos checksums da release.
- [x] Documentar instalacao, coexistencia, upgrade e remocao.
- [x] Validar com testes automatizados, `lintian` e smoke no Linux Mint.
- [x] Instalar em containers Debian 12, Ubuntu 22.04 e Ubuntu 24.04.
- [x] Registrar limites de containers, VMs Windows e validacao macOS.
- [x] Passar quality gate, matriz Python e CI antes da promocao.

**Evidencia local (2026-11-04)**: 372 testes passaram em Python 3.10, 3.11 e
3.12; cobertura global de 86%; compilacao, Ruff, mypy, sintaxe shell, build e
`git diff --check` passaram. O verificador isolado e `lintian` passaram, este
ultimo somente com o override documentado de pacote upstream independente. Instalacao real
por APT, CLI 0.13.0, schema 3, doctor e remocao sem residuos passaram nos
containers Debian 12, Ubuntu 22.04 e Ubuntu 24.04. O runtime 0.12.0 instalado
no host nao foi substituido.

O bundle limpo final foi verificado e vinculado ao commit `96365c2`. O workflow
remoto `Quality` tambem passou nos tres jobs Linux para esse commit (run
`41865096674`) depois da recuperacao do incidente externo do GitHub Actions.

### Task 053 - Release Linux 0.12.0

**Prioridade**: Critica
**Status**: concluida, promovida e validada
**Plano**: `docs/planning/TASK-053-release-0120.md`
**Objetivo**: publicar a sincronizacao bidirecional do chat e o schema 3 sob
uma versao minor propria, atualizar o runtime transacionalmente e promover
somente depois dos gates locais, hospedados e operacionais.

- [x] Validar o E2E Discord -> observer -> sessao Codex exata.
- [x] Incrementar os metadados para 0.12.0.
- [x] Passar quality gate, matriz Linux e CI remoto da branch de release.
- [x] Gerar e verificar o bundle canonico ligado ao commit candidato.
- [x] Validar dry-run, upgrade 0.11.3 -> 0.12.0 e migracao 2 -> 3.
- [x] Provar rollback 0.12.0 -> 0.11.3 com restauracao do banco.
- [x] Reaplicar 0.12.0 e validar servicos, hooks, controles, bandeja e alarme.
- [x] Corrigir a deteccao de bandeja duplicada iniciada por caminho symlink.
- [x] Promover por fast-forward para `develop` e `main` com CI verde.

### Task 052 - Sincronizacao bidirecional do chat com Discord

**Prioridade**: Alta
**Status**: concluida e validada com E2E Discord real
**Plano**: `docs/planning/TASK-052-bidirectional-discord-chat-sync.md`
**Objetivo**: manter perguntas e respostas explicitas do agente e do usuario
visiveis no chat local e no canal Discord configurado, preservando correlacao,
allowlist, sessao exata e estados de entrega independentes.

**Criterios de aceite**:

- [x] Mensagens explicitas do agente sao persistidas e espelhadas no Discord.
- [x] Mensagens humanas da bandeja chegam a sessao exata e sao espelhadas.
- [x] Respostas Discord continuam exigindo resposta direta correlacionada.
- [x] Falhas parciais ficam auditaveis sem duplicar mensagens ou repetir envio.
- [x] Estado do Discord aparece na bandeja e nos exports da CLI.
- [x] Configuracao, seguranca, rollback e protocolo do AI-worker documentados.
- [x] Testes automatizados e gates de pacote aprovados.

**Evidencia local (2026-11-03)**: 362 testes passaram em Python 3.10, 3.11 e
3.12; cobertura global de 86%; Ruff, mypy, compilacao, sintaxe shell, build de
wheel/sdist e `git diff --check` passaram. A janela de chat foi construida em
sessao grafica real usando HOME, configuracao e banco isolados.

O workflow remoto `Quality` da branch de tarefa tambem passou nos tres jobs
Linux (run `41721734878`).

**Evidencia E2E real (2026-11-03)**: uma resposta explicita do agente foi
persistida e publicada no Discord. A pergunta
`981016f5-2514-41a9-b3f6-1384c52f8657` recebeu uma resposta direta autorizada,
foi projetada no transcript sem duplicacao e despachada uma vez para a sessao
Codex exata. A sessao recebeu o envelope gerado pelo monitor
`[AI-PRESENCE-DISCORD-ANSWER:981016f5-2514-41a9-b3f6-1384c52f8657]`, seguido
do texto humano, e o hook operacional registrou atividade posterior as
21:06:11. Depois da inclusao do envelope, os 362 testes, a cobertura de 87%, o
quality gate e a matriz Python 3.10-3.12 passaram novamente.

### Task 051 - Release Linux 0.11.3

**Prioridade**: Critica
**Status**: concluida e promovida; publicacao externa nao executada
**Objetivo**: publicar a estabilizacao do alarme sob uma versao patch distinta,
atualizar o runtime transacionalmente e produzir um bundle inequivoco.

- [x] Incrementar metadados de 0.11.2 para 0.11.3.
- [x] Passar quality gate, matriz Linux e CI remoto.
- [x] Atualizar o runtime dedicado e verificar servicos/bandeja.
- [x] Gerar e verificar o bundle local ligado ao commit final.
- [x] Promover por fast-forward para `develop` e `main`.

**Plano**: `docs/planning/TASK-051-release-0113.md`.

### Task 050 - Corrida de identidade ao iniciar alarme Linux

**Prioridade**: Critica
**Status**: concluida e validada
**Objetivo**: impedir que o controlador grave o fingerprint pre-`exec` do
processo filho e classifique um alarme recem-iniciado como estado obsoleto.

- [x] Reproduzir a falha no release gate e no teste isolado.
- [x] Confirmar a transicao de `/proc/<pid>/cmdline` entre `fork` e `exec`.
- [x] Aguardar de forma limitada o fingerprint esperado do GNU `timeout`.
- [x] Adicionar regressao deterministica para o fingerprint transitorio.
- [x] Passar suite repetida, release gate, CI remoto e verificacao do bundle.

**Plano**: `docs/planning/TASK-050-alarm-spawn-race.md`.

### Task 049 - Fechamento do candidato 0.11.2

**Prioridade**: Alta
**Status**: concluida pela Task 050; publicacao externa nao executada
**Objetivo**: alinhar o commit promovido, a evidencia hospedada e o bundle
local verificavel sem confundir promocao de branches com publicacao.

- [x] Confirmar `develop` e `main` no mesmo commit por fast-forward.
- [x] Passar o workflow remoto na branch de tarefa, em `develop` e em `main`.
- [x] Regenerar e verificar o bundle local 0.11.2 a partir do commit final.
- [x] Manter tag e prerelease fora do escopo sem autorizacao especifica.

**Plano**: `docs/planning/TASK-049-release-closeout.md`.

### Task 048 - Gate CI com bandeja opcional

**Prioridade**: Alta
**Status**: concluida; matriz Linux remota aprovada
**Objetivo**: manter o CI Linux reproduzivel sem instalar a dependencia grafica
opcional, preservando tipagem estrita para o restante do produto.

- [x] Reproduzir a falha nos tres jobs Linux do GitHub Actions.
- [x] Confirmar que testes, cobertura e Ruff passam antes da falha de tipagem.
- [x] Limitar a excecao do mypy exclusivamente aos modulos `PySide6.*`.
- [x] Passar o quality gate local e o CI remoto em Python 3.10, 3.11 e 3.12.
- [x] Promover o `develop` validado para `main`.

**Plano**: `docs/planning/TASK-048-optional-tray-ci-gate.md`.

### Task 047 - Prompt rule nao despachou apos 52 minutos

**Prioridade**: Critica
**Status**: concluida no runtime Linux 0.11.2; regras falhadas exigem decisao humana
**Objetivo**: reproduzir e corrigir a regra configurada perto de 10:00 com
atraso de 52 minutos que nao forneceu prompt ate 13:03, sem confundir regra
vencida, tentativa de transporte e confirmacao do Codex.

- [x] Inspecionar metadados sanitizados da regra, runtime, servico e logs.
- [x] Reproduzir o estado em HOME, banco e controles isolados.
- [x] Identificar a causa na configuracao, ownership, scheduler ou transporte.
- [x] Implementar a menor correcao e teste de regressao correspondente.
- [x] Corrigir o preflight transacional para aceitar schema 1 integro e
      continuar rejeitando schema 1 corrompido.
- [x] Corrigir a unidade systemd para usar o caminho absoluto do Codex e
      limitar loops de reinicio quando a dependencia falha.
- [x] Reutilizar o mesmo executavel absoluto no App Server e no transporte
      `codex queue`, sem fallback ao PATH do systemd.
- [x] Validar quality gate, matriz Python e pacote instalado.
- [x] Executar E2E exato autorizado e registrar a evidencia.

**Plano**: `docs/planning/TASK-047-prompt-rule-missed-dispatch.md`.

**Diagnostico**: `docs/PROMPT-RULE-INCIDENT-2026-11-02.md`.

### Task 046 - Integracao e release do chat e da retomada automatica

**Prioridade**: Critica
**Status**: concluida e promovida para `develop` e `main`
**Objetivo**: validar o produto integrado, atualizar o runtime Linux e provar
os fluxos reais sem confundir emissao de input com processamento pelo Codex.

- [x] Passar quality gate, matriz Python e build local.
- [x] Testar migracao de banco e rollback com copia privada verificavel.
- [x] Instalar o candidato no runtime dedicado de forma transacional.
- [x] Instalar e ativar `prompt-rule-observer` sem duplicar processos.
- [x] Executar E2E de chat por sessao exata e E2E de retomada com marcador.
- [x] Verificar `doctor --strict`, bandeja, monitor e observers apos upgrade.
- [x] Promover para `develop`; promover para `main` somente com gates reais.

**Plano**: `docs/planning/TASK-046-integrated-chat-release.md`.

**Evidencia local (2026-11-02)**: 357 testes passaram em Python 3.10, 3.11 e
3.12; cobertura global de 87%; Ruff, mypy, compilacao, sintaxe shell, build e
`git diff --check` passaram. O release gate verificou o bundle 0.11.2 do commit
`83a5c66`. A migracao 1->2 e restauracao 2->1 passaram em copia isolada. O
runtime 0.11.2, schema 2, tres servicos, bandeja e hooks passaram em
`doctor --strict`; o observer permaneceu ativo com `NRestarts=0`.

O chat E2E persistiu e enviou um marcador exclusivo para a sessao exata e um
hook posterior confirmou `delivery_confirmed`. O observer E2E isolado obteve
`usage_available`, despachou um marcador exclusivo uma vez e persistiu
`dispatch_started`, desabilitado, com uma ocorrencia.

O GitHub Actions posteriormente passou em Python 3.10, 3.11 e 3.12 na branch
de tarefa, em `develop` e em `main`. O bundle final foi regenerado somente
depois do commit documental de fechamento, mantendo o manifesto ligado ao SHA
promovido final.

### Task 045 - Experiencia de chat na bandeja e projecao Discord

**Prioridade**: Alta
**Status**: concluida; E2E confirmado na Task 046
**Objetivo**: substituir o formulario isolado por uma conversa persistente,
legivel e vinculada ao projeto/agente/sessao exatos.

- [x] Exibir seletores de projeto/sessao e transcript paginado.
- [x] Persistir mensagem humana antes do transporte e atualizar seu estado.
- [x] Projetar perguntas/respostas Discord no mesmo historico sem duplicacao.
- [x] Atualizar incrementalmente sem roubar foco ou deslocar a leitura.
- [x] Exibir estados preliminares e confirmados com semantica correta.
- [x] Cobrir dominio, vazio, erro, troca de perfil, reinicio e isolamento.

**Plano**: `docs/planning/TASK-045-tray-agent-chat.md`.

### Task 044 - Dominio persistente e CLI do chat de agentes

**Prioridade**: Critica
**Status**: concluida; validacao integrada confirmada na Task 046
**Objetivo**: criar o contrato local de conversas e mensagens e permitir que o
humano e o AI-worker publiquem no proprio escopo de forma auditavel.

- [x] Migrar o SQLite de schema 1 para 2 sem perder tabelas existentes.
- [x] Criar conversas unicas por worker, agente e sessao Codex exata.
- [x] Criar mensagens append-only com papel, direcao, transporte, correlacao e
      estado de entrega.
- [x] Implementar listagem paginada e atualizacao de estado idempotente.
- [x] Adicionar CLI para listar conversas/mensagens e publicar resposta do
      agente somente no worker derivado do projeto corrente.
- [x] Adicionar servico de envio humano que persiste antes de usar a fila.
- [x] Adicionar exportacao com redacao opcional e arquivamento sem exclusao.
- [x] Cobrir validacao, isolamento entre projetos, paginacao e migracao.

**Plano**: `docs/planning/TASK-044-agent-chat-domain.md`.

### Task 043 - Chat persistente e retomada por recuperacao de uso

**Prioridade**: Critica
**Status**: concluida e integrada
**Objetivo**: substituir o compositor isolado da bandeja por conversas
persistentes por projeto/agente/sessao e permitir que uma prompt rule autorizada
retome a sessao exata quando o Codex voltar a informar uso disponivel, inclusive
depois de uma janela de cinco horas ou semanal.

**Retomada automatica**:

- [x] Identificar a limitacao: `observe-codex-limits --watch` encerrava quando o
      worker ficava inativo e a bandeja era o unico scheduler das regras.
- [x] Criar observer dedicado que continua avaliando regras vencidas mesmo com
      worker `idle`.
- [x] Consultar o App Server apenas quando houver regra habilitada, vencida,
      vinculada a sessao exata e com **Require available Codex usage**.
- [x] Preservar a regra em `waiting_for_usage` enquanto o estado for bloqueado,
      ausente ou desconhecido.
- [x] Enviar `continue` uma unica vez quando surgir evidencia fresca
      `usage_available`; desarmar antes do transporte e exigir hook posterior
      para confirmar atividade.
- [x] Separar a execucao: bandeja trata regras comuns e o observer trata regras
      condicionadas a uso, evitando disputa entre processos.
- [x] Disponibilizar `observe-prompt-rules` e o componente de servico
      `prompt-rule-observer`.
- [x] Instalar o novo servico no runtime dedicado e executar E2E real com
      marcador exclusivo sem esgotar tokens deliberadamente.

**Investigacao das prompt rules**:

- [x] Confirmar por leitura que alteracao de campo ou reabilitacao rearma a
      regra, enquanto salvar sem mudanca preserva o vencimento.
- [x] Confirmar por testes que regra one-shot envia uma vez, espera evidencia
      de uso exata/fresca e rejeita evidencia vencida ou de outro escopo.
- [x] Reproduzir a lacuna operacional de longa duracao: o produtor antigo
      dependia de worker ativo e a bandeja precisava permanecer aberta.
- [x] Cobrir a correcao com worker encerrado, limite atingido, recuperacao de
      uso e exatamente um despacho.
- [x] Passar 344 testes, 86% de cobertura, Ruff, mypy, shell e build no
      quality gate completo.
- [x] Passar os mesmos 344 testes em Python 3.10, 3.11 e 3.12.
- [x] Instalar o wheel 0.10.8 isoladamente e validar comando, ciclo ocioso e
      definicao systemd do novo componente.
- [x] Registrar E2E instalado do servico e atualizar a conclusao desta
      investigacao com evidencias reais.

**Chat completo**:

- [x] Criar modelo SQLite de conversa e mensagem por projeto, agente e sessao
      Codex exata, com direcao, transporte, correlacao e estado de entrega.
- [x] Migrar perguntas/respostas Discord existentes para a mesma leitura de
      historico sem perder os estados auditaveis de `remote_questions`.
- [x] Substituir **Respond to message** por uma janela de chat com lista de
      conversas, transcript paginado, compositor, estados vazio/erro/pendente e
      atualizacao incremental.
- [x] Permitir envio local pela fila Codex e projecao de pergunta/resposta
      correlacionada do Discord sem
      confundir `dispatch_started`, `input_emitted` e `delivery_confirmed`.
- [x] Adicionar comando para o AI-worker publicar respostas explicitas no
      transcript; capturar respostas arbitrarias somente quando existir uma API
      confiavel do Codex, sem inferi-las por hooks.
- [x] Implementar retencao, redacao/exportacao e limites de notificacao sem
      expor conteudo sensivel no desktop.
- [x] Validar isolamento entre dois projetos/agentes, reinicio da bandeja,
      ordenacao, concorrencia, Discord e sessao Codex exata.

**Plano**: `docs/planning/TASK-043-agent-chat-and-usage-recovery.md`.

### Task 040 - Condicao de disponibilidade de uso nas prompt rules

**Prioridade**: Alta
**Status**: concluida; a promocao historica foi incorporada por releases
posteriores ate 0.13.0
**Objetivo**: permitir que cada regra exija disponibilidade agregada de uso do
Codex, alem do gatilho temporal ou vermelho, sem presumir saldo nem misturar
evidencia entre workers ou sessoes.

- [x] Adicionar checkbox opt-in persistente por regra e perfil.
- [x] Manter compatibilidade com controles antigos usando default `false`.
- [x] Exigir `usage_available` valido, exato e posterior ao vencimento.
- [x] Falhar fechado em estado ausente, expirado, desconhecido ou bloqueado.
- [x] Preservar regra, vencimento e ocorrencias enquanto aguarda uso.
- [x] Expor `waiting_for_usage` no estado e na bandeja.
- [x] Documentar o observer necessario e os limites de seguranca.
- [x] Passar 335 testes, 86% de cobertura e quality gate completo.
- [x] Passar 335 testes em Python 3.10, 3.11 e 3.12.
- [x] Confirmar leitura live `usage_available` em dry-run sem persistencia.
- [x] Construir e verificar o candidato 0.10.6 no commit `2651bdd`.
- [x] Passar E2E isolado instalado diretamente do wheel 0.10.6.
- [x] Registrar evidencia, publicar branch e promover para `develop`.
- [x] Incorporar upgrade e promocao por release posterior validada.

**Plano**: `docs/planning/TASK-040-prompt-rule-usage-gate.md`.

### Task 038 - Desativacao de prompt rules pelo AI-worker

**Prioridade**: Alta
**Status**: concluida; a promocao historica foi incorporada por releases
posteriores ate 0.13.0
**Objetivo**: permitir que uma IA desabilite todas as regras de prompt somente
do proprio worker derivado, sem desligar a automacao geral nem afetar perfis de
outros projetos.

- [x] Adicionar comando sem argumentos de identidade.
- [x] Derivar o mesmo worker corrente usado pelo limite de automacao.
- [x] Desabilitar regras e limpar estado pendente preservando configuracao.
- [x] Manter `task-automation` e outros perfis inalterados.
- [x] Implementar dry-run sem persistencia.
- [x] Cobrir isolamento, preservacao, parser e runtime desabilitado.
- [x] Passar quality gate com 333 testes e 86% de cobertura.
- [x] Passar 333 testes em Python 3.10, 3.11 e 3.12 e release gate 0.10.5.
- [x] Executar E2E instalado e isolado sem alterar controles reais.
- [x] Promover a implementacao validada para `origin/develop`.
- [x] Registrar a CI hospedada zero-step por billing como nao aprovada.
- [x] Obter autorizacao e aplicar upgrade transacional do runtime para 0.10.5.
- [x] Incorporar promocao por release posterior validada.

**Plano**: `docs/planning/TASK-038-disable-current-prompt-rules.md`.

### Task 031 - Recuperacao do observer Discord e CI hospedada

**Prioridade**: Critica
**Status**: concluida; observer recuperado e a evidencia hospedada foi obtida
por releases posteriores
**Objetivo**: impedir que bloqueios SQLite e falhas transitórias de rede
derrubem o observer, validar sua recuperacao real sem duplicar input e restaurar
evidencia hospedada da matriz Linux.

- [x] Confirmar banco integro, Discord acessivel e ausencia de perguntas
      pendentes antes de qualquer reinicio.
- [x] Confirmar causas historicas: lock SQLite, timeout/DNS e StartLimitBurst.
- [x] Confirmar que a CI atual cria jobs sem steps e informa billing lock.
- [x] Adicionar espera SQLite explicita e backoff somente para polling seguro.
- [x] Cobrir lock, rede transitoria, erro permanente e reset do backoff.
- [x] Passar quality gate e matriz Python suportada.
- [x] Gerar e validar wheel de correcao.
- [x] Autorizar e aplicar upgrade local antes do reinicio do observer.
- [x] Confirmar observer ativo, polling estavel e doctor sem erro.
- [x] Classificar desconexao remota/reset de conexao como falha transitoria.
- [x] Instalar 0.10.2 e repetir recuperacao sustentada do observer.
- [x] Obter run hospedado Linux aprovado em release posterior, sem reabrir o
      incidente historico de billing.

**Plano**: `docs/planning/TASK-031-observer-ci-recovery.md`.

## Concluidas em 2026-10-15

### Task 042 - Upgrade 0.10.7 e promocao privada para main

**Prioridade**: Critica
**Status**: concluida; runtime 0.10.7 operacional e candidato promovido por
fast-forward para `origin/develop` e `origin/main`
**Objetivo**: provar upgrade e rollback transacionais, estabilidade da bandeja
e dos servicos, e promover o candidato Linux privado por fast-forward.

- [x] Validar os wheels autenticos 0.10.5 e 0.10.7 por SHA-256.
- [x] Executar dry-run e upgrade real de 0.10.5 para 0.10.7.
- [x] Validar schema, doctor, servicos, controles e hooks apos o upgrade.
- [x] Executar rollback manual com restauracao do banco e validar 0.10.5.
- [x] Executar novo dry-run e upgrade final para 0.10.7.
- [x] Confirmar uma bandeja ativa, tres componentes com `NRestarts=0` e
      disponibilidade grafica no Linux Mint.
- [x] Passar E2E isolado do observer de notificacoes no runtime instalado.
- [x] Passar 342 testes, 86% de cobertura e quality gate completo.
- [x] Passar 342 testes em Python 3.10, 3.11 e 3.12.
- [x] Construir e verificar bundle limpo 0.10.7.
- [x] Confirmar CI hospedada zero-step por billing e registrar excecao 0.10.7.
- [x] Repetir o release gate no commit documental exato `950e50f`.
- [x] Publicar o task branch e promover por fast-forward para `develop` e
      `main`.

**Plano**: `docs/planning/TASK-042-runtime-upgrade-main.md`.

### Task 041 - Notificacoes de desktop orientadas a eventos

**Prioridade**: Alta
**Status**: concluida; notificacoes instaladas no runtime 0.10.7 e promovidas
para `origin/main` pela Task 042
**Objetivo**: oferecer notificacoes locais opt-in e deduplicadas para eventos
confiaveis do monitor, sem confundir inicio de transporte com processamento da
mensagem pela IA.

- [x] Adicionar checkbox persistente no menu acima de **Respond to message...**.
- [x] Manter o controle global e desabilitado por padrao em arquivos antigos.
- [x] Notificar inicio/fim de tarefa e `Stop` observado do Codex.
- [x] Notificar alertas de inatividade e transicoes de perguntas Discord.
- [x] Colocar resultados das prompt rules sob o mesmo interruptor mestre.
- [x] Persistir cursores para nao repetir eventos depois de reiniciar a bandeja.
- [x] Suprimir backlog criado enquanto o recurso estiver desabilitado.
- [x] Limitar rajadas visuais e omitir prompt, pergunta e resposta do texto.
- [x] Passar quality gate com 342 testes e 86% de cobertura.
- [x] Passar 342 testes em Python 3.10, 3.11 e 3.12.
- [x] Confirmar disponibilidade da bandeja no Linux Mint com `tray --check`.
- [x] Passar release gate 0.10.7 sobre o commit candidato `84f6d34` limpo.
- [x] Verificar bundle e instalacao isolada do wheel 0.10.7.
- [x] Publicar a branch validada e promover para `develop`.
- [x] Obter autorizacao separada para upgrade 0.10.7 e promocao para `main`.

**Plano**: `docs/planning/TASK-041-desktop-notifications.md`.

### Task 039 - Upgrade transacional do runtime para 0.10.5

**Prioridade**: Alta
**Status**: concluida; runtime 0.10.5 instalado e componentes operacionais
revalidados
**Objetivo**: atualizar a instalacao Linux dedicada de 0.10.4 para 0.10.5 com
rollback verificavel, preservando banco, configuracao, servicos e bandeja.

- [x] Confirmar runtime 0.10.4, schema integro e tres componentes ativos.
- [x] Validar os wheels 0.10.5 e 0.10.4 e o manifesto do release gate.
- [x] Obter `would_upgrade` no dry-run antes da transacao.
- [x] Parar a bandeja antiga e executar uma unica transacao autorizada.
- [x] Confirmar manifesto `completed` e runtime instalado 0.10.5.
- [x] Confirmar schema atual, doctor estrito `ok` e servicos restaurados.
- [x] Iniciar uma unica bandeja nova com a versao atualizada.
- [x] Obter `would_rollback` para 0.10.4 sem executar a reversao.
- [x] Confirmar o novo comando no runtime instalado.

**Plano**: `docs/planning/TASK-039-runtime-upgrade-0105.md`.

## Concluidas em 2026-10-14

### Task 037 - Upgrade transacional do runtime para 0.10.4

**Prioridade**: Alta
**Status**: concluida; runtime 0.10.4 instalado e componentes operacionais
revalidados
**Objetivo**: atualizar a instalacao Linux dedicada de 0.10.3 para 0.10.4 com
rollback verificavel, preservando banco, configuracao, servicos e bandeja.

- [x] Confirmar runtime 0.10.3, schema integro e tres componentes ativos.
- [x] Validar o wheel 0.10.4 contra o manifesto limpo do release gate.
- [x] Validar o wheel 0.10.3 preservado contra o manifesto anterior concluido.
- [x] Obter `would_upgrade` no dry-run antes de autorizar a transacao.
- [x] Parar a bandeja antiga e executar uma unica transacao autorizada.
- [x] Confirmar manifesto `completed` e runtime instalado 0.10.4.
- [x] Confirmar schema atual, doctor estrito `ok` e servicos restaurados.
- [x] Iniciar uma unica bandeja nova com a versao atualizada.
- [x] Obter `would_rollback` sem restaurar pacote ou banco.

**Plano**: `docs/planning/TASK-037-runtime-upgrade-0104.md`.

### Task 036 - Release 0.10.4 e promocao do launcher para main

**Prioridade**: Alta
**Status**: concluida; candidato 0.10.4 aprovado e promovido por fast-forward
para `origin/develop` e `origin/main` com excecao local versionada
**Objetivo**: transformar o launcher da bandeja em ativo verificado do bundle
Linux 0.10.4 e promover o mesmo candidato validado de `develop` para `main`.

- [x] Criar branch dedicada a partir do `develop` validado da Task 035.
- [x] Incluir `start-tray.sh` nos ativos do bundle Linux.
- [x] Exigir permissao executavel do proprietario e sintaxe Bash valida.
- [x] Cobrir o verificador com casos positivo, sem permissao e sintaxe invalida.
- [x] Sincronizar versao 0.10.4 e documentacao operacional.
- [x] Passar quality gate completo com 331 testes e 86% de cobertura.
- [x] Passar 331 testes em Python 3.10, 3.11 e 3.12 no release gate.
- [x] Gerar e verificar bundle limpo vinculado ao commit `1ff2c21`.
- [x] Registrar runs hospedados zero-step por billing como nao aprovados.
- [x] Documentar excecao privada e versionada para esta promocao 0.10.4.
- [x] Promover o candidato por fast-forward para `develop` e `main`.

**Plano**: `docs/planning/TASK-036-tray-launcher-main-promotion.md`.

### Task 035 - Launcher executavel da bandeja

**Prioridade**: Media
**Status**: concluida; testes e inicializacao real aprovados, branch publicada
e implementacao promovida para `develop`
**Objetivo**: permitir que o usuario inicie o icone da bandeja do Linux Mint
por um arquivo executavel na raiz do projeto, sem manter terminal aberto.

- [x] Localizar o runtime instalado e um `.env` legivel sem expor valores.
- [x] Exigir sessao grafica e validar dependencias antes da inicializacao.
- [x] Iniciar uma unidade transitoria do usuario com reinicio apenas em falha.
- [x] Evitar duplicata gerenciada pelo launcher ou iniciada diretamente.
- [x] Mostrar notificacao de desktop quando disponivel.
- [x] Passar 328 testes, quality gate e smoke real da unidade transitoria.
- [x] Registrar commit, publicar o branch e promover para `develop`.

## Concluidas em 2026-10-13

### Task 034 - Rearmamento de regras de prompt

**Prioridade**: Alta
**Status**: concluida; runtime 0.10.3 instalado, E2E isolado aprovado e codigo
promovido por fast-forward para `origin/develop` e `origin/main`
**Objetivo**: garantir que reabilitar ou editar uma regra inicie nova contagem,
sem reutilizar estado de falha ou um episodio vermelho anterior, e consolidar
270 minutos como atraso padrao.

- [x] Preservar alteracoes locais do novo default de 270 minutos.
- [x] Investigar o estado persistido da regra que gerou a notificacao.
- [x] Persistir o instante de armamento com compatibilidade aditiva.
- [x] Reiniciar contagem e estado ao reabilitar ou alterar qualquer campo.
- [x] Preservar o vencimento quando nenhuma configuracao mudou.
- [x] Nao reaproveitar vermelho anterior ao novo armamento.
- [x] Cancelar vencimento inicial se atividade valida retornar antes do envio.
- [x] Passar quality gate completo e matriz Python suportada.
- [x] Registrar commit da implementacao depois dos gates locais.
- [x] Gerar e verificar bundle 0.10.3 a partir de uma arvore limpa.
- [x] Enviar o branch e promover o codigo validado para `develop`.
- [x] Instalar a 0.10.3 e executar E2E operacional isolado antes de `main`.

**Plano**: `docs/planning/TASK-034-prompt-rule-rearm.md`.

## Concluidas em 2026-10-11

### Task 032 - Promocao de main com excecao local de CI

**Prioridade**: Critica
**Status**: concluida; versao 0.10.2 promovida por fast-forward para
`origin/develop` e `origin/main` pela excecao local documentada
**Objetivo**: promover a correcao 0.10.2 de `develop` para `main` sem tratar a
CI hospedada bloqueada por cobranca como aprovada, usando evidencia local e
operacional reproduzivel para esta promocao somente.

- [x] Registrar escopo, risco e obrigacao de revalidacao da excecao.
- [x] Passar quality gate completo no candidato exato.
- [x] Passar release gate, matriz Python e verificacao offline no candidato.
- [x] Confirmar runtime 0.10.2, banco, monitor, observer e bandeja saudaveis.
- [x] Confirmar novamente que a falha hospedada executa zero etapas por billing.
- [x] Promover por fast-forward para `develop` e `main` sem tag ou release.
- [x] Enviar as duas branches e verificar os commits remotos.

**Plano**: `docs/planning/TASK-032-main-ci-exception.md`.

## Concluidas em 2026-10-09

### Task 030 - Prerelease publica Linux 0.10.0

**Prioridade**: Critica
**Status**: concluida; wheel final instalado, tagueado, publicado e verificado
novamente a partir da prerelease publica
**Objetivo**: produzir, validar, instalar e publicar a prerelease Linux 0.10.0
com rollback verificavel a partir da versao instalada 0.9.0.

- [x] Confirmar `main`/`develop` sincronizados e runtime instalado 0.9.0.
- [x] Confirmar monitor, hooks, fila nativa e banco operacional saudaveis.
- [x] Manter o reply observer falho fora do escopo, sem reinicio automatico.
- [x] Confirmar que o CI Quality falhou com zero steps executados.
- [x] Autorizar excecao especifica e divulgada para a prerelease publica apesar
      da CI hospedada ter executado zero etapas.
- [x] Gerar bundle limpo, checksums e manifesto vinculados ao commit exato.
- [x] Verificar wheel, sdist, instalacao isolada e isolamento entre projetos.
- [x] Preservar e verificar o wheel autentico 0.9.0 para rollback.
- [x] Executar dry-run do upgrade transacional.
- [x] Autorizar e validar upgrade real, rollback com banco e upgrade final.
- [x] Reconstruir e validar artefatos apos sincronizar documentacao 0.10.0.
- [x] Revalidar o wheel final exato no runtime instalado.
- [x] Criar e enviar a tag anotada `v0.10.0` no commit `447f309`.
- [x] Publicar prerelease publica com arquivo canonico e sidecar SHA-256.
- [x] Corrigir o sidecar para usar somente o basename do arquivo.
- [x] Baixar e verificar novamente as duas camadas de checksum.

**Release**: `https://github.com/JosueAmaral15/ai-presence-monitor/releases/tag/v0.10.0`.
Arquivo canonico: 345657 bytes, SHA-256
`106d0aaf853381826d63416b61712cdd406c4602eb9088d79da3eb23fc4a3144`.
Sidecar portavel: 106 bytes, SHA-256
`5feefeb6720c8dc5694477617956e20d50af2043e4c2dd57e87cee5ab9a9cbf6`.

**Plano**: `docs/planning/TASK-030-linux-release-0100.md`.

## Concluidas em 2026-10-08

### Task 028 - E2E do scheduler 0.10.0 e promocao para main

**Prioridade**: Critica
**Status**: E2E real aprovado e candidato promovido por fast-forward para
`origin/develop` e `origin/main` no commit `e55658f`
**Objetivo**: validar o scheduler e o gate vermelho com estado isolado, registrar
a evidencia e promover o mesmo candidato de `develop` para `main`.

- [x] Confirmar sessao atual, hooks e disponibilidade de `codex queue`.
- [x] Confirmar que o observer Discord falho e independente deste fluxo.
- [x] Definir banco e `control.json` temporarios, sem alterar estado operacional.
- [x] Emitir um unico marcador exclusivo por uma regra com gatilho vermelho e
      atraso adicional.
- [x] Confirmar que o usuario nao digitou o marcador e observar hook posterior.
- [x] Registrar resultado; nenhum codigo mudou depois dos gates completos.
- [x] Promover por fast-forward e enviar `main`.

**Plano**: `docs/planning/TASK-028-scheduled-prompt-e2e-main.md`.

### Task 029 - Regras multiplas de prompt por projeto/agente

**Prioridade**: Critica
**Status**: implementacao, gates locais, E2E real e promocao para `main`
concluidos
**Objetivo**: permitir varias regras persistentes de prompt por worker e uma
desativacao de automacao limitada ao projeto corrente do AI-worker.

- [x] Persistir todos os campos e estados de varias regras em `control.json`.
- [x] Adicionar/remover regras pela bandeja sem perder outros perfis.
- [x] Oferecer gatilho por atraso ou pelo vermelho canonico do protocolo.
- [x] Configurar regra one-shot ou repetitiva, com intervalo e limite.
- [x] Exigir hook posterior da mesma sessao antes de cada repeticao.
- [x] Parar a regra em falha ou incerteza, sem retry automatico.
- [x] Permitir que um AI-worker desabilite somente a automacao do worker
      derivado do projeto corrente.
- [x] Impedir mutacao CLI arbitraria de outro perfil; manter consulta
      sanitizada e edicao humana pela bandeja.
- [x] Migrar uma configuracao legada visivel quando o usuario salvar o perfil.
- [x] Atualizar documentacao humana, protocolo de agentes, seguranca e rollback.
- [x] Aprovar 312 testes, cobertura de 86%, matriz Python 3.10/3.11/3.12,
      Ruff, mypy, compileall, shell syntax, build e smoke da bandeja.

**Plano**: `docs/planning/TASK-029-profile-prompt-rules.md`.

### Task 028 - Perfis de automacao e gate de inatividade vermelha

**Prioridade**: Alta
**Status**: implementacao, gates e E2E integrados ao candidato 0.10.0 promovido
para `main`
**Objetivo**: isolar todos os controles da bandeja por worker/projeto e permitir
que o prompt temporizado aguarde tambem a inatividade vermelha do protocolo.

- [x] Persistir perfis completos por `worker_id` sem invalidar controles globais.
- [x] Selecionar perfil e sessoes correspondentes na bandeja.
- [x] Adicionar checkbox opcional para exigir inatividade vermelha.
- [x] Usar 30 minutos no Protocolo 1 e 15 minutos no Protocolo 2.
- [x] Manter o atraso configurado como prazo minimo e o envio como one-shot.
- [x] Fazer CLI e automacao ordinaria resolverem o perfil do worker quando aplicavel.
- [x] Cobrir isolamento, compatibilidade, gate e ausencia de retry com testes.
- [x] Atualizar guias humanos, protocolo de AI-workers, arquitetura e seguranca.

**Plano**: `docs/planning/TASK-028-profiled-red-gated-prompts.md`.

### Task 027 - Prompt temporizado one-shot por sessao

**Prioridade**: Alta
**Status**: concluida na branch `codex/task-027-scheduled-prompt`; versao
0.10.0 preparada, ainda nao publicada nem implantada
**Objetivo**: permitir que o usuario programe pela bandeja um unico prompt
nativo para uma sessao Codex exata, com atraso e texto configuraveis.

- [x] Expor checkbox, atraso em minutos e texto na janela de preferencias.
- [x] Usar `210` minutos e `continue` como defaults.
- [x] Congelar a sessao selecionada e o vencimento ao habilitar.
- [x] Desarmar antes do transporte para impedir repeticao automatica.
- [x] Preservar compatibilidade com `control.json` existente.
- [x] Nao atualizar presenca antes de um hook posterior da sessao.
- [x] Documentar seguranca, operacao, limites e rollback.
- [x] Aprovar testes focados, suite, cobertura, Ruff e mypy.

**Plano**: `docs/planning/TASK-027-scheduled-session-prompt.md`.

## Concluidas em 2026-09-24

### Task 026 - Release profissional Linux 0.9.0

**Prioridade**: Critica
**Status**: concluida; release privada Linux 0.9.0 validada, implantada,
tagueada e publicada como prerelease privada
**Objetivo**: concluir um produto Linux privado, instalavel em outro computador
e reutilizavel por projetos independentes sem depender do checkout.

- [x] Contrato de suporte, instalacao, compatibilidade e upgrade publicado.
- [x] Instalador Linux de wheel local e verificador offline implementados.
- [x] Conjunto deterministico de artefatos 0.9.0 com checksums verificaveis.
- [x] Gate local, matriz Python, instalacao limpa e isolamento por projeto.
- [x] Upgrade e rollback reais autorizados no runtime dedicado.
- [x] Candidato exato promovido para `develop`, depois `main`, e tagueado.

**Plano**: `docs/planning/TASK-026-linux-product-release.md`.

## Planejadas

### Task 025 - Superficie de produto e atualizacao transacional

**Prioridade**: Alta
**Status**: diagnostico, implementacao transacional, E2E operacional e release
privada concluidos; CI hospedada permanece externa e necessaria somente antes
de futura distribuicao publica
**Objetivo**: transformar a instalacao tecnica em um produto atualizavel,
diagnosticavel e distribuivel com rollback deterministico.

- [x] Publicar o registro do upgrade operacional em `develop` e `main`.
- [x] Reconciliar autorizacao persistente de `continue` para AI-workers.
- [x] Habilitar `task-automation` sem habilitar fallback GUI ou remoto.
- [x] Configurar autostart XDG da bandeja no Linux Mint atual.
- [x] Validar um unico `continue` nativo pos-upgrade na sessao exata.
- [x] Adicionar `ai-presence --version` deterministico.
- [x] Implementar upgrade e rollback transacionais com manifesto de backup.
- [x] Expor versao e estado de migracao do schema SQLite.
- [x] Criar comando sanitizado `doctor` para saude operacional.
- [x] Publicar artefatos tagueados e checksums SHA-256.
- [ ] Restaurar CI Linux hospedada antes de distribuicao publica.
- [x] Definir politicas de instalacao, upgrade, suporte e compatibilidade.

**Fase imediata**:
`docs/planning/TASK-025-immediate-product-activation.md`.

**Fase de diagnostico**:
`docs/planning/TASK-025-product-diagnostics.md`.

**Fase transacional**:
`docs/planning/TASK-025-transactional-upgrade.md`.

## Concluidas em 2026-09-20

### Task 024 - Upgrade operacional Linux para 0.8.0

**Prioridade**: Alta
**Status**: concluida; runtime dedicado atualizado de 0.7.0 para 0.8.0 com
backup, migracao aditiva e servicos validados
**Objetivo**: implantar a release privada validada sem perder dados, expor
segredos ou ampliar permissoes de automacao silenciosamente.

- [x] Versao operacional anterior confirmada fora do checkout como 0.7.0.
- [x] Wheel anterior, checksums, unidades, dependencias e banco SQLite salvos.
- [x] Wheel 0.8.0 instalado no ambiente virtual dedicado.
- [x] Integridade SQLite, hooks, bandeja e instaladores validados.
- [x] Monitor e observer de respostas ativos, habilitados e sem reinicios.
- [x] Controles preservados; `task-automation` continua desabilitado.

**Plano e evidencias**:
`docs/planning/TASK-024-operational-upgrade-productization.md`.

### Task 023 - E2E de recuperacao e release Linux privada 0.8.0

**Prioridade**: Critica
**Status**: concluida; release privada Linux 0.8.0 validada, publicada em
`develop` e `main`, com excecao CI externa limitada e documentada
**Objetivo**: comprovar um unico recovery nativo na sessao Codex exata,
validar o pacote instalado e promover a release Linux privada 0.8.0.

- [x] E2E isolado usa marcador unico, banco temporario e um unico despacho.
- [x] Usuario confirma uma notificacao Discord e o marcador automatico no
      Codex; hook posterior da mesma sessao confirma atividade.
- [x] Versao, changelog, decisoes, seguranca e rollback sao atualizados.
- [x] Gate completo, matriz Python, build, instalacao isolada e smokes Linux
      passam no candidato final.
- [x] Excecao de CI privada 0.8.0 e registrada porque o run `35514873721`
      continuou bloqueado externamente.
- [x] Task branch e integrada e publicada em `develop`; `main` recebe somente
      o candidato integralmente validado.

**Plano**: `docs/planning/TASK-023-recovery-e2e-release-080.md`.

### Task 022 - Diagnostico de causa por observers

**Prioridade**: Alta
**Status**: fases 1 a 8 e E2E real de recuperacao concluidos; adapter live
deferido como tarefa futura nao bloqueante da release Linux privada 0.8.0
**Objetivo**: distinguir causas conhecidas de uma interrupcao de atividade e
gerenciar um unico incidente correlacionado antes de enviar notificacoes.

**Fase 1**:

- [x] Tipos de evidencia, diagnostico, confianca, severidade e incidente.
- [x] Schema SQLite aditivo e inicializacao compativel com `PresenceStore`.
- [x] Correlacao obrigatoria por worker e sessao Codex.
- [x] Um unico incidente aberto por worker, atualizavel e resolvivel.
- [x] Testes focados de migracao, validacao e ciclo de incidente.
- [x] Gate local completo: 177 testes nas versoes Python 3.10, 3.11 e 3.12,
      87% de cobertura, Ruff, mypy, build e diff aprovados.
- [x] Commit da sessao e integracao local em `develop`.

**Fase 2**:

- [x] Cliente stdio com allowlist que nao oferece envio de input.
- [x] `thread/read(includeTurns=false)` da sessao exata validado localmente.
- [x] Leitura estruturada e sanitizada dos limites da conta validada.
- [x] Sanitizacao de status, erros, uso agregado e compactacao testada.
- [x] Tentativa controlada de assinatura rejeitada com
      `thread_already_active`; child separado nao observa sessao ativa da GUI.
- [x] Limite arquitetural e instrucoes para humanos e AI-workers documentados.
- [x] Gate completo: 189 testes nas versoes Python 3.10, 3.11 e 3.12,
      86% de cobertura, Ruff, mypy, build e diff aprovados.

**Fase 3**:

- [x] Hooks Codex reconhecidos tambem registram evidencia diagnostica curta e
      expiram sem armazenar payload, prompt, mensagem ou nome de ferramenta.
- [x] `observe-codex-limits` consulta somente `account/rateLimits/read` em um
      App Server filho e persiste estado sanitizado para o worker exato.
- [x] Polling e TTL possuem configuracao positiva, modo one-shot padrao e
      `--watch` explicito que encerra quando o worker deixa de estar ativo.
- [x] Evidencia diagnostica nao atualiza `last_activity_at`, `last_signal_at`
      nem rearma alertas de presenca.
- [x] Live subscription, diagnostico, incidentes, notificacao, alarme, input e
      recuperacao permanecem desabilitados.
- [x] Gate completo: 203 testes nas versoes Python 3.10, 3.11 e 3.12,
      86% de cobertura, Ruff, mypy, build e diff aprovados.
- [x] Dry-run real do App Server retornou `usage_available` sem escrever SQLite.
- [x] Commit da sessao e integracao local em `develop`.

**Fase 4**:

- [x] Processo Linux exige PID explicito e pode validar nome e troca por start
      ticks sem ler `cmdline`, ambiente ou arquivos abertos.
- [x] Rede observa apenas rota e links locais, sem afirmar acesso a Internet.
- [x] Energia detecta retomada entre amostras pelos relogios de boot e
      monotonic; coleta one-shot nao inventa historico de suspensao.
- [x] Servicos `.service` explicitos usam `systemctl --user show` sem shell e
      persistem somente estados sanitizados.
- [x] `observe-linux-state` oferece one-shot, dry-run e `--watch`, revalidando o
      worker antes e depois de cada coleta.
- [x] Configuracao, seguranca, arquitetura e guias humanos/AI foram atualizados.
- [x] Dry-run local validou processo, rota, energia e dois servicos ativos sem
      escrever SQLite.
- [x] Gate completo: 226 testes nas versoes Python 3.10, 3.11 e 3.12,
      87% de cobertura, Ruff, mypy, build e diff aprovados.
- [x] Commit da sessao e integracao local em `develop`.

**Fases finais e escopo deferido**:

- [ ] **Deferido, nao bloqueante**: adapter live somente para sessoes hospedadas
      em endpoint compartilhado, com autenticacao e E2E proprios.
- [x] E2E real de recuperacao usou sessao exata nao critica, marcador unico,
      autorizacao explicita, um despacho, relogio de presenca inalterado e hook
      posterior da mesma sessao.
- [x] Motor de diagnostico, precedencia, confianca e transicoes, com 242 testes
      aprovados em Python 3.10, 3.11 e 3.12, 87% de cobertura total e dry-run
      real sem escrita.
- [x] Notificacao Discord deduplicada com 259 testes em Python 3.10, 3.11 e
      3.12, 87% de cobertura total, 98% no modulo novo e dry-run real sem
      mensagem externa nem registro de tentativa.
- [x] Teste Discord E2E autorizado entregou uma mensagem, deduplicou a
      repeticao e teve exatamente um marcador confirmado pelo usuario no canal
      `warnings-worker-robot`; fault injection e gates passaram.
- [x] Recuperacao one-shot opcional implementada e validada com 271 testes em
      Python 3.10, 3.11 e 3.12, 88% de cobertura total, 93% no coordenador e
      dry-run real `no_open_incident`; nenhum input real foi autorizado ou
      emitido. Integrada localmente em `develop` pelo commit de task `e526782`.

**Plano**: `docs/planning/TASK-022-cause-aware-diagnostics.md`.

## Concluidas em 2026-09-13

### Task 021 - E2E nativo Discord e release Linux

**Prioridade**: Critica
**Status**: concluida; release 0.7.0 integrada e publicada em `develop` e
`main`
**Objetivo**: provar uma entrega unica da resposta Discord para a sessao exata
do Codex, estabilizar o observer e promover o resultado validado ate `main`.

**Criterios de aceite**:

- [x] Runtime local atualizado de 0.6.1 para 0.7.0 com rollback privado.
- [x] Observer recuperado da falha DNS e preflight Discord aprovado.
- [x] Sessao, transporte nativo/local e marcador exclusivo congelados.
- [x] Primeira pergunta invalidada antes da entrega; uma unica pergunta valida
      aceita e entregue, com GUI e retry automatico desabilitados.
- [x] Resposta direta aceita e entregue uma vez a sessao exata.
- [x] Hook da mesma sessao produz `delivery_confirmed`.
- [x] Observer reiniciado e estavel depois do teste.
- [x] Gate local completo passa com 171 testes e 86% de cobertura.
- [x] Evidencia final integrada em `develop` e promovida a `main`.

**Plano**: `docs/planning/TASK-021-native-discord-e2e-release.md`.

### Task 020 - Entrega nativa de respostas Discord

**Prioridade**: Alta
**Status**: concluida; implementacao e E2E real publicados na release 0.7.0
**Objetivo**: devolver cada resposta autorizada do Discord para a sessao exata
do Codex que publicou a pergunta, sem depender de foco, mouse ou teclado.

**Criterios de aceite**:

- [x] Pergunta congela transporte, sessao e destino antes da publicacao.
- [x] Entrega nativa reutiliza `codex queue` sem shell.
- [x] Sessao ausente, antiga ou ambigua falha fechada.
- [x] Falha nativa nao ativa GUI nem retry automatico.
- [x] Hook de outra sessao nao confirma entrega nativa.
- [x] GUI explicita e modo `store` permanecem disponiveis.
- [x] Migracao SQLite preserva perguntas existentes.
- [x] CLI, `.env.example`, arquitetura, seguranca e guias foram atualizados.
- [x] Gate local completo, build e instalacao isolada passam.
- [x] Commit da sessao e integracao funcional em `develop`.
- [x] E2E Discord-Codex real com marcador exclusivo e nova autorizacao.

**Plano**: `docs/planning/TASK-020-native-discord-answer-routing.md`.

## Concluida em 2026-09-12

### Task 019 - Release Linux com Windows experimental desabilitado

**Prioridade**: Critica
**Status**: concluida e integrada localmente em `develop`
**Objetivo**: habilitar oficialmente apenas Linux nesta release, preservando
todo o codigo Windows atras de opt-in experimental desabilitado por padrao.

**Criterios de aceite**:

- [x] Linux continua habilitado sem configuracao adicional.
- [x] Windows operacional falha antes de efeitos colaterais por padrao.
- [x] `PRESENCE_EXPERIMENTAL_WINDOWS_ENABLED=true` libera os adaptadores
      preservados somente para validacao controlada.
- [x] Diagnostico, encerramento e rollback continuam disponiveis no Windows.
- [x] CI obrigatoria cobre Linux; Windows permanece manual e nao bloqueante.
- [x] Testes, seguranca, portabilidade, ambiente e rollback estao documentados.
- [x] Gate local completo, build e instalacao isolada passam.

**Plano**: `docs/planning/TASK-019-linux-stable-runtime-gate.md`.

**Conclusao (2026-09-12)**: 162 testes passaram em Python 3.10, 3.11 e
3.12; cobertura ficou em 87%; Ruff, mypy, build 0.6.2, instalacao isolada,
factory Linux, bandeja e servicos locais foram validados. O wheel preserva os
modulos Windows. A CI remota Linux continua indisponivel pelo bloqueio de
cobranca da conta GitHub e deve ser tratada na decisao de promocao para `main`.

### Task 017 - Despacho nativo nao bloqueante na propria sessao

**Prioridade**: Critica
**Status**: concluida; E2E nativo real aprovado na sessao exata
**Objetivo**: impedir que `codex queue` bloqueie o turno ativo ao enviar para a
propria sessao e evitar falso positivo de atividade antes do hook.

**Criterios de aceite**:

- [x] E2E com marcador exclusivo chega uma unica vez a sessao exata.
- [x] Mensagem identificavel e hook posterior confirmam o processamento no alvo.
- [x] Tentativa anterior foi reclassificada como inconclusiva depois que o
      usuario informou ter digitado manualmente o `continue` observado.
- [x] A propria sessao usa processo destacado no Linux e no Windows.
- [x] `dispatch_started` nao grava `observation:automation:continue` nem altera
      `last_activity_at`.
- [x] Bandeja nao bloqueia enquanto o Codex recebe a mensagem.
- [x] CLI oferece `--detach` e `--no-detach` para diagnostico.
- [x] Gate completo, wheel e instalacao isolada passam.
- [x] Trabalho funcional e integrado localmente em `develop`.

**Plano**: `docs/planning/TASK-017-native-self-queue.md`.

**Conclusao (2026-09-12)**: uma unica execucao autorizada retornou
`dispatch_started`; o marcador exclusivo apareceu uma vez como mensagem de
usuario na sessao `019f5691-c118-7370-a205-94cfde0a93d7`, sem digitacao humana,
e o hook `UserPromptSubmit` 2607 foi registrado em seguida para a mesma sessao.
Nao houve retry nem processo `codex queue` remanescente.

## Concluida em 2026-09-11

### Task 018 - Guia de uso para humanos e AI-workers

**Prioridade**: Alta
**Status**: concluida e integrada localmente em `develop`
**Objetivo**: oferecer uma referencia unica para seres humanos, AI-workers e
adaptadores utilizarem o monitor como ferramenta sem superestimar evidencias.

**Criterios de aceite**:

- [x] Guia cobre instalacao, controles, bandeja e fluxos humanos.
- [x] Guia cobre `start`, hooks, `touch`, perguntas, `continue` e `finish` para
      AI-workers.
- [x] Existe contrato para wrappers, MCP e function calling.
- [x] Estados `dry-run`, `dispatch_started`, `input_emitted`, hook e
      `delivery_confirmed` possuem limites explicitos.
- [x] E2E nativo exige marcador exclusivo e distingue `prossiga` manual de
      `continue` automatizado.
- [x] Registro anterior foi corrigido para tentativa inconclusiva.
- [x] AGENTS, READMEs, indice, seguranca e guias relacionados apontam para a
      nova norma.
- [x] Gate completo passa com 152 testes e 86% de cobertura.
- [x] Commit `c4197fe` foi integrado em `develop` pelo merge `aab9f4c`.

**Guia**: `docs/USO-COMO-FERRAMENTA.md`.

### Task 016 - Bandeja do sistema e entrada nativa do Codex

**Prioridade**: Alta
**Status**: concluida em `develop`; promocao para `main` aguarda os gates Linux
da Task 019; a validacao Windows foi reclassificada como experimental
**Objetivo**: permitir que usuario e AI-worker controlem autorizacoes de
automacao em uma bandeja e enviem texto para uma sessao exata do Codex sem
ocupar mouse ou teclado.

**Criterios de aceite**:

- [x] Transporte nativo usa `codex queue` sem shell ou automacao fisica.
- [x] `continue` seleciona transporte nativo ou fallback GUI explicitamente.
- [x] CLI e bandeja compartilham uma politica persistente fora do repositorio.
- [x] Menu da bandeja oferece habilitar automacao, responder mensagem e sair.
- [x] Preferencias permitem habilitar ou desabilitar cada ferramenta.
- [x] O compositor envia localmente ou a endpoint remoto autenticado.
- [x] Testes e documentacao cobrem seguranca, portabilidade e operacao.

**Plano**: `docs/planning/TASK-016-system-tray-native-input.md`.

### Task 012 - Adaptadores operacionais para Windows

**Prioridade**: Alta
**Status**: implementacao preservada como experimental; CI real pendente e
nao bloqueante para a release Linux da Task 019
**Objetivo**: oferecer no Windows as integracoes locais que antes existiam
somente no Linux, preservando os mesmos protocolos, banco e regras de alerta.

**Criterios de aceite**:

- [x] Uma Abstract Factory seleciona automaticamente a familia Linux ou Windows.
- [x] O dispatcher Windows captura e revalida uma unica janela visivel por
      identificador e titulo antes de clicar, digitar e pressionar Enter.
- [x] O alarme Windows possui duracao maxima, deduplicacao, identidade de
      processo e interrupcao manual sem depender de `/proc` ou GNU `timeout`.
- [x] O monitor e o observer de respostas podem ser registrados no Task
      Scheduler para iniciar no logon do usuario.
- [x] Comandos Linux existentes continuam compativeis.
- [x] A CLI oferece comandos portateis para instalar e remover execucao
      continua, alem dos comandos legados de systemd.
- [x] O menu interativo informa e usa a integracao da plataforma atual.
- [ ] A CI executa testes em Linux e Windows com Python suportado.
- [x] README, arquitetura, portabilidade, seguranca, rollback, decisoes e
      changelog documentam a implementacao.
- [x] Testes, cobertura, lint, tipos, build e verificacao de diff passam.

**Plano**: `docs/planning/TASK-012-windows-platform-adapters.md`.

**Checkpoint experimental**: os runs `31540396474` e `34660530783` nao iniciaram
nenhum job porque a conta GitHub esta bloqueada por problema de cobranca. O
segundo run foi criado pelo push de `develop` em 2026-09-11 e repetiu o mesmo
resultado nos seis jobs. A validacao Windows permanece pendente ate um run real
em `windows-latest` passar, mas nao bloqueia a release Linux 0.6.2.

## Concluidas

### Task 015 - E2E local do comando continue

**Prioridade**: Alta
**Status**: concluida
**Objetivo**: validar, com autorizacao explicita, que o comando integrado
captura uma unica janela do Codex, aguarda o delay padrao, envia `continue` e
registra evidencia posterior de atividade.

**Criterios de aceite**:

- [x] Nao existe pergunta remota nem outra execucao de continuidade pendente.
- [x] O dry-run confirma mensagem, delay, worker, projeto e alvo esperados.
- [x] A janela configurada possui uma unica correspondencia visivel.
- [x] A execucao real termina com `input_emitted` sem retry automatico.
- [x] `continue` aparece como nova entrada no Codex GUI.
- [x] Um hook posterior confirma atividade do mesmo worker.
- [x] Evidencias e resultado final ficam registrados nesta tarefa.

**Conclusao (2026-09-11)**: a janela unica `ChatGPT` foi capturada no X11, o
delay padrao de 60 segundos terminou e `continue` apareceu nesta tarefa. O
banco registrou `observation:automation:continue` as `00:25:44` e
`observation:codex:UserPromptSubmit` as `00:25:45`, no mesmo worker, confirmando
a retomada sem retry automatico.

### Task 014 - Orientacao para respostas Discord invalidas

**Prioridade**: Alta
**Status**: concluida
**Objetivo**: orientar no proprio Discord o usuario autorizado quando houver
pergunta dentro do prazo, mas sua mensagem nao estiver vinculada ou nao puder
ser lida.

**Criterios de aceite**:

- [x] Mensagem autorizada sem resposta direta recebe instrucao para usar
      **Responder**.
- [x] Conteudo ocultado pelo Discord recebe orientacao sobre
      `Message Content Intent`.
- [x] Bots, webhooks, usuarios nao autorizados e ausencia de pergunta pendente
      nao produzem lembrete.
- [x] Cada mensagem invalida causa no maximo uma tentativa, sem loop ou retry
      automatico.
- [x] Respostas validas e a protecao da GUI permanecem inalteradas.
- [x] Testes, documentacao, build e instalacao local passam.
- [x] E2E real confirma a orientacao e a resposta valida depois de habilitar
      `Message Content Intent`.

**Plano**: `docs/planning/TASK-014-discord-reply-guidance.md`.

**Conclusao (2026-09-10)**: `Message Content Intent` confirmado pela flag
`524288`. O fluxo orientou uma referencia incorreta e aceitou a resposta direta
seguinte, concluindo em `delivery_confirmed` sem retry ou falha GUI.

### Task 013 - Hardening operacional e E2E Discord-Codex

**Prioridade**: Critica
**Status**: concluida
**Objetivo**: impedir tempestade de reinicios do observer em falhas persistentes
e validar o fluxo real de pergunta, resposta correlacionada e entrega no Codex
GUI.

**Criterios de aceite**:

- [x] O reply observer limita reinicios sem alterar a recuperacao do monitor.
- [x] O gate de qualidade local passa integralmente.
- [x] Wheel atualizado e servicos reinstalados sao validados.
- [x] E2E Discord-Codex alcanca `delivery_confirmed` sem retry automatico.
- [x] Workers historicos sao reconciliados conforme decisao do usuario.
- [x] Evidencias, rollback e dependencias externas ficam documentados.

**Plano**: `docs/planning/TASK-013-operational-hardening-and-e2e.md`.

**Conclusao (2026-09-10)**: a resposta autorizada `MANTER AMBOS` foi entregue
e confirmada por hook. Os workers historicos de AmaralAgenda e Vinterholm
permanecem ativos conforme a decisao do usuario.

### Task 011 - Duracao limitada do alarme vermelho

**Prioridade**: Critica
**Status**: concluida
**Objetivo**: garantir que cada disparo sonoro vermelho termine
automaticamente, mesmo quando o comando configurado usa loop continuo.

**Criterios de aceite**:

- [x] Existe duracao maxima configuravel com padrao seguro.
- [x] Comando em loop termina automaticamente.
- [x] Estado e processo sao limpos depois do limite.
- [x] Parada manual continua disponivel.
- [x] Documentacao e testes cobrem o comportamento.

### Task 010 - Alerta vermelho unico por episodio

**Prioridade**: Critica
**Status**: concluida
**Objetivo**: impedir mensagens vermelhas repetitivas durante o mesmo periodo
continuo de inatividade e rearma-las somente apos atividade valida.

**Criterios de aceite**:

- [x] Primeiro vermelho e enviado normalmente.
- [x] Verificacoes seguintes permanecem silenciosas no mesmo episodio.
- [x] Nova atividade rearma o alerta vermelho.
- [x] Repeticao configuravel de amarelo e laranja continua funcionando.
- [x] Documentacao e testes refletem a politica.

### Task 009 - Interrupcao segura do alarme

**Prioridade**: Critica
**Status**: concluida
**Objetivo**: impedir alarmes locais interminaveis sem controle e processos
zumbis.

**Criterios de aceite**:

- [x] O processo do alarme e identificado sem armazenar o comando em texto.
- [x] Um alarme ativo impede o inicio de duplicata.
- [x] `stop-alarm` oferece parada normal e fallback forcado.
- [x] PID reutilizado ou estado obsoleto nao sinaliza processo incorreto.
- [x] O processo filho e coletado com `wait()`.
- [x] CLI, menu, documentacao e testes cobrem a interrupcao.

### Task 008 - UX de comandos para AI-workers

**Prioridade**: Alta
**Status**: concluida
**Objetivo**: permitir que outra IA opere o monitor por um comando de terminal
estavel, com identidade explicita de projeto e protocolo documentado.

**Criterios de aceite**:

- [x] `ai-presence` pode ser exposto no `PATH` sem alias interativo.
- [x] `AGENTS.md` define regras operacionais e de seguranca.
- [x] O protocolo documenta `start`, hooks, `touch`, perguntas e `finish`.
- [x] Monitor, observer de respostas e dispatcher GUI sao diferenciados.
- [x] A limitacao de titulos de abas do terminal esta documentada.
- [x] Linux e Windows possuem limites de portabilidade explicitos.
- [x] Abstract Factory foi adiada ate existir um adaptador Windows concreto;
      a Task 012 implementa essa segunda familia.

### Task 007 - Unificacao com o comando de continuidade

**Prioridade**: Alta
**Status**: concluida
**Objetivo**: incorporar ao AI Presence Monitor o envio programado da mensagem
`continue` para o Codex GUI, eliminar a necessidade de executar o projeto
`mouse-control-clicker` separadamente e organizar o pacote no layout `src/`.

**Criterios de aceite**:

- [x] Existe um unico pacote e uma unica CLI para monitoramento e continuidade.
- [x] A mensagem padrao e `continue` e o atraso padrao e 60 segundos.
- [x] O alvo GUI e validado sem selecionar silenciosamente uma janela ambigua.
- [x] O envio oferece `--dry-run`; Linux preserva o clipboard e Windows nao o
      altera.
- [x] Depois de uma emissao GUI bem-sucedida, um worker ja ativo recebe uma
      observacao auditavel de automacao.
- [x] No Protocolo 2, essa observacao sincroniza `last_activity_at` e reinicia
      a contagem de inatividade, evitando alerta falso logo apos `continue`.
- [x] Agendamento, `dry-run`, falha GUI e worker inativo nao atualizam
      `last_activity_at`.
- [x] No Protocolo 1, `continue` nao atualiza `last_signal_at` nem substitui o
      heartbeat publico obrigatorio.
- [x] Um hook posterior continua sendo a evidencia de que o Codex retomou
      atividade depois da entrada automatizada.
- [x] O menu interativo oferece o mesmo recurso.
- [x] O pacote usa layout `src/` com importacoes, hooks e scripts corrigidos.
- [x] O `.env` e o banco existentes permanecem compativeis e intocados.
- [x] Testes, cobertura, lint, tipos, wheel e instalacao isolada passam.
- [x] O projeto antigo nao e necessario para executar o fluxo integrado.
- [x] O projeto antigo permanece intacto; retirada ou arquivamento dependem de
      aprovacao explicita.

### Task 006 - Respostas remotas Discord para Codex GUI

**Prioridade**: Alta
**Status**: concluida
**Objetivo**: correlacionar perguntas e respostas autorizadas no Discord e
entregar a resposta na janela exata do Codex GUI como fallback opcional.

**Criterios de aceite**:

- [x] Pergunta e resposta persistidas e correlacionadas no SQLite.
- [x] Observer aceita somente resposta direta de usuario autorizado.
- [x] Entrega GUI desativada por padrao e sem selecao ambigua de janela.
- [x] Estados `input_emitted` e `delivery_confirmed` auditaveis.
- [x] CLI, configuracao, seguranca e rollback documentados.
- [x] Testes automatizados e cobertura total >= 80%.

### Task 001 - Observer de hooks do Codex

**Prioridade**: Alta  
**Status**: concluida  
**Objetivo**: registrar evidencias locais de atividade do Codex por hooks, para que o Protocolo 2 alerte por ausencia real de atividade e nao apenas por ausencia de `touch` manual.

**Criterios de aceite**:

- [x] Hook recebe JSON do Codex via `stdin`.
- [x] Hook grava atividade no SQLite sem enviar notificacoes diretamente.
- [x] Hook nao bloqueia o Codex em caso de erro recuperavel.
- [x] CLI permite testar o hook manualmente.
- [x] Exemplo de `hooks.json` documentado.
- [x] README explica quando usar o observer.
- [x] Testes cobrem parsing, worker padrao e registro no banco.

### Task 002 - Instalador seguro de hooks do Codex

**Prioridade**: Alta  
**Status**: concluida  
**Objetivo**: permitir instalar e remover o hook do AI Presence Monitor em um arquivo `hooks.json` do Codex com backup, idempotencia e validacao.

**Criterios de aceite**:

- [x] Instalar hooks em `~/.codex/hooks.json` ou alvo informado.
- [x] Criar backup antes de modificar arquivo existente.
- [x] Nao duplicar hooks em reinstalacoes.
- [x] Remover somente hooks do AI Presence Monitor.
- [x] Permitir `--dry-run` para inspecionar sem escrever.
- [x] Testes cobrem merge, backup, instalacao e desinstalacao.

### Task 003 - Janela de expediente e repeticao de alertas

**Prioridade**: Alta  
**Status**: concluida  
**Objetivo**: permitir que o monitor cobre presenca apenas durante um intervalo
de expediente e repita alertas amarelos/laranjas enquanto o worker continuar
atrasado.

**Criterios de aceite**:

- [x] `.env` aceita janela de expediente com inicio, fim e timezone.
- [x] Monitor suprime alertas fora do expediente quando configurado.
- [x] Monitor pode repetir amarelo e laranja por intervalo configurado.
- [x] SQLite guarda `last_alert_at` para controlar repeticao.
- [x] Documentacao explica configuracao e comportamento.
- [x] Testes cobrem janela comum, janela noturna, supressao e repeticao.

## Backlog

- Projetar o adapter live somente quando as sessoes Codex puderem ser
  hospedadas em endpoint compartilhado autenticado; manter desabilitado ate
  passar isolamento e E2E de sessao exata.

## Concluida em 2026-07-27

### Task 004 - Portabilidade e reutilizacao

**Prioridade**: Alta
**Status**: concluida
**Objetivo**: permitir instalar o monitor como pacote, reutiliza-lo em outros
projetos e isolar workers por projeto ou sessao sem caminhos fixos desta maquina.

**Criterios de aceite**:

- [x] Wheel instalavel e comandos de console funcionais.
- [x] Configuracao e banco independentes do diretorio de execucao.
- [x] Hook portatil e compativel com instalacoes antigas.
- [x] Escopos global, projeto e sessao testados.
- [x] Servico systemd de usuario gerado de forma idempotente.
- [x] Documentacao e rollback atualizados.

## Concluida em 2026-07-27

### Task 005 - Cobertura e revalidacao

**Prioridade**: Alta
**Status**: concluida
**Objetivo**: elevar a cobertura total para pelo menos 80% e repetir toda a
validacao de portabilidade.

**Criterios de aceite**:

- [x] Cobertura total sem omissoes >= 80%.
- [x] CLI, menu interativo e notificadores com fluxos positivos e de erro.
- [x] Matriz Python 3.10-3.12 aprovada.
- [x] Wheel e integracoes locais revalidados.
