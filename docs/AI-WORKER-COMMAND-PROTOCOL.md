# Protocolo de Comandos para AI-workers

## Objetivo

For scoped feature configuration and mandatory completion/disable reports, use
[Agent Automation Tools](AGENT-AUTOMATION-TOOLS.md). `finish` and explicit
automation-disable commands now require `-m/--message`; do not run older examples
without adding an explicit reason. Feature enable/configure belongs to the
current-project agent tool; global and transport permission changes remain human
actions. Inspect exit status even when local stopping succeeds.

Este documento define como uma IA de programacao deve operar o AI Presence
Monitor por comandos deterministas de terminal. O monitor acompanha workers,
projetos e atividade registrada. Ele nao monitora uma aba de terminal pelo
texto exibido no cabecalho.

Para um Codex trabalhando no AmaralAgenda, a identidade recomendada e derivada
do caminho absoluto do projeto:

```text
notebook-josue:codex:project=AmaralAgenda-23813ab6
```

O nome pode variar em outra maquina porque o hash inclui o caminho absoluto.
Por isso, a IA deve informar `--project` e nao gravar o ID derivado em scripts.

## Descoberta do Comando

No Linux:

```bash
command -v ai-presence
ai-presence --help
```

Fallback Linux quando o comando nao estiver no `PATH`:

```bash
"$HOME/.local/share/ai-presence-monitor/venv/bin/ai-presence" --help
```

Preflight somente leitura:

```bash
ai-presence --version
ai-presence schema-status --json
ai-presence doctor --json --strict
```

Uma IA pode executar esses comandos sem autorizacao para input porque eles nao
enviam mensagens, notificam, alarmam, criam banco ou aplicam migracao. Codigo
nao zero deve ser relatado; nao execute `init` ou uma futura atualizacao para
ocultar o aviso sem revisar a causa.

Uma IA pode executar o preflight transacional em dry-run com wheels locais ja
fornecidos pelo operador:

```bash
ai-presence --dry-run upgrade \
  --package /caminho/absoluto/novo.whl \
  --rollback-package /caminho/absoluto/instalado.whl \
  --json
```

Ela nao deve acrescentar `--authorize-once`, executar `rollback-upgrade`,
restaurar banco ou reiniciar a bandeja sem autorizacao humana explicita para a
operacao. Resultado falho ou incerto deve ser reportado com o manifesto e nao
repetido automaticamente. O contrato completo esta em
[TRANSACTIONAL-UPGRADE.md](TRANSACTIONAL-UPGRADE.md).

No Windows, a instalacao Python cria `ai-presence.exe` dentro de
`%LOCALAPPDATA%\ai-presence-monitor\venv\Scripts`. Um alias de shell nao e o
mecanismo principal porque aliases geralmente nao sao carregados por
subprocessos, hooks, CI ou servicos.

## Variaveis do Turno

Antes dos comandos, a IA deve obter a raiz real do projeto:

```bash
PROJECT="$(git rev-parse --show-toplevel 2>/dev/null || pwd -P)"
TASK="descricao curta da tarefa"
```

O caminho deve identificar o projeto em que a IA esta trabalhando, nao o
checkout do AI Presence Monitor.

## Maquina de Estados

Global task automation now gates every project's automated continuation.
`ai-presence control disable task-automation` pauses all projects while
preserving their saved preferences. A profile remains disabled after global
re-enable if its own permission is off. `control show --profile WORKER_ID
--json` reports `effective_task_automation_enabled`. Do not infer permission
from an enabled rule checkbox alone. Explicit `continue --authorize-once` does
not bypass the global pause. Native input already dispatched cannot be recalled.

```text
idle --start-task--> active --hooks/touch--> active --finish--> idle
```

`PRESENCE_CODEX_AUTO_START=false` exige `start-task` explicito. Isso impede que
qualquer evento incidental do Codex reative um worker encerrado.

### 1. Inicio

Execute uma vez depois de aceitar a tarefa:

```bash
ai-presence start-task \
  --project "$PROJECT" \
  --protocol protocol2 \
  --task "$TASK" \
  --message "Codex iniciou a tarefa"
```

`start-task` exige o rotulo, registra o worker e publica no canal de ponto. Em
seguida, confirme o estado que alimenta **Automation Controls**:

```bash
ai-presence task-status --project "$PROJECT" --json
```

O resultado deve mostrar o `task` esperado, `status=active` e
`automation_profile_visible=true`. Nao repita `start-task` como heartbeat. Se o
rotulo estiver incorreto, corrija-o sem gerar atividade artificial:

