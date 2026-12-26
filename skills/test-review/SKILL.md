---
name: test-review
description: Use this skill to review tests that already exist and find the ones that would stay green if the code broke — missing or impossible assertions, mocks of the code under test, swallowed failures, expected values copied from the implementation, names that promise more than the test checks — and to prove it with mutation testing (StrykerJS, mutmut, PIT, Stryker.NET). Trigger on "review these tests", "are these tests any good", "weak tests", "test quality", "mutation testing", "mutation score", "surviving mutant", "stryker", "mutmut", "pitest". Do NOT use to write new tests (use the framework skill) or to review production code.
---

# Test Review & Mutation Testing

One question drives the whole review: **if the code broke, would this test
fail?** A test that cannot fail is worse than no test, because it reports
protection that does not exist.

## When to use / When NOT to use

| Use when | Do NOT use when |
| --- | --- |
| Reviewing tests in a PR or an existing suite | Writing new tests (use the framework skill) |
| Coverage is high but bugs still escape | Reviewing production code |
| Checking tests written by an AI agent | Finding out why CI failed |
| Setting up a mutation testing gate | Measuring trends across runs (use `test-dashboards`) |

## Core stack & versions

Checked on 2026-12-26.

| Language | Tool | Version | Needs |
| --- | --- | --- | --- |
| JS/TS | `@stryker-mutator/core` + a runner (`vitest-runner`, `jest-runner`) | 10.2.0 | Node 22+ |
| Python | `mutmut` | 3.10.0 | pytest |
| Java | `pitest-maven` (+ `pitest-junit5-plugin` 1.2.3 for JUnit 5/6) | 1.31.1 | Maven or Gradle |
| .NET | `dotnet-stryker` | 5.2.0 | .NET SDK |

Lint plugins that catch the simple cases before a human looks:
`eslint-plugin-playwright`, `eslint-plugin-cypress`, `eslint-plugin-jest`,
`@vitest/eslint-plugin` (the older `eslint-plugin-vitest` stopped in 2024).

## Review procedure

1. **Set the scope.** A PR: the test files in the diff *and* the code they
   cover. A folder: say which files you read.
2. **Read the code under test first.** List its branches, limits and errors.
   Without that list you can only judge style.
3. **For each test, name one change to the code that should make it fail.**
   Then check that the assertions would notice. If you cannot name one, it is
   a finding.
4. **Compare the name with the body.** Read the inputs literally: a test
   called "exactly 100" that passes 150 does not test 100.
5. **Work out where the expected value comes from.** A literal or an
   independent source is good. The same formula as the code is a finding.
6. **Run the tests.** A review of tests that do not run is incomplete.
7. **Confirm doubts with a mutation**: the tool, if it is configured, or a
   copy of the project in a temporary folder (`mktemp -d`), deleted at the
   end. Never change the code in the repo, not even to undo it later.
8. **List what no test covers** among the branches from step 2.
9. **Give every test a verdict**, the good ones included. A test you did not
   mention looks like a test you approved.

## Signs of a weak test

| Sign | Why it does not protect | Fix |
| --- | --- | --- |
| No assertion (only a call or a log) | Passes for any result that does not throw | Assert the result |
| Assertion that accepts almost anything (`toBeDefined`, `not.toBeNull`, `is not None`) | A wrong value still passes | Assert the exact value |
| Mock replaces the function under test | The test checks the mock | Mock only the dependency, call the real function |
| Expected value uses the code's own formula | Catches a later change, but not a rule that is wrong in both | Write the literal: `68`, not `80 - 80 * 0.15` |
| `try/catch` with the assertion in the `catch` | Passes when nothing is thrown | `toThrow`, `pytest.raises`, `assertThrows` |
| Missing `await` on an async assertion | The test ends before the check | `await` it and enable the lint rule |
| Name promises a limit the input does not reach | The limit is not tested | Use the limit and its neighbour |
| Huge snapshot | Nobody reads the diff, so it gets updated blindly | Assert the few fields that matter |
| Fixed wait (`sleep`, `waitForTimeout`) | Hides a race and fails at random | Wait for the condition |
| Needs another test to run first | Fails alone or in another order | Create its own data |
| Conditional assertion (`if (x) expect(...)`) | Can skip the check silently | Make the condition part of the setup |

