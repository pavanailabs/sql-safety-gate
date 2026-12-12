# Stage 2 — Plan

**Build with Codex · sql-safety-gate · 12 December 2026**

I used OpenAI Codex with model `gpt-6.3-astra` and **high** reasoning
effort, as recorded in the session metadata. I opened
[Stage 2 PR #16](https://github.com/pavanailabs/sql-safety-gate/pull/16)
from `stage/02-plan` into `stage/01-understand`.
[Stage 1 PR #1](https://github.com/pavanailabs/sql-safety-gate/pull/1) was open
when planning began. Its head (`a6262ff`) is the base for this review.

## Work completed

- Read all four [Stage 1 documents](../docs/01-understand/) before planning and checked the decisions against [sqlgate.toml](../sqlgate.toml). No policy values changed.
- Traced the [architecture](../docs/02-plan/architecture.md) from case intake through rollback, cleanup, report and PR status. Wrote [six decision records](../docs/02-plan/decisions/) with options, choices, rationale and consequences. Checked the linked technical references.
- Defined [check severity and controls](../docs/02-plan/checks.md), a [benchmark protocol](../docs/02-plan/benchmark.md) and a [test-first plan](../docs/02-plan/test-plan.md) covering PostgreSQL 16 and 17. The targets are a catch rate of at least 90% and at most one false alarm in 30 clean cases per version.
- Drafted [AGENTS.md](../AGENTS.md) and mapped four [weekly milestones](../docs/02-plan/milestones.md) to 14 GitHub issues. Each task has acceptance criteria and a stage label.

## Benchmark decisions after review

Pavan confirmed that he will independently review all reference disagreements
and a random 20% of the remaining cases. I documented the two-query check,
separate authoring and grading sessions, and the [per-case verification record](../docs/02-plan/benchmark.md#what-the-benchmark-file-must-record).

The [timing protocol](../docs/02-plan/benchmark.md#reference-timings) pairs
each candidate and baseline in the same GitHub Actions `ubuntu-latest` job.
Each result will include both five-run medians, their ratio, plan costs and
runner details. These are planning decisions. Verification and measurement
will occur after the sample shop and benchmark exist.

## Issue register

### Foundation · `stage:03-foundation`

- [#2 · Set up the Python package and test commands](https://github.com/pavanailabs/sql-safety-gate/issues/2)
- [#3 · Build the deterministic six-table shop](https://github.com/pavanailabs/sql-safety-gate/issues/3)
- [#4 · Provision isolated PostgreSQL 16 and 17 stacks and case copies](https://github.com/pavanailabs/sql-safety-gate/issues/4)
- [#5 · Prepare 30 shop tasks and collect AI-written pairs](https://github.com/pavanailabs/sql-safety-gate/issues/5)

### Review · `stage:04-review`

- [#6 · Validate review cases, policy and the SQL subset](https://github.com/pavanailabs/sql-safety-gate/issues/6)
- [#7 · Measure read results and join fan-out](https://github.com/pavanailabs/sql-safety-gate/issues/7)
- [#8 · Deliver the shared CLI report and pull request Action](https://github.com/pavanailabs/sql-safety-gate/issues/8)

### Safeguards · `stage:05-safeguards`

- [#9 · Explain plans and distinguish warnings from hard blocks](https://github.com/pavanailabs/sql-safety-gate/issues/9)
- [#10 · Preview updates and deletes with mandatory rollback](https://github.com/pavanailabs/sql-safety-gate/issues/10)
- [#11 · Enforce write limits, protected targets and expected IDs](https://github.com/pavanailabs/sql-safety-gate/issues/11)

### Evaluation and demo · `stage:06-evaluation`

- [#12 · Verify slow labels and freeze the benchmark and scorer](https://github.com/pavanailabs/sql-safety-gate/issues/12)
- [#13 · Calibrate and record the hard cost limit](https://github.com/pavanailabs/sql-safety-gate/issues/13)
- [#14 · Score both versions and audit the isolation results](https://github.com/pavanailabs/sql-safety-gate/issues/14)
- [#15 · Rehearse the PR demo and publish the evidence pack](https://github.com/pavanailabs/sql-safety-gate/issues/15)

## Verification and limits

Compared GitHub issue titles, labels, dependencies and acceptance criteria
against the plan. Checked local Markdown links, the diff against Stage 1
and whitespace with `git diff --check`. Reviewed the Mermaid source.
Setup and test commands in the guide are planned interfaces for the build.

This stage added Markdown only. No product code, real data or secrets were
used. The shop, automated tests, calibration and benchmark runs belong to
later stages.
