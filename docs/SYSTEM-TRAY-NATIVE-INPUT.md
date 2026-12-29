# Bandeja do Sistema e Entrada Nativa do Codex

## Resultado

A interface atual oferece duas formas de enviar texto ao Codex:

1. **entrada nativa**, por `codex queue`, sem mover mouse, usar teclado ou
   alterar clipboard;
2. **fallback GUI**, pelos adaptadores X11 ou Win32 existentes, somente quando
   estiver explicitamente habilitado.

A entrada nativa e a opcao recomendada. O Codex CLI instalado precisa expor o
comando `queue`. Na versao local `0.154.0`, ele recebe um UUID ou nome exato de
sessao e tambem pode se conectar a um app-server remoto.

`app-server`, `remote-control` e seus formatos ainda aparecem como recursos
experimentais no proprio Codex CLI. Atualizacoes do Codex podem mudar esse
contrato; execute os testes secos depois de atualizar o CLI.

## O Que Acontece Sem Mouse e Teclado

O fluxo local e:

```text
usuario, bandeja ou AI-worker
            |
            v
ai-presence -> codex queue --thread SESSAO --message TEXTO
            |
            v
fila da sessao Codex -> proximo hook registra atividade da sessao
```

O texto e passado como um item de uma lista de argumentos a `subprocess`, com
`shell=False` implícito. Ele nao e digitado na janela e nao e interpretado por
Bash, PowerShell ou `cmd.exe`.

Uma saida `dispatch_started` significa somente que o processo destacado foi
criado. `input_emitted` significa que uma chamada sincrona terminou com
sucesso. Um hook posterior comprova atividade da sessao, mas nao identifica
sozinho qual mensagem a originou. Um E2E exige marcador exclusivo. Timeout ou
erro nao produz retry automatico nem troca de transporte.

Quando o alvo coincide com `CODEX_SESSION_ID` ou `CODEX_THREAD_ID`, a CLI usa
automaticamente o despacho destacado para evitar espera circular. A bandeja
sempre usa esse modo para manter seu event loop responsivo.

## Instalar a Bandeja

O toolkit grafico e opcional para que servidores e instalacoes somente CLI nao
recebam uma dependencia grande:

```bash
python -m pip install '/caminho/para/ai-presence-monitor[tray]'
```

Durante desenvolvimento no checkout:

```bash
python -m pip install -e '.[dev,tray]'
```

Verifique a integracao sem manter um icone aberto:

```bash
ai-presence tray --check
```

Inicie a bandeja:

```bash
ai-presence tray
```

O entrypoint dedicado e equivalente:

```bash
ai-presence-tray
```

No bundle Linux 0.10.4 ou mais recente extraido, ou no checkout do projeto, o
launcher executavel da raiz inicia a bandeja como uma unidade transitoria da
sessao grafica e retorna sem prender o terminal:

```bash
./start-tray.sh
```

Ele usa primeiro o `.env` da raiz e depois o arquivo de configuracao do usuario,
valida as dependencias com `tray --check`, evita uma segunda instancia e mostra
uma notificacao quando possivel. O script nao habilita automacao, nao envia
input e nao altera o banco.

O processo precisa permanecer em execucao. **Exit** encerra somente o processo
da bandeja; monitor, hooks e observer de respostas continuam independentes.

### Inicio automatico no Linux Mint

Uma bandeja grafica deve iniciar dentro da sessao do desktop, nao como servico
headless do sistema. No Cinnamon, crie
`$HOME/.config/autostart/ai-presence-tray.desktop` com caminhos absolutos:

```ini
[Desktop Entry]
Type=Application
Version=1.0
Name=AI Presence Monitor
Comment=AI Presence Monitor system tray
Exec="/home/usuario/.local/share/ai-presence-monitor/venv/bin/ai-presence" --env-file "/caminho/absoluto/ai-presence-monitor/.env" tray
TryExec=/home/usuario/.local/share/ai-presence-monitor/venv/bin/ai-presence
Terminal=false
Hidden=false
X-GNOME-Autostart-enabled=true
OnlyShowIn=X-Cinnamon;Cinnamon;GNOME;
```

