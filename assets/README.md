# Assets

`ai-presence-alarm.wav` e um alarme original e opcional, sintetizado pelo
script rastreavel `scripts/generate_alarm_asset.py`. Ele nao contem gravacao ou
amostra de terceiros, nao e carregado automaticamente e nao faz parte do
wheel.

Proveniencia:

- autor do script e da composicao parametrica: Josue Amaral;
- formato: PCM WAV mono, 16 bits, 44.100 Hz;
- sintese: onda quadrada por aritmetica inteira, sem dependencia de `libm`;
- padrao: tres ciclos de 880 Hz por 180 ms, 80 ms de silencio, 660 Hz por
  180 ms e 200 ms de silencio;
- amplitude de sintese: 10.485 na faixa PCM de 16 bits (aproximadamente 32%);
- licenca: Apache-2.0, conforme o arquivo `LICENSE` na raiz;
- SHA-256: `5c175336ed360d80e37d06ad219e3ce6d28f564279b5a21d5af1a229e906ec29`.

Reproducao:

```bash
python scripts/generate_alarm_asset.py \
  --output assets/ai-presence-alarm.wav
sha256sum assets/ai-presence-alarm.wav
```

Uma configuracao pode referencia-lo por caminho absoluto:

```env
RED_NOTIFICATION_MODE=alarm
RED_ALERT_COMMAND=paplay /caminho/para/ai-presence-monitor/assets/ai-presence-alarm.wav
```

O usuario deve configurar um caminho absoluto. A instalacao e o upgrade nao
alteram o `.env` e nunca habilitam nem reproduzem o alarme automaticamente.

## Icone do aplicativo

`src/ai_presence_monitor/assets/ai-presence-monitor.png` e o icone original
empacotado da bandeja e das janelas. Ele foi gerado em 2026-12-13 a partir de
uma descricao original do AI Presence Monitor, sem imagem-fonte ou marca de
terceiros, e reduzido deterministicamente para PNG RGBA de 256 x 256 pixels.

- ferramenta: gerador de imagens OpenAI disponibilizado no ambiente Codex;
- conceito: pulso de presenca, terminal e indicador de estado;
- autoria/direcao: Josue Amaral com assistencia generativa;
- licenca do ativo no projeto: Apache-2.0, conforme `LICENSE`;
- SHA-256:
  `d65d343a6f691f24bb2a96ba8be1025a2701084f446887190a35b889d50c0f30`.

O arquivo-fonte gerado permanece fora do repositorio; somente a versao final,
inspecionada e otimizada para interface, e distribuida.
