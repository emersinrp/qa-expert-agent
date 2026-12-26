---
name: cypress
description: Use this skill for Cypress work — E2E and component tests, `cy.intercept` network stubbing, custom commands, `data-cy`/`data-testid` selector convention, Cypress Cloud parallel + retries, `cypress run` (headless CI) vs `cypress open` (interactive), plugins (before:spec, after:spec), `cypress-axe` for a11y, `cypress-real-events` for native events. Trigger on "Cypress", "cy.intercept", "cy.get", "data-cy", "Cypress Cloud", "cypress.config.ts", "cypress run", "cypress open", "Cypress component testing". Use ONLY for Cypress; for Playwright use playwright skill.
---

# Cypress Best Practices

## When to use / When NOT to use

| Use when | Do NOT use when |
| --- | --- |
| Already invested in Cypress; happy with its model | Need solid Safari/WebKit coverage (WebKit support is still experimental) — use Playwright |
| Want an interactive `cypress open` dev loop for the QA team | Need cross-browser matrix on CI at the same run cost as Playwright |
| Component tests live next to E2E tests for the React/Angular/Vue app | Pure unit tests (use `unit-testing`) |

## Core stack & versions

- **cypress** 16.x is current (needs Node 22, 24 or 26+). Pin per project and
  check the installed major before writing code — see "Version gotchas" below.
- **cypress-real-events** for native events (focus/blur/hover) — needed for
  a11y assertions that depend on real focus.
- **cypress-axe** + **axe-core** — a11y commands `cy.injectAxe()` /
  `cy.checkA11y()`. It is a community package; Deque publishes no official
  Cypress binding on npm.
- **@testing-library/cypress** — semantic queries (`cy.findByRole`).
- Browser scope: Chrome, Edge and Firefox are supported; WebKit is
  experimental (`experimentalWebKitSupport: true` + `playwright-webkit`).
  Electron is deprecated as a test browser since 16 — pass `--browser chrome`.
- Component testing works for React, Vue, Angular and Svelte. Cypress 16 needs
  Angular 21+, Vite 8+ or Next.js 15.0.4+.

### Version gotchas

| Major | What breaks |
| --- | --- |
| 12 | `cy.server()` / `cy.route()` removed → `cy.intercept()` |
| 16 | `Cypress.env()` removed → `cy.env([...])` for secrets, `Cypress.expose()` for public values (both exist since 15.10) |
| 16 | `cy.exec()` removed → `cy.task()`; `cy.end()` removed |
| 16 | `cypress-axe` 1.7.0 declares peer `cypress` up to 15, so npm refuses the install — see "Accessibility check" |

## Project structure (canonical)

```
project/
├── cypress.config.ts
├── package.json
├── cypress/
│   ├── e2e/
│   │   ├── login.cy.ts
│   │   └── dashboard.cy.ts
│   ├── component/                    # if using Cypress component tests
│   │   └── Button.cy.tsx
│   ├── support/
│   │   ├── e2e.ts                     # imports commands + index
│   │   ├── commands.ts                # custom commands (Cypress.Commands.add)
│   │   └── component.ts               # component mount setup
│   ├── fixtures/                      # JSON fixtures for cy.intercept
│   │   └── user.json
│   └── pages/                          # optional page-object modules
└── .github/workflows/cypress.yml
```

## Best practices checklist

1. ✅ `cypress.config.ts` is the source of truth: `baseUrl`, env vars,
   spec pattern, default timeout, retries (run vs open), screenshot/video.
2. ✅ **`data-cy` / `data-testid`** selector convention. Pick one and stick.
   Never select by fragile class or visible text alone.
3. ✅ **Custom commands** for high-frequency flows (`cy.loginByApi()`,
   `cy.findByDataId(...)`); live in `support/commands.ts`.
4. ✅ **`cy.intercept`** for mocking — returns spies, lets you assert the
   call. `cy.intercept('GET', '/api/me', { fixture: 'user.json' }).as('me')`
   then `cy.wait('@me')`.
