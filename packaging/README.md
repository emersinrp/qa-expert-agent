# QA Expert Agent

Three Quality Engineering agents and 16 testing skills. Passing tests are not always useful tests, so the agent that writes them is not the one that approves them.

## Install

In Claude Code:

```
/plugin install qa-expert-agent --marketplace emersinrp/qa-expert-agent
```

## Agents

| Agent | What it does | Edits files? |
|---|---|---|
| `qa-expert` | Plans, writes, fixes and runs tests | Yes |
| `qa-reviewer` | Reviews existing tests: would they fail if the code broke? | No edit tool |
| `qa-triage` | Finds out why a test or a CI run failed, with evidence | No edit tool |

Ask in plain language. The agents answer in the language you write in:

- "What should we test in this feature?"
- "Write API tests for the /orders endpoint."
- "Are the tests in this pull request any good?"
- "CI failed. What happened?"

## Skills

- **Decide and review:** `test-strategy`, `test-review`, `flaky-triage`, `test-dashboards`
- **Functional:** `unit-testing`, `api-testing`, `pact-contract`, `playwright`, `cypress`, `selenium`
- **Mobile:** `mobile-tests`, `browserstack`
- **Accessibility:** `a11y-axe`
- **Performance:** `tests-back-performance-k6`, `tests-back-performance-locust`, `jmeter`

## What it runs, sends and stores

- The plugin contains instructions only. It has no hooks, no MCP servers, no install scripts and no telemetry, and it stores nothing.
- The agents run commands in your project, such as the test runner, `git diff` and `gh run view`. Your permission settings apply to each one.
- `qa-reviewer` and `qa-triage` have no edit tool, but they keep the terminal, and a terminal command can still change files. Their instructions forbid it.
- The files, test results and CI logs that the agents read can contain personal data, such as a name in a log. The plugin does not look for it, and it does not keep or send any of it to its author.
- The skills contain examples that install testing tools or call the services listed below. Those examples read credentials from your own environment variables or CI secrets. Nothing is called unless you ask for that work.

### Services the skills can use

Data goes to these services only when you ask for work that needs them, with your own account:

| Service | What the skills use it for | What it receives |
|---|---|---|
| GitHub and GitHub Actions | Read CI runs, run tests in CI, publish reports | Workflow files, test reports, screenshots and traces |
| BrowserStack, Sauce Labs, LambdaTest | Run tests on remote browsers and devices | App and test builds, test traffic, results |
| Firebase Test Lab, AWS Device Farm, Maestro Cloud | Run mobile tests on remote devices | App and test builds, results |
| Cypress Cloud | Record and split test runs | Test results, screenshots and videos |
| Pact Broker, PactFlow | Share contracts between services | Contracts, versions and verification results |
| InfluxDB, Prometheus, Grafana | Show performance results | Test metrics |

The examples also download tools from their usual sources: npm, PyPI, Maven Central, NuGet, Homebrew, apt, Docker Hub, the Microsoft container registry (`mcr.microsoft.com`, Playwright image), `jmeter-plugins.org` (JMeter plugins), GitHub Actions and the browser downloads of Playwright and Cypress. Two k6 examples import JavaScript libraries from `jslib.k6.io` when the test runs. The tests themselves call the application you point them at.

Read the [privacy policy](https://github.com/emersinrp/qa-expert-agent/blob/master/PRIVACY.md).

## Limits

- If your request and your project files are in different languages, a smaller model may answer in the language of the files.
- The `tests-back-performance-locust` skill is written in Portuguese.
- Check numbers and claims about your project before you act on them, above all with smaller models. The measured results, including the cases that fail, are in [RESULTADOS.md](https://github.com/emersinrp/qa-expert-agent/blob/master/tests/behavior/RESULTADOS.md) (in Portuguese).
- The Swift, Dart, Detox and BrowserStack examples have not been executed.

## Support

Open an issue at [github.com/emersinrp/qa-expert-agent](https://github.com/emersinrp/qa-expert-agent/issues). Licensed under MIT.
