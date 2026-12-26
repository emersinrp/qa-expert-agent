---
name: jmeter
description: Use this skill for Apache JMeter work — load/performance/stress tests authored via GUI (Thread Group → Sampler → Listener), Test Plan (.jmx), JSR223 with Groovy for dynamic data, properties (-J/-G), distributed testing (master + slaves), non-GUI mode (`-n -t plan.jmx -l out.jtl`), CI integration, plugins (Custom Thread Groups, Dummy Sampler, Throughput Shaping Timer), analysis with Grafana/dashboard. Trigger on "JMeter", ".jmx", "Thread Group", "JSR223", "Distributed JMeter", "Throughput Controller", "jmeter-maven-plugin". Use ONLY for JMeter; for k6 use tests-back-performance-k6 skill, for Locust use tests-back-performance-locust skill.
---

# Apache JMeter Best Practices

## When to use / When NOT to use

| Use when | Do NOT use when |
| --- | --- |
| Team standardized on JMeter test plans (.jmx) | Modern k6/Locust is the team's chosen tool — use those skills |
| GUI scripting needed for QA teams less keen on code | Pure TS/JS workflow (k6 is faster to maintain) |
| Testing SOAP / JMS / legacy protocols (k6 gaps) | Load tests against a browser-like UI (use k6/browser or Playwright) |
| Reporting to stakeholders expecting JMeter HTML report | Need scheduled cron-style runs without infra |

## Core stack & versions

- **JMeter 5.6.3** is the current stable release; it needs Java 8+ (use a
  supported LTS such as 17 or 21).
- Docker image: `alpine/jmeter` (community-maintained, multi-arch). Pin the
  tag. Apache publishes no official image. The image sets the JVM heap itself
  (80% of free memory), so `JVM_ARGS` passed with `-e` is ignored.