5. ✅ Use **`cy.intercept`**; `cy.server`/`cy.route` were removed in Cypress 12.
6. ✅ **No `cy.wait(500)`** — flaky + slow. Use `cy.wait('@alias')` after
   `cy.intercept().as(...)`. Use timings via `cy.findBy...` (testing
   library) which auto-retries.
7. ✅ **Test isolation**: each test resets state — fresh visit, fresh API
   stubs, no shared `before` mutating app state.
8. ✅ **App actions / login shortcuts**: prefer API login (`cy.request({
   method: 'POST', url: '/api/login', body })`) + cookie reuse over UI
   logins for setup. UI login only when login itself is under test.
9. ✅ **Fixtures** for static payloads; use `cy.fixture('user.json')` to
   load.
10. ✅ **`data-testid`**, `aria-label`, `role` via `@testing-library/cypress`
    for resilient queries.
11. ✅ Keep **`testIsolation: true`** (the E2E default): Cypress clears the page,
    cookies, localStorage and sessionStorage before each test. `cy.visit`
    alone does not clear storage.
12. ✅ **Retries**: `retries: { runMode: 2, openMode: 0 }` — never in open
    mode (masks flakiness locally); standard 2 for CI.
13. ✅ **`cy.task`** for Node-side work (seed a DB, read a file); register the
    handler in `cypress.config.ts` under `setupNodeEvents`.
14. ✅ **`cy.session`** (Cypress 12+) for caching logins — stores + restores
    cookies + localStorage. Drastically faster E2E; read the docs and
    configure `cacheAcrossSpecs: true` when safe.
15. ✅ **Component tests** as a sibling of unit tests for UI libraries —
    live in `cypress/component/*.cy.tsx` with `cy.mount(<Component/>)`.
16. ✅ **Network error verification** assert `cy.contains('Network error')`
    after `forceNetworkError: true` on `cy.intercept`.
17. ✅ **`cypress run`** in CI; **`cypress open`** locally (interactive
    runner with time-travel). Do not run `cypress open` in CI.
18. ✅ Cypress Cloud for **dashboard + parallel**: `--record` posts run;
    parallelize via `--parallel` from multiple CI runners; or use a third-party
    reporter like `cypress-mochawesome-reporter` for self-hosted HTML.
19. ✅ **`--browser chrome|firefox|edge`** in CI — name the browser explicitly;
    don't rely on the Electron default.
20. ✅ **Config values**: secrets go in `env` and are read with
    `cy.env(['KEY'])`; public values go in `expose` and are read with
    `Cypress.expose('key')`. On Cypress ≤15.9 both are `Cypress.env('KEY')`.
21. ✅ **`.then()` sparingly**: prefer chained commands and `.should()`, which
    retry; `.then()` callbacks run once.
22. ✅ **Don't drive third-party sites** with `cy.visit`; use `cy.request` when
    you only need to check that they respond.
23. ✅ **Snapshot diffing** via `@simonsmith/cypress-image-snapshot`
    (`cy.matchImageSnapshot()`) — commit the baseline; require a reviewed
    update on intentional change.
24. ✅ **`cypress-axe`** — call `cy.injectAxe()` after every `cy.visit`, then
    `cy.checkA11y()` per main view.

## Canonical patterns

### `cypress.config.ts`

