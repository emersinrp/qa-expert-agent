---
name: browserstack
description: Use this skill for BrowserStack App Automate (mobile E2E on real devices) and App Live (manual/interactive mobile testing) — uploading apps, configuring capabilities (bstack:options), running XCUITest / Espresso / Detox / Appium suites on cloud, parallel sharding, local testing tunnel (BrowserStack Local), CI integration, screenshots and video artifacts, observability dashboard. Trigger on "BrowserStack", "App Automate", "App Live", "bstack:options", "browserstack local", "browserstack appium", "browserstack xcuitest", "browserstack espresso", "browserstack detox", "browserstack.yml", "BROWSERSTACK_ACCESS_KEY". Use ONLY for BrowserStack device-farm work; for local mobile E2E authoring use mobile-tests skill, for guidance picking a device farm use mobile-tests skill.
---

# BrowserStack Best Practices (App Automate + App Live)

## When to use / When NOT to use

| Use when | Do NOT use when |
| --- | --- |
| Run mobile E2E on real iOS / Android devices in CI | Local emulator/simulator dev loop (faster + free; use mobile-tests skill) |
| Verify parity across dozens of device/OS combos without buying hardware | Visual regression on web (use Percy / Chromatic — different products) |
| Manual QA needs interactive access to a real device they don't own | Need a device, carrier or SIM that is not in the BrowserStack catalog |
| Reproduce a bug reported on a specific device/OS combination | Need raw Instruments / Android profiler traces (not fully exposed in cloud) |

## Core stack & versions

- **App Automate**: runs `Appium`, `XCUITest` (iOS), `Espresso` (Android) and
  `Detox` (Android only, beta) suites on real devices.
- **App Live**: interactive manual sessions on real devices in the browser.
- **BrowserStack SDK** (`browserstack-node-sdk`, plus Java/Python equivalents):
  the simplest way to run Appium suites. It reads `browserstack.yml` and
  handles the app upload, the device matrix and the Local tunnel.
- **BrowserStack Local**: tunnel that lets a cloud device reach a private or
  internal environment.
- **REST API**: `https://api-cloud.browserstack.com/app-automate/...`, HTTP
  Basic auth with `USERNAME:ACCESS_KEY`.
- **Capabilities**: W3C keys (`platformName`, `appium:*`) at the top level;
  BrowserStack's own keys inside `bstack:options`.

## Project structure (canonical)

```
project/
├── browserstack.yml                   # SDK config: app, devices, tunnel (no secrets)
├── browserstack/
│   ├── upload_app.sh                  # REST upload (.ipa/.apk/.aab)
│   └── run_xcuitest.sh                # REST build trigger (XCUITest/Espresso)
└── .github/workflows/mobile-e2e.yml   # CI that triggers BrowserStack runs
```

## Best practices checklist

1. ✅ **Credentials via env, never in committed files**: `BROWSERSTACK_USERNAME`
   and `BROWSERSTACK_ACCESS_KEY`, from CI secrets.
2. ✅ Set **`projectName`, `buildName` and `sessionName`** in every run. Name
   sessions by feature so the dashboard is searchable.
3. ✅ Include the **git SHA** in `buildName`: `"orders-app 3f2a1c9"` → links
   dashboard build → CI run → commit.
4. ✅ **Pin device + OS version** (`iPhone 14` / `16`) for regression suites, so
   two runs are comparable.
5. ✅ Take device names from the API
   (`GET /app-automate/devices.json`), not from memory: the catalog changes
   and names must match exactly.
6. ✅ **Upload the app once per CI run**, then use the returned
   `bs://<app_id>` in every parallel session.
7. ✅ Use **`custom_id`** for a stable name across uploads. Reference it as the
   plain name (`"appium:app": "orders-app-staging"`), without the `bs://`
   prefix.
8. ✅ In CI prefer the exact **`app_url`** of that run: a `custom_id` points to
   the latest upload, so two concurrent builds can swap apps.
9. ✅ **Local tunnel only when needed**: set `local: true` in `bstack:options`
   when the app must reach an internal environment.
10. ✅ Give each CI job a unique **`localIdentifier`**, and pass the same value
    to the tunnel and to the capabilities.
11. ✅ **Stop the tunnel** in a step that always runs (`if: ${{ always() }}`).
12. ✅ **Evidence**: `networkLogs: true`, `deviceLogs: true` and `debug: true`
    (screenshots per command). `networkLogs` can capture tokens and personal
    data, so enable it on purpose.
13. ✅ **`idleTimeout`** defaults to 90 s and accepts up to 300 s. Raise it only
    for a measured reason; a slow test needs fixing, not a longer timeout.
14. ✅ **Parallelism is limited by the plan**: match the runner's worker count
    to your parallel slots. Extra sessions queue.
15. ✅ **Retry in the test runner**, at most once, and report what passed only
    on retry as flaky.
16. ✅ **Report the status**: Appium sessions do not know whether your
    assertions passed. The SDK sets it; without the SDK, call `PUT
    /app-automate/sessions/<session-id>.json`.
