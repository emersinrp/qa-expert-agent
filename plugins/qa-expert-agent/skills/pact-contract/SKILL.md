---
name: pact-contract
description: Use this skill for Pact consumer-driven contract testing — Pact JS, Pact-JVM, pact-python, pact-go, Pact Rust, Pact Net, pact-broker / Pactflow. Trigger on "Pact", "consumer contract", "pact-broker", "can-i-deploy", "matchers", "provider verification", "Pact JS", "Pact JVM", "bi-directional contracts". Use ONLY for contract testing; for E2E use playwright/cypress skills.
---

# Pact Best Practices

## When to use / When NOT to use

| Use when | Do NOT use when |
| --- | --- |
| Consumer-provider pairs where the consumer cares about a subset of the provider's API | Solo service with no external consumer — use unit/integration tests instead |
| Migrating from monolith → services, where both must honor the same API shape | Public third-party API you cannot write pacts for (use OpenAPI schema validation) |
| Decoupled teams shipping independently | Few services with co-located teams — full E2E may be cheaper |

## Core stack & versions

- **Pact JS 17.x** for Node/TS: needs Node 22+; the `Pact` class writes V4-spec
  contracts.
- **Pact JVM** for JVM-side verifications.
- **pact-python**, **pact-go**, **pact-rust**, **Pact Net** for other stacks.
- **pact-broker** self-hosted Docker (`pactfoundation/pact-broker`) or **Pactflow**
  SaaS (commercial per-workspace tier).
- Spec V3 added multiple provider states, state parameters and generators; V4
  adds mixed HTTP/message contracts and pending/comment metadata.

## Project structure (canonical, JS consumer)

```
consumer-service/
├── package.json
├── pact/
│   ├── pact.config.ts
│   └── tests/
│       └── usersApi.pact.test.ts
├── pact/pacts/                # generated JSON contracts (gitignored, only broker)
└── .github/workflows/pact.yml

provider-service/
└── src/test/java/com/myapi/pact/
    └── UsersApiPactVerificationTest.java
└── pact/pacts/                 # fetched from broker at verify time
```

Generated pacts pushed to the broker — never commit the JSON.

## Best practices checklist

1. ✅ The **consumer** side writes the test asserting what it expects; the
   test produces a contract JSON pushed to the broker.
2. ✅ The **provider** side verifies the broker's JSON against its actual
   implementation in CI every merge.
3. ✅ Use **matchers** (`like`, `eachLike`, `regex`, `integer`, `datetime`)
   instead of hardcoding fixed values. Match types not content.
4. ✅ Use `like({...})` for shape and free primitive values; `eachLike(...)`
   for arrays; `regex(/pattern/, 'example')` or `uuid()` for constrained
   values. (`term` is the old Pact JS V2 name.)
5. ✅ **Provider states** (`given`) name the data the provider must have.
   `given("a user with id 1 exists")` maps to a provider-side handler with
   **exactly** the same text.
6. ✅ Each provider state is set up and torn down per interaction via the
   state handler URL on the provider (or annotated method on JVM).
7. ✅ Run the consumer tests → **publish** the contract to the broker with the
   commit SHA as version, plus the branch.
8. ✅ Run provider verification **after pulling latest contracts** from
   broker for the relevant branch; report results back to broker.
9. ✅ Use `can-i-deploy` lookup before deploy: returns nonzero exit when
   consumer and provider versions are not mutually compatible.
10. ✅ Always version both consumer and provider with git SHA + branch.
11. ✅ Use **branches and environments**, not tags: publish with `--branch`,
    then run `record-deployment --environment <env>` after each deploy, so
    can-i-deploy knows what is really running there.
12. ✅ Publish on every build. The broker recognizes identical contract
    content and reuses its existing verification results.
13. ✅ Write one interaction per distinct request/response pair (status +
    headers + body), each in its own test.
14. ✅ Use **message pacts** for async bus / event-driven systems where
    there's no HTTP request/response; consumer publishes expected message
    schema.
15. ✅ **Bi-directional contracts** (Pactflow feature): provider publishes
    its own OpenAPI spec and Pactflow compares it statically with the
    consumer contract. The provider must still prove that its API matches the
    spec.
16. ✅ Never run the real provider against the real DB in consumer tests —
    consumer tests use a mock provider (Pact spins up a real HTTP server
    on a local port that replays the contract).
17. ✅ Provider verification should use a **test runner** that exercises the
    real endpoints but with provider-state fixtures (in-memory / test DB).
18. ✅ Always clean provider state between interactions; cross-state
    leakage silently breaks contract verification.
