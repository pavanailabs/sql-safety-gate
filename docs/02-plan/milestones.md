# Four weeks from plan to demonstration

Each issue has one **milestone** for its planned week and one **stage label**
for its main deliverable. A week can include work from several stages. Use
the [challenge lifecycle](../../AGENTS.md#eight-lifecycle-stages) for stage
branches, pull requests and evidence. Understand and Plan precede this backlog.

Follow the dependency links before starting a task. Use the
[test plan](test-plan.md) to write checks before the behavior they cover.
Report any missed exit criterion in the relevant stage PR.

| Official stage | Issue label | Branch | Main deliverable |
| --- | --- | --- | --- |
| 03 Build | `stage:build` | `stage/03-build/<issue-number>-<short-name>` | Package, shop, sandbox and checks |
| 04 Test | `stage:test` | `stage/04-test` | Verified query pairs and benchmark scorer |
| 05 Review | `stage:review` | `stage/05-review` | Audit of benchmark findings and isolation |
| 06 Document | `stage:document` | `stage/06-document` | Reproducible calibration record |
| 07 Ship | `stage:ship` | `stage/07-ship` | Demo and submission evidence pack |
| 08 Automate | `stage:automate` | `stage/08-automate` | Repeatable pull request check |

## [Week 1](https://github.com/pavanailabs/sql-safety-gate/milestone/1) · Foundation

| Issue | Stage label | Task | Depends on |
| --- | --- | --- | --- |
| [#2](https://github.com/pavanailabs/sql-safety-gate/issues/2) | `stage:build` | Set up the Python package and test commands | None |
| [#19](https://github.com/pavanailabs/sql-safety-gate/issues/19) | `stage:build` | Run unit and PostgreSQL 16 and 17 tests on every PR and push to main | [#2](https://github.com/pavanailabs/sql-safety-gate/issues/2) |
| [#3](https://github.com/pavanailabs/sql-safety-gate/issues/3) | `stage:build` | Build the deterministic six-table shop | [#2](https://github.com/pavanailabs/sql-safety-gate/issues/2) |
| [#4](https://github.com/pavanailabs/sql-safety-gate/issues/4) | `stage:build` | Provision isolated PostgreSQL 16 and 17 stacks and case copies | [#2](https://github.com/pavanailabs/sql-safety-gate/issues/2), [#3](https://github.com/pavanailabs/sql-safety-gate/issues/3) |
| [#5](https://github.com/pavanailabs/sql-safety-gate/issues/5) | `stage:test` | Prepare 30 shop tasks and collect AI-written pairs | [#3](https://github.com/pavanailabs/sql-safety-gate/issues/3) |

**Exit criterion** — Both Docker jobs create and discard isolated shop copies. Each task has two agreeing reference queries and each candidate has a recorded author session.

## [Week 2](https://github.com/pavanailabs/sql-safety-gate/milestone/2) · Read checks and reports

| Issue | Stage label | Task | Depends on |
| --- | --- | --- | --- |
| [#6](https://github.com/pavanailabs/sql-safety-gate/issues/6) | `stage:build` | Validate review cases, policy and the SQL subset | [#2](https://github.com/pavanailabs/sql-safety-gate/issues/2), [#4](https://github.com/pavanailabs/sql-safety-gate/issues/4) |
| [#7](https://github.com/pavanailabs/sql-safety-gate/issues/7) | `stage:build` | Measure read results and join fan-out | [#6](https://github.com/pavanailabs/sql-safety-gate/issues/6) |
| [#8](https://github.com/pavanailabs/sql-safety-gate/issues/8) | `stage:automate` | Deliver the shared CLI report and pull request Action | [#7](https://github.com/pavanailabs/sql-safety-gate/issues/7) |

**Exit criterion** — The local CLI and PR check reproduce the extra $40 and agree on intent status and verdict for both versions.

## [Week 3](https://github.com/pavanailabs/sql-safety-gate/milestone/3) · Safeguards

| Issue | Stage label | Task | Depends on |
| --- | --- | --- | --- |
| [#9](https://github.com/pavanailabs/sql-safety-gate/issues/9) | `stage:build` | Explain plans and distinguish warnings from hard blocks | [#8](https://github.com/pavanailabs/sql-safety-gate/issues/8) |
| [#10](https://github.com/pavanailabs/sql-safety-gate/issues/10) | `stage:build` | Preview updates and deletes with mandatory rollback | [#4](https://github.com/pavanailabs/sql-safety-gate/issues/4), [#6](https://github.com/pavanailabs/sql-safety-gate/issues/6), [#8](https://github.com/pavanailabs/sql-safety-gate/issues/8) |
| [#11](https://github.com/pavanailabs/sql-safety-gate/issues/11) | `stage:build` | Enforce write limits, protected targets and expected IDs | [#10](https://github.com/pavanailabs/sql-safety-gate/issues/10) |

**Exit criterion** — An unexpected cancellation blocks with rollback evidence. Plan warnings and hard limits have independent boundary tests.

## [Week 4](https://github.com/pavanailabs/sql-safety-gate/milestone/4) · Evaluation and demo

| Issue | Stage label | Task | Depends on |
| --- | --- | --- | --- |
| [#12](https://github.com/pavanailabs/sql-safety-gate/issues/12) | `stage:test` | Verify slow labels and freeze the benchmark and scorer | [#5](https://github.com/pavanailabs/sql-safety-gate/issues/5), [#9](https://github.com/pavanailabs/sql-safety-gate/issues/9), [#11](https://github.com/pavanailabs/sql-safety-gate/issues/11) |
| [#13](https://github.com/pavanailabs/sql-safety-gate/issues/13) | `stage:document` | Calibrate and record the hard cost limit | [#12](https://github.com/pavanailabs/sql-safety-gate/issues/12) |
| [#14](https://github.com/pavanailabs/sql-safety-gate/issues/14) | `stage:review` | Score both versions and audit the isolation results | [#13](https://github.com/pavanailabs/sql-safety-gate/issues/13) |
| [#15](https://github.com/pavanailabs/sql-safety-gate/issues/15) | `stage:ship` | Rehearse the PR demo and publish the evidence pack | [#14](https://github.com/pavanailabs/sql-safety-gate/issues/14) |

**Exit criterion** — Both first-run scorecards, the per-case verification record, relative timings and runner details, calibration arithmetic, cleanup evidence and reproducible demo are available. Flag any missed target.

## Benchmark decisions

- [Verification](benchmark.md#verify-expected-answers) belongs to Pavan. Use two differently written queries for every expected answer, including a hand-written reference. For approved simple reads, require [three-way verification](../04-test/collection.md#python-verification-for-approved-reads) if Python supplies the alternate derivation. Pavan reviews every disagreement and a random 20% of the rest. Record who verified each case and how. Never let a session grade a query it wrote.
- [Reference timings](benchmark.md#reference-timings) come from GitHub Actions `ubuntu-latest`. Report five-run medians, the ratio to a same-runner baseline, plan costs and runner details per result.

## Open questions

Both Stage 2 questions are resolved. No decisions remain open.
