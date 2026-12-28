# Changelog

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/).

## [Não lançado]

### Adicionado

- Pacote da OpenAI: link da política de privacidade, exigida nas diretrizes, e testes das regras de envio. O pacote foi instalado no Codex 0.171 e as 17 skills carregaram.

### Alterado

- README: no Codex, a instalação passa a ser pelo plugin, com dois comandos, no lugar de colar o agente no `AGENTS.md`.

### Corrigido

- README do plugin: a lista de origens de download não citava `jslib.k6.io`, `apt`, `jmeter-plugins.org` e `mcr.microsoft.com`. Os exemplos que usam essas origens não mudaram.

## [0.4.2] - 2026-12-27

Corrige o motivo da recusa da v0.4.1 pelo diretório da Anthropic.

### Corrigido

- `mobile-tests`: o exemplo de golden test do Flutter citava um arquivo de imagem pelo nome. O diretório não aceita isso em plugin novo que tem ícone. O exemplo agora recebe o caminho por variável.

### Adicionado

- Teste que reprova imagem ou fonte no plugin, além do ícone, e texto que cite arquivo desses tipos.

## [0.4.1] - 2026-12-26

Deixa claro o que o plugin lê e para onde os dados podem ir, como pede o diretório da Anthropic. Os agentes e as skills não mudaram.

### Adicionado

- `PRIVACY.md`: política de privacidade. O projeto não coleta nem guarda nada, mas os agentes leem arquivos e logs que podem conter dados pessoais.
- O README do plugin lista os serviços que as skills podem usar, o que cada um recebe e de onde os exemplos baixam ferramentas. Antes, só o BrowserStack era citado pelo nome.
- Links de documentação, suporte e privacidade no `plugin.json`.

## [0.4.0] - 2026-12-26

Pacotes de plugin para o diretório da Anthropic e para o da OpenAI, e agentes que respondem no idioma de quem pergunta. As skills não mudaram.

### Adicionado

- **Plugin do Claude Code** em `plugins/qa-expert-agent/`, com os 3 agentes e as 16 skills. O repositório também é um marketplace, então dá para instalar sem o `install.sh`.
- **Pacote da OpenAI**: um ZIP gerado em `dist/`, só com skills, porque ela não aceita agentes. O `qa-expert` entra como uma skill que escolhe as outras.
- `scripts/build_plugin.py`: gera os dois pacotes. Os testes reprovam se `plugins/` estiver diferente das fontes.

### Alterado

- **Idioma**: os 3 agentes respondem no idioma do pedido, não mais sempre em português. Cada resposta começa dizendo o idioma escolhido.
- As descrições do `qa-reviewer` e do `qa-triage` no Claude Code passaram para o inglês, com os exemplos de pedido em português mantidos.

### Limites conhecidos

- O idioma pode sair errado quando o pedido está em inglês e os arquivos do projeto estão em português, principalmente com o Haiku. Os números estão em `tests/behavior/RESULTADOS.md`.
- A skill `tests-back-performance-locust` está escrita em português.
- O pacote da OpenAI foi conferido contra a documentação, mas ainda não foi enviado ao portal nem testado no Codex ou no ChatGPT.

## [0.3.1] - 2026-12-26

Corrige os achados menores da revisão da v0.3.0.

### Corrigido

- **install.sh**: um pacote sem `skills/` é recusado antes de gravar qualquer arquivo. Antes, os agentes já tinham sido instalados quando o erro aparecia, e uma pasta vazia terminava com sucesso.
- **install.sh**: um cabeçalho do Claude sem quebra de linha no fim não gera mais um agente inválido. Os cabeçalhos publicados não tinham o problema.
- **install.sh**: o texto inicial mostra quantos agentes e skills serão instalados, em vez de falar em um agente só.
- **qa-reviewer** e **test-review**: não se contradizem mais sobre testar uma mutação à mão. Ela é feita só em uma cópia temporária, nunca no repositório.
- **test-review**: sem mutantes, o StrykerJS só passa no gate quando algum teste importa o arquivo; caso contrário, sai com erro. A skill também avisa das pastas `reports/` e `.stryker-tmp/`.
- **unit-testing**: diz quais versões do Surefire terminam com sucesso sem rodar nenhum teste: a 2.12.4 com qualquer JUnit 5 ou 6, e a 2.22.2 a partir do JUnit 5.12.
- **qa-expert**: a quarentena exige ticket, responsável, causa e prazo de até duas semanas, como na `flaky-triage`. O `qa-reviewer` e o `qa-triage` só são sugeridos no opencode e no Claude Code, onde são instalados.
- Gabarito do caso `review`: um teste que contava como fraco passou a ser discutível. Nenhuma aprovação mudou.

## [0.3.0] - 2026-12-26

Dois agentes e quatro skills novas. Quem já usa o `qa-expert` precisa rodar o instalador de novo para recebê-los.

### Adicionado

- **Agente `qa-reviewer`**: revisa testes que não escreveu e aponta os que passariam mesmo com o código quebrado. Não edita arquivos.
- **Agente `qa-triage`**: investiga falhas de teste e de CI e separa bug do produto, defeito do teste e problema de ambiente. Sem evidência, responde "inconclusiva". Não edita arquivos.
- **Skill `test-strategy`**: matriz de risco, nível de teste por risco, o que fica sem teste e critérios de release respondidos com sim ou não.
- **Skill `unit-testing`**: Vitest, Jest, pytest e JUnit 5/6, com cobertura das linhas alteradas.
- **Skill `test-review`**: revisão de testes, com mutation testing (StrykerJS, Stryker.NET, mutmut e PIT).
- **Skill `flaky-triage`**: reproduzir, isolar e pôr em quarentena com ticket e prazo.
- `tests/behavior/`: casos que conferem, com modelos reais, se as instruções dos agentes e das skills são seguidas. Rodam à mão, fora do CI, porque consomem tokens.

### Alterado

- **install.sh**: instala os 3 agentes no opencode e no Claude Code. Os cabeçalhos do Claude ficam em `agents/claude/`.
- **qa-expert**: encaminha pedidos de revisão e de triagem para os novos agentes.
- **playwright**, **cypress** e **mobile-tests**: apontam para `unit-testing` quando o teste é unitário.
- O validador confere os cabeçalhos do Claude, se todo agente tem o par nas duas ferramentas e se as contagens de skills e agentes da documentação estão certas.
- A descrição do **qa-expert** passou a citar testes unitários e a deixar revisão e triagem para os outros dois agentes.

### Limites conhecidos

- Os casos de comportamento foram escritos junto com as skills, então não provam o mesmo ganho em outros projetos.
- O `qa-reviewer` e o `qa-triage` mantêm o terminal, e um comando ainda pode alterar arquivos.
- A `test-strategy` não passa no próprio caso de teste com o Haiku: inventou números nas 2 execuções. Com o Sonnet, passou em 3 de 3. Confira números e afirmações sobre o seu projeto.
- A `unit-testing` teve os exemplos executados, mas não tem caso de comportamento com modelo.
- Os exemplos de Swift, Dart, Detox e BrowserStack não foram executados.

## [0.2.2] - 2026-12-26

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
