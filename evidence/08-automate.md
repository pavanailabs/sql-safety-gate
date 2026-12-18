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

## First health audit

18 December 2026 · [Issue #8](https://github.com/pavanailabs/sql-safety-gate/issues/8)
· [PR #51](https://github.com/pavanailabs/sql-safety-gate/pull/51)
· [Schedule and instructions](../docs/08-automate/health-audit.md)
· [Audited revision](https://github.com/pavanailabs/sql-safety-gate/commit/64ba179d10597251a7bf5f5929496fbf79aba2c9)

**No unexplained workflow failures or changes to the release, policy or
frozen results surfaced in this first check.** The audit found three places
where the project summary could mislead a reviewer. This documentation
update addresses all three.

1. **Clarify the verdicts.** The [first scorecards](05-review.md#first-scored-run)
   credit 28 of 30 defects on each version. Only 20 blocked the change.
   The other eight triggered the same selective scan warning and could
   proceed. Without expectations, nine blocked and eight warned.
2. **Separate the decisions on PR #44.** The [local finding](https://github.com/pavanailabs/sql-safety-gate/commit/1dacb8c070a1fe63b2082322e283d2e4f3daf112)
   and Pavan's approval preceded the [hosted P1](https://github.com/pavanailabs/sql-safety-gate/pull/44#discussion_r4962091353).
   The review identified that the scorer could accept the provisional
   lock. The [two-run check](../docs/04-test/benchmark.md#freeze-and-score-offline)
   is a separate step before publishing a lock. Keep the confirmation
   evidence alongside the first attempt used for scoring.
3. **Use the setting for the actual turn.** The [shop setup record](03-build.md)
   originally said high. The exported turn 02.003 records xhigh. The
   build log and [stage index](README.md#codex-use-by-stage) now agree.

### Trigger and scope

Codex saved an active, device-only task for Mondays at 09:00 India time
starting 21 December 2026. I checked the saved project, trigger, prompt,
model and status. The weekly task uses `gpt-6.3-astra` with high effort
to reconcile multiple sources. Its instructions require a private report
and prohibit publishing changes.

I ran the same audit **on demand** in the project conversation with
`gpt-6.3-astra` and the existing ultra effort setting. This used the
Codex scheduler, terminal, GitHub connector and CLI, plus a separate
offline benchmark check. The scheduled task has no recorded timed run
in this snapshot. Publishing this report was a separate requested step.
No SQL, new timings or live integration tests ran during the audit.

The baseline covers 11 December 08:15 UTC inclusive through 18 December
08:15 UTC exclusive. It ends at `64ba179`, before this report. There
was no prior weekly report for comparison.

### What ran on GitHub

The seven-day window contained 234 reachable commits, 35 merged PRs
(34 into main and [#16 into a stage branch](https://github.com/pavanailabs/sql-safety-gate/pull/16))
and 200 workflow runs. Of these, 169 came from PRs and 31 from pushes.

| Workflow | Successful | Failed | Skipped |
| --- | ---: | ---: | ---: |
| CI | 100 | 0 | 0 |
| SQL review | 58 | 1 | 0 |
| Benchmark timings | 34 | 2 | 0 |
| Frozen benchmark evaluation | 1 | 0 | 4 |
| **Distinct runs** | **193** | **3** | **4** |

- **Resolved timing failures.** [49989859996](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49989859996)
  and [49989885769](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49989885769)
  stopped on R03-a. The [investigation](04-test.md#timing-handoff-and-failed-attempts)
  isolated planner drift. Both attempts stayed excluded. Timing servers
  now disable autovacuum and still reject cost changes.
- **Expected SQL block.** [50132271877](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50132271877)
  exposed the extra $40 and order 21. The [corrected cases](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50132923537)
  passed on both versions.
- **Planned repeat.** [50070392684](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50070392684)
  was the only run with two attempts. Both [designated attempts](04-test.md#designated-jobs-and-results)
  succeeded. The four skipped evaluations were outside the
  [Stage 05 branch condition](../.github/workflows/evaluate.yml).

### Verification record

| Check | Method and result |
| --- | --- |
| Activity | `git rev-list --count` with the window above and paginated `gh api` queries for closed PRs and Actions runs. Filtered by merge and creation times, respectively. |
| Release | Anonymous `curl` returned HTTP 200 for the [preview](https://github.com/pavanailabs/sql-safety-gate/releases/tag/v0.1.0.dev0) and [tagged setup guide](https://github.com/pavanailabs/sql-safety-gate/blob/d602fb242f83e6559c738554c3c2bf099289650f/README.md#try-it). `shasum -a 256 -c` passed. All 203 files matched `git ls-tree` and `git show` at `d602fb2` byte for byte. Only seven Markdown files changed between the tag and the audited revision. |
| Policy | Parsed `sqlgate.toml` and checked the [catalog](../docs/02-plan/checks.md). Both write limits (100 rows and 5%), three protected tables and the 13,649 cost limit agreed. |
| Saved evaluation | All 12 hashes in [SHA256SUMS](../benchmark/evaluation/SHA256SUMS) passed. `python -m tools.scorecard` and its `--timings` output reproduced six scorecards and the index byte for byte. The saved audits account for 480 copy removals and 120 verified rollbacks. |
| Timing and cost | Offline `python -m sqlgate.benchmark` commands `confirm`, `freeze` and `calibrate` reproduced the separate confirmation, reference lock and cost summary byte for byte. |

**Next check.** Compare the first timed report against this baseline.
Track [P08-b and P09-b](05-review.md#both-missed-plans) as known misses.
Keep any new detection experiments separate from the frozen evaluation.
