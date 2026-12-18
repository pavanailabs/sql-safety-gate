# Stage 8 — Automate

## [#8 · Shared CLI and pull request review](https://github.com/pavanailabs/sql-safety-gate/issues/8)

15 December 2026 · [PR #25](https://github.com/pavanailabs/sql-safety-gate/pull/25)
from `stage/08-automate` into `main` at `39db103`, after
[PR #24](https://github.com/pavanailabs/sql-safety-gate/pull/24).

I used Codex with `gpt-6.3-astra` and `high` reasoning effort, confirmed
in the session metadata. The important decisions were where to separate
trusted tooling from proposed data, how to preserve failure status across
multiple cases and how to keep a cleanup error from hiding a mismatch.
I used the terminal for Git, pytest, Docker and the installed CLI. The
GitHub connector supplied the issue, PR and job results. I used the GitHub
CLI to verify the pinned artifact action and inspect the status files.

### Tests before code

- [First test commit](https://github.com/pavanailabs/sql-safety-gate/commit/422921ff2036c076cfe3db71a72e6128341fe9c0)
  gave 12 failing unit cases and a failing parity test on each server.
  The [report tests](../tests/unit/test_report.py) cover verdict priority,
  escaped and bounded summaries, complete JSON, exact intent labels and
  retained findings. The [workflow tests](../tests/unit/test_review_action.py)
  cover changed cases, missing files, symlinks, permissions, pinned actions
  and independent jobs.
- [Two more failing tests](https://github.com/pavanailabs/sql-safety-gate/commit/a0ae3aaca87a627e2470f4806f43c44e9dc1fce8)
  exposed a publication problem. A failed summary could prevent writing
  every JSON report. The [fix](https://github.com/pavanailabs/sql-safety-gate/commit/ac8361de727a78afa0dde14e77b2d2f07fd08494)
  saves all reports first, fails on publication errors and links the
  uploaded evidence even after a block.

### What passed and what blocked

The [parity test](../tests/integration/test_report_parity.py) uses a
temporary synthetic Git history with a proposed script and an invalid
proposed policy. The job adapter and installed CLI returned identical JSON
for each PostgreSQL version. Both used the reviewed policy digest. The
adapter preserved both reports when the first case blocked. These are
functional checks of the existing shop example. No benchmark grading
took place.

| Input | Observation | Exit |
| --- | --- | ---: |
| Prompt and query only | $140, two orders, three joined rows, order 1 repeated, **intent not verified** | 0 |
| Same query with $100 expected | $100 missing, $140 extra, **expectation mismatch** | 1 |
| Required query file missing | Incomplete review, result unavailable | 2 |

I ran the [walkthrough](../docs/08-automate/review.md) in zsh. It exposed
a read-only shell variable in the loop. I corrected the example and
reran it. Both majors reproduced exits 0 and 1. The incomplete case
exited 2. No `sqlgate_` containers, networks or volumes remained.

### Workflow and limits

Every pull request triggers the [SQL review workflow](../.github/workflows/sql-review.yml).
It compares the base and proposed merge under `cases/<name>/`, runs the
base CLI and policy with read-only permissions and uploads JSON separately
for each major. The case root and display limits are implementation choices
left open in the plan. There is no supplied secret or PR comment permission.

The [first SQL review run](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49460951784)
passed on [16](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49460951784/job/152257577304)
and [17](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49460951784/job/152257577705).
I opened both status artifacts. Each said **no SQL was reviewed** because
this PR changes tooling only. Both jobs skipped SQL execution.

The Week 2 live demonstration remains open. As
[decision 006](../docs/02-plan/decisions/006-review-interface.md)
anticipates, the workflow and adapter must first be reviewed and merged.
A separate case PR can then demonstrate a successful run and a blocked
revision with both job links. Plan checks and write previews remain
separate work. No change to the plan was needed.

### Verification at `3ae0c2f`

[CI run 49460951799](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49460951799)
on `ubuntu-latest` with Python 3.12.16 matched local counts on Python
3.12.14. Dependency checks, local documentation links and
`git diff --check` passed.

| Command | GitHub Actions |
| --- | --- |
| `python -m pytest tests/unit` | [206 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49460951799/job/152257577451) |
| `python -m pytest tests/integration --pg-version=16` | [28 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49460951799/job/152257578174) |
| `python -m pytest tests/integration --pg-version=17` | [28 passed](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49460951799/job/152257578036) |

## Live case demonstration

[PR #47](https://github.com/pavanailabs/sql-safety-gate/pull/47) completed
the live demonstration deferred above. [Both jobs succeeded](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50131860842)
with no expectations. [Both blocked](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50132271877)
when the same revenue and cancellation queries were compared with the
expected total and IDs. [Both succeeded again](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50132923537)
after the SQL fixes. The [shipping record](07-ship.md#live-pull-request-review)
links each version job, all 24 JSON reports and the local replay.
The SQL review workflow used the same reviewed base throughout.

## Required checks on main

On 18 December 2026 I enabled branch protection on `main` and read the
settings back through the GitHub API. GitHub requires the branch to be
up to date and accepts these checks from GitHub Actions. The rules
apply to administrators too.

| Workflow | Required check names |
| --- | --- |
| [CI](../.github/workflows/ci.yml) | `Unit tests`, `PostgreSQL 16`, `PostgreSQL 17` |
| [SQL review](../.github/workflows/sql-review.yml) | `Review SQL on PostgreSQL 16`, `Review SQL on PostgreSQL 17` |

I ran `gh pr checks 49 --required` and matched all five names to the
[publication evidence PR](https://github.com/pavanailabs/sql-safety-gate/pull/49/checks).
The SQL jobs report when a PR changes no case files. The
[workflow trust caveat](../docs/08-automate/review.md#pull-request-workflow)
still applies. [CODEOWNERS](../.github/CODEOWNERS) identifies reviewers.
This rule does not require a separate approving review.