### What is NOT a finding

False alarms cost the review its credibility. Do not flag:

- A mock of a real external dependency (network, payment gateway, clock) when
  the test asserts what the code did with the answer.
- A short test. One precise assertion is enough for one behaviour.
- A table of cases with literal expected values.
- A good test that could have more cases. Report the missing case as a gap in
  coverage, not as a weak test.

## Mutation testing

The tool makes small changes to the code (`>=` becomes `>`) and runs the tests.
If some test fails, the mutant is **killed**. If none does, it **survived**:
that change could reach production unnoticed.

The examples use the same rule everywhere: shipping is free from 100 up.
A test that only tries 150 lets the `>=` → `>` mutant survive. Testing 100 and
99 kills it.

### JavaScript / TypeScript (StrykerJS)

```js
// src/shipping.js
export function isFreeShipping(total) {
  return total >= 100;
}
```

```js
// test/shipping.test.js
import { expect, it } from 'vitest';
import { isFreeShipping } from '../src/shipping.js';

it.each([
  [99, false],
  [100, true],
])('total %d: free shipping is %s', (total, expected) => {
  expect(isFreeShipping(total)).toBe(expected);
});
```

```js
// stryker.config.mjs
export default {
  testRunner: 'vitest',
  mutate: ['src/**/*.js'],
  reporters: ['clear-text', 'html', 'json'],
  thresholds: { high: 90, low: 80, break: 80 },
};
```

```bash
npm install --save-dev @stryker-mutator/core @stryker-mutator/vitest-runner
npx stryker run --mutate "src/shipping.js"   # only the file you changed
npx stryker run --incremental                # reuse the previous results
```

Stryker writes `reports/` and, when a run fails, leaves `.stryker-tmp/` behind.
Add both to `.gitignore`.

### Python (mutmut)

```toml
# pyproject.toml
[tool.mutmut]
source_paths = ["src/"]
only_mutate = ["src/shipping.py"]

[tool.pytest.ini_options]
pythonpath = ["src"]
```

```bash
mutmut run
mutmut results               # surviving mutants
mutmut show "$MUTANT"        # the change behind one name from that list
```

**`mutmut run` exits with 0 even when mutants survive**, so it cannot be the
CI gate by itself. Export the numbers and check them:

```python
# scripts/check_mutants.py
import json
import sys

MAX_SURVIVED = 0

with open("mutants/mutmut-cicd-stats.json") as file:
    stats = json.load(file)

# An interrupted run still exits 0, so count what has a result instead.
# With type_check_command set, this always stops: mutmut does not export that count.
finished = sum(stats[key] for key in ("killed", "survived", "no_tests", "timeout", "skipped"))
if stats["total"] == 0 or finished < stats["total"]:
    sys.exit(f"{finished} of {stats['total']} mutants have a result: not evaluated")
if stats["survived"] + stats["no_tests"] > MAX_SURVIVED:
    sys.exit(f"{stats['survived']} survived, {stats['no_tests']} without tests")
print(f"{stats['killed']} of {stats['total']} mutants killed")
```

```bash
mutmut run && mutmut export-cicd-stats && python scripts/check_mutants.py
```

### Java (PIT)

```xml
<!-- pom.xml, inside build/plugins -->
<plugin>
  <groupId>org.pitest</groupId>
  <artifactId>pitest-maven</artifactId>
  <version>1.31.1</version>
  <dependencies>
    <dependency>
      <groupId>org.pitest</groupId>
      <artifactId>pitest-junit5-plugin</artifactId>
      <version>1.2.3</version>
    </dependency>
  </dependencies>
  <configuration>
    <targetClasses>
      <param>${pit.target}</param>
    </targetClasses>
    <mutationThreshold>80</mutationThreshold>
  </configuration>
</plugin>
```