17. ✅ **XCUITest / Espresso** need two uploads, the app and the test suite,
    and one build request that references both.
18. ✅ **App Live for triage**: when CI fails on one device/OS, reproduce it by
    hand on the same combination.

## Canonical patterns

### Appium with the BrowserStack SDK (`browserstack.yml`)

```yaml
# userName / accessKey come from BROWSERSTACK_USERNAME / BROWSERSTACK_ACCESS_KEY
projectName: orders-app
buildName: orders-app-e2e
app: ./app/build/outputs/apk/staging/app-staging.apk
platforms:
  - platformName: android
    deviceName: Google Pixel 7 Pro
    platformVersion: "13.0"
  - platformName: android
    deviceName: Samsung Galaxy S22 Ultra
    platformVersion: "12.0"
browserstackLocal: false        # true only to reach a private environment
debug: true
networkLogs: false
```

Run a Node suite with `npx browserstack-node-sdk <your usual test command>`.

### Appium capabilities without the SDK

```ts
const capabilities = {
  platformName: 'ios',
  'appium:automationName': 'XCUITest',
  'appium:deviceName': 'iPhone 14 Pro Max',
  'appium:platformVersion': '16',
  'appium:app': process.env.BROWSERSTACK_APP,        // bs://<app_id> or a custom_id
  'bstack:options': {
    userName: process.env.BROWSERSTACK_USERNAME,
    accessKey: process.env.BROWSERSTACK_ACCESS_KEY,
    projectName: 'orders-app',
    buildName: `orders-app ${process.env.GIT_SHA}`,
    sessionName: 'Login flow',
    local: true,
    localIdentifier: process.env.BROWSERSTACK_LOCAL_IDENTIFIER,
    deviceLogs: true,
    idleTimeout: 90,
  },
};
```

### App upload via REST (shell)

```bash
#!/usr/bin/env bash
# browserstack/upload_app.sh <app path> [custom_id] → prints the bs:// url
set -euo pipefail

curl --fail-with-body -sS -u "$BROWSERSTACK_USERNAME:$BROWSERSTACK_ACCESS_KEY" \
  -X POST "https://api-cloud.browserstack.com/app-automate/upload" \
  -F "file=@$1" \
  -F "custom_id=${2:-orders-app-staging}" | jq -er .app_url
```

### CI with the Local tunnel (GitHub Actions)

```yaml
jobs:
  mobile-e2e:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v7
        with: { node-version: 24, cache: npm }
      - run: npm ci
      # These steps receive secrets: replace @master with a reviewed commit SHA
      - uses: browserstack/github-actions/setup-env@master
        with:
          username: ${{ secrets.BROWSERSTACK_USERNAME }}
          access-key: ${{ secrets.BROWSERSTACK_ACCESS_KEY }}
      - uses: browserstack/github-actions/setup-local@master
        with: { local-testing: start, local-identifier: random }
      - name: Upload the app and run the suite
        env:
          GIT_SHA: ${{ github.sha }}
        run: |
          # APP_PATH: the .apk/.ipa produced by your build job
          BROWSERSTACK_APP="$(./browserstack/upload_app.sh "$APP_PATH" "orders-app-$GIT_SHA")"
          export BROWSERSTACK_APP
          npm run test:e2e      # reads BROWSERSTACK_APP and BROWSERSTACK_LOCAL_IDENTIFIER
      - uses: browserstack/github-actions/setup-local@master
        if: ${{ always() }}
        with: { local-testing: stop }
```

### XCUITest build via REST

The tests are ordinary XCUITest code (see the `mobile-tests` skill); nothing in
Swift is BrowserStack-specific.

```bash
#!/usr/bin/env bash
# browserstack/run_xcuitest.sh <App.ipa> <UITests-Runner.zip>
set -euo pipefail
API="https://api-cloud.browserstack.com/app-automate/xcuitest/v2"
bs() { curl --fail-with-body -sS -u "$BROWSERSTACK_USERNAME:$BROWSERSTACK_ACCESS_KEY" "$@"; }

APP_URL="$(bs -X POST "$API/app" -F "file=@$1" | jq -er .app_url)"
SUITE_URL="$(bs -X POST "$API/test-suite" -F "file=@$2" | jq -er .test_suite_url)"

jq -n --arg app "$APP_URL" --arg suite "$SUITE_URL" \
  '{app: $app, testSuite: $suite, devices: ["iPhone 14-16"], project: "orders-app"}' |
  bs -X POST "$API/build" -H "Content-Type: application/json" -d @-
```

The request returns a `build_id` right away. Poll `GET $API/builds/<build_id>`
until it finishes and fail the CI job unless its status is `passed`. Espresso
works the same way under `/app-automate/espresso/v2`, with devices such as
`"Google Pixel 7-13.0"`.

### Detox (Android only, beta)

BrowserStack needs its own Detox build. In `package.json`:

