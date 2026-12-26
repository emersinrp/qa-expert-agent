# Changelog

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/).

## [0.2.2] - não lançada

### Corrigido

- **opencode 1.x**: o agente não rodava (reproduzido na 1.17.15) e falhava com `Model not found: inherit/.`, porque `model: inherit` só existe no Claude Code. O campo saiu do `qa-expert.md`; sem ele, o opencode usa o modelo da sessão. Quem já instalou precisa rodar o instalador de novo.
- O validador reprova `model` que não esteja no formato `provedor/modelo`.

## [0.2.1] - 2026-12-26

Correções no conteúdo das skills, licença e validação automática. Nenhuma skill nova.

### Adicionado

- Licença MIT.
- `scripts/validate_skills.py`: valida frontmatter, roteamento, sintaxe dos exemplos, pacotes npm/PyPI, GitHub Actions e links.
- Testes do instalador, do validador e do gerador de dashboard.
- CI (`.github/workflows/validate.yml`) em push, PR e uma vez por semana.
- `install.sh`: `QA_EXPERT_SOURCE` instala de um checkout local.

### Corrigido

- **install.sh**: skills e agente customizados eram sobrescritos (as skills, sem backup). Agora todo arquivo que seria alterado vai antes para `<config>/backups/qa-expert-<data>/`. A descrição no Claude Code passou a citar testes de API e dashboards.
- **cypress**: `@axe-core/cypress` não existe no npm → `cypress-axe`. Exemplos atualizados para o Cypress 16 (`cy.env()` e `expose` no lugar de `Cypress.env()`), com tabela do que quebra em cada versão.
- **a11y-axe**: os gates "WCAG 2.1 AA" rodavam só as regras da 2.0; faltavam as tags `wcag21a` e `wcag21aa`. Removido o atributo inventado `data-axe-ignore`.
- **playwright**: removidos dois pacotes inexistentes. No CI com shards, os jobs subiam artefatos com o mesmo nome; agora usa blob report e um job de merge.
- **pact-contract**: exemplos de consumer (Pact JS 17) e provider (Pact-JVM) reescritos, porque os antigos não funcionavam. Branches e environments no lugar de tags.
- **tests-back-performance-k6**: chave de threshold repetida anulava os SLOs; removidos o executor `externally-controlled`, a flag inexistente `--env-file` e a action arquivada.
- **tests-back-performance-locust**: `self.user_id` não existe; nome correto do método de percentil; credenciais nos workers do Compose.
- **jmeter**: `-p` substituía o `jmeter.properties` e quebrava o relatório HTML → `-q`. O gate de CI não reprovava nada. Uma das imagens Docker não existia.
- **browserstack**: reescrita a partir da documentação oficial. Capabilities, endpoints e a config do Detox estavam errados, e o CI baixava o binário de macOS no Linux.
- **mobile-tests**: `pumpAndSettle(duration)` era tratado como timeout; removidas APIs inexistentes de XCUITest e Detox.
- **selenium**: `By.role` não existe em Java; asserção que não compilava; Compose do Grid atualizado.
- **api-testing**: flags do schemathesis 4.
- **test-dashboards**: testes pulados derrubavam o pass-rate. Agora ele conta só os executados.
- 19 links quebrados, versões de Node fora de suporte e trechos de texto corrompido.
