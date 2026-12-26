---
name: unit-testing
description: Use this skill to write unit tests with Vitest, Jest, pytest or JUnit 5/6 — choosing what deserves one, boundary and table-driven cases, fakes vs stubs vs mocks, controlling clock, randomness and I/O, property-based testing (fast-check, Hypothesis) and coverage of changed lines (diff-cover). Trigger on "unit test", "vitest", "jest", "pytest", "junit", "mock", "stub", "fake timers", "parametrize", "property-based", "test coverage". Do NOT use for browser components (cypress/playwright), HTTP endpoints (api-testing), or to judge tests that already exist (test-review).
---

# Unit Testing Best Practices

A unit test calls code directly, in memory, in milliseconds. It is the
cheapest place to prove a rule, so rules belong here and not in an E2E test.

## When to use / When NOT to use

| Use when | Do NOT use when |
| --- | --- |
| Business rules, calculations, parsing, validation | A component in a real browser (use `cypress` or `playwright`) |
| Many combinations of input | Status, schema or auth of an endpoint (use `api-testing`) |
| Reproducing a bug before fixing it | SQL, ORM mappings: use an integration test with a real database |
| Error paths that are hard to cause from outside | Reviewing existing tests (use `test-review`) |

**What does not deserve one:** getters, framework configuration, code that only
passes values along, and private functions (test them through the public one).

## Core stack & versions

Checked on 2026-12-26. Use what the project already has; do not add a second
runner.

| Stack | Runner | Property-based | Coverage |
| --- | --- | --- | --- |
| JS/TS | Vitest 5.1.2 (Node 22.12+) or Jest 30.5.2 | `fast-check` 5.0.1 | `@vitest/coverage-v8` |
| Python | pytest 9.2.0 | `hypothesis` 6.179.0 | `pytest-cov` 7.1.0 |
| Java | JUnit Jupiter 6.1.3 (Java 17+; JUnit 5 uses the same API) | — | JaCoCo |

Coverage of changed lines in any of them: `diff-cover` 12.0.0 (package
`diff_cover`, Python 3.11+).

## Best practices checklist

1. ✅ **Start from a scenario** (Given/When/Then). One behaviour per test.
2. ✅ **Name the behaviour, not the function**: "free shipping from 100 up",
   not "test calculate".
3. ✅ **Test each limit and its neighbour**: 99.99 and 100, empty and one item,
   the last valid day and the next one.
4. ✅ **Write expected values as literals.** Never recompute them with the
   formula of the code.
5. ✅ **Use a table** when only the data changes. Use separate tests when the
   behaviour changes.
6. ✅ **Test the error paths**: the type and the message or code that callers
   depend on.
7. ✅ **Control the clock, randomness and I/O.** Prefer passing them in as
   parameters; fake timers are for code you cannot change.
8. ✅ **Prefer a fake to a mock.** Mock only when the call itself is the
   behaviour ("the customer is charged once").
9. ✅ **See the test fail once**, before the code exists or by breaking the
   code on purpose.
10. ✅ **Fix a bug test-first**: the new test reproduces it, then the fix passes.
11. ✅ **Keep tests independent**: they pass alone and in any order.

### Fake, stub or mock?

| Double | What it is | Use it for |
| --- | --- | --- |
| **Fake** | A small working version (in-memory repository) | State you read back afterwards |
| **Stub** | Returns a fixed answer | Leading the code into a branch, such as a timeout |
| **Mock** | Also records how it was called | An effect that leaves the system: charge, e-mail, event |

Replace what you do **not** own and cannot run in memory (network, clock, disk,
payment). Never replace the code under test, or simple collaborators.

## Canonical patterns

The same rules in the three stacks: shipping is free from 100 up, otherwise the
carrier sets the price; a quote is valid until its expiry instant, inclusive.

### Vitest

```js
// src/shipping.js
export async function quoteShipping(total, zip, carrier) {
  if (total < 0) throw new RangeError('total must not be negative');
  if (total >= 100) return 0;
  return carrier.price(zip);
}

export function isExpired(quote) {
  return Date.now() > quote.expiresAt.getTime();
}

export function splitCents(cents, parts) {
  const base = Math.floor(cents / parts);
  const rest = cents % parts;
  return Array.from({ length: parts }, (_, i) => base + (i < rest ? 1 : 0));
}
```

