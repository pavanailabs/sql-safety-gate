# Four weeks from plan to demonstration

Each task has one GitHub issue. Dependencies identify the earliest useful
starting point. A stage closes with one reviewed PR, the tests and evidence
for its tasks, and an explicit account of any missed exit criterion.
Use the [test plan](test-plan.md) before implementing the corresponding behavior.

## Week 1 · Stage 03 · Foundation

Set up the toolchain, shop, isolated copies and task pairs. Use branch `stage/03-foundation` and label `stage:03-foundation`.

| Issue | Task | Depends on |
| --- | --- | --- |
| [#2](https://github.com/pavanailabs/sql-safety-gate/issues/2) | Set up the Python package and test commands | None |
| [#3](https://github.com/pavanailabs/sql-safety-gate/issues/3) | Build the deterministic six-table shop | [#2](https://github.com/pavanailabs/sql-safety-gate/issues/2) |
| [#4](https://github.com/pavanailabs/sql-safety-gate/issues/4) | Provision isolated PostgreSQL 16 and 17 stacks and case copies | [#2](https://github.com/pavanailabs/sql-safety-gate/issues/2), [#3](https://github.com/pavanailabs/sql-safety-gate/issues/3) |
| [#5](https://github.com/pavanailabs/sql-safety-gate/issues/5) | Prepare 30 shop tasks and collect AI-written pairs | [#3](https://github.com/pavanailabs/sql-safety-gate/issues/3) |

**Exit criterion** — Both Docker jobs create and discard isolated shop copies. Candidate pairs and their provenance are ready for verification.

## Week 2 · Stage 04 · Review

Deliver read checks and matching local and PR reports. Use branch `stage/04-review` and label `stage:04-review`.

| Issue | Task | Depends on |
| --- | --- | --- |
| [#6](https://github.com/pavanailabs/sql-safety-gate/issues/6) | Validate review cases, policy and the SQL subset | [#2](https://github.com/pavanailabs/sql-safety-gate/issues/2), [#4](https://github.com/pavanailabs/sql-safety-gate/issues/4) |
| [#7](https://github.com/pavanailabs/sql-safety-gate/issues/7) | Measure read results and join fan-out | [#6](https://github.com/pavanailabs/sql-safety-gate/issues/6) |
| [#8](https://github.com/pavanailabs/sql-safety-gate/issues/8) | Deliver the shared CLI report and pull request Action | [#7](https://github.com/pavanailabs/sql-safety-gate/issues/7) |

**Exit criterion** — The local CLI and PR check reproduce the extra $40 and agree on intent status and verdict for both versions.

## Week 3 · Stage 05 · Safeguards

Implement measured write previews and enforce the review policy. Use branch `stage/05-safeguards` and label `stage:05-safeguards`.

| Issue | Task | Depends on |
| --- | --- | --- |
| [#9](https://github.com/pavanailabs/sql-safety-gate/issues/9) | Explain plans and distinguish warnings from hard blocks | [#8](https://github.com/pavanailabs/sql-safety-gate/issues/8) |
| [#10](https://github.com/pavanailabs/sql-safety-gate/issues/10) | Preview updates and deletes with mandatory rollback | [#4](https://github.com/pavanailabs/sql-safety-gate/issues/4), [#6](https://github.com/pavanailabs/sql-safety-gate/issues/6), [#8](https://github.com/pavanailabs/sql-safety-gate/issues/8) |
| [#11](https://github.com/pavanailabs/sql-safety-gate/issues/11) | Enforce write limits, protected targets and expected IDs | [#10](https://github.com/pavanailabs/sql-safety-gate/issues/10) |

**Exit criterion** — An unexpected cancellation blocks with rollback evidence. Plan warnings and hard limits have independent boundary tests.

## Week 4 · Stage 06 · Evaluation and demo

Freeze, calibrate, score and demonstrate the gate. Use branch `stage/06-evaluation` and label `stage:06-evaluation`.

| Issue | Task | Depends on |
| --- | --- | --- |
| [#12](https://github.com/pavanailabs/sql-safety-gate/issues/12) | Verify slow labels and freeze the benchmark and scorer | [#5](https://github.com/pavanailabs/sql-safety-gate/issues/5), [#9](https://github.com/pavanailabs/sql-safety-gate/issues/9), [#11](https://github.com/pavanailabs/sql-safety-gate/issues/11) |
| [#13](https://github.com/pavanailabs/sql-safety-gate/issues/13) | Calibrate and record the hard cost limit | [#12](https://github.com/pavanailabs/sql-safety-gate/issues/12) |
| [#14](https://github.com/pavanailabs/sql-safety-gate/issues/14) | Score both versions and audit the isolation results | [#13](https://github.com/pavanailabs/sql-safety-gate/issues/13) |
| [#15](https://github.com/pavanailabs/sql-safety-gate/issues/15) | Rehearse the PR demo and publish the evidence pack | [#14](https://github.com/pavanailabs/sql-safety-gate/issues/14) |

**Exit criterion** — Both first-run scorecards, calibration arithmetic, cleanup evidence and reproducible demo are available. Flag any missed target.

## Open questions

- Who will independently verify the benchmark answers and resolve disputed labels before the freeze?
- Which machine should be the reference host for timing the slow cases on both PostgreSQL versions?