19. ✅ Treat pact failures as **hard blocks**: if the consumer expects a
    field the provider no longer emits, the consumer WILL break in prod;
    block the merge.
20. ✅ Use the **`can-i-deploy`** exit code to gate deploys in CI.
21. ✅ Send branch and build metadata when publishing: `pact broker publish
    <dir> --branch "$BRANCH" --build-url "$CI_JOB_URL"`.
22. ✅ Automate **Webhook** in broker: when a new pact is published for
    `<consumer>`, trigger the `<provider>` verification pipeline.
23. ✅ Enable **pending pacts** and **WIP pacts** on the provider, so a new
    consumer expectation does not break the provider's build.
24. ✅ Use pact-broker **matrix** to inspect current compatibility state;
    embed monitoring badge in your service README.

## Canonical patterns

### Consumer test (Pact JS 17)

```ts
// pact/tests/usersApi.pact.test.ts
import path from 'node:path';
import axios from 'axios';
import { Pact, Matchers } from '@pact-foundation/pact';

const { eachLike, like, regex } = Matchers;

const provider = new Pact({
  consumer: 'orders-service',
  provider: 'users-api',
  dir: path.resolve(__dirname, '../pacts'),
});

describe('User API consumer contract', () => {
  it('fetches a user by id', async () => {
    await provider
      .addInteraction()
      .given('a user with id abc-123 exists')       // must match the provider's @State
      .uponReceiving('a request for a user')
      .withRequest('GET', '/v1/users/abc-123', (builder) => {
        builder.headers({ Accept: 'application/json' });
      })
      .willRespondWith(200, (builder) => {
        builder.headers({ 'Content-Type': 'application/json' });
        builder.jsonBody({
          id: regex(/^[a-z0-9-]+$/, 'abc-123'),
          email: like('a@b.com'),
          roles: eachLike('admin'),
        });
      })
      .executeTest(async (mockServer) => {
        // Call your real API client here, pointed at mockServer.url
        const res = await axios.get(`${mockServer.url}/v1/users/abc-123`, {
          headers: { Accept: 'application/json' },
        });
        expect(res.data.email).toBe('a@b.com');
      });
  });
});
```

`executeTest` starts the mock server, checks that the request arrived, writes
the contract and shuts down. On Pact JS ≤15 the same builder is exported as
`PactV4`; the old `setup()` / `verify()` / `finalize()` class is now `PactV2`.

### Provider verification (Pact-JVM)

Dependency: `au.com.dius.pact.provider:junit5` (4.7.x), test scope.

```java
// src/test/java/com/myapi/pact/UsersApiPactVerificationTest.java
@Provider("users-api")
@PactBroker   // reads the pactbroker.url / pactbroker.auth.token system properties
class UsersApiPactVerificationTest {

  @BeforeEach
  void setTarget(PactVerificationContext context) throws Exception {
    context.setTarget(HttpTestTarget.fromUrl(new URL("http://localhost:8080")));
  }

  @TestTemplate
  @ExtendWith(PactVerificationInvocationContextProvider.class)
  void verifyPact(PactVerificationContext context) {
    context.verifyInteraction();
  }

  @State("a user with id abc-123 exists")
  void aUserExists() {
    // seed the test DB with user abc-123
  }
}
```

Set `pact.verifier.publishResults=true`, `pact.provider.version` and
`pact.provider.branch` in CI only, so local runs never publish results.

### Publish, gate and record the deployment

The CLI below is the Rust `pact` binary (Docker image `pactfoundation/pact`). The older
`pactfoundation/pact-cli` image is the Ruby CLI.

```bash
export PACT_BROKER_BASE_URL PACT_BROKER_TOKEN   # from CI secrets
pact() {
  docker run --rm -v "$PWD:/work" -w /work \
    -e PACT_BROKER_BASE_URL -e PACT_BROKER_TOKEN pactfoundation/pact:1.0.1 "$@"
}

# 1. Consumer CI, after the contract tests
pact broker publish pact/pacts --consumer-app-version "$GIT_SHA" --branch "$BRANCH"

# 2. Before deploying: non-zero exit = incompatible with what runs in staging
pact broker can-i-deploy --pacticipant orders-service --version "$GIT_SHA" \
  --to-environment staging --retry-while-unknown 12 --retry-interval 10

# 3. After the deploy succeeds
pact broker record-deployment --pacticipant orders-service --version "$GIT_SHA" \
  --environment staging
```

### CI consumer `pact.yml`

