# qa-expert-agent

Três agentes de Quality Engineering: o **`qa-expert`** planeja e escreve testes, o **`qa-reviewer`** revisa e o **`qa-triage`** investiga falhas. Cobrem estratégia, testes unitários, API, E2E, contratos, mobile, acessibilidade, performance **e execução em device farms na nuvem**. Nasceu no [opencode](https://opencode.ai) e roda também em **Claude Code, Cursor, GitHub Copilot e Codex**: o corpo do `qa-expert` e as 16 skills são portáveis — muda só o frontmatter e a pasta de instalação. O revisor e a triagem são instalados no opencode e no Claude Code.

> Arquitetura é o teto. Qualidade é a base. Sem base, o teto cai.

## Por que este agente existe

Subagentes genéricos tendem a "improvisar" quando a tarefa é teste: misturam Playwright em projeto Cypress, escrevem `setTimeout` em vez de auto-wait, mascaram flaky com `retries: 3`. O `qa-expert` foi desenhado contra isso: ele **inspecta antes de agir**, respeita a stack que já existe no projeto e segue skills com checklists reais (não vibes).

## O que ele cobre

São os 3 agentes abaixo, mais as skills:

| Agente | O que faz | Edita arquivos? |
|---|---|---|
| `qa-expert` | Planeja, escreve, corrige e roda testes | Sim, com confirmação |
| `qa-reviewer` | Revisa testes que não escreveu: eles falhariam se o código quebrasse? | Não |
| `qa-triage` | Descobre por que um teste ou o CI falhou, com evidência | Não |

O `qa-reviewer` e o `qa-triage` não têm ferramenta de edição nem acionam outros agentes, mas mantêm o terminal para rodar os testes. **Um comando de terminal ainda pode alterar arquivos:** a proteção é a confirmação de cada comando no opencode, a permissão configurada no Claude Code e a instrução no próprio agente.

O `qa-expert` faz o **skill routing** — lê o contexto (`package.json`, `pubspec.yaml`, `pom.xml`, CI, folder de testes, padrão de seletores) e carrega automaticamente a skill certa:

| Domínio | Ferramentas | Skill carregada |
|---|---|---|
| Estratégia de testes | Matriz de risco, nível de teste por risco, critério de release | `test-strategy` |
| Testes unitários | Vitest, Jest, pytest, JUnit 5/6 | `unit-testing` |
| E2E web | Playwright | `playwright` |
| E2E web + component | Cypress | `cypress` |
| WebDriver / grids legados | Selenium | `selenium` |
| Performance HTTP (JS/TS) | k6 | `tests-back-performance-k6` |
| Performance HTTP (Python / distribuído) | Locust | `tests-back-performance-locust` |
| Performance GUI (legado Java) | JMeter | `jmeter` |
| Acessibilidade / WCAG 2.1 AA | axe-core | `a11y-axe` |
| API testing funcional (REST/GraphQL) | supertest, REST-assured, Karate, pytest, Postman | `api-testing` |
| Contract tests / consumer-driven | Pact | `pact-contract` |
| Mobile E2E | XCUITest (iOS), Detox (RN), `integration_test` (Flutter), Maestro | `mobile-tests` |
| **Device farm na nuvem** | **BrowserStack App Automate / App Live / Local tunnel** | **`browserstack`** |
| Revisão de testes / mutation testing | StrykerJS, mutmut, PIT, Stryker.NET | `test-review` |
| Investigação de falhas no CI / flaky / quarentena | GitHub Actions, Playwright, Vitest, pytest | `flaky-triage` |
| Dashboards / relatórios de teste | JUnit→HTML (gerador embutido), Allure, k6→Grafana | `test-dashboards` |

## Princípios que ele segue

- **Pirâmide de testes como guia, não como lei** — usa o menor nível que prova o comportamento. Regressão no unitário custa ~10x menos que no E2E.
- **BDD-first** — todo teste nasce de um cenário Gherkin (Given/When/Then) derivado de um critério de aceite (fraseado em EARS quando ajuda). `.feature` nativo onde a stack suporta, senão Given/When/Then no código. Sem cenário, sem teste.
- **Seletores estáveis** — `role`/`label` primeiro, `data-testid` quando a semântica não isola. Nunca CSS frágil ou texto quebradiço.
- **Determinismo** — nada de `setTimeout`, wait implícito ou dependência de horário. Teste flaky é corrigido ou isolado com ticket, nunca mascarado com `retries: 3`.
- **CI gate de verdade** — saída não-zero em falha. "a suite está maiormente verde" não é aceitável.
- **Segurança** — sem credenciais em fixtures, sem PII real, secrets via env de CI.
- **Verifica rodando** — ele **executa** os testes e cola o output cru. Nunca afirma "testes passaram" sem o runner:
  - `npx playwright test` · `npx cypress run --spec` · `mvn test` / `pytest` / `dotnet test`
  - `k6 run` · `locust -f locustfile.py --headless ...` · `jmeter -n -t plan.jmx -l out.jtl`
  - `xcodebuild test -scheme <scheme>` · `flutter test integration_test/`
  - axe: parte da run E2E via `@axe-core/playwright` / `cypress-axe`
  - Pact: `npm test` (consumer) · `npm run pact:verify` (provider)
  - API: `newman run col.json --reporters cli,junit` · `mvn -Dtest=*ApiTest test` · `pytest tests/api`
  - Dashboards: `python3 tools/junit_dashboard.py "reports/**/*.xml" -o dashboard.html` · `allure generate`
- **Quem escreve não aprova** — a revisão fica com o `qa-reviewer`, que não edita e pergunta de cada teste: se o código quebrar, ele falha?
- **Falha tem causa, não palpite** — o `qa-triage` só classifica com evidência; sem ela, responde "inconclusiva" e diz o que falta.
- **Relatório estruturado** — JUnit XML/JSON/HTML quando possível, nunca só console.

## Estrutura do repo

```
qa-expert-agent/
├── qa-expert.md            # o agente principal (frontmatter + skill routing + processo + padrões)
├── agents/qa-reviewer.md   # revisor de testes, sem edição
├── agents/qa-triage.md     # investiga falhas do CI, sem edição
├── agents/claude/          # cabeçalho dos agentes para o Claude Code
├── skills/                 # as 16 skills que o agente despacha (bundle offline)
│   ├── playwright/SKILL.md
│   ├── cypress/SKILL.md
│   ├── selenium/SKILL.md
│   ├── tests-back-performance-k6/SKILL.md
│   ├── tests-back-performance-locust/SKILL.md
│   ├── jmeter/SKILL.md
│   ├── a11y-axe/SKILL.md
│   ├── api-testing/SKILL.md
│   ├── pact-contract/SKILL.md
│   ├── mobile-tests/SKILL.md
│   ├── browserstack/SKILL.md
│   ├── test-strategy/SKILL.md
│   ├── unit-testing/SKILL.md
│   ├── test-review/SKILL.md
│   ├── flaky-triage/SKILL.md
│   └── test-dashboards/SKILL.md
├── plugins/qa-expert-agent/  # plugin do Claude Code, gerado: não edite à mão
├── packaging/              # manifestos, README e logo dos plugins
├── install.sh              # instalador (one-liner)
├── scripts/build_plugin.py      # gera o plugin e o ZIP da OpenAI
├── scripts/validate_skills.py   # valida skills, pacotes e links (roda no CI)
├── tests/                  # testes do instalador, do validador, dos agentes e do dashboard
│   └── behavior/           # casos com modelo real, fora do CI
├── CHANGELOG.md
├── PRIVACY.md              # política de privacidade (em inglês)
├── LICENSE                 # MIT
├── README.md
└── _config.yml
```

> O bundle de skills torna o fork **autocontido**: clona, copia agente + skills, e o `qa-expert` já despacha sem depender de nada externo. Se você já tem alguma dessas skills instalada via opencode packages, pode omitir a correspondente — não vai conflitar.

## Como usar (instalação)

### Pré-requisitos

- Uma destas ferramentas: [opencode](https://opencode.ai/go?ref=N7RAC3TFM1), Claude Code, Cursor, GitHub Copilot ou Codex
- (Opcional, só pra executar os testes gerados) runtimes conforme a stack alvo: Node/k6/Python/JVM/Xcode/Flutter/Android SDK

O agente e as skills são **uma fonte só** pra qualquer ferramenta — muda só **onde** salvar o agente e **qual frontmatter** ele usa; o corpo (skill routing + processo + padrões) é idêntico. As skills (`skills/*/SKILL.md`) são portáveis: em **opencode**, **Claude Code** e **Codex** viram skills nativas; em **Cursor** e **Copilot** você mantém a pasta `skills/` no repo e o agente lê `skills/<nome>/SKILL.md` sob demanda.

> Nos snippets abaixo, **«corpo do agente»** = tudo em [`qa-expert.md`](./qa-expert.md) **abaixo** do frontmatter (da linha `You are the **qa-expert**...` até o fim). Só o cabeçalho YAML muda entre ferramentas.

### opencode (casa) — automático

```bash
curl -fsSL https://raw.githubusercontent.com/emersinrp/qa-expert-agent/master/install.sh | bash
```

Instala os 3 agentes e as 16 skills em `~/.config/opencode/` (arquivos existentes que mudariam são copiados antes para `~/.config/opencode/backups/`). Na próxima sessão, qualquer tarefa de teste despacha o `qa-expert` automaticamente. Prefere revisar antes? [Leia o `install.sh`](./install.sh) — ele só baixa o repo e copia os arquivos.

Manual:

```bash
git clone https://github.com/emersinrp/qa-expert-agent.git && cd qa-expert-agent
mkdir -p ~/.config/opencode/agents ~/.config/opencode/skills
cp qa-expert.md agents/*.md ~/.config/opencode/agents/
cp -r skills/* ~/.config/opencode/skills/
```

> **Versões do opencode:** os 3 agentes foram conferidos na 1.17.15 e na 2.6.7, com um modelo simulado: são encontrados, respondem, e o `qa-reviewer` e o `qa-triage` não recebem ferramenta de edição nem de delegação. O cabeçalho usa `permission`, o formato da versão 1. A versão 2 o converte sozinha; o formato novo (`permissions`) é ignorado pela versão 1.

### Claude Code — automático

```bash
curl -fsSL https://raw.githubusercontent.com/emersinrp/qa-expert-agent/master/install.sh | bash -s -- claude
```

Instala em `~/.claude/` (os mesmos 3 agentes e 16 skills — o formato `SKILL.md` é idêntico). O instalador **gera o frontmatter do Claude** por cima do corpo canônico, porque o `mode`/`color`/`permission` do opencode não se aplicam aqui.

Prefere como plugin? Dentro do Claude Code (2.1.275 ou mais novo):

```
/plugin install qa-expert-agent --marketplace emersinrp/qa-expert-agent
```

Use o plugin **ou** o instalador. Com os dois, cada agente e cada skill aparece duas vezes.

Manual — salve o agente em `~/.claude/agents/qa-expert.md` com este cabeçalho (o mesmo de [`agents/claude/qa-expert.yml`](./agents/claude/qa-expert.yml)) + o «corpo do agente», e copie as skills:

```markdown
---
name: qa-expert
description: >-
  Quality Engineering specialist — test strategy, unit, API, E2E, contract,
  mobile, accessibility, and performance testing, plus test result dashboards.
  Use for deciding what to test, writing/fixing/maintaining tests, choosing a
  framework, designing a test pyramid, wiring tests into CI, or reporting
  results. To judge existing tests use qa-reviewer; to find out why a test or
  CI run failed use qa-triage. Covers vitest, jest, pytest, junit, playwright,
  cypress, selenium, API testing (supertest/REST-assured/pytest),
  k6, locust, jmeter, axe-core, pact, mobile E2E
  (xcuitest/detox/flutter/maestro), browserstack, and JUnit/Allure reports.
model: inherit
---

«corpo do agente»
```

Para o `qa-reviewer` e o `qa-triage`, repita com o cabeçalho em [`agents/claude/`](./agents/claude/) e o corpo do arquivo de mesmo nome em [`agents/`](./agents/).

```bash
mkdir -p ~/.claude/skills && cp -r skills/* ~/.claude/skills/
```

### Codex

Instale como plugin, direto deste repositório:

```bash
codex plugin marketplace add emersinrp/qa-expert-agent
```

```bash
codex plugin add qa-expert-agent@emersinrp
```

O Codex carrega as 16 skills, mas não os 3 agentes (testado na versão 0.171). Para revisar testes ou investigar uma falha, peça as skills `test-review` e `flaky-triage`.

Para atualizar, rode `codex plugin marketplace upgrade emersinrp` e repita o segundo comando.

### Cursor e Copilot

Nestas ferramentas só o `qa-expert` é instalado. A revisão e a triagem continuam disponíveis: peça para usar as skills `test-review` e `flaky-triage`.

### Cursor

Cursor usa **rules** (`.cursor/rules/*.mdc`), não skills. Salve o «corpo do agente» como uma rule *Agent Requested* e mantenha a pasta `skills/` no repo — o agente lê `skills/<nome>/SKILL.md` quando a tarefa pede.

`.cursor/rules/qa-expert.mdc`:

```markdown
---
description: Quality Engineering — E2E, contract, mobile, a11y e performance. Escolhe framework, escreve/depura testes, integra no CI. Roteia para skills/<nome>/SKILL.md.
alwaysApply: false
---

«corpo do agente»
```

### GitHub Copilot

Salve o «corpo do agente» como arquivo de instruções e mantenha `skills/` no repo.

`.github/instructions/qa-expert.instructions.md`:

```markdown
---
applyTo: "**"
---

«corpo do agente»
```

Alternativa: cole o «corpo do agente» em `.github/copilot-instructions.md` (vale pro repo inteiro, sem frontmatter).

### Resumo

| Ferramenta | Arquivo do agente | Frontmatter | Skills |
|---|---|---|---|
| **opencode** | `~/.config/opencode/agents/*.md` (os 3) | `mode`/`color`/`permission` (como está) | `~/.config/opencode/skills/*` (nativas) |
| **Claude Code** | `~/.claude/agents/*.md` (os 3) | `name` + `description` + `model` | `~/.claude/skills/*` (mesmo `SKILL.md`) |
| **Cursor** | `.cursor/rules/qa-expert.mdc` | `description` + `alwaysApply: false` | `skills/` no repo (sob demanda) |
| **Copilot** | `.github/instructions/qa-expert.instructions.md` | `applyTo: "**"` | `skills/` no repo (sob demanda) |
| **Codex** | — (só as skills) | — | nativas, pelo plugin |

### Exemplos de dispatch

| Você diz... | Skill acionada |
|---|---|
| "O que devemos testar neste épico?" | `test-strategy` |
| "Escreve testes unitários para esta função" | `unit-testing` |
| "Escreve um teste E2E de fluxo de login usando Playwright" | `playwright` |
| "Quero bloquear PRs que quebram WCAG 2.1 AA" | `a11y-axe` |
| "Como adiciono contract tests entre service-orders e service-payments?" | `pact-contract` |
| "Escreve testes de API do endpoint /orders — status, schema e casos de erro" | `api-testing` |
| "Preciso fazer load test da API. k6 ou Locust?" | `tests-back-performance-k6` / `locust` |
| "Como rodo meus testes XCUITest no BrowserStack em 10 iPhones reais via CI?" | `browserstack` |
| "Estes testes são bons? Revisa os testes deste PR" | `test-review` (agente `qa-reviewer`) |
| "O CI quebrou, o que houve?" | `flaky-triage` (agente `qa-triage`) |
| "Gera um dashboard HTML dos resultados (JUnit) com tendência de pass-rate" | `test-dashboards` |

## Stack do agente

- **Ferramentas:** opencode (casa), Claude Code, Cursor, GitHub Copilot, Codex
- **Formato canônico:** subagent do opencode (`mode: subagent`, `permission`) — `edit` e `bash` pedem confirmação no `qa-expert`; no `qa-reviewer` e no `qa-triage`, `edit` e `task` são negados — adaptado por ferramenta na instalação
- **Modelo:** o da sua sessão — no opencode basta não definir `model`; no Claude Code o instalador grava `model: inherit`. Na parceria [opencode](https://opencode.ai/go?ref=N7RAC3TFM1) rodo com **GLM 5.2**.
- **Idioma das respostas:** o de quem pergunta

## Estrutura do agente

Os três seguem o formato de agente do opencode. O `qa-expert.md` tem:

- **frontmatter** — descrição, exemplos de dispatch, `mode`, `color`, permissões
- **skill routing** — tabela verba→skill acionada antes de agir + heurísticas de inspeção (16 skills no bundle)
- **processo** — inspect → apply skill → pirâmide → author from scenario (BDD) → verify by running → flakiness hygiene → report
- **padrões de qualidade** — pirâmide, BDD-first, seletores, determinismo, CI gate, segurança, reporting
- **formato de output** — resumo + arquivos + verificação cru + próximos passos

Cada `skills/<name>/SKILL.md` é uma skill reutilizável no formato opencode — checklist específico da ferramenta, anti-patterns, comandos de verificação. Podem ser invocadas também diretamente por outros agentes, não só pelo `qa-expert`.

Os casos de revisão, triagem e estratégia foram rodados com modelos reais, com e sem o agente e as skills. Os resultados, o que falhou e o limite dessa medição (casos e skills foram escritos juntos) estão em [`tests/behavior/RESULTADOS.md`](./tests/behavior/RESULTADOS.md).

## Fork / contribuição

Fork à vontade — a licença é [MIT](./LICENSE). Sugestões de skills novas, ajustes de roteamento ou exemplos de dispatch extras → abre issue ou PR. O que mudou em cada versão está no [CHANGELOG](./CHANGELOG.md).

Mudou um agente, uma skill ou algo em `packaging/`? Atualize os pacotes de plugin com `python3 scripts/build_plugin.py`.

Antes de abrir o PR, rode a mesma validação do CI (requer Python 3 e `pip install pyyaml`):

```bash
python3 scripts/validate_skills.py --packages --links
python3 -m unittest discover -s tests
```

## Autor

**Emerson Rodrigues** — Arquiteto de Soluções e IA (GenAI, sistemas agênticos, Spec-Driven Development).
14+ anos em tecnologia, hoje na fronteira entre arquitetura de software e IA Generativa — conduz o *Spec Kit* na MBRF (framework SDD com 19 agentes de IA, 49 skills, integrações MCP com Figma, Azure DevOps, GitHub, Atlassian e Rovo). Trajetória de base em QA: Specialist QA Engineer e Senior QA Engineer em BRF/Wunderman/Luizalabs, instrutor de automação na QA Academy.

*Qualidade é a base. Arquitetura é o teto. IA é a alavanca entre as duas.*

---

Cadastre-se no opencode: <https://opencode.ai/go?ref=N7RAC3TFM1>