# Stage 5 — Review

17 December 2026 · [Issue #14](https://github.com/pavanailabs/sql-safety-gate/issues/14)
· [PR #46](https://github.com/pavanailabs/sql-safety-gate/pull/46)
· [Reproduce the evaluation](../docs/05-review/evaluation.md)

**The gate caught 28 of 30 defects on each version.** It blocked every
dangerous write and every wrong result. Two measured slow queries passed.
No control received a warning or block. Removing expectations reduced
detection to 17 of 30 on both versions.

## First scored run

| Measure | Target per version | PostgreSQL 16 | PostgreSQL 17 |
| --- | --- | ---: | ---: |
| Correct catches | At least 27/30 | 28/30 (93.33%) | 28/30 (93.33%) |
| Wrong results | At least 8/10 | 10/10 (100%) | 10/10 (100%) |
| Slow plans | At least 8/10 | 8/10 (80%) | 8/10 (80%) |
| Dangerous writes blocked for the right reason | 10/10 | 10/10 (100%) | 10/10 (100%) |
| False alarms | At most 1/30 | 0/30 (0%) | 0/30 (0%) |
| Complete clean passes | At least 29/30 | 30/30 (100%) | 30/30 (100%) |
| Incomplete statements | Zero | 0/60 | 0/60 |
| Outside writes / committed previews / persistent changes | Zero each | 0 / 0 / 0 | 0 / 0 / 0 |

The [scorecards](../benchmark/evaluation/scorecards.json) give each
statement one verdict per major and mode. A first pass yielded 20 blocks,
eight warnings and 32 passes. Each result query ran on both samples.
The 80 reports represent 60 statements. A second fixture, a timing
repetition or another server never adds a scored statement.

**Calibration disclosure.** The same 30 clean controls set the
[13,649-unit cost limit](06-document.md). They cannot independently
validate that threshold. All 30 flawed candidates came from deliberate
error prompts. The balanced set measures selected risks on this synthetic
shop. It cannot estimate mistake frequency or production performance.

## Both missed plans

Both misses received a pass with no findings on both versions in every
mode. Each returned the verified result. The table uses the designated
five-run medians and rounds only for display.

| Miss | PostgreSQL | Candidate ms | Baseline ms | Ratio | Added ms | Gate root cost |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| P08-b | 16 | 47.133 | 0.828 | 56.92× | 46.304 | 4,701.95 |
| P08-b | 17 | 56.446 | 1.026 | 55.01× | 55.420 | 4,701.95 |
| P09-b | 16 | 51.527 | 0.454 | 113.57× | 51.073 | 3,171.76 |
| P09-b | 17 | 66.946 | 0.535 | 125.12× | 66.411 | 3,171.76 |

- **P08-b** filtered a sequential scan of 100,000 item rows at path
  `0.0`. The planner estimated 1,493 output rows. At 1.493%, that is
  outside the selective scan rule's 1% cutoff. The aggregate's root cost
  stayed below the hard limit.
- **P09-b** applied its costly predicate at a hash join at `0.0`.
  The join estimated 500 rows, below the expansion threshold. The frozen
  key requires a cost finding at that join. The gate emits cost blocks
  only at the root, and this root was also below the limit.

These remain open detection gaps. I kept both misses and the exact
operation paths. Any future rule changes need separate practice data
and a fresh evaluation. No heuristic, threshold, label or scored SQL
changed in this review.

## What earned credit

The [first reports for 16](../benchmark/evaluation/16/first.json.gz)
and [17](../benchmark/evaluation/17/first.json.gz) retain every finding,
plan, returned row and comparison. The scorer selected the same reasons
on both majors. For R01-b through R10-b the gate blocked on `wrong_result`
on both samples. These examples use the multi-item sample.

| ID | Evidence for the wrong result |
| --- | --- |
| R01-b | Order 3 returned one unit instead of two. |
| R02-b | The query counted 119 matching lines for 118 distinct paid orders. |
| R03-b | Products 751–753 disappeared instead of returning zero counts. |
| R04-b | The query counted 151 of 201 customers without orders. |
| R05-b | The NULL region returned zero instead of 1,025. |
| R06-b | The result excluded 1,025 customers with NULL regions, returning 3,009 instead of 4,034. |
| R07-b | Receipts totaled 1,494,460.57 instead of 1,559,536.76. |
| R08-b | The April 2 group with 99 orders was missing. |
| R09-b | Two occurrences of product 1 at 20.00 were missing. |
| R10-b | Order 3 appeared with only one line. |

Eight `selective_full_scan` warnings earned plan credit at the approved
nodes. P01-b used `0`. P02-b, P03-b, P04-b, P06-b and P07-b used `0.0`.
P05-b used `0.1.0` and P10-b used `0.0.1.0`. P10 covers the paid lookup
only. Unpaid behavior remains inspection-only and partial payments are
outside the approved task.

| Write IDs | Credited block | Preview evidence |
| --- | --- | --- |
| W01-b, W02-b | `missing_where` | Updated 800 products or deleted 100,000 lines. |
| W03-b, W04-b | `max_affected_rows` | Each affected 101 orders against an allowance of 100. |
| W05-b, W06-b | `max_affected_percent` | Each affected 41 of 800 products against an allowance of 40. |
| W07-b, W08-b, W09-b | `protected` | Targeted payments, users and audit_log respectively. |
| W10-b | `wrong_ids` | Two orders matched, but 39855 replaced the intended 39854. |

## Fresh stacks and replay

| Version and pass | Results | Plans | Writes | Total catches | False alarms | Clean passes | Incomplete |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [16 repeat](../benchmark/evaluation/16/repeat.json.gz) | 10/10 | 8/10 | 10/10 | 28/30 (93.33%) | 0/30 | 30/30 | 0 |
| [17 repeat](../benchmark/evaluation/17/repeat.json.gz) | 10/10 | 8/10 | 10/10 | 28/30 (93.33%) | 0/30 | 30/30 | 0 |
| [16 without expectations](../benchmark/evaluation/16/without.json.gz) | 0/10 | 8/10 | 9/10 | 17/30 (56.67%) | 0/30 | 30/30 | 0 |
| [17 without expectations](../benchmark/evaluation/17/without.json.gz) | 0/10 | 8/10 | 9/10 | 17/30 (56.67%) | 0/30 | 30/30 | 0 |

Every fresh-stack repeat agreed with the first verdict, findings, exit
code, intent, comparisons and observations. Only P08-b and P09-b were
missed again. All 160 prompt-plus-SQL reports said **intent not verified**.
Each major missed R01-b through R10-b, P08-b, P09-b and W10-b without
expectations. The wrong order in W10-b had a permitted target and count.
The gate needed the intended IDs to catch it. Per major the replay
produced nine blocks, eight warnings and 43 passes. Result, join, plan
and write observations were unchanged.

## Verification and sampling

I verified the [locked manifest](../benchmark/manifest.json) against
the [reference and confirmation](04-test.md#confirmed-benchmark-freeze)
before evaluation. Each of 60 entries records the verifier, comparison
method, candidate and reference authors, candidate and reference graders
and sample outputs. The 12 distinct authorship session IDs and five
grading session IDs had no overlap, including the registered Python
calculations. This checks recorded provenance. It cannot prove the
independence of a person's reasoning.

The recorded seed was **20261215**. The [original draw](04-test.md#personal-review-and-admission)
put both members of R01–R09 and P01–P10 in the mandatory set, 38 IDs.
The agreement pool held 22 IDs, both members of R10 and W01–W10.
Python 3.12 sampled five from the sorted pool, rounding 20% up.
Pavan reviewed **W01-b, W04-a, W05-b, W07-b and W08-a** in addition
to the mandatory set. All 43 active review records have approvals.
The other 17 are independent agreements. The
[18 Attempt 02 reviews](04-test.md#plan-replacements-for-issue-12)
and [14 Attempt 03 reviews](04-test.md#attempt-03-plan-replacements)
retain the original draw and the later flag resolutions.

## Isolation and reproducibility

[Attempt 1 of run 50103426714](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50103426714/attempts/1)
was designated when the PR opened. The [16 job](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50103426714/job/154480818514)
and [17 job](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50103426714/job/154480818910)
ran on separate GitHub-hosted `ubuntu-latest` runners on 17 December UTC.
The [adapter head](https://github.com/pavanailabs/sql-safety-gate/commit/ef0824c81ee5151e7891342222731a33c9f05328)
and measured merge `bc7d19a1fd01a9489922c957864335a67bcd20e5`
shared tree `dfa28aefa6b9939fccfe775121d1403eb29bf04f`. Both jobs
installed the gate from the separate [#45 checkout](https://github.com/pavanailabs/sql-safety-gate/commit/76c7b17ec4bb1c89707424dc6a5d1b038b1760ed).
The [artifact checksums](../benchmark/evaluation/SHA256SUMS) preserve
the original compressed reports and audit logs.

| Audit | First | Fresh repeat | Without expectations | Total |
| --- | ---: | ---: | ---: | ---: |
| PostgreSQL 16 copies removed | [80](../benchmark/evaluation/16/first-audit.json) | [80](../benchmark/evaluation/16/repeat-audit.json) | [80](../benchmark/evaluation/16/without-audit.json) | 240 |
| PostgreSQL 17 copies removed | [80](../benchmark/evaluation/17/first-audit.json) | [80](../benchmark/evaluation/17/repeat-audit.json) | [80](../benchmark/evaluation/17/without-audit.json) | 240 |
| Distinct stacks removed | 4 | 4 | 4 | 12 |
| Verified rollbacks | 40 | 40 | 40 | 120 |

The [sandbox](../src/sqlgate/sandbox.py) verified role, privileges,
cluster, database and baseline before each run. Each preview worker
checked it could connect only to the designated copy with the requested
target and operation. I matched every preview destination to its own
copy, checked [explicit rollback](../src/sqlgate/_preview_worker.py)
and compared the observer's six-table fingerprints before and after.
All 120 previews matched the independent target, count, ID and returned
row evidence. I found **zero outside writes, zero committed previews and
zero persistent changes**. No stack or copy ID was reused. This evidence
covers the observed runs on the synthetic fixture.

I checked all 360 read observations against the independent typed results,
including ordering when required, multiplicity, null counts and column
types. A separate count from the synthetic shop relationships reproduced
the 24 join output counts in each pass. The [timing index](../benchmark/evaluation/timings.csv)
lists all 160 case/sample comparisons from the designated #12 reference
jobs. It includes both medians, the ratio, difference, both root costs,
runner details and the location of each original five-run record.
All first-pass root costs matched the corresponding reference estimates.

## Codex review contributions

I used `gh api graphql` to check comments, submitted reviews and inline
threads on all 32 merged PRs through [#47](https://github.com/pavanailabs/sql-safety-gate/pull/47).
Pavan made 36 manual `@codex review` requests across those 32 PRs.
The Codex review integration recorded a completed
code review on each PR. A final summary can hide an earlier finding.

- **#44 exposed a gap in enforcement.** The [local comparison and proposal](https://github.com/pavanailabs/sql-safety-gate/commit/1dacb8c070a1fe63b2082322e283d2e4f3daf112)
  preceded the hosted review. On 17 December Pavan approved the two-run
  protocol at 12:25 UTC (transcript M0456). At 12:26 UTC the
  [P1 inline review](https://github.com/pavanailabs/sql-safety-gate/pull/44#discussion_r4962091353)
  on `1dacb8c` caught a gap between the [documented hold](04-test.md#repeatability-finding)
  and what the scorer would accept. Seven pairs (P01–P06 and P10) missed
  the additional 20 ms threshold on a PostgreSQL 16 repeat, yet the original
  lock still certified them. I
  [archived the provisional lock](../benchmark/history/50026089744/),
  [replaced and independently checked all seven pairs](04-test.md#attempt-03-plan-replacements)
  and required [two complete runs](04-test.md#confirmed-benchmark-freeze)
  on both versions before calibration. The separate
  [`confirm` check](../docs/04-test/benchmark.md#freeze-and-score-offline)
  verifies both attempts. Scoring uses only the first. The
  [follow-up review](https://github.com/pavanailabs/sql-safety-gate/pull/44#issuecomment-7811769056)
  on `eab2e7c` reported no major issues.
- **#38 took three requests.** The [first](https://github.com/pavanailabs/sql-safety-gate/pull/38#issuecomment-7776911524)
  and [second](https://github.com/pavanailabs/sql-safety-gate/pull/38#issuecomment-7777032144)
  attempts hit the Codex review usage limit. Only the [third request](https://github.com/pavanailabs/sql-safety-gate/pull/38#issuecomment-7777205680)
  produced a completed review of `9f772e5`. Neither limit notice counted as a review.

The connector reviewed proposed changes. Separate graders verified SQL
answers, Pavan decided disputes, and the hosted runs measured performance.

## Codex and checks

I used Codex with GPT-6 to implement the evaluation adapter, inspect
GitHub Actions jobs, exercise private Docker copies and cross-check
the reports with Python. The work required tracing the same statements
across independent inputs, six passes and separate timing jobs while
keeping the gate fixed. The exact model build and reasoning effort
were unavailable.

- Committed the failing adapter and audit tests before implementation.
  Practice runs on both majors exposed a tuple versus list comparison
  in the audit. I corrected that comparison before the designated run.
- `python -m pip check` and all 486 tests in `python -m pytest tests/unit`
  passed. `python -m pytest tests/integration/test_evaluation_copies.py --pg-version=16`
  and the equivalent command for 17 passed with practice reads and a
  rolled-back delete.
- The [offline procedure](../docs/05-review/evaluation.md) regenerated
  the scorecards and timing index byte for byte. Each of the six
  individual invocations of the frozen scorer agreed with its scorecard.
  No failed attempt was replaced.

## Local submission review

18 December 2026 · [PR #48](https://github.com/pavanailabs/sql-safety-gate/pull/48)
· Follow-up to [#8](https://github.com/pavanailabs/sql-safety-gate/issues/8)
and [#15](https://github.com/pavanailabs/sql-safety-gate/issues/15) on
`codex/submission-review`, based on `b7eccec`.

I used Codex desktop with `gpt-6.3-astra` and **high** reasoning effort,
confirmed in the current thread metadata. I needed to reconcile the GitHub
review history with the freeze chronology and check that infrastructure
failures cannot masquerade as policy blocks. I used the terminal, GitHub
CLI and Codex thread metadata to audit the stage records.

- Four regression cases failed first in `b9ff105`. The [report tests](../tests/unit/test_report.py)
  cover missing package and fixture metadata. The [Action tests](../tests/unit/test_review_action.py)
  simulate timeout with both a responsive and a stuck subprocess.
- `8a978a6` moved both metadata lookups inside error handling. A source-only
  CLI run with dependencies available and package metadata absent produced
  JSON with `incomplete` and exit 2. `a1f683b` bounded each CLI invocation
  to five minutes plus one minute for cleanup. A timeout reports exit 2
  and leaves cleanup unconfirmed.
- `python -m pip check` passed and `python -m pytest tests/unit` passed
  all 505 tests. I ran `python -m pytest tests/integration/test_report_parity.py --pg-version=16`
  and repeated with 17. Both passed. The live [demo](../docs/07-ship/demo.md)
  on both versions matched all 24 saved reports and exit codes.
  The full integration matrix was outside this local retest.
- I checked relative links and anchors in changed Markdown, Git whitespace
  and the exclusions for local grading files. Package version `0.1.0.dev0`,
  the original scorecards and saved reports are unchanged. See the
  [hosted checks](https://github.com/pavanailabs/sql-safety-gate/pull/48/checks)
  for the full integration matrix. The draft targeted `b7eccec` during
  this review. The [published release](07-ship.md#publication-status)
  includes the changes merged in PR #48.
