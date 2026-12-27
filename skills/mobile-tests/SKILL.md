---
name: mobile-tests
description: Use this skill for mobile E2E testing across stacks — Flutter `integration_test`, iOS native `XCUITest`, React Native `Detox`, Maestro cross-platform flows. Trigger on "integration_test", "XCUITest", "Detox", "Maestro", "mobile E2E", "tap on element", "accessibility identifier", "UI test host". Use ONLY for mobile native / RN / Flutter tests; for web E2E use playwright / cypress skills.
---

# Mobile E2E Testing Best Practices

## When to use / When NOT to use

| Use when | Do NOT use when |
| --- | --- |
| Mobile app E2E (Flutter, native iOS, React Native) | Pure widget/component unit tests (use flutter_test / XCTest / Jest + React Native Testing Library; for Jest see `unit-testing`) |
| Cross-platform flows in Maestro when a thin layer is enough | Performance tests (use Xcode Instruments / Flutter DevTools in profile mode) |
| Store screenshots & release smoke tests | Web-based mobile viewport tests (use Playwright mobile viewports) |

## Core stack & versions

- **Flutter `integration_test`** package: ships with Flutter SDK ≥ 3.0;
  replaces the older `flutter_driver` (do not use `flutter_driver`).
- **iOS `XCUITest`**: UI testing on top of XCTest (`XCTestCase` subclasses;
  mark them `@MainActor` under Swift 6 strict concurrency).
- **React Native `Detox`** 20.x — gray-box: it synchronizes with the app and
  runs on Jest. On iOS it supports **simulators only**.
- **Maestro** — YAML-driven, cross-platform; great for smoke flows, with
  Maestro Studio for authoring.
- **Android Espresso** — native Android counterpart of `XCUITest`.
- **Firebase Test Lab / AWS Device Farm** for real-device lab matrix.

## Project structure (canonical, Flutter example)

```
my_app/
├── integration_test/
│   ├── app_test.dart
│   ├── helpers/                    # shared test helpers
│   │   └── auth_helper.dart
│   ├── pages/
│   │   └── login_page.dart
│   └── smoke_test.dart
└── lib/
```

## Best practices checklist

### Flutter `integration_test`

1. ✅ Use the official `integration_test` package, not `flutter_driver`.
2. ✅ Initialize with `IntegrationTestWidgetsFlutterBinding.ensureInitialized()`
   at top of the test file.
3. ✅ Use `tester.tap(find.byKey(const Key('email')))`; set a stable **Key**
   on key widgets in production code. Fall back to `find.byType` /
   `find.byTooltip`.
4. ✅ Use `find.bySemanticsLabel` when testing accessibility labels —
   verifies both test identity and a11y labelling in one go.
5. ✅ Pump-and-settle: `await tester.pumpAndSettle();` after an action that
   animates. Its first argument is the interval **between frames**, not a
   timeout; the timeout is the third one and defaults to 10 minutes.
6. ✅ With an endless animation (spinner), `pumpAndSettle` never settles. Pump
   in a loop until the finder matches or a deadline passes (see the
   `pumpUntilFound` helper below).
7. ✅ Press back via `await tester.pageBack();` — backs through Navigator
   stack safely.
8. ✅ Native UI (permission dialogs, notifications) is out of reach for
   `integration_test`; use Patrol or Maestro for those flows.
9. ✅ Golden images: `await expectLater(find.byType(MyApp),
   matchesGoldenFile(goldenPath))`, with the path relative to the test file.
10. ✅ Run on a chosen device: `flutter test integration_test -d <device-id>`
   (list ids with `flutter devices`).
11. ✅ Use `testWidgets('Title (a11y): action', ...)` — annotate title with
   `a11y:` prefix when the case is focused on a11y.

### iOS `XCUITest`

12. ✅ One `XCTestCase` subclass per feature area, inheriting a base for
    setup/teardown.
13. ✅ Use `app.buttons["Sign In"]` (accessibility identifier) — set
    `accessibilityIdentifier` in production code on key elements.
14. ✅ Find text fields by identifier too (`app.textFields["email"]`), not by
    placeholder text, which changes with the copy and the language.
15. ✅ Wait for elements: `XCTAssertTrue(button.waitForExistence(timeout: 5))`
    — never `sleep()`.
16. ✅ Use `app.swipeUp(velocity: .fast)` rather than fixed-offset swipes —
    resilient to dynamic type sizing.
17. ✅ Screenshots: `XCTAttachment(screenshot: app.screenshot())` with
    `lifetime = .keepAlways`, then `add(attachment)`. (`snapshot("...")` is a
    fastlane helper, not XCTest.)
