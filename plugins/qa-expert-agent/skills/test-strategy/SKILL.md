---
name: test-strategy
description: Use this skill to decide WHAT to test before choosing how — a risk matrix, the cheapest test level for each risk, what stays untested on purpose, and yes/no entry and release criteria — from a requirement, an epic or an existing repo. Trigger on "test strategy", "test plan", "what should we test", "risk-based testing", "risk matrix", "release criteria", "definition of done for QA", "quality gate". Do NOT use to write the tests (use the framework skill) or to estimate team effort.
---

# Risk-Based Test Strategy

A strategy is a set of decisions: what can go wrong, where it is cheapest to
catch, and what the team accepts not testing. A list of every possible test is
not a strategy, because nobody can tell what matters.

## When to use / When NOT to use

| Use when | Do NOT use when |
| --- | --- |
| An epic or feature has no test plan yet | Writing the tests (use the framework skill) |
| A repo has tests and nobody knows what is missing | Judging whether tests are good (use `test-review`) |
| Deciding if a release can go out | Estimating team effort or dates |

## The rule about what you do not know

Requirements always have holes. **Never fill one silently.**

- Something the source does not say becomes a **question**, with the default
  you used in the meantime marked `(assumption)`.
- A score with no evidence is marked `(assumption)` too.
- Never write a number the source does not give (volume, SLA, deadline,
  percentage) as if it were a fact. This includes coverage targets.
  A threshold in a criterion ("load test if above N a day") is also a number,
  and so is "usual" market knowledge ("banks take N days"): ask instead.
- State rules count as facts too. "Only paid orders can be cancelled" is an
  assumption if the source does not say it.
- So do mechanisms. Do not write that the API is idempotent, locks the record
  or retries unless you saw it in the source or the code.
- Nobody accepted anything yet: write "to be defined" until a person does.

Put the gaps **first**. The answers can change the strategy.

## Procedure

1. **Read the sources**: the epic, the acceptance criteria, the code and CI
   when there is a repo, and past incidents if someone has them.
2. **Fill the gap table**, all seven rows, before thinking about risks. It opens
   the document. Each row holds either what the source says or a question:

   | Topic | What to find out |
   | --- | --- |
   | States | In which states is the action allowed? What about late ones (shipped, paid, cancelled)? |
   | Partial | Some of the items, part of the amount? |
   | Time limit | Until when is the action allowed? |
   | Time to result | How long until the user gets *each* thing the feature promises, and what do they see meanwhile? |
   | Failure | For each dependency: who retries, what the user sees, who fixes it |
   | Volume | How many per day, and peaks |
   | People | Who may do it, and what each role sees |

3. **List the risks** as an event and its consequence: "the refund is sent
   twice and the company loses money", not "refund".
4. **Score** probability and impact from 1 to 3 and write the reason. Ways to
   reach the same damage are **one risk**, scored by the likeliest way: a double
   click, a retry and two people acting at once are all "paid twice". Give each
   way its own test case, not its own line with a lower score.
5. **Choose the level** for each risk: the cheapest one that would catch it.
6. **Say what stays untested** and who accepts that.
7. **Write the criteria** as yes/no questions.

### Where risks usually hide

- **The same action twice**: double click, retry after a timeout, a message
  delivered twice, two people acting at once.
- **Half-finished work**: step 1 succeeded, step 2 failed. In what state is the
  user?
- **Someone else's data**: changing the id in the URL.
- **Limits**: zero, the maximum, the last valid day, rounding.
- **What already exists**: old records, old app versions, the internal panel.

## Risk matrix

Score = probability × impact.

| | 1 | 2 | 3 |
| --- | --- | --- | --- |
| **Probability** | Needs rare conditions | Can happen in normal use | Will happen, or already did |
| **Impact** | Annoyance, has a workaround | A task fails, support is called | Money, personal data, legal, or everyone blocked |

| Score | Class | Requires |
| --- | --- | --- |
| 6 or 9 | **High** | An automated test that blocks the merge, or a written exception with a name |
| 3 or 4 | **Medium** | An automated test at the cheapest level |
| 1 or 2 | **Low** | Can be left out; say so |

Impact 3 is never "low": with probability 1 the score is 3, so it still gets a
test.

## Choosing the level

Start at the top and stop at the first level that would catch the risk.

| The risk is in | Level | Skill |
| --- | --- | --- |
| A rule, calculation or validation | Unit | `unit-testing` |
| An endpoint: status, schema, permission, repeated request | API | `api-testing` |
| The agreement between two services, or a queue message | Contract | `pact-contract` |
| A flow that only exists across screens | E2E, few of them | `playwright`, `cypress`, `selenium` |
| A native app or a specific device | Mobile | `mobile-tests`, `browserstack` |
| Behaviour under many users | Load | `tests-back-performance-k6`, `tests-back-performance-locust`, `jmeter` |
| People who use a keyboard or a screen reader | Accessibility | `a11y-axe` |
| Something only a person can judge | Manual, time-boxed | — |