```ts
import { defineConfig } from "cypress";
import { readFile } from "node:fs/promises";

export default defineConfig({
  e2e: {
    baseUrl: process.env.CYPRESS_BASE_URL ?? "http://localhost:5173",
    specPattern: "cypress/e2e/**/*.cy.{ts,tsx}",
    supportFile: "cypress/support/e2e.ts",
    viewportWidth: 1280, viewportHeight: 720,
    defaultCommandTimeout: 8000,
    retries: { runMode: 2, openMode: 0 },
    video: false,                        // CI: turn off to save space; turn on for flaky investigation
    screenshotOnRunFailure: true,
    setupNodeEvents(on, config) {
      on("task", {
        readTextFile: (path: string) => readFile(path, "utf8"),
      });
      return config;
    },
  },
  component: {
    devServer: { framework: "react", bundler: "vite" },
    specPattern: "cypress/component/**/*.cy.{ts,tsx}",
    indexHtmlFile: "cypress/support/component-index.html",
  },
  // secrets — read with cy.env([...]); never exposed to the page
  env: {
    E2E_USER: process.env.E2E_USER,
    E2E_PASS: process.env.E2E_PASS,
  },
  // public values — read synchronously with Cypress.expose("apiUrl")
  expose: {
    apiUrl: process.env.API_URL ?? "http://localhost:3000/api",
  },
});
```

### Test with `cy.intercept`

```ts
// cypress/e2e/orders.cy.ts

describe("Orders", () => {
  beforeEach(() => {
    cy.intercept("GET", "/api/orders", { fixture: "orders.json" }).as("orders");
    cy.login("a@b.com", "secret123");
    cy.visit("/orders");
    cy.wait("@orders");
  });

  it("lists orders from the fixture", () => {
    cy.findByRole("table").should("be.visible");
    cy.findByText("Order #10041").should("exist");
  });

  it("shows error on server error", () => {
    cy.intercept("GET", "/api/orders", { statusCode: 500, body: "boom" }).as("err");
    cy.visit("/orders");
    cy.findByText("Network error").should("be.visible");
  });
});
```

### Custom command for API login

```ts
// cypress/support/commands.ts
declare namespace Cypress {
  interface Chainable {
    login(email: string, password: string): Chainable<void>;
    findByDataId(id: string): Chainable<JQuery<HTMLElement>>;
  }
}

Cypress.Commands.add("login", (email, password) => {
  cy.request("POST", "/api/login", { email, password }).then((r) => {
    cy.setCookie("session", r.body.token);
  });
});

Cypress.Commands.add("findByDataId", (id) => cy.get(`[data-testid="${id}"]`));
```

### Accessibility check

Setup: `npm i -D cypress-axe axe-core`, then `import "cypress-axe";` in
`cypress/support/e2e.ts`. On Cypress 16, allow the peer range in
`package.json` (remove it once `cypress-axe` lists 16):

```json
{ "overrides": { "cypress-axe": { "cypress": "$cypress" } } }
```

```ts
// cypress/e2e/a11y.cy.ts
describe("Accessibility", () => {
  beforeEach(() => {
    cy.visit("/");
    cy.injectAxe();
  });
  it("home has no critical or serious WCAG 2.1 AA violations", () => {
    cy.checkA11y(undefined, {
      // axe tags are not cumulative: list every level and version you gate on
      runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] },
      includedImpacts: ["critical", "serious"],
    });
  });
});
```

### Parallel CI with Cypress Cloud (recording)