```js
// test/shipping.test.js
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { isExpired, quoteShipping } from '../src/shipping.js';

const carrier = { price: async () => 20 };

describe('quoteShipping', () => {
  it.each([
    { total: 0, expected: 20 },
    { total: 99.99, expected: 20 },
    { total: 100, expected: 0 },
  ])('total $total costs $expected', async ({ total, expected }) => {
    expect(await quoteShipping(total, '01001-000', carrier)).toBe(expected);
  });

  it('rejects a negative total', async () => {
    await expect(quoteShipping(-0.01, '01001-000', carrier)).rejects.toThrow(RangeError);
  });

  it('reports the failure when the carrier is down', async () => {
    const down = { price: async () => { throw new Error('carrier timeout'); } };
    await expect(quoteShipping(50, '01001-000', down)).rejects.toThrow('carrier timeout');
  });
});

describe('isExpired', () => {
  const quote = { expiresAt: new Date('2026-03-10T12:00:00Z') };

  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it.each([
    ['2026-03-10T12:00:00.000Z', false],
    ['2026-03-10T12:00:00.001Z', true],
  ])('at %s expired is %s', (now, expected) => {
    vi.setSystemTime(new Date(now));
    expect(isExpired(quote)).toBe(expected);
  });
});
```

**Property-based**: state a rule that holds for *every* input and let the tool
look for a counterexample. Good candidates: round trips (encode/decode), sums
that must match, sorting, idempotence.

```js
// test/split.test.js
import * as fc from 'fast-check';
import { expect, it } from 'vitest';
import { splitCents } from '../src/shipping.js';

it('the parts always add up to the total and differ by at most 1 cent', () => {
  fc.assert(
    fc.property(fc.nat(1_000_000), fc.integer({ min: 1, max: 48 }), (cents, parts) => {
      const split = splitCents(cents, parts);
      expect(split.reduce((sum, value) => sum + value, 0)).toBe(cents);
      expect(Math.max(...split) - Math.min(...split)).toBeLessThanOrEqual(1);
    }),
  );
});
```

### Jest differences

| Vitest | Jest |
| --- | --- |
| `import { expect, it, vi } from 'vitest'` | Globals, or `import { expect, it, jest } from '@jest/globals'` |
| `vi.fn()`, `vi.spyOn()` | `jest.fn()`, `jest.spyOn()` |
| `vi.useFakeTimers()`, `vi.setSystemTime()` | `jest.useFakeTimers()`, `jest.setSystemTime()` |
| `vi.mock(path, factory)`: the factory returns the module | `jest.mock(path, factory)`: add `__esModule: true` for a default export |
| ES modules work by default | CommonJS by default; ES modules need `node --experimental-vm-modules` or Babel |
| `vitest run`, `--changed` | `jest`, `--changedSince=main` |

### pytest

```toml
# pyproject.toml: lets the tests import from src/
[tool.pytest.ini_options]
pythonpath = ["src"]
```

```python
# src/shipping.py
from datetime import datetime


def quote_shipping(total, zip_code, carrier):
    if total < 0:
        raise ValueError("total must not be negative")
    if total >= 100:
        return 0
    return carrier.price(zip_code)


def is_expired(expires_at: datetime, now: datetime) -> bool:
    return now > expires_at


def split_cents(cents, parts):
    base, rest = divmod(cents, parts)
    return [base + (1 if i < rest else 0) for i in range(parts)]
```

```python
# tests/test_shipping.py
from datetime import datetime, timedelta, timezone

import pytest
from hypothesis import given
from hypothesis import strategies as st

from shipping import is_expired, quote_shipping, split_cents


class FakeCarrier:
    def __init__(self, prices):
        self.prices = prices

    def price(self, zip_code):
        return self.prices[zip_code]


CARRIER = FakeCarrier({"01001-000": 20})


@pytest.mark.parametrize(("total", "expected"), [(0, 20), (99.99, 20), (100, 0)])
def test_free_shipping_starts_at_100(total, expected):
    assert quote_shipping(total, "01001-000", CARRIER) == expected


def test_rejects_a_negative_total():
    with pytest.raises(ValueError, match="must not be negative"):
        quote_shipping(-0.01, "01001-000", CARRIER)


@pytest.mark.parametrize(("late_by", "expected"), [(0, False), (1, True)])
def test_quote_is_valid_until_the_expiry_instant(late_by, expected):
    expires_at = datetime(2026, 3, 10, 12, tzinfo=timezone.utc)
    now = expires_at + timedelta(microseconds=late_by)
    assert is_expired(expires_at, now) is expected


@given(cents=st.integers(0, 1_000_000), parts=st.integers(1, 48))
def test_parts_add_up_to_the_total(cents, parts):
    split = split_cents(cents, parts)
    assert sum(split) == cents
    assert max(split) - min(split) <= 1
```