```bash
# every class of the package, then only the class you changed
mvn test-compile org.pitest:pitest-maven:mutationCoverage -Dpit.target='com.example.shipping.*'
mvn test-compile org.pitest:pitest-maven:mutationCoverage -Dpit.target=com.example.shipping.Shipping
```

`-DwithHistory` (incremental runs) fails on PIT 1.31.1 with "no history plugin
has been installed" unless you add a history plugin, so limit the classes
instead.

### .NET (Stryker.NET)

```bash
dotnet new tool-manifest
dotnet tool install dotnet-stryker
cd tests/Shop.Tests                       # run it from the test project
dotnet stryker --break-at 80
dotnet stryker --since:main --break-at 80 # only what changed since main
```

## Reading the result

- **A surviving mutant is a lead, not a defect.** Ask whether the change would
  matter to a user. If yes, there is a missing case. If the mutated code
  behaves the same (an *equivalent mutant*), ignore it and say why.
- **Do not chase 100%.** The 80 in the examples is only an example: start with
  the score you have as the threshold and raise it. The money, permission and data-loss code deserves the highest bar.
- **Mutate only the files that changed.** Every mutant runs tests, so the whole
  repo on every PR is too slow.
- **Zero mutants is "not evaluated", never "approved".** The tools disagree:

  | Tool | No mutants generated |
  | --- | --- |
  | StrykerJS 10.2.0, a test imports the file | exit 0, score `NaN` — **passes the gate** |
  | StrykerJS 10.2.0, no test imports it | exit 1, "No tests were executed" |
  | Stryker.NET 5.2.0 | exit 0, "unable to calculate a mutation score" — **passes the gate** |
  | PIT 1.31.1 | build fails, "No mutations found" |
  | mutmut 3.10.0 | exit 1 |

  With either Stryker, read the count from the report before trusting a green
  job. It is expected when the diff touches no code that can be mutated.

## How to report

Order findings by what could escape, not by file order:

1. **High** — the test cannot fail, or it covers money, permission or data.
2. **Medium** — it fails for some bugs but misses the one in its name.
3. **Low** — hard to read or slow, but it does protect.

For each one: `file:line`, the change to the code that would go unnoticed, and
the corrected assertion. Then the good tests in one line each, the untested
branches, and what you could not verify. If there are no findings, say so; do
not invent one.

## Common pitfalls / anti-patterns

- ❌ Judging by coverage. A test with no assertion still covers lines.
- ❌ Approving because the suite is green. Weak tests are always green.
- ❌ Reading only the test file. Half of these defects are only visible next to
  the code.
- ❌ Calling every mock a problem.
- ❌ Fixing the tests during the review. Report first; whoever owns the change
  decides.
- ❌ A high mutation threshold on day one of a legacy repo. The team turns the
  job off.

## Security

1. Mutation tools run your test suite many times. Never point it at a shared or
   production service.
2. HTML and JSON reports embed source code. Publish them only where the source
   itself may be read.

## Official docs & references

- StrykerJS configuration: https://stryker-mutator.io/docs/stryker-js/configuration/
- StrykerJS incremental mode: https://stryker-mutator.io/docs/stryker-js/incremental/
- Stryker.NET configuration: https://stryker-mutator.io/docs/stryker-net/configuration/
- mutmut: https://mutmut.readthedocs.io/
- PIT for Maven: https://pitest.org/quickstart/maven/
- eslint-plugin-playwright: https://github.com/mskelton/eslint-plugin-playwright
- eslint-plugin-cypress: https://github.com/cypress-io/eslint-plugin-cypress
- eslint-plugin-jest: https://github.com/jest-community/eslint-plugin-jest
- @vitest/eslint-plugin: https://github.com/vitest-dev/eslint-plugin-vitest