Proteja o arquivo com modo `600`. O valor de `.env` nao e copiado para o
arquivo; somente o caminho aparece no comando. Valide antes com:

```bash
ai-presence tray --check
```

O autostart entra em vigor no proximo login grafico. Para iniciar na sessao
atual, execute `ai-presence tray` em segundo plano dentro do proprio desktop.
Nao use uma unidade systemd sem acesso ao barramento grafico.

## Menu da Bandeja

O menu de contexto inclui:

- **Enable task automation (global default)**: habilita ou desabilita o default
  herdado por novos perfis; preferencias de um worker sao alteradas no dialogo;
- **Enable desktop notifications**: habilita notificacoes locais deduplicadas;
- **Synchronize devices...**: observa sessoes Codex locais e permite executar
  um unico ciclo criptografado, limitado e explicitamente iniciado pelo usuario;
- **Respond to message...**: abre o compositor e permite escolher este
  computador ou o computador cliente;
- **Stop alarm**: aparece somente enquanto o processo controlado do alarme
  local esta realmente ativo. A parada ocorre fora da thread da interface e a
  opcao desaparece quando o som termina ou e interrompido;
- **Exit**: remove o icone e encerra a bandeja.

Um clique simples no icone abre as preferencias.

**Stop alarm** interrompe apenas a reproducao atual. Ele nao desabilita alertas
vermelhos futuros, nao altera os limites de 15 ou 30 minutos dos protocolos e
nao limpa o episodio de alerta. A identidade do processo continua validada por
PID, instante de inicio e fingerprint do comando, como no comando
`ai-presence stop-alarm`.

### Contraste do Agent Chat

As mensagens do Agent Chat nao herdam mais a cor do texto do tema do desktop.
Mensagens do agente usam texto escuro sobre cinza claro, mensagens humanas usam
texto verde escuro sobre verde claro e a selecao usa texto branco sobre azul
escuro. Os tres pares mantem contraste WCAG AA minimo de 4,5:1 para texto de
tamanho normal, inclusive quando o Linux usa tema escuro.

### Observer de sessoes e sincronizacao manual

O dialogo **Synchronize devices...** usa um Subject/Observer. Enquanto o
dialogo esta aberto, o Subject consulta somente metadados allowlisted pelo
app-server e combina o resultado com os hooks persistidos pelo monitor. Os
observers da GUI recebem uma nova fotografia somente quando ela muda. Preview,
turnos, prompts e conteudo de conversa nao entram nessa fotografia.

Um processo app-server dedicado normalmente classifica historico como
`notLoaded`; por isso o estado **active** exige tambem worker ativo e hook da
sessao exata dentro da janela vermelha do protocolo: 30 minutos no Protocolo 1
e 15 minutos no Protocolo 2. Essa regra evita marcar como ativa uma sessao
antiga somente porque seu worker nao recebeu `finish`.

O botao **Synchronize now** nao sincroniza a sessao selecionada: ele executa um
ciclo por dispositivo para os registros criptografados que ja estiverem no
journal. O clique e a autorizacao daquela invocacao. As senhas da identidade e
do relay sao mascaradas, apagadas dos campos antes da thread iniciar e nunca
gravadas. A janela nao fecha durante o ciclo, evitando interromper uma operacao
parcial. Nenhum timer, pairing, enqueue ou input Codex e ativado.

Para verificar somente a construcao visual, sem sincronizar:

```bash
ai-presence tray --check-sync
```

### Notificacoes do desktop

O checkbox de notificacoes e global, fica acima de **Respond to message...** e
e salvo em `control.json`. Ele inicia desabilitado em configuracoes antigas.
Ao desabilitar ou reabilitar, a bandeja avanca os cursores para o estado atual;
eventos produzidos durante o periodo desabilitado nao sao despejados depois.
Ao reabilitar, o aviso informa quantas perguntas Discord ainda estao pendentes.