```bash
ai-presence set-task \
  --project "$PROJECT" \
  --task "$TASK" \
  --message "rotulo da tarefa corrigido"
```

`set-task` preserva os relogios de sinal/atividade, alertas, status e ultima
mensagem; ele grava somente o novo rotulo e um evento de auditoria.

### 2. Durante o Trabalho

Os hooks `SessionStart`, `UserPromptSubmit`, `PreToolUse`, `PostToolUse` e
`Stop` registram observacoes silenciosas. Hooks reconhecidos tambem registram
um fato diagnostico curto e com TTL. Esse segundo registro nao atualiza os
relogios dos protocolos. Com hooks funcionando, a IA nao precisa executar
`touch` em cada comando.

Quando os hooks estiverem indisponiveis, registre somente atividade real:

```bash
ai-presence touch \
  --project "$PROJECT" \
  --protocol protocol2 \
  --task "$TASK" \
  --message "checkpoint de trabalho concluido"
```

Nao execute `touch` apenas porque um temporizador expirou. O objetivo e reduzir
falsos positivos sem criar presenca artificial sem trabalho correspondente.

Quando a tarefa atribuida exigir observacao dos limites Codex, execute uma
leitura estruturada para o worker ja iniciado:

```bash
ai-presence observe-codex-limits \
  --project "$PROJECT" \
  --session SESSAO_EXATA
```

O modo padrao e one-shot. Use `--watch` somente quando o observer continuo for
parte explicita da tarefa; ele revalida o worker a cada poll e encerra depois
de `finish`. O comando consulta apenas `account/rateLimits/read` e nao atualiza
presenca, diagnostica a causa final, notifica, toca alarme ou envia input.

Uma regra de prompt com **Require available Codex usage** e processada pelo
servico dedicado `prompt-rule-observer`, inclusive depois de `finish` ou de uma
espera de cinco horas/uma semana. O servico somente consulta o Codex quando
existe regra habilitada e vencida, e aceita `usage_available` do mesmo worker e
sessao, com TTL valido e observado depois do vencimento. O AI-worker nao deve
fabricar evidencia, remover o gate nem substituir estado ausente ou
desconhecido por disponibilidade presumida.

Para gatilhos de atividade ou inatividade, o mesmo servico observa o ultimo
relogio real do protocolo, cria o prazo no evento escolhido e continua sem
consultar a conta ate esse prazo vencer. Um `finish` real atualiza esse relogio e deixa o
worker `idle`, suprimindo alertas, mas uma regra explicitamente armada continua
sua contagem independente.

Instalacao Linux feita pelo operador humano:

```bash
ai-presence install-background-service --component prompt-rule-observer
systemctl --user daemon-reload
systemctl --user enable --now ai-presence-prompt-rule-observer.service
```

O mesmo servico processa a aba humana **Availability recovery**, mas ela e um
mecanismo independente de Prompt Rules. Um AI-worker nao pode habilitar,
rearmar nem redirecionar essa regra. O envio exige uma transicao agregada de
indisponivel para disponivel, `task-automation`, entrada nativa e uma nova
validacao read-only da sessao exata. O worker precisa estar ativo e manter um
rotulo de tarefa aceita. `finish` muda a regra para `paused_idle`, cancela a
transicao pendente e exige um novo `start-task` seguido por novo ciclo de
indisponibilidade. Disponibilidade inicial, inatividade e estado desconhecido
nao autorizam entrada. `waiting_for_session` nao autoriza fallback GUI; falha
ou incerteza de transporte nao deve ser repetida.

Uma IA pode consultar a trilha sanitizada sem alterar regras ou presenca:

```bash
ai-presence dispatch-audit --profile WORKER_ID --limit 20 --json
```

O comando nao retorna texto de prompt nem ID bruto da sessao. Estado de
transporte preliminar nao autoriza declarar E2E; exija `confirmed` e, para uma
prova formal, marcador exclusivo que o usuario nao digitou.

Para coletar evidencias locais no Linux:

```bash
ai-presence observe-linux-state \
  --project "$PROJECT" \
  --session SESSAO_EXATA \
  --process-pid PID_EXATO \
  --expected-process-name codex \
  --service ai-presence-monitor.service
```

Rede e energia sao incluidas por padrao. PID e servicos devem ser confirmados
explicitamente; nunca selecione o primeiro processo com nome semelhante. Um
default route nao prova acesso a Internet, e retomada de suspensao exige duas
amostras no mesmo `--watch`. O observer registra fatos com TTL, nao atualiza
presenca e nao autoriza diagnostico, alerta ou recuperacao.

