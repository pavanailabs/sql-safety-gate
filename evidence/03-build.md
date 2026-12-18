# Stage 3 — Build

## [#2 · Python package and test commands](https://github.com/pavanailabs/sql-safety-gate/issues/2)

12 December 2026 · [PR #18](https://github.com/pavanailabs/sql-safety-gate/pull/18)
from `stage/03-build/2-python-foundation` into `main` at `6e397fd`.

I used Codex with `gpt-6.3-astra` and `xhigh` reasoning effort, confirmed
in the session metadata. The extra reasoning helped separate the Docker
prerequisites from the later sandbox work and check that a missing service
or unfinished CLI could never produce a passing review. I used the GitHub
connector to compare the Build issues with the [milestones](../docs/02-plan/milestones.md)
and the terminal to run pytest, inspect image digests and repeat the
installation from a clean local clone.

### From failing tests to working commands

1. [Tests first](https://github.com/pavanailabs/sql-safety-gate/commit/fe83e9611cc5ee0260e49509ef36c09daafdc511).
   With only pytest installed, all 14 unit cases failed. There was no
   `sqlgate` executable. Both integration commands rejected `--pg-version`
   and running without it exposed the missing fixture.
2. [Package and CLI](https://github.com/pavanailabs/sql-safety-gate/commit/f318c1038dbb3bdad0af0e97cdfa3b54760d7bb9).
   Pinned the Python 3.12 build backend, Psycopg binary driver, pglast,
   pytest and transitive dependencies. Generated [the lock file](../requirements-dev.txt)
   with uv. Six [CLI tests](../tests/unit/test_cli.py) cover installed help,
   both supported versions, missing and invalid versions and a rejected host option.
3. [Integration targets](https://github.com/pavanailabs/sql-safety-gate/commit/88a148010ca29a7527e6ec0df42bdc0a4a66861e).
   Eight [command tests](../tests/unit/test_integration_command.py) cover
   collection, version selection and explicit failures for missing Docker,
   an unavailable daemon, missing Compose and a failed container. A
   [Docker test](../tests/integration/test_postgres.py) compares the selected
   major with the actual binary in each [digest-pinned image](../tests/integration/conftest.py).

### Verification at `88a1480`

Repeated the [setup commands](../AGENTS.md#set-up-and-test) in a clean clone
on macOS arm64 with Python 3.12.14, Docker 29.8.1 and Compose v5.5.1.
The two local integration runs were independent.

| Check | Result |
| --- | --- |
| New venv, `python -m pip install -r requirements-dev.txt`, `python -m pip install --no-deps -e .`, `python -m pip check` | Installed with no broken requirements. Imported pglast 7.25 and Psycopg 3.3.10 with its binary implementation. |
| `sqlgate check --help` | Displayed the case directory and both target versions. A review request exits 2 before reading SQL. |
| `python -m pytest tests/unit` with only the virtual environment on `PATH` | 14 passed without Docker. |
| `python -m pytest tests/integration --pg-version=16` | 1 passed, PostgreSQL 16.16. |
| `python -m pytest tests/integration --pg-version=17` | 1 passed, PostgreSQL 17.12. |

The Docker probes ran only `postgres --version` with networking disabled
and automatic removal. A container count by image digest returned zero
for both versions after the probes. No shop records, SQL or credentials
were needed.

### Plan and limits

Pavan requested a separate branch and PR for each Build issue. This PR
proposes that Stage 3 exception to the original per-stage workflow.
The development commands match the plan. The probes establish tool
availability only. The [Week 1](../docs/02-plan/milestones.md) exit
criterion still needs the synthetic shop, isolated stacks, copies and
benchmark references. No database execution, CI or rollback result is claimed.

## [#19 · Continuous integration](https://github.com/pavanailabs/sql-safety-gate/issues/19)

12 December 2026 · [PR #20](https://github.com/pavanailabs/sql-safety-gate/pull/20)
from `stage/03-build/19-ci` into `main` at `efcebe1`, after PR #18 merged.

Pavan added CI to [Week 1](../docs/02-plan/milestones.md) before #3 so
the shop will have automated tests from its first PR. I used Codex with
`gpt-6.3-astra` and `xhigh` reasoning effort, confirmed in the session
metadata. This helped check which code each job runs, limit permissions
and keep both PostgreSQL results visible if one fails. I used the terminal
for pytest and Docker, and the GitHub connector to verify release commits,
create the issue and PR, and check the job steps and test counts.

### Tests and workflow

- [Tests first](https://github.com/pavanailabs/sql-safety-gate/commit/a92fd02ce58a8d0dcd16d984c645a70cad0aed5f).
  The [three new tests](../tests/unit/test_ci.py) failed with a missing
  workflow. The other 14 passed. The tests parse YAML to check events,
  independent jobs, both versions, permissions and pinned actions.
  PyYAML is a development dependency only.
- [Workflow](https://github.com/pavanailabs/sql-safety-gate/commit/e5c528ea3a142942e819e18c65108fee40fb45da).
  [CI](../.github/workflows/ci.yml) runs on all pull requests and pushes
  to `main`. Each job installs the locked development environment and
  editable package in a fresh Python 3.12 virtual environment. The workflow
  grants read-only access to contents, disables checkout credential
  persistence and requires no supplied secrets.

### Verification

[PR run 48990439314](https://github.com/pavanailabs/sql-safety-gate/actions/runs/48990439314)
passed at `6729e57` on three `ubuntu-latest` runners with Python 3.12.16.
The same commands passed locally on Python 3.12.14. All three runners and
the local environment passed `python -m pip check`.

| Command | GitHub Actions result |
| --- | --- |
| `python -m pytest tests/unit` | [17 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/48990439314/job/150683483988) |
| `python -m pytest tests/integration --pg-version=16` | [1 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/48990439314/job/150683484208) |
| `python -m pytest tests/integration --pg-version=17` | [1 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/48990439314/job/150683484238) |

The PR run verifies the pull request trigger. The push trigger awaits
merge to `main`. Both integration jobs check the selected PostgreSQL
binary in a disposable container. Shop creation, database isolation and
the trusted SQL review Action remain in #3, #4 and #8 respectively.

## [#3 · Deterministic synthetic shop](https://github.com/pavanailabs/sql-safety-gate/issues/3)

12 December 2026 · [PR #21](https://github.com/pavanailabs/sql-safety-gate/pull/21)
from `stage/03-build/3-synthetic-shop` into `main` at `045253e`.
The [main push after PR #20](https://github.com/pavanailabs/sql-safety-gate/actions/runs/48994404241)
passed before work began.

I used Codex with `gpt-6.3-astra` and `xhigh` reasoning effort. The
18 December [audit](08-automate.md#first-health-audit) checked turn 02.003
in the evidence pack and corrected the original thread-level label of
`high`. The main design task was to vary join multiplicity
without changing order totals, payments or table sizes. I used local
pytest and Docker to exercise both pinned database images and the GitHub
connector to verify the issue, PR and independent CI jobs.

### Test-first changes

- [Tests](https://github.com/pavanailabs/sql-safety-gate/commit/9e8b2a6d1a67f5b5548f665ddae52814d17d0913).
  Nine new unit cases failed and the original 17 passed. Both integration
  targets reported 11 setup errors because the shop loader was missing.
  The tests cover repeatability, the line split, exact counts, validated
  relationships, order and payment totals, both examples, five boundary
  sizes, unknown samples and unconfirmed container removal.
- [Shop](https://github.com/pavanailabs/sql-safety-gate/commit/dc1ae093ff27aa0f5e965f6ce97a13fb188cec2f).
  Seed `20261212` and fixed 2025 dates produce both [full samples](../docs/03-build/shop.md).
  Order 3 takes the opposite line split on another day. The boundary
  samples contain 0, 19, 20, 21 or 2,000 unreferenced orders.
- [PostgreSQL fixture](https://github.com/pavanailabs/sql-safety-gate/commit/84c8323fd69355d57281cbf3b599ec5ca918a087).
  Each sample starts with a fresh, network-disabled container. The fixture
  uses a local socket, loads generated rows, runs `ANALYZE`, reads the
  observations in a read-only transaction and verifies container removal.

### Fixture checks

The [Stage 1 examples](../docs/01-understand/problem.md) supplied the
expected answers before the generator was written. The [integration
assertions](../tests/integration/test_shop.py) check them in two ways.

| Example | Checks on both versions |
| --- | --- |
| Paid revenue on 1 January | Paid orders and a separate sum of receipts both give $100. The joined rows give $100 with two lines and $140 with three. |
| Cancellation in batch 9001 | The overdue filter for user 7 and a separate lookup of that user's orders without payments both return 11. The full overdue list is 11 and 21. Order 12 is paid. |

No candidate was executed or graded. These checks verify the fixture
against prior requirements. They confer no independent benchmark grade or
personal review credit. The Week 1 review stack and case copies remain
with #4, and benchmark references require a separate grading session.

### Local and hosted results

[PR run 48995555991](https://github.com/pavanailabs/sql-safety-gate/actions/runs/48995555991)
passed at `0a20164` on `ubuntu-latest` with Python 3.12.16. The same test
counts passed locally with Python 3.12.14 on macOS arm64.

| Command | GitHub Actions |
| --- | --- |
| `python -m pytest tests/unit` | [26 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/48995555991/job/150699773161) |
| `python -m pytest tests/integration --pg-version=16` | [12 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/48995555991/job/150699773436) |
| `python -m pytest tests/integration --pg-version=17` | [12 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/48995555991/job/150699773562) |

The local image probes reported PostgreSQL 16.16 and 17.12. Both full
samples on both versions matched all six [planned counts](../docs/01-understand/scope.md#sample-shop)
and five foreign keys. No test shop containers remained. I built a wheel
with `python -m pip wheel --no-deps .` and confirmed that it included
the generator and `schema.sql`. Local documentation links, shell syntax
and `git diff --check` passed.

## [#4 · Private stacks and case copies](https://github.com/pavanailabs/sql-safety-gate/issues/4)

14 December 2026 · [PR #22](https://github.com/pavanailabs/sql-safety-gate/pull/22)
from `stage/03-build/4-isolated-stacks` into `main` at `f8cb19b`.

I used Codex with `gpt-6.3-astra` and `high` reasoning effort, confirmed
in the session metadata. The main challenge was keeping setup privileges
out of the worker and making sure exceptions and termination signals
could not turn incomplete cleanup into a pass. I used the terminal for
pytest, Docker Compose and Git, and the GitHub connector to check the
issue, open the PR and inspect CI.

### Test-first implementation

- [Isolation tests](https://github.com/pavanailabs/sql-safety-gate/commit/ca18d639e4e3890abad8e684f5320221a761bbc1).
  Before implementation, 12 unit cases and six integration cases per
  version failed. They covered external targets, partial startup, copy
  identity, template state, privileges, concurrent use and disposal.
- [Private services](https://github.com/pavanailabs/sql-safety-gate/commit/2db4e7ed858b51b66a377b9fd33edba01b1620a2)
  and [case lifecycle](https://github.com/pavanailabs/sql-safety-gate/commit/feb8c16e0d6cc282fc5ee23c96e4a2f9f84acae1).
  The first live PostgreSQL 16 run exposed a privilege lookup that tried
  to resolve a system table in the shop schema. Using relation IDs fixed
  it. Setup seals the seeded database before any case connects.
- [Additional tests](https://github.com/pavanailabs/sql-safety-gate/commit/13074c5f9ecc550fbf091df0c9b283ecb44f95e8)
  separated login refusals from later SQL errors. Two unit cases showed
  that the worker helper still accepted the shop and maintenance database
  names. The [fix](https://github.com/pavanailabs/sql-safety-gate/commit/cd7f27766d98d58d6783eadf7409def95d043d12)
  pins the role and rejects non-case names before invoking Docker.

### What the checks prove

The [integration tests](../tests/integration/test_case_copies.py) inspect
the live network, mounts, resource limits and absence of host port bindings.
Two distinct cases matched the sealed shop on counts and ordered row
digests for all six tables. The worker could connect only to its current
copy. PostgreSQL refused access to the template, maintenance databases
and setup role. Project resource checks found no remaining containers,
volumes or networks after normal completion, exceptions, SIGINT or SIGTERM.

The [sandbox guide](../docs/03-build/sandbox.md) describes the limits.
This issue uses fixed read-only observations in the worker. No candidate
SQL ran and no write rollback is claimed. An uncatchable kill or daemon
loss can prevent cleanup. Week 1 benchmark verification remains separate.

### Verification at `6dc37f5`

[PR run 49300457528](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49300457528)
on `ubuntu-latest` with Python 3.12.16 matched the local results on macOS
arm64 with Python 3.12.14, Docker 29.8.1 and Compose v5.5.1.

| Command | GitHub Actions |
| --- | --- |
| `python -m pytest tests/unit` | [43 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49300457528/job/151691095823) |
| `python -m pytest tests/integration --pg-version=16` | [18 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49300457528/job/151691096258) |
| `python -m pytest tests/integration --pg-version=17` | [18 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49300457528/job/151691096339) |

`python -m pip check`, local documentation links and `git diff --check`
passed. A separate count after the local runs found zero remaining
`sqlgate_` containers, networks or volumes.

## [#6 · Review cases, policy and SQL](https://github.com/pavanailabs/sql-safety-gate/issues/6)

14 December 2026 · [PR #23](https://github.com/pavanailabs/sql-safety-gate/pull/23)
from `stage/03-build/6-validate-inputs` into `main` at `798e8f3`.

I used Codex with `gpt-6.3-astra` and `high` reasoning effort, confirmed
in the session metadata. The extra reasoning helped trace nested SQL
expressions and resolve names in join order, especially where aliases
hide a table or a column belongs to multiple sources. I used the terminal
to inspect pglast trees, run pytest and check the grammar in Docker.
The GitHub connector supplied the acceptance criteria, PR and CI results.

### Tests before code

1. [Policy and input tests](https://github.com/pavanailabs/sql-safety-gate/commit/643b6fe7f8779b17dc2fcb90957025c7fa809bd2)
   came first. All 52 failed. They covered the four policy fields,
   missing files, invalid types, external settings and the difference
   between no expectation and an explicitly empty result or ID set.
2. [Parser, CLI and grammar tests](https://github.com/pavanailabs/sql-safety-gate/commit/a164bee9caa50c63ad6d5aefe6f3cde50dc1d624)
   brought the initial unit result to 129 failing and 43 passing.
   The new grammar test failed on both servers before implementation.
   The [parser suite](../tests/unit/test_sql_subset.py) includes comments,
   quoted names, ambiguous joins, nested functions, batches, transaction
   statements, CTEs, key assignments and unsupported write clauses.
3. Further failing tests covered simultaneous write findings, unknown
   policy fields and invalid Unicode in column names. Combined collection
   found a filename collision with the PostgreSQL probe. Renaming the
   parser tests fixed it. Both selectors now collect 196 tests each.

### Decisions and limits

The [case guide](../docs/03-build/validation.md) specifies choices left
open in the plan. Read expectations use named and typed columns, rows and
optional ordering. Write expectations use distinct IDs. Limits are 64 KiB
each for prompt and SQL, and 8 MiB for expectations. Cases cannot supply
connection settings or override the separately loaded policy. The loader
records its SHA-256 digest. The future review Action still needs to select
the trusted base revision.

The CLI reports invalid input and static findings. I ran the documented
case with both selectors, with and without expected rows. Missing answers
showed **intent not verified**. All four runs exited 2 without executing
SQL. The [server test](../tests/integration/test_grammar.py) used PREPARE
and DEALLOCATE for five fixed examples on fresh, read-only copies as the
restricted worker. No prepared statement was executed or graded. Result
comparison, plan findings and write previews remain separate work.

### Verification at `fdb07ae`

[PR run 49304841144](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49304841144)
passed on `ubuntu-latest` with Python 3.12.16. Counts matched the local
unit and integration runs on macOS arm64 with Python 3.12.14.

| Command | GitHub Actions |
| --- | --- |
| `python -m pytest tests/unit` | [177 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49304841144/job/151706422271) |
| `python -m pytest tests/integration --pg-version=16` | [19 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49304841144/job/151706423061) |
| `python -m pytest tests/integration --pg-version=17` | [19 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49304841144/job/151706423444) |

`python -m pip check`, local documentation links and `git diff --check`
passed. The Week 2 exit criterion still needs the result measurements
and the shared CLI and PR reports.

## [#7 · Read results and join fan-out](https://github.com/pavanailabs/sql-safety-gate/issues/7)

14 December 2026 · [PR #24](https://github.com/pavanailabs/sql-safety-gate/pull/24)
from `stage/03-build/7-read-results` into `main` at `22d3aa2`.

I used Codex with `gpt-6.3-astra` and `high` reasoning effort, confirmed
in the session metadata. Tracking a row through successive joins required
distinguishing repeated source IDs from duplicate results and handling
unmatched rows on either side. I used the terminal to inspect pglast
trees, run pytest and reproduce the example in Docker. I used the GitHub
connector to check the issue, open the PR and inspect the CI jobs.

### Tests before code

- [First commit](https://github.com/pavanailabs/sql-safety-gate/commit/49ef3dc8af2e9fd10baefa157a6e16b47ef5fe77)
  recorded 14 failing [unit tests](../tests/unit/test_results.py) and eight
  failing [read tests](../tests/integration/test_reads.py) on each version.
  They cover null positions, duplicate counts, columns and types, exact
  decimals, optional ordering, missing and empty expectations, lost rows,
  chained joins, worker errors and overflow.
- [Four more failures](https://github.com/pavanailabs/sql-safety-gate/commit/abc356a4720329dacd44a314d93da2bedb25f761)
  showed that inconsistent worker counts could be accepted. The
  [fix](https://github.com/pavanailabs/sql-safety-gate/commit/ba8c42c24857fb8e86f9f31437bbba9a44d92fe9)
  checks the measurements against each other and the verified shop sizes.

### What the read showed

The inner join lost 200 draft orders without items. Filtering to the
reserved day left two paid orders. With one line each, the sum was $100.
With two lines for order 1, three rows entered the sum and it returned
$140. Both results had one row and zero duplicates. Expecting $100
blocked the second result. Without expectations, the repeated ID
remained visible alongside **intent not verified**. I reproduced the
[Python example](../docs/03-build/reads.md) on both versions using the
existing synthetic fixtures. No benchmark cases were graded.

The plan calls for bounded measurements and leaves the size open. I
chose 200,000 rows per result or diagnostic to accommodate the 100,000
items plus unmatched rows. Overflow makes the check incomplete. The
runner uses a single repeatable-read, read-only snapshot per fresh clone.
The Week 2 exit criterion still needs [#8](https://github.com/pavanailabs/sql-safety-gate/issues/8)
for the shared CLI report and review Action. No plan changes were needed.

### Verification at `718d193`

[PR run 49346163461](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49346163461)
on `ubuntu-latest` with Python 3.12.16 matched the local results with
Python 3.12.14. The pinned images reported PostgreSQL 16.16 and 17.12
locally.

| Command | GitHub Actions |
| --- | --- |
| `python -m pytest tests/unit` | [195 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49346163461/job/151854465141) |
| `python -m pytest tests/integration --pg-version=16` | [27 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49346163461/job/151854465703) |
| `python -m pytest tests/integration --pg-version=17` | [27 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49346163461/job/151854465957) |

`python -m pip check`, local documentation links and `git diff --check`
passed. The post-run count found zero remaining `sqlgate_` containers,
networks or volumes.

## Week 2 handoff to [#8](https://github.com/pavanailabs/sql-safety-gate/issues/8)

15 December 2026 · [PR #25](https://github.com/pavanailabs/sql-safety-gate/pull/25)
connects the read runner to the CLI and pull request check. I used
`gpt-6.3-astra` with `high` effort to separate trusted policy from
proposed data and preserve failed checks. Both PostgreSQL versions passed
the CLI and Action JSON comparison. The [Stage 8 evidence](08-automate.md)
records the tests, job links and remaining live demonstration after merge.

## [#9 · Estimated plan warnings and cost blocks](https://github.com/pavanailabs/sql-safety-gate/issues/9)

15 December 2026 · [PR #26](https://github.com/pavanailabs/sql-safety-gate/pull/26)
from `stage/03-build/9-plan-checks` into `main` at `225f851`.

I used Codex with `gpt-6.3-astra` and `high` reasoning effort, confirmed
in the session metadata. The work required tracing nested plan inputs,
checking strict and inclusive boundaries and preserving earlier findings
if execution later fails. I used the terminal for pytest, Git, Docker and
the installed CLI. The GitHub connector supplied the issue, PR and job
results. I used the GitHub CLI to inspect the uploaded JSON artifacts.

### Tests before code

- [First test commit](https://github.com/pavanailabs/sql-safety-gate/commit/dd08cd365d4ad059a87cb11e0efec8993a0d9ffb)
  came before implementation. The plan and report tests produced 49 unit
  failures. Both servers initially returned `pass` where a selective
  scan should warn.
- [Plan fixtures](../tests/unit/test_plans.py) cover each warning and
  near misses, reversed join input order, an intervening Materialize,
  malformed evidence and simultaneous findings. The
  [report tests](../tests/unit/test_report.py) check escaped aliases and
  retain a cost block and warning when the read fails.
- [A failing case test](https://github.com/pavanailabs/sql-safety-gate/commit/32c469e9a1c5d92410fdd5416064759e990d8cb0)
  preceded the [batch-count example](../cases/batch-count/query.sql).
  The [integration test](../tests/integration/test_estimates.py) uses
  that case and temporary policy files. The [parity test](../tests/integration/test_report_parity.py)
  checks complete CLI and Action JSON and separates measured fan-out
  from estimated expansion.

### What the plan showed

I ran `sqlgate check cases/batch-count --pg-version 16` and repeated
with 17. Both local servers estimated 3 matches from a sequential scan
of 40,000 orders. The aggregate's root cost of 820.02 already included
the scan cost of 820.00. Only 820.02 was compared with the policy.
The result was one row containing 3 and **intent not verified**.

| Temporary limit relative to the observed root | Finding | Exit |
| --- | --- | ---: |
| 0.01 above | Selective full scan | 0 |
| Equal | Selective full scan | 0 |
| 0.01 below | Selective full scan and hard cost block | 1 |

The tests use the observed cost on each server. The
[shared policy](../sqlgate.toml) stays at the provisional 100,000.
The [plan guide](../docs/03-build/plans.md) explains the three fixed
heuristics and the choice to show the three costliest descendants in
summaries. No benchmark grading or calibration took place. The plan
needed no changes. Original write estimates and rollback remain part
of [#10](https://github.com/pavanailabs/sql-safety-gate/issues/10).

### Live SQL review on the previous base

The [SQL review run](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49506383342)
used the reviewed CLI from #8. I checked the artifacts from
[PostgreSQL 16](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49506383342/job/152409531328)
and [PostgreSQL 17](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49506383342/job/152409531898).
Each contained `case-1.json` for `batch-count`, the matching policy
digest, a count of 3 and **intent not verified**. Both passed with plan
evidence unavailable on that base. CI below tested the proposed code.
A live blocked case remains a separate Stage 8 demonstration.

### Verification at `9d0cdae`

[CI run 49506383566](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49506383566)
on `ubuntu-latest` with Python 3.12.16 matched the local counts on
Python 3.12.14. Local image probes reported PostgreSQL 16.16 and 17.12.

| Command | GitHub Actions |
| --- | --- |
| `python -m pytest tests/unit` | [253 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49506383566/job/152409531683) |
| `python -m pytest tests/integration --pg-version=16` | [29 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49506383566/job/152409532015) |
| `python -m pytest tests/integration --pg-version=17` | [29 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49506383566/job/152409532163) |

`python -m pip check`, local documentation links and `git diff --check`
passed. No `sqlgate_` containers, networks or volumes remained after
the local runs.

## [#10 · Write previews with mandatory rollback](https://github.com/pavanailabs/sql-safety-gate/issues/10)

15 December 2026 · [PR #27](https://github.com/pavanailabs/sql-safety-gate/pull/27)
from `stage/03-build/10-write-previews` into `main` at `6fb5582`.

I used Codex with `gpt-6.3-astra` and `high` reasoning effort, confirmed
in the session metadata. I needed to trace a write through validation,
privilege checks, capture, forced rollback, independent verification
and cleanup, including a lost acknowledgement at each boundary. I used
the terminal to inspect the pinned Psycopg transaction implementation,
run pytest, build the private worker and exercise the installed CLI.
The GitHub connector supplied the issue, PR and checks. I used the
GitHub CLI to inspect the two workflow artifacts.

### Tests before enabling writes

- [First test commit](https://github.com/pavanailabs/sql-safety-gate/commit/ff0b809ccb0d65a7189e5c817abc6237baf85f09)
  produced 23 unit failures and five integration failures per version.
  The [protocol tests](../tests/unit/test_write_protocol.py) cover
  invalid statements, forced rollback without a commit path, identity,
  planning, execution, capture, driver counts, cancellation, session
  loss, digest mismatch and unconfirmed cleanup.
- The [database tests](../tests/integration/test_write_previews.py)
  capture updated rows and deleted originals on distinct clones and
  verify zero matches. They check the limited role, a protected update
  without a filter, a constraint error and a simulated failure to drop
  the copy. The last two cases also check that reuse is refused.
- [Two further failures](https://github.com/pavanailabs/sql-safety-gate/commit/35a35700e9b04a0d5df68e8c9f37be7647d8b1bf)
  showed that a lost worker or timeout discarded the fresh observation.
  The [fix](https://github.com/pavanailabs/sql-safety-gate/commit/7cf5c522670fc248caca54cabe6723fb1a8444c2)
  retains the verification counts, marks rollback unconfirmed and
  leaves affected rows unknown.

### Decisions and observed behavior

The original worker had only `psql`. To follow the
[forced rollback decision](../docs/02-plan/decisions/003-write-previews.md),
write stacks build a worker with pinned Python and Psycopg using no
checkout build context. The owner verifies its image ID. The existing
read role keeps SELECT access. Setup grants the separate preview role
SELECT and the requested operation on one table in the current clone.
Only the restricted worker receives the candidate statement.

I ran the [CLI walkthrough](../docs/03-build/previews.md) on both full
synthetic shops. Each preview captured one order, ID 11, with the new
status `cancelled`. A new read-only connection found all 40,000 original
orders and the same ordered digest. The report showed verified rollback
and **intent not verified**. No candidate write was committed.

The CLI keeps write reviews incomplete (exit 2) pending the size limits
and expected-ID checks in [#11](https://github.com/pavanailabs/sql-safety-gate/issues/11).
This also leaves the Week 3 policy exit criterion open. Docker may cache
the worker image. No policy or plan change was needed and no benchmark
cases were graded.

The separate [SQL review workflow](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49571015861)
found no changes under `cases/`. I opened both status files and confirmed
**no SQL was reviewed**. The proposed preview ran in the CI tests.

### Verification at `0c7d535`

[CI run 49571015602](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49571015602)
on `ubuntu-latest` with Python 3.12.16 matched the local results with
Python 3.12.14. Local image probes reported PostgreSQL 16.16 and 17.12.

| Command | GitHub Actions |
| --- | --- |
| `python -m pytest tests/unit` | [275 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49571015602/job/152636256258) |
| `python -m pytest tests/integration --pg-version=16` | [34 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49571015602/job/152636256330) |
| `python -m pytest tests/integration --pg-version=17` | [34 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49571015602/job/152636255683) |

`python -m pip check`, local documentation links and `git diff --check`
passed. The final Docker inventory found zero remaining `sqlgate_`
containers, networks or volumes.

## [#11 · Enforce write limits, protected targets and expected IDs](https://github.com/pavanailabs/sql-safety-gate/issues/11)

15 December 2026 · [PR #28](https://github.com/pavanailabs/sql-safety-gate/pull/28)
from `stage/03-build/11-write-policy` into `main` at `a5998ad`.

I used Codex with `gpt-6.3-astra` and `high` reasoning effort to check
decimal boundaries and keep independent findings visible when cleanup
fails. I used the terminal for pytest, Docker and CLI comparisons, the
GitHub connector for the issue, PR and CI logs, and the GitHub CLI to
inspect both SQL review artifacts.

### Tests first

- [The first commit](https://github.com/pavanailabs/sql-safety-gate/commit/8f0abf891c629cfd69c82be5827e25f1bb022230)
  added 28 [unit tests](../tests/unit/test_write_limits.py) and 10
  [integration tests](../tests/integration/test_write_policy.py).
  Before the implementation, 27 unit tests failed. The missing-capture
  test already passed. With `-x`, each database run stopped on the first
  filtered write against an empty table because the pending check exited 2.
- The unit tests cover exact and fractional limits, ID sets with equal
  counts but different members, empty and missing expectations, IDs
  beyond the display sample and cleanup failure after multiple blocks.
- Both UPDATE and DELETE run at all seven planned sizes. One row blocks
  at 19 and passes at 20 and 21. Two block at 21. At 800 rows, 40 pass
  and 41 exceed 5%. At 2,000 and 40,000 rows, 100 pass and 101 block.
  Both limits fire at 2,000 and only the row limit fires at 40,000.
  Missing WHERE blocks even on the empty table. Writes to `payments`,
  `audit_log` and `users` block at zero and one match with matching IDs.

### Cancellation and rollback

I ran the [walkthrough](../docs/03-build/previews.md) and compared
`sqlgate check --json` with `python -I -m sqlgate.action` on temporary
synthetic cases. Full JSON agreed for both cases on each major. The
batch update captured orders 11 and 21, or 0.005% of 40,000 orders.
With only 11 expected, order 21 blocked the review (exit 1). Without
expectations the scan warning remained and the report said **intent
not verified** (exit 0). Both reports showed verified rollback, unchanged
counts and matching digests. This covers the cancellation part of the
[Week 3 exit criterion](../docs/02-plan/milestones.md) alongside the
plan boundaries tested in #9.

No plan or policy changes were needed. These are functional regressions
using the Stage 1 example. No benchmark cases were graded. This PR
changed no case files, so both [hosted SQL review artifacts](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49585754767)
reported **no SQL was reviewed**. The proposed code ran in CI.

### Verification at `2bc64f9`

[CI run 49585754768](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49585754768)
on `ubuntu-latest` with Python 3.12.16 matched the local results on
Python 3.12.14. The pinned images reported PostgreSQL 16.16 and 17.12.

| Command | GitHub Actions |
| --- | --- |
| `python -m pytest tests/unit` | [303 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49585754768/job/152689120888) |
| `python -m pytest tests/integration --pg-version=16` | [44 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49585754768/job/152689121524) |
| `python -m pytest tests/integration --pg-version=17` | [44 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49585754768/job/152689121589) |

`python -m pip check`, local documentation links and `git diff --check`
passed. The local Docker inventory after the tests and examples showed
zero remaining `sqlgate_` containers, networks or volumes.
