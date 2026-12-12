# Stage 2 — Plan

**Build with Codex · sql-safety-gate · 12 December 2026**

I used OpenAI Codex with model `gpt-6.3-astra` and **high** reasoning
effort, as recorded in the session metadata. I opened
[Stage 2 PR #16](https://github.com/pavanailabs/sql-safety-gate/pull/16)
from `stage/02-plan` into `stage/01-understand`.
[Stage 1 PR #1](https://github.com/pavanailabs/sql-safety-gate/pull/1) was open
when planning began. Its head (`a6262ff`) was the base for PR #16.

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

## Before Build · Issue labels and weekly milestones

I updated the original 14 issues in place and opened
[PR #17](https://github.com/pavanailabs/sql-safety-gate/pull/17) from
`stage/02-plan-labels` into `main` to record the changes.
Each issue now has one stage label for its primary deliverable and one
[GitHub milestone](https://github.com/pavanailabs/sql-safety-gate/milestones)
for its original week. The six remaining challenge stages cover eight Build
tasks, two Test tasks and one each for Review, Document, Ship and Automate.

I used the GitHub connector for issue updates and the GitHub CLI to create
the label definitions and milestones and verify the assignments. I checked
each issue against its original title and week and the updated
[milestone plan](../docs/02-plan/milestones.md). All 14 remained open,
with 4, 3, 3 and 4 issues in Weeks 1 through 4 respectively.

## Revert check and branch correction

GitHub merged PR #1 into `main` before PR #16 landed on
`stage/01-understand`. That timing left the planning files off `main`.
An accidental click on Revert for PR #16 created `revert-16-stage/02-plan`
at `7fbe3fc`. No revert PR was opened or merged. I checked the PR list and
commit history, confirmed the branch contained only the reversal to the
pre-plan tree, and deleted that branch with Pavan's approval.

The labels branch initially started at the Stage 1 branch's merge commit
(`11e4d8e`). I replayed its two commits directly on
[the last commit of PR #16](https://github.com/pavanailabs/sql-safety-gate/commit/0e6ad25e42e713baed30454cf12eb67cf7c2f4af)
(`stage/02-plan`, `0e6ad25`) and kept PR #17 targeted at `main`.
`git range-diff` matched both patches, and the file trees were identical
before this evidence update. Only the milestones and this record differ
from the plan branch.

The merge check covers 13 files from PR #16. These are all 11 files under
`docs/02-plan/`, including six decision records, plus `AGENTS.md` and
`evidence/02-plan.md`. Compare the file list with `0e6ad25` and the contents
with PR #17's approved head on the fetched `main` branch.

## Issue register

| Task | Stage label | Milestone |
| --- | --- | --- |
| [#2 · Set up the Python package and test commands](https://github.com/pavanailabs/sql-safety-gate/issues/2) | `stage:build` | [Week 1](https://github.com/pavanailabs/sql-safety-gate/milestone/1) |
| [#3 · Build the deterministic six-table shop](https://github.com/pavanailabs/sql-safety-gate/issues/3) | `stage:build` | [Week 1](https://github.com/pavanailabs/sql-safety-gate/milestone/1) |
| [#4 · Provision isolated PostgreSQL 16 and 17 stacks and case copies](https://github.com/pavanailabs/sql-safety-gate/issues/4) | `stage:build` | [Week 1](https://github.com/pavanailabs/sql-safety-gate/milestone/1) |
| [#5 · Prepare 30 shop tasks and collect AI-written pairs](https://github.com/pavanailabs/sql-safety-gate/issues/5) | `stage:test` | [Week 1](https://github.com/pavanailabs/sql-safety-gate/milestone/1) |
| [#6 · Validate review cases, policy and the SQL subset](https://github.com/pavanailabs/sql-safety-gate/issues/6) | `stage:build` | [Week 2](https://github.com/pavanailabs/sql-safety-gate/milestone/2) |
| [#7 · Measure read results and join fan-out](https://github.com/pavanailabs/sql-safety-gate/issues/7) | `stage:build` | [Week 2](https://github.com/pavanailabs/sql-safety-gate/milestone/2) |
| [#8 · Deliver the shared CLI report and pull request Action](https://github.com/pavanailabs/sql-safety-gate/issues/8) | `stage:automate` | [Week 2](https://github.com/pavanailabs/sql-safety-gate/milestone/2) |
| [#9 · Explain plans and distinguish warnings from hard blocks](https://github.com/pavanailabs/sql-safety-gate/issues/9) | `stage:build` | [Week 3](https://github.com/pavanailabs/sql-safety-gate/milestone/3) |
| [#10 · Preview updates and deletes with mandatory rollback](https://github.com/pavanailabs/sql-safety-gate/issues/10) | `stage:build` | [Week 3](https://github.com/pavanailabs/sql-safety-gate/milestone/3) |
| [#11 · Enforce write limits, protected targets and expected IDs](https://github.com/pavanailabs/sql-safety-gate/issues/11) | `stage:build` | [Week 3](https://github.com/pavanailabs/sql-safety-gate/milestone/3) |
| [#12 · Verify slow labels and freeze the benchmark and scorer](https://github.com/pavanailabs/sql-safety-gate/issues/12) | `stage:test` | [Week 4](https://github.com/pavanailabs/sql-safety-gate/milestone/4) |
| [#13 · Calibrate and record the hard cost limit](https://github.com/pavanailabs/sql-safety-gate/issues/13) | `stage:document` | [Week 4](https://github.com/pavanailabs/sql-safety-gate/milestone/4) |
| [#14 · Score both versions and audit the isolation results](https://github.com/pavanailabs/sql-safety-gate/issues/14) | `stage:review` | [Week 4](https://github.com/pavanailabs/sql-safety-gate/milestone/4) |
| [#15 · Rehearse the PR demo and publish the evidence pack](https://github.com/pavanailabs/sql-safety-gate/issues/15) | `stage:ship` | [Week 4](https://github.com/pavanailabs/sql-safety-gate/milestone/4) |

## Verification and limits

Compared GitHub issue titles, labels, dependencies and acceptance criteria
against the plan. Checked local Markdown links, the diff against Stage 1
and whitespace with `git diff --check`. Reviewed the Mermaid source.
Setup and test commands in the guide are planned interfaces for the build.

This stage added Markdown only. No product code, real data or secrets were
used. The shop, automated tests, calibration and benchmark runs belong to
later stages.