Quando a tarefa atribuida incluir correlacao de causa, execute uma leitura
one-shot. Use a sessao exata para impedir mistura entre sessoes atuais:

```bash
ai-presence --dry-run diagnose \
  --project "$PROJECT" \
  --session SESSAO_EXATA \
  --json

ai-presence diagnose \
  --project "$PROJECT" \
  --session SESSAO_EXATA
```

`diagnose` deriva a severidade do relogio do protocolo e aplica no maximo uma
transicao: abrir, atualizar, resolver ou nenhuma. Evidencia insuficiente deve
resultar em `unexplained_inactivity`, nao em uma causa inventada. A IA nao deve
usar o incidente como autorizacao para notificar, alarmar, reenviar input ou
recuperar a sessao; essas integracoes permanecem em fases separadas.

Quando a tarefa atribuida incluir a notificacao do incidente, a IA deve
inspecionar primeiro o payload sem efeitos:

```bash
ai-presence --dry-run notify-diagnostic-incident \
  --project "$PROJECT" \
  --session SESSAO_EXATA \
  --json
```

O comando real produz uma mensagem externa no Discord. Uma IA so pode
executa-lo quando a tarefa ou a autorizacao do usuario incluir esse envio:

```bash
ai-presence notify-diagnostic-incident \
  --project "$PROJECT" \
  --session SESSAO_EXATA \
  --json
```

`delivered` confirma a resposta do webhook e atualiza o incidente.
`deduplicated` significa que a mesma combinacao de incidente, causa, confianca
e severidade ja foi tentada e nao autoriza novo envio. `rejected`, `uncertain`
ou uma tentativa interrompida tambem bloqueiam retry automatico. A IA deve
relatar o estado sem usar Telegram, alarme, telefonia, input do Codex ou outro
canal como fallback.

Quando a tarefa incluir recuperacao, a IA deve executar somente o dry-run sem
autorizacao adicional:

```bash
ai-presence --dry-run recover-diagnostic-incident \
  --project "$PROJECT" \
  --json
```

A forma real e uma acao de input separada e exige autorizacao explicita do
usuario para uma unica invocacao:

```bash
ai-presence recover-diagnostic-incident \
  --project "$PROJECT" \
  --authorize-once \
  --json
```

A IA nao deve inferir essa autorizacao de `task-automation`, de uma notificacao
Discord entregue ou de uma autorizacao anterior. `would_dispatch` nao e prova
de envio. `dispatch_started`, `input_emitted`, `uncertain` e `pending` nao
autorizam repeticao e nao comprovam que o Codex processou `continue`. A IA deve
aguardar um hook posterior da mesma sessao e executar novamente `diagnose`; nao
deve emitir `touch`, sincronizar presenca, usar GUI/remoto ou resolver o
incidente por conta propria.

### 3. Pergunta ao Usuario

Quando a superficie do Codex oferecer entrada nativa do usuario, prefira esse
mecanismo. Como fallback remoto:

```bash
ai-presence ask-user \
  --project "$PROJECT" \
  --thread SESSAO_EXATA \
  --question "Pergunta objetiva para o usuario"
```

O observer de respostas e um processo separado. Uma resposta so e aceita se
estiver correlacionada com a pergunta e vier de um usuario permitido. Por
padrao, a pergunta salva a sessao exata e o observer usa `codex queue`, sem
mouse ou teclado. Se `--thread` for omitido, zero ou mais de uma sessao recente
do mesmo worker causa falha fechada. `store` e GUI sao alternativas explicitas;
falha nativa nunca autoriza fallback nem retry.

A entrada entregue comeca com
`[AI-PRESENCE-DISCORD-ANSWER:ID_DA_PERGUNTA]`. Esse envelope e gerado pelo
monitor, nao pelo usuario, e permite correlacionar a resposta recebida com o
registro auditavel e com a sessao exata. O texto humano permanece na linha
seguinte.

Quando uma resposta ou resultado do agente deve aparecer no historico local da
bandeja, publique-a explicitamente a partir do proprio projeto:

```bash
ai-presence publish-agent-message \
  --project "$PROJECT" \
  --session SESSAO_EXATA \
  --text "Resposta ou resultado objetivo para o usuario"
```

`$PROJECT` precisa ser o caminho absoluto do diretorio corrente e `start` deve
ter criado o worker. O comando nao aceita perfil arbitrario nem infere texto a
partir de hooks. Quando respostas remotas estao habilitadas, a publicacao e
persistida primeiro e espelhada no canal Discord configurado. Falha ou incerteza
do webhook fica auditavel e nunca autoriza repeticao automatica. Perguntas de
`ask-user` e respostas Discord correlacionadas aparecem no mesmo transcript.