Com o recurso ativo, a bandeja observa:

- `start` e `finish` registrados por AI-workers;
- hook `Stop` do Codex, descrito como fim de turno observado;
- alertas amarelo, laranja e vermelho persistidos pelo monitor;
- pergunta Discord pendente, resposta autorizada, transporte de entrada,
  evidencia posterior da sessao, falha de despacho, falha de publicacao e
  expiracao;
- disparo ou falha/incerteza de uma prompt rule.

IDs de eventos e alertas e o ultimo estado de cada pergunta ficam em
`observer_state`, portanto reiniciar a bandeja nao repete avisos consumidos. No
maximo cinco avisos detalhados sao mostrados por ciclo; os demais viram um
resumo. O texto nao inclui prompt, pergunta nem resposta.

`dispatch_started` e `input_emitted` continuam sendo estados de transporte. O
aviso correspondente exige evidencia posterior para falar em atividade e nunca
afirma que a IA interpretou a mensagem. Atualmente respostas de IA sao
observadas diretamente apenas no Codex, pelo hook `Stop`. Outras plataformas
precisam de um adapter que grave eventos confiaveis no monitor; a bandeja nao
inspeciona arbitrariamente o conteudo de janelas.

## Preferencias e Checkboxes

As preferencias oferecem:

- **Project or agent**: escolhe o perfil identificado pelo `worker_id`; o item
  **Global defaults** define somente a heranca de perfis ainda inexistentes;

- **Enable task automation**: permite que `ai-presence continue` seja acionado
  por um AI-worker que cumpra a norma de continuidade;
- **Enable native Codex input**: libera `codex queue`;
- **Allow mouse and keyboard fallback**: libera X11/Win32 somente quando o modo
  selecionado precisar de GUI;
- **Allow input on a client computer**: libera o destino remoto configurado;
- **Synchronize successful continue as activity**: permite atualizar
  `last_activity_at` depois de uma emissao bem-sucedida.

Os campos de destino sao:

- **Default Codex session**: alvo padrao para comandos manuais; para um perfil,
  mostra somente sessoes vistas pelos hooks do mesmo worker;
- **Client endpoint**: endereco `ws://`, `wss://` ou `unix://` do app-server;
- **Token variable**: nome da variavel de ambiente que contem o bearer token.

O valor do token nao e exibido nem salvo pela bandeja.

## Regras de Prompt

Nas preferencias:

1. selecione o worker em **Project or agent**;
2. pressione `+` para adicionar uma regra;
3. marque **Enabled** e escolha uma sessao exata do mesmo worker;
4. escolha **After arming**, **After last activity**, **After yellow
   inactivity**, **After orange inactivity** ou **After red inactivity**;
5. informe **Delay** e **Prompt**; os defaults sao `270 min` e `continue`;
6. opcionalmente marque **Require available Codex usage**;
7. se desejar repeticao, marque **Repeat after confirmed session activity**,
   informe o intervalo e a quantidade maxima de envios;
8. pressione **Save**.

O botao `-` remove uma regra. Cada linha possui ID estavel e seu proprio estado.
Salvar sem mudar seus campos preserva o vencimento; alterar configuracao ou
reativar uma regra rearma a contagem. Desmarcar **Enabled** preserva os campos,
mas cancela a execucao pendente.

Rearmar zera ocorrencias, tentativa anterior, espera de confirmacao e
vencimento. Se o evento escolhido ja ocorreu, o novo atraso comeca no instante
do rearmamento, sem reutilizar o inicio do episodio antigo. Atividade valida
antes do primeiro envio recalcula o vencimento a partir do novo relogio.

Nos gatilhos de inatividade, o atraso comeca depois que o relogio real atinge:

| Protocolo | Relogio | Amarelo | Laranja | Vermelho |
|---|---|---:|---:|---:|
| Protocolo 1 | `last_signal_at` | 7 min | 15 min | 30 min |
| Protocolo 2 | `last_activity_at` | 5 min | 10 min | 15 min |