Use what the repo already has. One E2E test for the main path is usually
enough; the variations go to the cheaper levels.

## Output: one page

The gap table, then four parts, and **stop there**: no effort estimate, no
closing summary, no test counts. Those extras repeat the tables and are where
invented numbers appear. Example for "the customer changes the delivery
address of an order":

```markdown
# Test strategy: change the delivery address

## Gaps (the answers change this strategy)
| Topic | The source says | Question | Used meanwhile |
|---|---|---|---|
| States | nothing | Can a shipped order change address? | No (assumption) |
| Partial | nothing | Can items go to different addresses? | No (assumption) |
| Time limit | nothing | Is there a deadline besides shipping? | No (assumption) |
| Time to result | nothing | When does the warehouse see the new address? | Not known |
| Failure | nothing | What does the customer see if the queue is down? | An error (assumption) |
| Volume | nothing | How many changes per day? | Not known |
| People | "customer or support" | — | — |

## 1. Risks
| # | Risk | P | I | Score | Why |
|---|---|---|---|---|---|
| R1 | A customer changes the address of someone else's order | 2 | 3 | 6 high | The order id is in the URL |
| R2 | The order ships to the old address | 2 | 3 | 6 high | The warehouse gets the change through a queue; its delay is unknown (assumption) |
| R3 | The shipping price is not updated for a new region | 2 | 2 | 4 medium | Two services calculate it (assumption) |
| R4 | The new address appears cut off on the page | 1 | 1 | 1 low | Same component as the sign-up page |

## 2. Where each risk is tested
| Risk | Level | Case | Skill |
|---|---|---|---|
| R1 | API | Another customer's order returns 403 or 404 and stays unchanged | api-testing |
| R2 | Contract + API | The "address changed" message has the agreed format; a shipped order refuses the change | pact-contract, api-testing |
| R3 | Unit | Same region, new region, limit of free shipping | unit-testing |
| Main path | E2E | One test: change the address and see it on the order page | playwright |

## 3. Not tested, on purpose
| What | Why | Who accepts it |
|---|---|---|
| R4 | Low score, same component already in use | to be defined |
| Load | Volume unknown; ask before leaving it out | to be defined |

## 4. Criteria
**Start testing when:** the States and Failure gaps are answered; the staging queue is available.
**Release when:**
- [ ] The R1, R2 and R3 tests pass in CI and block the merge
- [ ] No open bug on a high risk
- [ ] Someone named accepted section 3
- [ ] There is a way to switch the feature off
```

## Starting from an existing repo

1. List what the tests cover today by level, from the code and CI, not from
   the README.
2. Find what matters most: the money and login paths, the files that change
   most (`git log`), and past incidents.
3. Cross both lists. A high risk with no test is the first item.
4. Look for the opposite too: many E2E tests over a rule that one unit test
   would cover.

```bash
git log --since="6 months ago" --name-only --pretty=format: | sort | uniq -c | sort -rn | head -20
```

## Common pitfalls / anti-patterns

- ❌ A list of 40 cases with no order. Nobody knows which three matter.
- ❌ Organising by tool ("Playwright tests, API tests") instead of by risk.
- ❌ Coverage targets by level ("70% unit") with no source for the number.
- ❌ Every risk scored high. Then none is.
- ❌ A concurrency risk left for "later" because it is hard in E2E. Test it in
  the API.
- ❌ "Release when quality is good." It must be answerable with yes or no.
- ❌ Hiding what is not tested. Someone will find out in production.
- ❌ A strategy nobody updates. Review it when a question is answered or after
  an incident.

## Validation

Before you deliver, check:

- [ ] Every fact in the strategy is in the source, or is marked `(assumption)`
- [ ] All seven gap rows are filled
- [ ] Reread every digit outside the scores: volumes, durations, percentages,
      cut-off points ("above 500 a day"). Not in the source → delete it, even
      when marked as an example
- [ ] Every high risk has a level, a case and a skill, or a named exception
- [ ] The "same action twice" and "half-finished work" risks were considered
- [ ] Section 3 is not empty
- [ ] Each criterion can be answered with yes or no
- [ ] It fits on about one page

## Official docs & references

- Practical test pyramid: https://martinfowler.com/articles/practical-test-pyramid.html
- EARS requirements syntax: https://alistairmavin.com/ears/