Para consultar o proprio historico:

```bash
ai-presence conversations --project "$PROJECT" --session SESSAO_EXATA
ai-presence messages --project "$PROJECT" --session SESSAO_EXATA \
  --conversation ID_DA_CONVERSA
```

### 4. Continuidade

`continue` envia entrada a uma sessao Codex. Por padrao, usa `codex queue` sem
controlar mouse ou teclado; X11/Win32 e apenas fallback. Ele nao e necessario
para registrar atividade comum:

```bash
ai-presence control show --profile WORKER_ID
ai-presence --dry-run continue --project "$PROJECT" --thread SESSAO_EXATA
ai-presence continue --project "$PROJECT"
```

Use o comando real somente quando `task-automation` estiver habilitado ou o
usuario tiver autorizado `--authorize-once`, e depois de aplicar a
[norma de acionamento](CONTINUE-CODEX.md#norma-de-acionamento-pela-ia). Em
resumo: a etapa atual deve estar concluida, a proxima tarefa precisa ser
concreta e nao pode existir pergunta, bloqueio ou outra execucao pendente.

Uma emissao sincrona bem-sucedida pode atualizar `last_activity_at` de um
worker ativo no Protocolo 2. Ao enviar para a propria sessao, a CLI retorna
`dispatch_started` sem atualizar o monitor; somente o hook posterior registra
atividade. Falha, cancelamento, dry-run e worker inativo tambem nao atualizam o
monitor. Nenhum estado inicial prova que o Codex processou a mensagem.

Na ausencia de `PRESENCE_CODEX_THREAD_ID`, o comando real pode inferir a sessao
do hook mais recente do mesmo worker. Nunca escolha outra sessao para contornar
uma falha. Consulte [SYSTEM-TRAY-NATIVE-INPUT.md](SYSTEM-TRAY-NATIVE-INPUT.md).

A bandeja possui regras humanas persistentes de prompt por `worker_id`. Elas
podem ser one-shot ou repetitivas e usar atraso desde a ativacao, desde a
ultima atividade real ou desde os pontos amarelo, laranja e vermelho do
protocolo. Regras por evento aceitam atraso zero. Repeticoes sao limitadas e
ficam pausadas ate
um hook posterior da mesma sessao exata. Um AI-worker pode consultar o estado
sanitizado por `control show --profile WORKER_ID`, mas nao deve armar,
postergar, remover ou editar regras em nome do usuario.

Os unicos comandos de mutacao de perfil permitidos a um AI-worker sao:

```bash
ai-presence disable-current-automation
ai-presence disable-current-prompt-rules
```

Ele deriva o worker exclusivamente do diretorio corrente, do escopo configurado
e, quando aplicavel, da sessao presente no ambiente. Nao aceita identificador de
outro perfil. `control enable`, `control disable` e `control target` com
`--profile` sao proibidos e rejeitados. Desabilitar a automacao suspende todos
os agendamentos sem apagar seus campos. Desabilitar somente as regras cancela
seus vencimentos e estados pendentes, preserva a configuracao e nao altera
`task-automation`; o humano pode rearma-las pela bandeja e o agente pode usar
`agent-control` somente no proprio projeto. As permissoes superiores continuam
sob controle humano. O vencimento,
o vermelho e o timer nao sao heartbeat nem evidencia de trabalho; somente
atividade real observada por hook cumpre esse papel.

No fallback GUI, uma aba do GNOME Terminal nao e uma janela X11 independente. O nome da aba pode
nao aparecer no titulo da janela e, nesse caso, nao serve como alvo seguro para
`xdotool`.

No Windows, o alvo e uma janela superior Win32 e `--window-id` recebe o
`MainWindowHandle`, nao o PID. Em ambas as plataformas, prefira um padrao de
titulo unico e estavel.

### 5. Encerramento

Execute uma vez quando o trabalho solicitado terminar:

```bash
ai-presence finish \
  --project "$PROJECT" \
  --protocol protocol2 \
  --task "$TASK" \
  --message "Codex concluiu a tarefa"
```

Nao use `finish` para pausas curtas se a tarefa continua sob responsabilidade
do mesmo worker.

## Integracao Git por Sessao

Ao terminar cada sessao de implementacao:

1. execute os gates aplicaveis e revise o diff;
2. crie um commit na branch da tarefa;
3. integre trabalho funcional e validado em `develop`;
4. promova `develop` para `main` somente quando todos os requisitos de
   publicacao, testes de integracao e dependencias externas obrigatorias
   estiverem concluidos;
5. registre bloqueios no plano ou em `docs/TASKS.md`, sem declarar a versao
   pronta para publicacao.

Uma suite local aprovada nao substitui um E2E real exigido pelo plano nem uma
CI de plataforma que ainda nao executou. Commit e promocao de branch devem
preservar o historico; nunca descarte alteracoes do usuario para obter um
worktree limpo.

## Comandos de Diagnostico

Estes comandos nao controlam a GUI:

```bash
ai-presence status
ai-presence stop-alarm
systemctl --user status ai-presence-monitor.service
journalctl --user -u ai-presence-monitor.service -n 100 --no-pager
```

Se houver um alarme audivel, a IA pode executar `ai-presence stop-alarm`
imediatamente. Essa operacao nao exige autorizacao adicional porque apenas
interrompe um processo de alarme previamente iniciado pelo monitor.

O monitor e o observer de respostas sao componentes diferentes:

| Componente | Funcao |
|---|---|
| hooks do Codex | registram evidencia local de atividade |
| monitor | avalia atrasos e envia alertas |
| observer de respostas | consulta o Discord e processa respostas |
| politica diagnostica | envia no maximo um POST por chave semantica reservada |
| transporte nativo | enfileira texto em uma sessao exata com `codex queue` |
| dispatcher GUI | fallback opcional de mouse e teclado |

`observer nao instalado` significa que a unidade systemd do Linux ou a tarefa
`AI Presence Reply Observer` do Windows ainda nao foi instalada. Isso nao
impede o monitor de alertas nem os hooks de funcionar.

## Codigos de Saida

- `0`: comando concluido;
- valor diferente de zero: falha de configuracao, transporte ou operacao.

A IA deve verificar o codigo de saida e relatar o erro. Nao deve repetir
automaticamente nenhum envio com resultado incerto.

`dispatch_started` com codigo zero significa apenas que o processo destacado
foi criado. A IA deve encerrar o turno e aguardar evidencia posterior, sem
executar novo envio nem `touch` para fabricar confirmacao. Hook isolado prova
atividade, nao autoria; testes E2E exigem o marcador exclusivo definido em
[USO-COMO-FERRAMENTA.md](USO-COMO-FERRAMENTA.md).

## Linux e Windows

Para preparar outro computador, um AI-worker deve seguir
[INSTALL-LINUX.md](INSTALL-LINUX.md), verificar `SHA256SUMS` e
`release-manifest.json` e nunca improvisar uma instalacao a partir do checkout.
O contrato de compatibilidade esta em [SUPPORT.md](SUPPORT.md).

O nucleo, SQLite e a CLI Python sao portateis. `pip` gera um launcher apropriado
para cada sistema:

- Linux: `venv/bin/ai-presence`;
- Windows: `venv\Scripts\ai-presence.exe`.

Desde a versao 0.6.2, somente Linux e um runtime suportado. A implementacao
Windows foi preservada, mas fica desabilitada por padrao. Um AI-worker nao deve ativar
`PRESENCE_EXPERIMENTAL_WINDOWS_ENABLED=true` sem autorizacao explicita para uma
validacao controlada.

Uma Abstract Factory seleciona os adaptadores operacionais sem alterar os casos
de uso:

| Capacidade | Linux atual | Windows |
|---|---|---|
| processo continuo | systemd de usuario | Task Scheduler do usuario |
| entrada nativa Codex | `codex queue` | `codex queue.exe` |
| controle GUI | X11, `xdotool`, `xclip` | API Win32 e `SendInput` |
| alarme limitado | GNU `timeout` e `/proc` | runner e `taskkill /T /F` |
| CLI e banco | suportado | experimental com opt-in |

Use os comandos portateis `install-background-service` e
`uninstall-background-service`; a factory escolhe systemd ou Task Scheduler. A
logica dos Protocolos 1 e 2 permanece compartilhada. No Windows, instalacao e
operacao exigem o opt-in; ajuda e recuperacao permanecem acessiveis sem ele.

## Instrucao para Outro Codex

Use esta orientacao no prompt inicial:

```text
Leia AGENTS.md, docs/USO-COMO-FERRAMENTA.md e
docs/AI-WORKER-COMMAND-PROTOCOL.md do projeto ai-presence-monitor. Use
ai-presence com --project apontando para a raiz deste projeto. Registre start
ao iniciar, confie nos hooks durante o trabalho e registre finish somente ao
concluir. Prefira entrada nativa e nao execute automacao de continuidade ou
fallback GUI sem autorizacao. Em E2E, use marcador exclusivo e nunca atribua
uma mensagem ao transporte apenas porque ocorreu um hook posterior.
```