**After last activity** usa o relogio sem somar threshold. Gatilhos por evento
aceitam `0 min`; **After arming** continua exigindo pelo menos um minuto.

Um worker ausente ou com protocolo/relogio invalido permanece aguardando. Um
`finish` atualiza o relogio e suprime os alertas do worker `idle`, mas nao
cancela uma regra explicitamente armada; a duracao vermelha e o atraso seguem
a partir desse ultimo evento real.

O gate de uso e uma segunda condicao independente. Quando habilitado, uma
regra vencida aceita somente a evidencia `usage_available` mais recente do
mesmo worker e sessao, desde que tenha sido observada depois do vencimento e
ainda esteja valida. Essa classificacao sanitizada usa a decisao agregada do
Codex para as janelas de cinco horas, semanal, plano ou creditos aplicaveis.
Ela nao salva percentuais, saldo, identidade da conta ou payload bruto.

Evidencia ausente, expirada, desconhecida ou bloqueada produz
`waiting_for_usage`; a regra continua habilitada, preserva o vencimento e nao
consome uma ocorrencia. O servico dedicado deve permanecer ativo:

```bash
ai-presence install-background-service --component prompt-rule-observer
systemctl --user enable --now ai-presence-prompt-rule-observer.service
```

Esse servico possui todas as fases das Prompt Rules modernas. Para um gatilho
por atividade ou inatividade, ele primeiro observa o relogio real e grava o
prazo posterior ao evento sem consultar a conta. Somente quando uma regra condicionada
vence ele le a disponibilidade e avalia a segunda condicao. A bandeja nao
despacha essas regras, evitando dois proprietarios do mesmo envio.

Uma regra sem repeticao e desarmada antes de uma unica tentativa. Uma regra
repetitiva usa limite padrao de tres envios e limite absoluto de 100. Depois de
cada transporte, ela aguarda um hook com `observed_at` posterior, do mesmo
worker e da mesma sessao, antes de iniciar o proximo intervalo. Falha ou
resultado incerto desabilita a regra sem retry. Em cada ciclo da bandeja, no
maximo uma regra por perfil pode iniciar transporte.

`task-automation` e um interruptor superior: quando desabilitado, as regras e o
agendamento legado permanecem salvos, mas nao despacham.

O recurso usa somente `codex queue` local. No vencimento, o estado e desarmado
antes de criar o processo destacado. Assim, encerramento da bandeja, falha ou
resultado incerto nao repetem a mensagem. `dispatch_started` nao prova que o
Codex processou o texto; aguarde um hook posterior da mesma sessao.

O observer dedicado processa regras com ou sem gate de uso mesmo com a bandeja
fechada. Se o computador suspender, uma tentativa ainda armada sera processada
uma vez na proxima verificacao apos a retomada. Nao use o campo para senhas,
tokens ou segredos, pois o texto e armazenado no arquivo privado de controle e
enviado como argumento local do Codex CLI.

## Controle Equivalente pela CLI

Consultar o estado:

```bash
ai-presence control
ai-presence control show --json
ai-presence control show --profile WORKER_ID --json
```

Os defaults globais podem ser administrados pela CLI:

```bash
ai-presence control enable task-automation
ai-presence control disable task-automation
ai-presence control enable native-input
ai-presence control disable gui-fallback
```

Perfis explicitos sao somente leitura na CLI. O usuario altera um perfil pela
bandeja. Um AI-worker pode apenas suspender a automacao do perfil derivado do
projeto corrente:

```bash
ai-presence disable-current-automation
ai-presence disable-current-prompt-rules
```

Os comandos nao aceitam overrides de identidade. Para escopos `session` e
`project-session`, eles exigem o ID da sessao no ambiente. O segundo desabilita
somente as regras, limpa vencimentos e estado de tentativa e preserva seus
campos; a automacao geral continua inalterada. A restricao protege contra
alteracoes acidentais entre projetos, nao contra um processo malicioso executado
pelo mesmo usuario do sistema operacional.