```json
{ "devDependencies": { "detox": "npm:@browserstack/detox@20.51.3-cloud.0" } }
```

Upload the app to `/app-automate/detox/v2/android/app` and the test client to
`/app-automate/detox/v2/android/app-client`, then:

```js
// detox.config.js
module.exports = {
  testRunner: { args: { $0: 'jest', config: 'e2e/jest.config.js' } },
  apps: {
    'android.cloud': {
      type: 'android.cloud',
      app: process.env.BROWSERSTACK_APP,
      appClient: process.env.BROWSERSTACK_APP_CLIENT,
    },
  },
  devices: {
    cloud: {
      type: 'android.cloud',
      device: { name: 'Samsung Galaxy S22', osVersion: '12.0' },
    },
  },
  configurations: {
    'android.cloud': {
      device: 'cloud',
      app: 'android.cloud',
      cloudAuthentication: {
        username: process.env.BROWSERSTACK_USERNAME,
        accessKey: process.env.BROWSERSTACK_ACCESS_KEY,
      },
      session: {
        server: 'wss://detox.browserstack.com/init',
        project: 'orders-app',
        build: `orders-app ${process.env.GIT_SHA}`,
        name: 'Login flow',
      },
    },
  },
};
```

Run: `detox test -c android.cloud`. The integration is in beta: check the
current guide before you change versions.

### Set the session status (Appium without the SDK)

```bash
curl --fail-with-body -sS -u "$BROWSERSTACK_USERNAME:$BROWSERSTACK_ACCESS_KEY" \
  -X PUT "https://api-cloud.browserstack.com/app-automate/sessions/$SESSION_ID.json" \
  -H "Content-Type: application/json" \
  -d '{"status": "failed", "reason": "Welcome screen not shown"}'
```

## Common pitfalls / anti-patterns

- ❌ Hard-coding `BROWSERSTACK_ACCESS_KEY` in committed JSON, YAML or env files.
- ❌ Uploading the same `.ipa`/`.apk` per session instead of per CI run.
- ❌ Writing `bs://` in front of a `custom_id` — the prefix is only for the
  generated app id.
- ❌ Using `localTesting` as the capability — the key is `local`.
- ❌ Downloading the macOS Local binary on a Linux runner. The official action
  picks the right one.
- ❌ Leaving the tunnel open after the run, or sharing one `localIdentifier`
  between jobs.
- ❌ Pointing device sessions at production — use a staging environment.
- ❌ Treating "build triggered" as "tests passed" for XCUITest/Espresso: the
  POST returns before the tests run.
- ❌ Treating App Live sessions as E2E — they are manual; use them for triage.
- ❌ Running the full matrix before one device is green.

## Testing & validation

- After uploading, `GET /app-automate/recent_apps` shows the latest uploads;
  confirm that yours is there.
- **Smoke on one device first**; expand to the matrix once it is green.
- **Tunnel probe**: make the first spec load something that exists only on the
  internal environment. If it fails, the tunnel is the problem, not the app.
- Compare one older and one newer OS version of the same platform in the matrix.

## Performance & tuning

- Match worker count to the plan's parallel slots.
- Smaller binaries install faster: upload a minified (R8) or symbol-stripped
  build when the test does not need a debug one.
- Keep tests independent so they can run in any order and in parallel.
- Run a small device set on PRs and the full matrix nightly.

## Security (top 5)

1. **No app secrets in uploaded binaries** — the app leaves your network.
2. **Access keys** only in CI secrets, never in logs; rotate them periodically.
3. **Pin third-party actions** that receive the access key to a commit SHA.
4. **Test data only**: video, screenshots and network logs are stored by
   BrowserStack. Never sign in with a real customer account.
5. **Session links**: treat them as sensitive; share them in private channels,
   not in public issue trackers.

## Official docs & references

- BrowserStack docs (all products): https://www.browserstack.com/docs/
- App Automate home: https://www.browserstack.com/app-automate
- App Live home: https://www.browserstack.com/app-live
- Capabilities reference: https://www.browserstack.com/docs/app-automate/capabilities
- REST API: https://www.browserstack.com/docs/app-automate/api-reference/introduction
- Device list endpoint: https://www.browserstack.com/docs/app-automate/api-reference/appium/devices
- Session status endpoint: https://www.browserstack.com/docs/app-automate/api-reference/appium/sessions
- XCUITest: https://www.browserstack.com/docs/app-automate/xcuitest/getting-started
- Espresso: https://www.browserstack.com/docs/app-automate/espresso/getting-started
- Detox: https://www.browserstack.com/docs/app-automate/detox/getting-started
- GitHub Actions: https://www.browserstack.com/docs/app-automate/appium/integrations/github-actions
- Local testing: https://www.browserstack.com/docs/app-automate/appium/getting-started/local-testing
- Local binary flags: https://www.browserstack.com/docs/local-testing/binary-params
- Test Reporting & Analytics: https://www.browserstack.com/docs/test-reporting-and-analytics
