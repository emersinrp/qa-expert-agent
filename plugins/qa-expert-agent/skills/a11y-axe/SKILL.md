---
name: a11y-axe
description: Use this skill for accessibility testing with axe-core and WAI-ARIA semantics — axe-core (web), @axe-core/playwright, cypress-axe, jest-axe, Storybook (@storybook/addon-a11y), @axe-core/puppeteer, @axe-core/cli. Trigger on "axe-core", "WCAG", "accessibility", "jest-axe", "cypress-axe", "axe-playwright", "a11y", "ARIA", "screen reader", "Accessibility Insights", "VoiceOver tests". Use ONLY for accessibility testing; for general E2E use playwright/cypress skills.
---

# axe-core / Accessibility Best Practices

## When to use / When NOT to use

| Use when | Do NOT use when |
| --- | --- |
| Automated / gated a11y in CI for web | Proving full WCAG conformance — automation finds only part of the issues; manual testing is still required |
| Smoke-test a11y on every page in E2E suite | One-off audits (use Lighthouse / WAVE / the axe DevTools extension) |
| Storybook component testing via `@storybook/addon-a11y` | Native iOS / Android apps (use mobile-tests skill, Accessibility Inspector / Accessibility Scanner) |

## Core stack & versions

- **axe-core** latest (4.x). Rules are tagged per WCAG version and level.
- **Browser bindings**:
  - `@axe-core/playwright` — Playwright tests
  - `cypress-axe` — Cypress tests (community package; Deque publishes no
    official Cypress binding on npm)
  - `@axe-core/puppeteer` — Puppeteer scripts
  - `jest-axe` — Jest unit tests (component markup in jsdom)
  - `@storybook/addon-a11y` — runs axe on each story
- CLI: `@axe-core/cli` for one-off URL audits:
  `axe https://staging.example.com --tags wcag2a,wcag2aa,wcag21a,wcag21aa`.
- WCAG versions: WCAG 2.1 stable; WCAG 2.2 added "Focus Not Obscured",
  "Target Size (Minimum)", etc.

### Tags are not cumulative

`wcag2aa` runs only WCAG **2.0** AA rules. A gate that lists just `wcag2a` and
`wcag2aa` silently skips every rule added in 2.1. List all of them:

| Target | Tags |
| --- | --- |
| WCAG 2.0 AA | `wcag2a`, `wcag2aa` |
| WCAG 2.1 AA | `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa` |
| WCAG 2.2 AA | the four above + `wcag22aa` |

## Project structure (canonical)

```
project/
├── package.json
├── tests/
├── e2e/                              # Playwright/Cypress with axe checks
│   ├── home.a11y.spec.ts
│   ├── login.spec.ts
│   └── a11y-axe.test.ts           # reused helpers
├── src/
│   └── components/__tests__/         # jest-axe for component unit tests
└── .github/workflows/a11y.yml       # gate on critical violations
```

## Best practices checklist

1. ✅ Always test WCAG 2.1 AA as baseline CI target. WCAG 2.2 AA recommended
   for new projects.
2. ✅ Run axe inside one smoke E2E test (per page type), not every spec.
   Reduces total noise.
3. ✅ Scope axe runs to the rendered page via context selector
   (`AxeBuilder({ page }).include('#main-content').analyze()`).
4. ✅ Filter `violations` by `impact` — `critical`, `serious` should block,
   `moderate` rarely, `minor` rarely. Document the threshold.
5. ✅ Snapshot violations (count) in CI artifacts so you can trend week over
   week; raw violations pile up faster than reviewers can read them.
6. ✅ Use **custom rules** selection to disable rule violations that are
   impossible in your context (`color-contrast` when design tokens aren't
   final) — but document a tracking ticket.
7. ✅ Run axe in **component unit tests** too (`jest-axe`):
   `expect(await axe(container)).toHaveNoViolations()`. jsdom does not lay out
   the page, so `color-contrast` is never checked there.
8. ✅ `axe-core` cannot always know the visible label is descriptive — pair
   with manual screen-reader checks (VoiceOver / NVDA) for an ARIA labelling
   audit at least once per release.
9. ✅ Pair axe with **Storybook + `@storybook/addon-a11y`** — covers
   individual components in isolation against the same tag set.
10. ✅ Test components in **multiple states** — including error, loading,
    disabled — axe on a single happy state misses rules like "Input without
    label" that appear only in error.