Definir o alvo global local ou remoto:

```bash
ai-presence control target \
  --thread SESSAO_EXATA \
  --remote 'wss://cliente.exemplo/app-server' \
  --remote-auth-token-env CODEX_REMOTE_AUTH_TOKEN
```

Remover alvos persistidos:

```bash
ai-presence control target --clear-thread --clear-remote
```

## Enviar uma Mensagem

Teste seco local:

```bash
ai-presence --dry-run send-input \
  --thread SESSAO_EXATA \
  --message 'continue'
```

Envio local real:

```bash
ai-presence send-input --profile WORKER_ID --message 'Resposta para o agente'
```

Para escolher explicitamente o modo nao bloqueante:

```bash
ai-presence send-input --detach --message 'Resposta para o agente'
```

`--no-detach` preserva a chamada sincrona para diagnostico fora da sessao de
destino. Ele nao deve ser usado pelo turno que recebera a propria mensagem.

Envio ao computador cliente:

```bash
ai-presence send-input \
  --destination client \
  --message 'Resposta para o agente'
```

`send-input` exige entrada nativa habilitada. O destino cliente tambem exige
`remote-input`, endpoint, nome da variavel e valor do token no ambiente.

## Automacao de `continue`

Habilitar a automacao nao inicia um timer. Isso registra uma autorizacao para
que um AI-worker execute o procedimento quando houver uma proxima tarefa
concreta, sem pergunta ou bloqueio pendente:

```bash
# Habilite task automation no perfil pela bandeja.
ai-presence --dry-run continue \
  --project /caminho/absoluto/do/projeto
ai-presence continue \
  --project /caminho/absoluto/do/projeto
```

Quando a autorizacao persistente estiver desligada, uma acao humana isolada
pode usar:

```bash
ai-presence continue --authorize-once --project /caminho/absoluto/do/projeto
```

`auto` prefere entrada nativa. Se a sessao nao estiver configurada, `continue`
tenta obter o ultimo `session_id` observado por hook **do mesmo worker**. A GUI
so sera selecionada se o fallback estiver habilitado. Para forcar uma escolha:

```bash
ai-presence continue --transport native --thread SESSAO_EXATA
ai-presence continue --transport gui --window-title '^Codex$'
```

Consulte a [norma completa de acionamento](CONTINUE-CODEX.md).

## Computador Cliente

O AI Presence Monitor e cliente do app-server; ele nao publica nem administra
automaticamente o servidor Codex remoto. No computador de destino:

1. confirme `codex app-server --help` e `codex queue --help`;
2. configure o app-server com autenticacao para listener nao local;
3. prefira `wss://` por TLS ou um tunel seguro;
4. mantenha o token em arquivo/secret store no servidor e em uma variavel de
   ambiente no cliente;
5. restrinja firewall e rede ao usuario/computador autorizado;
6. valide primeiro com uma sessao descartavel e uma mensagem inofensiva.

Nunca exponha `ws://0.0.0.0:PORTA` sem autenticacao. O modo remoto do Codex e
experimental e precisa ser revalidado apos cada atualizacao.

## Arquivo de Controle

Por padrao, o estado fica fora do checkout, na area de estado do usuario. No
Linux, normalmente sera:

```text
~/.local/state/ai-presence-monitor/control.json
```

No Windows, normalmente fica sob:

```text
%LOCALAPPDATA%\ai-presence-monitor\control.json
```

O arquivo e gravado por substituicao atomica e recebe modo `600` em sistemas
POSIX. `settings` contem os defaults globais e `profiles` contem uma configuracao
completa por `worker_id`: flags, sessao, endpoint, **nome** da variavel de token
e todas as regras com checkboxes, gatilhos, atrasos, textos, repeticoes, limites
e estados de execucao. Nunca contem o valor do token. `control show` informa
somente quantidades e se existe texto legado configurado, sem imprimir prompts.