18. ✅ Ambiguous matches: `app.buttons.matching(identifier: "row.delete")
    .element(boundBy: 0)`, or scope the query to a container first.
19. ✅ Run on a real device in CI via `xcodebuild test
    -destination 'platform=iOS,id=<udid>'`.
20. ✅ Give each CI job its own `-derivedDataPath`, so jobs never share stale
    build products.
21. ✅ Use **Launch Arguments / Launch Environment** to seed state:
    `app.launchArguments += ["-UITEST_SEED_USER", "alice"]; app.launchEnvironment["API_BASE_URL"]
    = "https://staging..."`.

### React Native `Detox`

22. ✅ Detox Startup config (`detox.config.js`) — `configurations` per env
    (ios.sim.debug / ios.sim.release / android.emu.release).
23. ✅ Use **`testID`** prop in RN components and `element(by.id(testID))`
    in tests — same `data-testid` philosophy on web.
24. ✅ Match in components: `<TouchableOpacity testID="login.submit" />`
    and `await waitFor(element(by.id('login.submit')))
    .toBeVisible().withTimeout(5000)`.
25. ✅ Use `device.reloadReactNative()` between tests, NOT
    `device.launchApp({ newInstance: true })` unless demanded — far
    faster; the bridge stays warm.
26. ✅ Mock the network with a local mock server that the app calls, or a mock
    build (`*.mock.js` files via Metro). `nock`/`msw` in the test process
    cannot intercept requests: the app runs in a separate process.
27. ✅ Use `await device.setURLBlacklist(['.*analytics.example.com.*'])` so
    Detox does not wait for telemetry calls before each action.
28. ✅ Run the **release** configuration (`-c ios.sim.release`) in CI: no Metro,
    closer to what ships. For real iPhones use XCUITest or Maestro.

### Maestro cross-platform

29. ✅ Use Maestro Studio to record flows: `maestro studio` opens a
    window you click through; writes YAML line by line.
30. ✅ Keep flows small ("login", "checkout"), not one end-to-end script; chain
    them through `runFlow` in main flows.

### Common / CI

31. ✅ Use **Firebase Test Lab** or **AWS Device Farm** for matrix device
    runs: nightly and before a release, not on every PR.
32. ✅ Parallelize via sharded suites with one device per shard.
33. ✅ No production backend — test against staging or a mock server.
34. ✅ PRs run on simulators/emulators (fast feedback); run critical flows on
    real devices before a release.

## Canonical patterns

### Flutter integration_test (login flow)

```dart
// integration_test/login_test.dart
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:my_app/main.dart' as app;

/// Waits for a widget even while a spinner keeps the app from settling.
Future<void> pumpUntilFound(WidgetTester tester, Finder finder,
    {Duration timeout = const Duration(seconds: 10)}) async {
  final deadline = DateTime.now().add(timeout);
  while (finder.evaluate().isEmpty) {
    if (DateTime.now().isAfter(deadline)) fail('Timed out waiting for $finder');
    await tester.pump(const Duration(milliseconds: 100));
  }
}

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('User can log in', (tester) async {
    app.main();
    await pumpUntilFound(tester, find.byKey(const Key('email')));

    await tester.enterText(find.byKey(const Key('email')), 'a@b.com');
    await tester.enterText(find.byKey(const Key('password')), 'secret123');
    await tester.tap(find.byKey(const Key('submit')));

    await pumpUntilFound(tester, find.text('Welcome'));
    expect(find.text('Welcome'), findsOneWidget);
  });
}
```

Run: `flutter test integration_test/login_test.dart -d <device-id>`.

### iOS XCUITest (login)

```swift
// AppUITests/LoginUITests.swift
import XCTest

final class LoginUITests: XCTestCase {
  @MainActor
  func testUserCanLogIn() throws {
    let app = XCUIApplication()
    app.launchEnvironment["API_BASE_URL"] = "https://staging.example.com"
    app.launchArguments += ["-UITEST_SEED_USER", "alice"]
    app.launch()

    let email = app.textFields["login.email"]      // accessibilityIdentifier
    XCTAssertTrue(email.waitForExistence(timeout: 5))
    email.tap()
    email.typeText("a@b.com")

    let pwd = app.secureTextFields["login.password"]
    pwd.tap()
    pwd.typeText("secret123")

    app.buttons["login.submit"].tap()

    XCTAssertTrue(app.staticTexts["Welcome"].waitForExistence(timeout: 5))
  }
}
```

Run: `xcodebuild test -scheme MyApp -destination 'platform=iOS Simulator,name=<simulator>,OS=latest'`
(names: `xcrun simctl list devices available`).