11. ✅ Never `expect(violations).toEqual([])` blindly — assert on filtered
    violations, so known false positives don't break the suite.
12. ✅ **Keyboard navigation** manual smoke + **tab order** assertions. Axe
    does not press Tab, so it cannot tell whether the focus order makes sense.
13. ✅ ARIA roles per WAI-ARIA 1.2; verify via axe + VoiceOver on iOS/macOS
    + NVDA on Windows.
14. ✅ **Color contrast** must satisfy 4.5:1 (AA) minimum for body, 3:1 for
    large text (≥18pt or 14pt bold). Use `axe-core color-contrast` rule.
15. ✅ **Data tables**: use `<th scope="col|row">` headers; axe checks header
    and cell associations. Open tickets for legacy tables that fail.
16. ✅ **Forms**: every input has associated `<label for="...">`
    programmatically — `aria-labelledby` only when no `<label>` fits.
17. ✅ **Dynamic content**: `aria-live` for announcements without focusing;
    axe only sees the DOM at the moment it runs, so run it again after the
    update.
18. ✅ Use Accessibility Insights browser extension during dev for quick
    assessment (`Fastpass` shows automated issues + tab stops).
19. ✅ **Reduced motion**: respect `prefers-reduced-motion` CSS media query
    — axe does not check it, so assert it with the browser's
    reduced-motion emulation.
20. ✅ Audit page tree in tests that exercise theme switching — dark mode
    `color-contrast` differs and can silently break AA.
21. ✅ **Viewport** for each breakpoint — axe test lower-density layouts to
    ensure content doesn't overflow / stays operable at 320px width.
22. ✅ Skip a known violation as narrowly as possible: `.exclude(selector)`
    for one element, or `.disableRules([...])` for one test, with the ticket
    number in a comment. axe has no "ignore" attribute for markup.
23. ✅ Automated audits catch only part of WCAG — pair with manual tests
    using NVDA / VoiceOver at least once per release.
24. ✅ Adopt a "definition of done" that requires zero new `critical` /
    `serious` a11y violations for each PR.

## Canonical patterns

### Playwright + axe smoke

```ts
// e2e/a11y/home.a11y.spec.ts
import AxeBuilder from '@axe-core/playwright';
import { test, expect } from '@playwright/test';

const WCAG_21_AA = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'];

test('Home page has no blocking a11y violations', { tag: '@a11y' }, async ({ page }) => {
  await page.goto('/');
  const results = await new AxeBuilder({ page })
    .withTags(WCAG_21_AA)
    .analyze();

  const breaking = results.violations.filter(
    v => v.impact === 'critical' || v.impact === 'serious'
  );
  expect(breaking, JSON.stringify(breaking, null, 2)).toEqual([]);
});

test('Login form a11y', { tag: '@a11y' }, async ({ page }) => {
  await page.goto('/login');
  const results = await new AxeBuilder({ page })
    .withTags(WCAG_21_AA)
    .include('form')                    // scope
    .disableRules(['color-contrast'])   // TICKET-123: tokens being re-themed
    .analyze();
  expect(results.violations).toEqual([]);
});
```

### Cypress + axe

`import 'cypress-axe';` goes in `cypress/support/e2e.ts`. For the Cypress 16
peer-dependency issue, see the `cypress` skill.

```ts
// cypress/e2e/a11y.cy.ts
describe('Accessibility', () => {
  beforeEach(() => {
    cy.visit('/');
    cy.injectAxe();
  });
  it('Home passes WCAG 2.1 AA', () => {
    cy.checkA11y(undefined, {
      runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] },
    }, (violations) => {
      // 'log' must be registered in setupNodeEvents: on('task', { log: (m) => (console.log(m), null) })
      cy.task('log', violations.map((v) => v.id).join(','));
    });
  });
});
```

### Jest + jest-axe (component)

```ts
// src/components/Button/Button.test.tsx
import { render } from '@testing-library/react';
import { axe, toHaveNoViolations } from 'jest-axe';
expect.extend({ toHaveNoViolations });

it('Button has no a11y violations', async () => {
  const { container } = render(<button>Save</button>);
  const results = await axe(container);
  expect(results).toHaveNoViolations();
});
```

### CI gate (GitHub Actions)

```yaml
# .github/workflows/a11y.yml
jobs:
  a11y:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v7
        with: { node-version: 24, cache: npm }
      - run: npm ci
      - run: npx playwright install --with-deps
      - run: npx playwright test --project=chromium --grep "@a11y"
      - uses: actions/upload-artifact@v7
        if: always()
        with: { name: a11y-report, path: playwright-report/ }
```