```yaml
# .github/workflows/cypress.yml
jobs:
  e2e:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        containers: [1, 2, 3, 4]
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v7
        with: { node-version: 24, cache: npm }
      - uses: cypress-io/github-action@v7
        with:
          start: npm run dev
          wait-on: "http://localhost:5173"
          record: true
          parallel: true
          browser: chrome
        env:
          CYPRESS_RECORD_KEY: ${{ secrets.CYPRESS_RECORD_KEY }}
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

### `cy.session` for stable auth

```ts
beforeEach(() => {
  cy.env(["E2E_USER", "E2E_PASS"]).then(({ E2E_USER, E2E_PASS }) => {
    cy.session(["login", E2E_USER], () => {
      cy.request("POST", "/api/login", { email: E2E_USER, password: E2E_PASS })
        .then((r) => cy.setCookie("session", r.body.token));
    });
  });
});
```

## Common pitfalls / anti-patterns

- ❌ `cy.wait(500)` instead of `cy.wait('@alias')` — flaky + slow.
- ❌ Sharing app state via `before` without `beforeEach` reset.
- ❌ Selecting by class `.submit-btn` — breaks on Tailwind refactor.
- ❌ Mixing assertions of async vs sync (`.should` is async-chain, `expect`
  is sync) — explicit `then` for sync.
- ❌ `cy.server`/`cy.route`, `Cypress.env()`, `cy.exec()` on a current major —
  they were removed; see "Version gotchas".
- ❌ Putting real API tokens in `cypress.env.json` committed — use CI secrets.
- ❌ Component tests using global app setup — they should mount the component
  in isolation.
- ❌ Running `cypress open` in CI — it hangs; only `cypress run`.
- ❌ One giant `cypress/e2e/all.cy.ts` — splits limit parallelism & caching.
- ❌ Records `video: true` in CI for every spec on green builds — wasted
  storage; only turn on for known flaky tests.

## Testing & validation

- `npx cypress run` (headless) for CI; reports `passing`/`failing`.
- `npx cypress run --browser=firefox` to sanity cross-browser.
- `npx cypress run --spec "cypress/e2e/orders.cy.ts"` to scope.
- `npx cypress open` for local debugging — interactive runner with time
  travel and command log.
- Report generators: `cypress-mochawesome-reporter` (HTML + JSON) or Cypress
  Cloud dashboard for hosted reporting.
- Retry flaky runs via `retries: 2` but track every flaky test in your team's
  health dashboard; mark with flake flag + ticket to investigate.

## Performance & tuning

- **`cy.session`**: cache auth per spec — often halves run time.
- **`specPattern` sharding**: multiple specs split across CI runners via
  `--parallel` + Cypress Cloud, OR filesystem split (`cypress/e2e/{a,b,c}.cy.ts`)
  with matrix filtering.
- **Browser**: test on an installed browser (`--browser chrome`); Electron is
  deprecated as a test browser.
- **`numTestsKeptInMemory`**: default is 50 — reduce on small CI runners
  to ~10 to lower RAM pressure.
- **Node**: Cypress 16 needs Node 22, 24 or 26+; cache npm in `setup-node`.
- **Component tests** are much faster than E2E — move atomic assertions
  into component tests when possible.
- **`modifyObstructiveCode`**: default `true`; Cypress strips frame-busting
  code from the app so it can run inside its iframe. Turn it off only if that
  rewrite breaks your app.

## Security (top 5)

1. **No tokens in committed `cypress.config.ts`** — inject secrets
   from CI environment variables and read them with `cy.env()`. Never put a secret in
   `expose`: page scripts can read it.
2. **`cypress.env.json`** is per-developer, gitignored; never committed.
3. **Test-only endpoints**: prefer an API login route that bypasses MFA so
   E2E doesn't request real TOTP codes; isolate it from prod with feature
   flag.
4. **Sandboxing cookies / storage**: `cy.session` scopes per spec; share
   across specs (`cacheAcrossSpecs`) only when intended.
5. **No prod traffic**: point tests at dedicated staging / ephemeral env;
   teardown test users.

## Official docs & references

- Cypress docs: https://docs.cypress.io/
- Configuration reference: https://docs.cypress.io/app/references/configuration
- Best practices: https://docs.cypress.io/app/references/best-practices
- `cy.intercept`: https://docs.cypress.io/api/commands/intercept
- Custom commands: https://docs.cypress.io/api/cypress-api/custom-commands
- `cy.session`: https://docs.cypress.io/api/commands/session
- Component testing: https://docs.cypress.io/app/component-testing/get-started
- Cypress Cloud: https://docs.cypress.io/cloud/get-started/introduction
- Migration guide (removed APIs per major): https://docs.cypress.io/app/references/migration-guide
- cypress-axe: https://github.com/component-driven/cypress-axe
- @testing-library/cypress: https://testing-library.com/docs/cypress-testing-library/intro/
- cypress-real-events: https://github.com/dmtrKovalenko/cypress-real-events
- GitHub Action: https://github.com/cypress-io/github-action