### React Native Detox (login)

```ts
// e2e/login.e2e.ts
describe('Login', () => {
  beforeAll(async () => {
    await device.launchApp({ newInstance: true, permissions: { notifications: 'YES' } });
  });

  it('shows welcome after submit', async () => {
    await element(by.id('email')).tap();
    await element(by.id('email')).typeText('a@b.com');
    await element(by.id('password')).typeText('secret123\n');
    await element(by.id('submit')).tap();
    await waitFor(element(by.text('Welcome'))).toBeVisible().withTimeout(5000);
  });
});
```

### Maestro YAML

```yaml
# .maestro/login.yaml
appId: com.example.myapp
---
- launchApp:
    clearState: true
- tapOn:
    id: "email"
- inputText: "a@b.com"
- tapOn:
    id: "password"
- inputText: "secret123"
- tapOn:
    text: "Sign In"
- assertVisible:
    text: "Welcome"
```

## Common pitfalls / anti-patterns

- ❌ `flutter_driver` (legacy) — switch to `integration_test`.
- ❌ Asserting `element.exists` right after an action in `XCUITest` — it does
  not wait; use `.waitForExistence(timeout:)`.
- ❌ `pumpAndSettle(Duration(seconds: 2))` as a "wait 2 seconds" in Flutter —
  that is the frame interval, and it hangs on endless animations.
- ❌ `app.buttons["Submit"]` (text) instead of accessibility identifier —
  fragile to localization; set `accessibilityIdentifier` on production
  code.
- ❌ Detox `device.launchApp({ newInstance: true })` on every test —
  slow; use `reloadReactNative()` where state reset is
  sufficient.
- ❌ Maestro flows longer than ~30 steps — extract partial flows into separate `.yaml` files via `runFlow:`.
- ❌ Real prod credentials in CI launch environment.
- ❌ Tests against real network (slow; flaky) — mock or use staging.
- ❌ Simulators with derived data not cleared between CI runs.
- ❌ Hiding Detox flakiness behind `--retries` — use it to detect flaky tests,
  then fix the synchronization problem.

## Testing & validation

- Flutter: `flutter test integration_test` always needs a target (device,
  emulator, simulator or desktop); choose it with `-d <device-id>`.
- iOS: `xcodebuild test -scheme MyApp -destination '...'` runs every test in
  the scheme's test plan; narrow it with `-only-testing:<Target>/<Class>`.
- Detox: `detox test -c ios.sim.release` runs `e2e/*.e2e.ts` via Jest.
- Maestro: `maestro test .maestro/login.yaml` runs the flow once;
  supports `--format junit` for CI integration.
- Detox screenshots: `await device.takeScreenshot('welcome')`, saved with the
  run's artifacts.

## Performance & tuning

- iOS: build once with `xcodebuild build-for-testing`, then run shards with
  `test-without-building`.
- Detox: prefer `by.id`; it does not depend on copy or language.
- Flutter: every integration test file is a separate app build and launch;
  group related cases in one file.
- Detox workers are Jest workers: `detox test -c ios.sim.release --maxWorkers 3`
  uses one simulator per worker, so size it to the CI machine.

## Security (top 5)

1. **No real credentials** — seed test-only users via `launchEnvironment` /
   `--dart-define`. Never ship a test-only auth bypass in a release build.
2. **Fake identities** — no real names or addresses in tests; use
   `@test.invalid` emails.
3. **Test snapshots** can contain rendered PII of test users — ephemeral
   only; never persist to long-term storage.
4. **Device Farm upload** of binaries to AWS / Firebase — scope IAM to
   your project; rotate access keys for upload.
5. **Maestro Cloud tokens** stored as CI secrets; never in `.maestro/`.

## Official docs & references

- Flutter integration_test: https://docs.flutter.dev/testing/integration-tests
- XCTest / XCUITest: https://developer.apple.com/documentation/xctest
- XCUITest tutorial: https://developer.apple.com/library/archive/documentation/DeveloperTools/Conceptual/testing_with_xcode/chapters/09-ui_testing.html
- Detox docs: https://wix.github.io/Detox/
- Detox config reference: https://wix.github.io/Detox/docs/introduction/project-setup
- Maestro docs: https://docs.maestro.dev/
- Maestro Studio: https://docs.maestro.dev/maestro-studio
- Firebase Test Lab: https://firebase.google.com/docs/test-lab
- AWS Device Farm: https://aws.amazon.com/device-farm/
- Espresso (Android): https://developer.android.com/training/testing/espresso