Um perfil novo herda os defaults globais ate ser salvo. Depois disso, suas
mudancas nao alteram outros workers. A separacao real depende do escopo do
worker: use `PRESENCE_CODEX_WORKER_SCOPE=project` para manter, por exemplo,
Clarify e Ethos Agenda independentes. Para voltar a todos os defaults, encerre a
bandeja e remova somente `control.json`; isso tambem remove todos os perfis e
agendamentos, portanto faca backup quando quiser preservar as escolhas.

Defina `PRESENCE_CONTROL_PATH` apenas para substituir esse local. Um caminho
relativo explicito e resolvido a partir do diretorio do `.env`.

## Limites

- A bandeja precisa de sessao grafica com system tray disponivel.
- Ela inicia automaticamente somente quando o usuario configura um mecanismo
  da sessao grafica, como a entrada XDG acima.
- O envio nativo depende do comando experimental `codex queue` instalado no
  mesmo computador que executa `ai-presence`.
- Um processo destacado pode falhar depois de `dispatch_started`; um hook
  posterior comprova atividade da sessao e atualiza o monitor, mas a mensagem
  especifica ainda exige correlacao.
- O texto segue em `--message` para o processo Codex e pode aparecer
  temporariamente em ferramentas locais de inspecao; nao envie segredos.
- O compositor manual nao correlaciona a mensagem com uma pergunta Discord;
  o observer Discord continua sendo o fluxo correlacionado.
- Ferramentas genericas de LLM podem chegar ao mesmo resultado por function
  calling ou MCP, invocando a CLI como ferramenta autorizada; nao precisam
  simular um cursor.
## Mouse and Keyboard Tab

In **Automation controls**, select the project or agent, then open **Mouse and
keyboard**. This tab is independent from native Prompt Rules and Availability
Recovery. It requires a Linux X11 desktop, `xdotool`, and `xclip` when typing.

1. Enable **Allow mouse and keyboard fallback** in **Controls**.
2. In the new tab, enable the action and enter a specific window title pattern.
   Optionally enter its decimal X11 window ID; ambiguous title matches fail.
3. Set horizontal/vertical percentages relative to that window (defaults
   50%/90%), delay in minutes (default 1), and the click action.
4. Select **Type message**, edit the message (default `continue`), and choose
   whether to press Enter. Move-only and click-only actions are supported.
5. **Save** persists the selected project's fields without scheduling input.
   Reopen the dialog and use **Run once...** for the default one-shot action,
   or **Start schedule...** for an event/repeat configuration. Confirming starts
   one bounded invocation using the current fields without saving them.
6. **Cancel pending action**, closing/saving the dialog, changing the project,
   or revoking the GUI permission cancels the pending execution. Input already
   emitted cannot be undone. Keep the dialog open until execution completes.

The target is captured before waiting and validated again after the delay.
Keyboard input stops if another window has focus. The clipboard is restored.
Saved settings survive restart, but pending jobs deliberately do not restart.
The status reports transport only, not agent receipt; this action does not
fabricate worker activity. Do not put credentials in the saved message.

### Event and Repeat Settings

**Trigger** supports After delay, After last activity, After yellow inactivity,
After orange inactivity and After red inactivity. Event schedules use the
selected project's canonical protocol clock, not notification delivery. The
configured delay follows that event; when the event predates arming, the delay
starts at arming. New activity before the first send recalculates the deadline.

Enable **Repeat after confirmed session activity**, choose the exact
**Confirmation session**, and set **Repeat interval** and **Maximum sends**
(1-100, default 3). The maximum includes the first send. Each additional send
waits for a later hook from that session in that project, then the interval.
No hook means no repeat. Selecting another session's activity cannot confirm it.

Event/repeat schedules require a project (not Global defaults), an active
accepted task, and saved task-automation and GUI-input permissions. Finishing
the task or revoking either permission stops the schedule. Errors and uncertain
input terminate it without retry. Reopening the app never resumes physical
input automatically. Keep the dialog open while the explicitly approved
schedule runs; the status shows waiting reason and send count.