`is_expired` receives `now`, so no clock library is needed. When you cannot
change the signature, use [`time-machine`](https://time-machine.readthedocs.io/en/latest/).

### JUnit 5/6

```java
// src/main/java/com/example/Shipping.java
package com.example;

import java.math.BigDecimal;
import java.time.Clock;
import java.time.Instant;

public class Shipping {
    public interface Carrier {
        BigDecimal price(String zip);
    }

    private static final BigDecimal FREE_FROM = new BigDecimal("100");
    private final Carrier carrier;
    private final Clock clock;

    public Shipping(Carrier carrier, Clock clock) {
        this.carrier = carrier;
        this.clock = clock;
    }

    public BigDecimal quote(BigDecimal total, String zip) {
        if (total.signum() < 0) throw new IllegalArgumentException("total must not be negative");
        return total.compareTo(FREE_FROM) >= 0 ? BigDecimal.ZERO : carrier.price(zip);
    }

    public boolean isExpired(Instant expiresAt) {
        return clock.instant().isAfter(expiresAt);
    }
}
```

```java
// src/test/java/com/example/ShippingTest.java
package com.example;

import static org.junit.jupiter.api.Assertions.*;

import java.math.BigDecimal;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;

class ShippingTest {
    private static final Instant NOW = Instant.parse("2026-03-10T12:00:00Z");
    private final Shipping shipping =
            new Shipping(zip -> new BigDecimal("20"), Clock.fixed(NOW, ZoneOffset.UTC));

    @ParameterizedTest(name = "total {0} costs {1}")
    @CsvSource({"0, 20", "99.99, 20", "100, 0"})
    void freeShippingStartsAt100(BigDecimal total, BigDecimal expected) {
        assertEquals(expected, shipping.quote(total, "01001-000"));
    }

    @Test
    void rejectsNegativeTotal() {
        assertThrows(IllegalArgumentException.class,
                () -> shipping.quote(new BigDecimal("-0.01"), "01001-000"));
    }

    @ParameterizedTest(name = "expiry {0}: expired is {1}")
    @CsvSource({"2026-03-10T12:00:00Z, false", "2026-03-10T11:59:59.999Z, true"})
    void quoteIsValidUntilTheExpiryInstant(Instant expiresAt, boolean expected) {
        assertEquals(expected, shipping.isExpired(expiresAt));
    }
}
```

`junit-jupiter` already includes `@ParameterizedTest`. Set Surefire to
3.x in the `pom.xml`. An older one can report success with **zero** tests run:
2.12.4 does it with any JUnit 5 or 6, and 2.22.2 from JUnit 5.12 on. Check the
count, not only the green build.

## Coverage

Coverage finds code that **no** test runs. It does not say that a test checks
anything, so a repo-wide percentage is a poor target. Gate the lines that the
PR changed instead:

```bash
npx vitest run --coverage --coverage.reporter=cobertura --coverage.include="src/**"
diff-cover coverage/cobertura-coverage.xml --compare-branch=origin/main --fail-under=80
```

```bash
pytest --cov=src --cov-report=xml
diff-cover coverage.xml --compare-branch=origin/main --fail-under=80
```

In CI, fetch the history (`fetch-depth: 0` in `actions/checkout`); without it
there is no base branch to compare with. When coverage is high and bugs still
escape, use mutation testing (`test-review`).

## Common pitfalls / anti-patterns

- ❌ Mocking the function under test, or so much that only mocks are left.
- ❌ Asserting the order of internal calls. The test breaks on every refactor.
- ❌ `Date.now()`, `new Date()` or `random()` in the expected value.
- ❌ `sleep` to wait for async code. `await` it, or advance the fake clock.
- ❌ Fake timers left on after the test. Restore them in `afterEach`.
- ❌ Mutable state in a module variable shared by tests.
- ❌ An in-memory database standing in for the production one in a query test.
- ❌ Money as floating point in new code. Use cents or a decimal type.

## Testing & validation

- Run the new test alone, then the whole suite.
- Break the code on purpose (`>=` to `>`) and see a test fail. If none does,
  the limit is not covered.
- Paste the real output with the number of tests that ran.

## Security

1. No real customer data in fixtures; generate it.
2. Read secrets from the environment, and use obviously false values in tests.

## Official docs & references

- Vitest: https://vitest.dev/api/vi
- Vitest timers: https://vitest.dev/guide/mocking/timers
- Jest object: https://jestjs.io/docs/jest-object
- Jest and ES modules: https://jestjs.io/docs/ecmascript-modules
- pytest parametrize: https://docs.pytest.org/en/stable/how-to/parametrize.html
- JUnit user guide: https://docs.junit.org/current/user-guide/
- fast-check: https://fast-check.dev/
- Hypothesis: https://hypothesis.readthedocs.io/en/latest/
- diff-cover: https://github.com/Bachmann1234/diff_cover
- Test doubles: https://martinfowler.com/bliki/TestDouble.html