### Exclude a rule with reason

```ts
const results = await new AxeBuilder({ page })
  .exclude('#legacy-banner')
  .disableRules(['region'])   // demoted because the page uses ARIA landmarks elsewhere
  .analyze();
```

## Common pitfalls / anti-patterns

- ❌ `expect(violations).toEqual([])` for the entire page — false positives
  from third-party widgets break the gate repeatedly.
- ❌ Scanning once per component of every storybook story — slow + noisy;
  prefer one combined Storybook a11y test job.
- ❌ Disabling rules globally with no comment / ticket — knowledge lost.
- ❌ Skipping `color-contrast` because "design is final" — the AA ratios are
  objective.
- ❌ Claiming a WCAG 2.1 gate with only `wcag2a` + `wcag2aa` tags.
- ❌ Using axe results as the END of accessibility testing — axe covers
  maybe half; pair with manual tests.
- ❌ Forgetting `aria-live` regions test — axe doesn't catch all of them at
  runtime; smoke manually.
- ❌ Marking tests as `// skip` because they are flaky on color-contrast with
  different fonts loaded async — wait for fonts via `await page.evaluate(() =>
  document.fonts.ready)`.
- ❌ Only testing desktop viewports — mobile breakpoints introduce a11y bugs
  (small touch targets, off-screen content).
- ❌ Scanning before the page settles — wait for the content you care about,
  and scan again after opening a menu, dialog or error state.

## Testing & validation

- Add axe to Playwright `*.a11y.spec.ts` with a single `@a11y` tag
  so CI can run them separately (`--grep "@a11y"`).
- Snapshot violations count in CI (`counts.json`) to trend.
- Manual pairing: run **NVDA / VoiceOver / TalkBack** for screen reader smoke
  across top user flows (login, checkout, dashboard).
- Use **Accessibility Insights Fastpass** browser extension for fast triage.
- **Storybook a11y**: install `@storybook/addon-a11y` and tick axe checks in
  each Story page during dev.

## Performance & tuning

- `axe-core` runs in ~50-200ms per page; smoke tests per page type, not per
  test, to keep E2E suite bounded.
- Use `.include(selector)` to scope to the relevant subtree; scan the shared
  header/footer once, not on every page.
- Run as a **smoke test** in parallel with functional tests rather than
  gating every functional test on it.

## Security (top 5)

1. axe itself doesn't expose anything sensitive; reports may leak DOM
   snippets — treat axe HTML reports as secrets-adjacent; do not publish
   internal UI screenshots/traces to public buckets.
2. While running axe against staging, use the same staging secrets policy as
   functional tests (no real PII).
3. axe JSON output may include user-generated content shown during testing;
   redact before persisting.
4. **Reports embed HTML snippets** of failing elements; keep tokens and
   personal data out of the pages you scan, or scope with `.include()`.
5. Browser-side axe doesn't transmit data anywhere; double-check no custom
   reporter posts results to a third party without approval.

## Official docs & references

- axe-core: https://github.com/dequelabs/axe-core
- axe-core rules: https://github.com/dequelabs/axe-core/blob/develop/doc/rule-descriptions.md
- @axe-core/playwright: https://github.com/dequelabs/axe-core-npm/tree/develop/packages/playwright
- axe-core API and tag list: https://github.com/dequelabs/axe-core/blob/develop/doc/API.md#axe-core-tags
- cypress-axe: https://github.com/component-driven/cypress-axe
- jest-axe: https://github.com/NickColley/jest-axe
- Storybook accessibility tests: https://storybook.js.org/docs/writing-tests/accessibility-testing
- WCAG 2.1: https://www.w3.org/TR/WCAG21/
- WCAG 2.2: https://www.w3.org/TR/WCAG22/
- WAI-ARIA 1.2: https://www.w3.org/TR/wai-aria-1.2/
- WAI tutorials: https://www.w3.org/WAI/
- Accessibility Insights: https://accessibilityinsights.io/
- WebAIM contrast checker: https://webaim.org/resources/contrastchecker/
- NVDA: https://www.nvaccess.org/
- VoiceOver (Apple): https://www.apple.com/accessibility/vision/
- axe CLI: https://github.com/dequelabs/axe-core-npm/tree/develop/packages/cli