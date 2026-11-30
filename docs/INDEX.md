# Indice da Documentacao

## Uso

- [Primeiros passos no Linux](PRIMEIROS-PASSOS.md)
- [Getting started on Linux](GETTING-STARTED.md)
- [Uso como ferramenta para humanos e AI-workers](USO-COMO-FERRAMENTA.md)
- [Configuracao rapida do `.env`](CONFIGURANDO-ENV.md)
- [Protocolo de comandos para AI-workers](AI-WORKER-COMMAND-PROTOCOL.md)
- [Probe read-only do Codex App Server](CODEX-APP-SERVER-PROBE.md)
- [Guia completo do ambiente](ENVIRONMENT-GUIDE.md)
- [Continue integrado para o Codex](CONTINUE-CODEX.md)
- [Bandeja do sistema e entrada nativa](SYSTEM-TRAY-NATIVE-INPUT.md)
- [Respostas remotas Discord para Codex](RESPOSTAS-REMOTAS-DISCORD-CODEX.md)
- [Portabilidade e reutilizacao](PORTABILIDADE.md)
- [Guia operacional do Windows](WINDOWS.md)
- [Upgrade e rollback transacionais](TRANSACTIONAL-UPGRADE.md)
- [Instalacao Linux e uso multiprojeto](INSTALL-LINUX.md)
- [Pacote Debian, Ubuntu e Linux Mint](INSTALL-DEB.md)
- [Canais de distribuicao Linux](DISTRIBUTION-CHANNELS.md)
- [Suporte e compatibilidade](SUPPORT.md)

## Projeto

- [Requisitos](REQUIREMENTS.md)
- [Arquitetura](ARCHITECTURE.md)
- [Decisoes](DECISIONS.md)
- [Tasks](TASKS.md)
- [Changelog](CHANGELOG.md)
- [Processo de release Linux](RELEASING.md)
- [Plano de orientacao para respostas Discord invalidas](planning/TASK-014-discord-reply-guidance.md)
- [Plano de entrega nativa de respostas Discord](planning/TASK-020-native-discord-answer-routing.md)
- [Plano do E2E nativo Discord e release Linux](planning/TASK-021-native-discord-e2e-release.md)
- [Plano da sincronizacao bidirecional do chat Discord](planning/TASK-052-bidirectional-discord-chat-sync.md)
- [Plano da release Linux 0.12.0](planning/TASK-053-release-0120.md)
- [Plano do pacote Debian e matriz Linux](planning/TASK-054-debian-package.md)
- [Plano da release 0.15.1 e onboarding](planning/TASK-071-release-0151-onboarding.md)
- [Plano de distribuicao publica](planning/TASK-055-public-package-distribution.md)
- [Plano de sincronizacao segura do historico Codex](planning/TASK-056-secure-codex-history-sync.md)
- [Plano de sincronizacao criptografada do chat entre dispositivos](planning/TASK-074-secure-cross-device-chat-sync.md)
- [Sessao 01 da sincronizacao criptografada](planning/TASK-074-session-01-encrypted-sync-foundation.md)
- [Sessao 02: keystore e dispositivos confiaveis](planning/TASK-074-session-02-device-keystore.md)
- [Sessao 03: pareamento mutuo de uso unico](planning/TASK-074-session-03-one-time-pairing.md)
- [Sessao 04: journal local de sincronizacao](planning/TASK-074-session-04-local-sync-journal.md)
- [Sessao 05: contrato do relay de ciphertext](planning/TASK-074-session-05-relay-contract.md)
- [Sessao 06: engine de sincronizacao at-least-once](planning/TASK-074-session-06-sync-engine.md)
- [Sessao 07: merge no read model do chat](planning/TASK-074-session-07-chat-read-model-merge.md)
- [Sessao 08: servico de sync recuperavel apos reinicio](planning/TASK-074-session-08-restart-safe-sync-service.md)
- [Sessao 09: coordenador recuperavel de pareamento](planning/TASK-074-session-09-pairing-coordinator.md)
- [Sessao 10: repositorio duravel do relay](planning/TASK-074-session-10-durable-relay-repository.md)
- [Sessao 11: credenciais de dispositivo do relay](planning/TASK-074-session-11-relay-device-credentials.md)
- [Sessao 12: fronteira HTTP autenticada do relay](planning/TASK-074-session-12-authenticated-http-relay.md)
- [Avaliacao da skill para Agensi](planning/TASK-057-agensi-skill-assessment.md)
- [Observer independente de recuperacao de cotas](planning/TASK-058-codex-quota-recovery-observer.md)
- [E2E natural de Token Recovery](planning/TASK-065-natural-token-recovery-e2e.md)
- [Recuperacao generica de disponibilidade](planning/TASK-066-generic-availability-recovery.md)
- [Plano de diagnostico de causa por observers](planning/TASK-022-cause-aware-diagnostics.md)
- [Plano do E2E de recovery e release 0.8.0](planning/TASK-023-recovery-e2e-release-080.md)
- [Upgrade operacional 0.8.0 e proximos passos de produto](planning/TASK-024-operational-upgrade-productization.md)
- [Ativacao imediata do produto e E2E pos-upgrade](planning/TASK-025-immediate-product-activation.md)
- [Diagnostico de produto e contrato de schema](planning/TASK-025-product-diagnostics.md)
- [Plano do upgrade transacional](planning/TASK-025-transactional-upgrade.md)
- [Plano da release profissional Linux 0.9.0](planning/TASK-026-linux-product-release.md)
- [Plano do prompt temporizado por sessao](planning/TASK-027-scheduled-session-prompt.md)
- [Plano dos perfis e gate vermelho](planning/TASK-028-profiled-red-gated-prompts.md)
- [Plano do E2E do scheduler 0.10.0](planning/TASK-028-scheduled-prompt-e2e-main.md)
- [Plano das regras persistentes de prompt](planning/TASK-029-profile-prompt-rules.md)
- [Plano da prerelease publica Linux 0.10.0](planning/TASK-030-linux-release-0100.md)
- [Plano das notificacoes de desktop](planning/TASK-041-desktop-notifications.md)
- [Plano de hardening e E2E Discord-Codex](planning/TASK-013-operational-hardening-and-e2e.md)
- [Plano da bandeja e entrada nativa](planning/TASK-016-system-tray-native-input.md)
- [Plano do despacho nativo na propria sessao](planning/TASK-017-native-self-queue.md)
- [Plano do gate Linux estavel](planning/TASK-019-linux-stable-runtime-gate.md)

## Controle

- [Seguranca](security/SECURITY.md)
- [Auditoria de licenca e titularidade](audits/TASK-055-license-audit.md)
- [Rollback](rollback/ROLLBACK.md)
- [Planejamentos](planning/)
- [Auditorias](audits/)

## Historico

- [Especificacao v0.1.1](v0.1.1-SPECIFICATIONS.md)

Os documentos historicos podem mencionar caminhos e comandos validos apenas na
versao em que foram escritos. Para operacao atual, comece pelos documentos de
uso.