```yaml
jobs:
  consumer-pact:
    runs-on: ubuntu-latest
    env:
      PACT_BROKER_BASE_URL: ${{ secrets.PACT_BROKER_BASE_URL }}
      PACT_BROKER_TOKEN: ${{ secrets.PACT_BROKER_TOKEN }}
      GIT_SHA: ${{ github.sha }}
      BRANCH: ${{ github.head_ref || github.ref_name }}
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v7
        with: { node-version: 24, cache: npm }
      - run: npm ci
      - run: npm test -- pact             # writes pact/pacts/*.json
      - run: |                            # a broker webhook then triggers the provider build
          docker run --rm -v "$PWD:/work" -w /work \
            -e PACT_BROKER_BASE_URL -e PACT_BROKER_TOKEN pactfoundation/pact:1.0.1 \
            broker publish pact/pacts --consumer-app-version "$GIT_SHA" --branch "$BRANCH"
```

## Common pitfalls / anti-patterns

- ❌ Hardcoding full string values in pact bodies — fails every time the
  fixture changes; use `like({...})`, and `regex` for constrained formats.
- ❌ Provider state leakage — provider test step seeds "a user exists", then
  the next interaction receives the wrong user; clean between interactions.
- ❌ Generating JSON pacts committed to git — push to broker only; the
  broker is the source of truth.
- ❌ Forgetting the `can-i-deploy` step — contracts get verified but nothing
  stops an incompatible deploy.
- ❌ Skipping `record-deployment` — `can-i-deploy --to-environment` then
  compares against the wrong versions.
- ❌ Provider verification against the staging DB — leaks test data and
   introduces cross-env variance; use an ephemeral DB
   (`DATABASE_URL=postgres://test:test@...`).
- ❌ Consumer tests doing too much in one interaction (multiple endpoints
   chained) — split into one interaction per request.
- ❌ Manual pact JSON hand-editing — tooling generates valid JSON; manual
   edits always drift.
- ❌ Skipping provider state handlers — `@State` methods on the JVM,
   `stateHandlers` in the Pact JS `Verifier`. Pact calls them before each
   interaction; without them you verify against stale fixtures.
- ❌ Treating pacts as functional tests — a contract covers only the fields
   this consumer uses, not the provider's business rules.

## Testing & validation

- Consumer test suite filters run pact tests via `npm test -- pact`.
- Provider verifier: `mvn -Dtest='*PactVerificationTest' test` (or equivalent).
- `can-i-deploy` exit codes — nonzero = incompatible versions.
- Broker UI matrix view — quickly eyeball compatibility.
- Overall strategy: use matrix report at release time.

## Performance & tuning

- Consumer tests run in-process against a local mock server, so keep them in
  the unit-test stage.
- For provider verification, start the app once per suite, not per interaction,
  and stub its downstream dependencies.
- Use **bi-directional contracts** (Pactflow) when the provider already has an
  OpenAPI spec that its own tests validate — no replay of each consumer pact.

## Security (top 5)

1. **Broker tokens** should be rotation-capable per-workspace; never embed
   in client-side / browser-facing config.
2. **Provider state handler endpoints** should ONLY be reachable from tests
   (network ACL to CI pod subnet); exposing them allows bypassing auth in
   prod.
3. Pacts may include representative request/response bodies — never put real
   customer records; use `like({...})` to assert shape only.
4. CI Pact jobs interact with the broker; if the broker is self-hosted,
   add basic-auth + TLS at the reverse proxy.
5. Verification runs on provider CI must not run against prod — providers
   mistake in tests could delete real records; isolate DB.

## Official docs & references

- Pact docs: https://docs.pact.io/
- Pact JS: https://github.com/pact-foundation/pact-js
- Pact JVM: https://github.com/pact-foundation/pact-jvm
- pact-python: https://github.com/pact-foundation/pact-python
- pact-go: https://github.com/pact-foundation/pact-go
- pact-broker: https://github.com/pact-foundation/pact-broker
- Pactflow SaaS: https://pactflow.io/
- Pact specification: https://github.com/pact-foundation/pact-specification
- Matchers reference: https://docs.pact.io/getting_started/matching
- Provider states: https://docs.pact.io/getting_started/provider_states
- can-i-deploy: https://docs.pact.io/pact_broker/can_i_deploy
- Bi-directional contracts (Pactflow): https://support.smartbear.com/swagger/contract-testing/docs/en/user-guide/contract-testing/bi-directional-contract-testing/overview.html
- Pact CLI (Rust; binary and Docker image): https://github.com/pact-foundation/pact-cli