- **Plugins Manager** (https://jmeter-plugins.org/) installed as jar in
  `lib/ext/`. Useful plugins: `Custom Thread Groups`, `Throughput Shaping
  Timer`, `Dummy Sampler`, `PerfMon` listener.
- **JSR223 + Groovy** is the recommended scripting engine. Beanshell is
  deprecated and slow. Keep *Cache compiled script if available*
  checked so the script compiles once.
- Backend listener → InfluxDB / Telegraf for live Grafana dashboards.

## Project structure (canonical)

```
perf/
├── plans/
│   ├── checkout_load.jmx
│   ├── checkout_stress.jmx
│   └── login_smoke.jmx
├── data/
│   └── users.csv                # CSV data set for parameterized users
├── properties/
│   ├── local.properties         # dev env values, gitignored secrets
│   ├── staging.properties
│   └── prod.properties
├── results/                     # .jtl outputs (gitignored)
├── reports/                     # HTML reports (gitignored)
├── Dockerfile
└── run.sh                       # wrapper for jmeter non-GUI
```

`.jmx` test plans committed; results and reports gitignored.

## Best practices checklist

1. ✅ **Non-GUI mode always in CI**: `jmeter -n -t plan.jmx -l out.jtl -e -o
   report/`. GUI mode is for authoring only.
2. ✅ `-e -o <dir>` generates the HTML dashboard after the run.
3. ✅ **Thread Group**: `Number of threads` = virtual users; `Ramp-up` =
   seconds to spread start; tick *Infinite* loop count **and** *Specify Thread
   lifetime* with a Duration for bounded runs — infinite without a duration
   never ends.
4. ✅ Prefer **Concurrency Thread Group** + **Throughput Shaping Timer**
   (plugins) for precise RPS scheduling over time.
5. ✅ **Stepping Thread Group** for staged stress tests (warm up in steps).
6. ✅ **CSV Data Set Config** for parameterized users/endpoints/payloads;
   one row per request; `Sharing mode = All threads` or `Current thread group`.
7. ✅ **JSR223 + Groovy** instead of Beanshell, with script caching on. Read
   variables with `vars.get("x")`, not `${x}`: a `${}` inside the script is
   substituted before compilation, which defeats the cache.
8. ✅ Variables `${VarName}` are thread-scoped; properties `${__P(prop)}`
   read a JVM property; `-J` sets local prop, `-G` sets distributed prop.
9. ✅ **HTTP Request Defaults** sets common base URL + headers + credentials
   for all samplers; samplers set only path-specific things.
10. ✅ **HTTP Header Manager** for headers (auth tokens); **HTTP Cookie
    Manager** for sessions (`Clear cookies each iteration` typically on).
11. ✅ **Response assertions** per sampler (response code equals 200, body
    contains the expected field); not on whole test plan.
12. ✅ **JSON Extractor** parses and chains values (`${user.id}` → next
    sampler payload).
13. ✅ **Timers**: `Constant Timer` only for small realism; rely on
    scheduler. `Synchronizing Timer` for spike tests with a synchronized
    barrier.
14. ✅ **Listeners** kept only for authoring; non-GUI run uses `-l` JTL +
    `-e` dashboard. Listeners cost memory under load.
15. ✅ **Backend Listener** pushes live metrics to InfluxDB → Grafana;
    crucial for distributed tests to aggregate across slaves.
16. ✅ **Distributed testing**: master + slaves via `remote_hosts` in
    `jmeter.properties` (or `-R host1,host2`); master sends plan via RMI.
17. ✅ **RMI SSL** is on by default: generate the keystore with
    `create-rmi-keystore.sh` and copy it to every node. Only set
    `server.rmi.ssl.disable=true` inside an isolated network.
18. ✅ **Heap size** raised: `-Xms2g -Xmx4g` for master collecting large
    results; slaves can run with smaller heap.
19. ✅ **CI integration**: `com.lazerycode.jmeter:jmeter-maven-plugin`
    runs plans in Maven `verify` phase; `jmeter-gradle-plugin` for Gradle.
20. ✅ **TearDown Thread Group** to clean up generated state (delete sessions
    via API); keeps env clean and tests repeatable.
21. ✅ **SetUp Thread Group** to seed data (auth tokens, test data) before
    the main group.
22. ✅ Use **Dummy Sampler** to stub third-party APIs when isolating the SUT.
23. ✅ **Properties files** per env, added with `-q staging.properties`. `-p`
    **replaces** `jmeter.properties` instead of adding to it. Never bake
    secrets into `.jmx`.
24. ✅ **HTML report** ships a 15MB+ folder — use as CI artifact, do not commit.
25. ✅ **Source the docs** when in doubt: JMeter manual is dense but correct.

## Canonical patterns

### `run.sh` wrapper (non-GUI, Docker)

```bash
#!/usr/bin/env bash
set -euo pipefail

PLAN=${1:-plans/checkout_load.jmx}
ENV_NAME=${2:-staging}
TS=$(date +%Y%m%d_%H%M%S)
OUT="results/$(basename "${PLAN%.jmx}")_${TS}.jtl"
REP="reports/$(basename "${PLAN%.jmx}")_${TS}"

mkdir -p results reports

docker run --rm \
  -v "$PWD:/perf" -w /perf \
  alpine/jmeter:5.6.3 \
  -n -t "$PLAN" \
  -q "properties/${ENV_NAME}.properties" \
  -l "$OUT" \
  -e -o "$REP" \
  -Jthreads="${THREADS:-100}" \
  -Jrampup="${RAMP:-30}" \
  -Jduration="${DURATION:-300}"

echo "Report: $REP/index.html"
```

### Distributed test command

```bash
# On master node:
jmeter -n -t plans/checkout_load.jmx \
  -R slave1:1099,slave2:1099,slave3:1099 \
  -q properties/staging.properties \
  -l results/checkout_$(date +%s).jtl \
  -e -o reports/checkout_$(date +%s)
```

### JSR223 PreProcessor (Groovy) for dynamic payload

```groovy
// JSR223 PreProcessor on the HTTP sampler, language groovy, script caching on.
// The HTTP sampler's Body Data is ${REQ_BODY}.
import groovy.json.JsonOutput

def userIndex = ctx.getThreadNum() + 1   // unique per thread in the group
def email    = "perfUser_${userIndex}@test.invalid"
def password = "perf-pass-${userIndex}"

def payload = JsonOutput.toJson([
    email   : email,
    password: password
])

vars.put("REQ_BODY", payload)
```

### CSV Data Set → HTTP Request payload binding

Author these in the GUI: a real `.jmx` element carries `guiclass`/`testclass`
attributes and `hashTree` nesting, so hand-written XML rarely loads.

| Element | Field | Value |
| --- | --- | --- |
| CSV Data Set Config | Filename | `../data/users.csv` (relative to the `.jmx`) |
| | Variable Names | `EMAIL,PASSWORD` (empty = use the header row) |
| | Recycle on EOF / Stop thread on EOF | `True` / `False` |
| HTTP Request | Method / Path | `POST` / `/api/login` |
| | Body Data | `{"email":"${EMAIL}","password":"${PASSWORD}"}` |

### CI gate + HTML report artifact (GitHub Actions)

JMeter exits 0 even when samples fail, so the gate has to read the results.

```yaml
jobs:
  perf:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - run: ./run.sh plans/login_smoke.jmx staging
      - name: Gate — error rate <= 1% and p95 <= 1000 ms
        run: |
          # errorPct is a percentage; pct2ResTime is p95 with the default percentiles
          jq -e '.Total | .sampleCount > 0 and .errorPct <= 1 and .pct2ResTime <= 1000' \
            reports/login_smoke_*/statistics.json
      - uses: actions/upload-artifact@v7
        if: ${{ !cancelled() }}
        with: { name: jmeter-report, path: reports/ }
```

## Common pitfalls / anti-patterns

- ❌ Running tests in GUI mode for load — GUI adds listener overhead, hides
  throughput. CLI only.
- ❌ Many `View Results Tree` listeners enabled — eat memory, slow run.
- ❌ Hardcoded URLs in samplers — use `HTTP Request Defaults` with
  `${__P(baseUrl)}`.
- ❌ Mixing `${var}` (per thread) with `${__P(prop)}` (global) — easy to
  misread scalability; document usage.
- ❌ Distributed run without the RMI keystore on every node — the
  master-slave handshake aborts.
- ❌ Heap too small (1GB) for big test plans → OOM mid-run.
- ❌ Forgetting `-e -o` so no HTML report is generated — lose the dashboard
  for stakeholders.
- ❌ Putting secret tokens in `.jmx` — use properties files instead
  (`-q env.properties`).
- ❌ Loading the env file with `-p` — it replaces `jmeter.properties`, and the
  HTML report fails with "Cannot assign ... apdex_satisfied_threshold".
- ❌ Tests against live prod DB by accident — verify env via `${baseUrl}`
  before ramping.
- ❌ Overloading a load generator — when its CPU saturates, the response times
  you record are its own. Watch it during the run and add nodes.
- ❌ Using Beanshell instead of JSR223 + Groovy — Beanshell is interpreted and
  does not scale under load.

## Testing & validation

- Smoke test every plan via `jmeter -n -t plan.jmx -Jthreads=1
  -Jduration=10 -l out.jtl` before ramping (seconds, no unit).
- Check the `success` column of `out.jtl`: all `true` for smoke and load; in a
  stress test, only the failures you expect.
- Compare `statistics.json` (in the HTML report folder) against prior run
  as baseline trend.
- Grafana JMeter dashboard (Backend Listener) for live / historical.

## Performance & tuning

- Threads per node depend on the plan and the hardware: measure with one node
  before adding more.
- Use `jmeter-maven-plugin` `propertiesUser` to inject from CI env vars,
  avoids plaintext secrets.
- Throughput Shaping Timer for shaped ramp-up; replaces manual `ThreadGroup`
  ramp calculations.
- Distributed runs return samples in `mode=StrippedBatch` by default, which
  drops response bodies to save bandwidth; keep it.
- Outside Docker, set the heap with
  `HEAP="-Xms2g -Xmx2g" jmeter -n -t plan.jmx ...`.

## Security (top 5)

1. **No secrets in `.jmx`** — properties files only, sourced via env vars in CI.
2. **`server.rmi.ssl.disable=true`** only inside an ACL-isolated network
   between master and slaves; default-SSL in 5.x is correct for untrusted nets.
3. **Test users** must be fake (`perfUser_x@test.invalid`) and isolated on a
   staging env; never enumerate real customers.
4. **RMI ports** (`1099`, `50000-51000`) gated by firewall rules; not exposed
   to the public internet.
5. **Result files** may contain echoed payloads or Authorization headers —
   treat them as sensitive; clean them out before sending around or storing
   long-term.

## Official docs & references

- JMeter user manual: https://jmeter.apache.org/usermanual/index.html
- Element reference: https://jmeter.apache.org/usermanual/component_reference.html
- Functions: https://jmeter.apache.org/usermanual/functions.html
- Best practices: https://jmeter.apache.org/usermanual/best-practices.html
- Distributed testing: https://jmeter.apache.org/usermanual/remote-test.html
- JSR223 + Groovy: https://jmeter.apache.org/usermanual/best-practices.html#best_practices_jsr223
- jmeter-maven-plugin: https://github.com/jmeter-maven-plugin/jmeter-maven-plugin
- jmeter-plugins: https://jmeter-plugins.org/
- Live results (Backend Listener → InfluxDB/Grafana): https://jmeter.apache.org/usermanual/realtime-results.html
- Docker image (alpine/jmeter): https://hub.docker.com/r/alpine/jmeter
