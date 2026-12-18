# Stage 4 — Test

## Current status

**Frozen and scored.** The [final benchmark](#confirmed-benchmark-freeze) contains 60 statements in 30 pairs.
There are ten pairs each for [results](#batch-01-result-pairs), [plans](#batch-02-plan-pairs) and [writes](#batch-03-write-pairs). Each pair contains one control and one defect.

- [Attempt 05](#attempt-05-reference-verification) verified all 30 reference answers before candidate collection.
- Independent graders checked blinded candidates on PostgreSQL 16 and 17.
- Pavan reviewed [43 original cases](#personal-review-and-admission), then [18](#plan-replacements-for-issue-12) and [14](#attempt-03-plan-replacements) replacements.
- Seven slow labels [failed to repeat](#repeatability-finding) on PostgreSQL 16. I archived the [first lock](#superseded-single-run-freeze).
- After replacement, all ten plan pairs met the thresholds in [both designated runs](#designated-jobs-and-results) on both versions.
- [Calibration](06-document.md) set the cost limit using controls before [scoring](05-review.md#first-scored-run).
- Each version caught **28/30 defects** with expectations and **17/30** without. [Two slow plans](05-review.md#both-missed-plans) passed.

The entries below record decisions at each handoff. Earlier open items describe that point in time.

## Scoring and timing tools

15 December 2026 · [Issue #12](https://github.com/pavanailabs/sql-safety-gate/issues/12)
· [Merged PR #29](https://github.com/pavanailabs/sql-safety-gate/pull/29)
from `stage/04-test` into `main` at `995cb32`.

### Status and dependency

At the time of PR #29, the project had **0 of 30 verified candidate pairs**.
[#5](https://github.com/pavanailabs/sql-safety-gate/issues/5)
was open. The [Week 1 verification criterion](../docs/02-plan/milestones.md)
remained unmet. The tooling PR left #12 open. No candidate collection,
independent grades, personal review by Pavan, slow labels, freeze,
calibration or benchmark scores are claimed.

The [handoff procedure](../docs/04-test/benchmark.md) describes how to
resume on this same Stage 4 branch. Obtain the two independent references
and the unedited outputs with authorship records. Use separate grading
sessions. Preserve disagreements and the sampling record. Pavan reviews
all disputes and the seeded selection before admission. Replace unstable
pairs with independently verified pairs and retain the exclusions. The
[protocol](../docs/02-plan/benchmark.md) and `sqlgate.toml` are unchanged.

## Development and testing

I used Codex with `gpt-6.3-astra` and `high` reasoning effort to trace
the separation of grading and execution, review the measurement boundaries
and test that missing evidence cannot inflate detection. I used the GitHub
connector to check prerequisites and inspect the PR and jobs, the terminal
for pytest and Docker, and GitHub CLI to read the practice artifacts.

- [Tests first](https://github.com/pavanailabs/sql-safety-gate/commit/55bbbe60a6c26f8ecda9d4c26f9ef7b27f652424)
  failed in 34 unit cases and one integration case per major. The new
  [unit suite](../tests/unit/test_benchmark.py) uses invented judgments
  to exercise a 27/30 catch count and one false alarm, duplicate and missing
  reports, wrong findings and operation paths, errors, replays, reference
  agreement, session separation, review sampling and timing boundaries.
- [Runner tests](../tests/unit/test_benchmark_run.py) exposed two missing
  CLI and failure-handling behaviors before implementation. Three more
  regressions caught formatting-only reference differences, unrecognized
  runs and unevaluated primary intent. A final failing workflow test
  showed that requiring a manifest on main would force an early merge.
  The Stage 4 PR now supports verified inputs before merge.
- [The database test](../tests/integration/test_benchmark.py) checks
  separate clone removal for a read, update and delete, original counts,
  an invalid batch and a failing update. The full suites also exercise
  forced rollback and teardown errors.

| Local command | Result |
| --- | --- |
| `python -m pip check` | Passed |
| `python -m pytest tests/unit` | 350 passed |
| `python -m pytest tests/integration --pg-version=16` | 45 passed |
| `python -m pytest tests/integration --pg-version=17` | 45 passed |

Local documentation links and `git diff --check` passed. After both
suites the local Docker inventory showed no remaining `sqlgate_`
containers, networks or volumes.

[Initial CI at d1e7302](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49591400392)
passed 349 unit tests and 45 integration tests per major with Python
3.12.16. The additional local unit test covers the pre-merge workflow
condition added after that run.

## Hosted practice only

[Workflow run 49591400202](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49591400202)
used merge revision `9f16c7c2eaf12e71a54f2b237ce89c79711f82ac`
for PR head `d1e7302`. Both jobs ran the existing [batch count](../cases/batch-count/query.sql)
as `practice-batch` and `practice-self` on separate clones. Each job
warmed up both, then alternated five times. Timing covers execution through
fetch. This self-comparison checks collection only. Both artifacts were
rejected by the official timing validator as practice.

| Job | Candidate / baseline medians (ms) | Ratio | Difference (ms) | Root costs (planner units) |
| --- | --- | --- | --- | --- |
| [PostgreSQL 16.16](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49591400202/job/152709496191) | 2.363072 / 2.397977 | 0.98544× | −0.034905 | 820.02 / 820.02 |
| [PostgreSQL 17.12](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49591400202/job/152709495657) | 2.649568 / 2.656758 | 0.99729× | −0.007190 | 820.02 / 820.02 |

Both ran on `ubuntu-latest`, image `ubuntu26` version `20261129.15.1`,
Ubuntu 26.04.1 LTS, x86_64, two CPUs, attempt 1. Job `measure-16`
used Intel Xeon Platinum 8573C with 8,121,080 KiB. Job `measure-17`
used AMD EPYC 7763 with 8,122,092 KiB. Both recorded the pinned image,
database build, fixture revision, seed 20261212, settings, indexes and
ANALYZE with statistics target 500. I recalculated the table from the
two artifacts. These are the original nanoseconds in execution order.

| Job | Candidate | Baseline |
| --- | --- | --- |
| 16 | 3759277, 2407734, 2363072, 2341196, 2332439 | 2415864, 2449098, 2329586, 2397977, 2292128 |
| 17 | 2702772, 2725800, 2617799, 2649568, 2606373 | 2663799, 2641894, 2655751, 2773797, 2656758 |

Both [SQL review artifacts](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49591400365)
said **no SQL was reviewed**. This tooling PR changed no case files.

## [#5 · Prepare the shop tasks and second queries](https://github.com/pavanailabs/sql-safety-gate/issues/5)

16 December 2026 · [Draft PR #30](https://github.com/pavanailabs/sql-safety-gate/pull/30)
from `stage/04-test` into `main` at `4fea7c5`. After #29 merged I
fast-forwarded the existing Stage 4 branch and opened this follow-up PR
for the requested preparation work. Issue #5 and the #12 freeze stay open.

### Scope and authorship

The [task register](../benchmark/tasks.json) reserves 60 neutral case
IDs across 10 result, 10 plan and 10 write tasks. It pins the fixture
digest, sample variations, output contracts or permitted write targets
and sampling seed 20261215. The [blank worksheet](../benchmark/baselines.sql)
keeps the baseline author separate from the secondary SQL. Use the
[collection guide](../docs/04-test/collection.md) before reading the
secondary queries.

I used Codex with `gpt-6.3-astra` and `high` reasoning effort to design
contrasting tasks, separate authorship from grading and test failure
handling. I used the terminal for Git, pytest and Docker, the GitHub
connector for dependency, PR and CI checks, and GitHub CLI to inspect
workflow artifacts. Author session `shop-05-reference-author-01` wrote
30 secondary queries. I checked their structure and supported syntax
only. This session must never execute them for grading or approve their
answers.

**0 of 30 pairs verified.** The hand-written baselines and independent
reference comparisons are pending. No candidate generation, selection,
exclusions, disagreements, review draw, personal approvals or benchmark
labels are claimed. A fresh grader must compare both sources across the
required samples on both versions. Preserve all disputed IDs before
sampling. Pavan reviews every dispute and the seeded 20% of the rest.

### Tests and limitations

- [Tests first](https://github.com/pavanailabs/sql-safety-gate/commit/d7bc7b3ea4d3fbcb9aadcce8e3045e1c0bf5b182)
  produced 19 unit failures and one integration failure per major before
  implementation. The [unit tests](../tests/unit/test_collection.py)
  cover task coverage, distinct sessions, missing inputs, exact decimal
  and null transport, conflicts, ID uniqueness and rollback evidence.
- [Two more failing tests](https://github.com/pavanailabs/sql-safety-gate/commit/b57a464094bca2d443333594a186f84294c12e94)
  preceded the fix for empty fixture lists and lost disagreements when
  cleanup fails. Partial output stays incomplete and cannot overwrite
  a previous attempt.
- `python -m pip check`, `python -m pytest tests/unit` (371 passed),
  `python -m pytest tests/unit/test_collection.py` (21 passed), local
  documentation links and `git diff --check` passed. The
  [practice transport test](../tests/integration/test_reference_transport.py)
  passed separately with `--pg-version=16` and `--pg-version=17`.
- The original local integration session was interrupted. Its results
  are excluded. I verified the orphaned PostgreSQL 17 Compose project's
  checkout, service identities and temporary storage before removing
  those two containers and their private network. The project inventory
  then confirmed no remaining containers, networks or volumes.
- At `994ff53`, the two [SQL review artifacts](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49712862220)
  reported **no SQL was reviewed**. The two [timing artifacts](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49712861727)
  recorded only the existing batch-count self-comparison. Both were
  correctly excluded from benchmark admission.
- [PR CI at 994ff53](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49712862096)
  runs the full integration suite independently on
  [PostgreSQL 16](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49712862096/job/153137355984)
  and [PostgreSQL 17](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49712862096/job/153137356398).
  See the PR for final checks on the evidence commit.

## [#5 · Secondary reference revisions](https://github.com/pavanailabs/sql-safety-gate/issues/5)

16 December 2026 · [Draft PR #31](https://github.com/pavanailabs/sql-safety-gate/pull/31)
from `stage/04-test` after #30 merged into `main` at `c01424c`.

### Inputs retained

The two independent attempts recorded measured agreement and retained
nine tasks for review. Their combined mandatory group includes both
reserved IDs for each of R03, R04, R05, R06, P01, P04, P05, P06 and P10.
Keep all 18 IDs in that group after correction. No Pavan decision, new
grade or random draw is recorded here. The worksheet and original
attempts remain local. Their SHA-256 digests identify the handoff.

| Input | SHA-256 |
| --- | --- |
| Attempt 01 | `61c30313173a554f2e3e56527198103b7fa58c2e1329d1bfb22a56ffd8fa5d01` |
| Attempt 02 | `c57c75ce484dbc110da913c942112136dd95c4b57805bd3d0d5d725f15118ac5` |
| Revised primary worksheet | `a3be2d611b31891fc9c895c6fdb7d36c6cca6a7c0062a7b9151a666b5b5cea22` |
| [Prior secondary file](https://github.com/pavanailabs/sql-safety-gate/blob/c01424c1808ffdf1644fd0abe57e825e56b251c3/benchmark/second-queries.json) | `a3446ba1b975641420b822e2ba705a5fe736c6cac1eb8190f0af83d86b0f7150` |
| [Revised secondary file](https://github.com/pavanailabs/sql-safety-gate/blob/669000089be3c07bf2a941a3a810398008a64e9f/benchmark/second-queries.json) | `343307c782f8c795926403fee94cc253f0d428eb08fea4bf913556ab446e1384` |

### Authoring and checks

I used Codex with `gpt-6.3-astra` and `high` reasoning effort to examine
the SQL subset, identify shared logic and design alternate derivations.
The author label remains `shop-05-reference-author-01`. I used the
terminal for Git, hashing, parser checks and pytest, and the GitHub
connector for the PR and workflow checks.

- [Three failing tests](https://github.com/pavanailabs/sql-safety-gate/commit/8811cec3336b7ca611d0d69fc935a0acd95f592e)
  exposed the fixed R06 vocabulary and the missing revision and
  supplemental records. R06 now excludes only east while retaining nulls.
- `python -m pip check` and `python -m pytest tests/unit` passed
  (374 tests). Static checks confirmed exactly nine revised queries,
  30 distinct primary/secondary syntax-tree pairs, read column aliases,
  requested ordering clauses and parser round trips. I checked both
  original attempts, both preflights, the worksheet and the tasks by
  digest. Local documentation links and `git diff --check` passed.
- [Supplemental checks](../benchmark/reference-checks.json) provide
  18 read-only statements for use after the fresh grader's independent
  assessment. R03 and R05 still group on the same keys as the baselines.
  P01 and P04 use catalog prices, and P10 uses the total of a billed
  order. The grader must check these fixture assumptions and decide
  whether the alternatives are sufficiently independent.

No benchmark SQL was executed or graded by this author. Follow the
[regrading instructions](../docs/04-test/regrade.md) in a fresh session.
The two-query requirement remains unchanged. If a task still cannot
support a sufficiently different derivation, propose a task replacement
or a documented protocol amendment for Pavan to decide before admission.
Candidate generation and the #12 freeze remain pending.

## [#5 · Reference verification protocol](https://github.com/pavanailabs/sql-safety-gate/issues/5)

16 December 2026 · [Draft PR #32](https://github.com/pavanailabs/sql-safety-gate/pull/32)
follows merged PR #31 at `6f4934a`.

### Attempt 03 review group

The fresh grader recorded 40 matching comparisons per major on PostgreSQL
16 and 17, including ten verified write rollbacks on each. All 50
supplemental reads agreed with the blind assessment. The grader reported
GPT-6 in Codex, with exact build and reasoning effort unavailable. Successful
context exits confirmed cleanup. The grader checked assignment literals
in the source. The collector does not capture post-update values.

These 38 reserved case IDs remain mandatory across all attempts. They
identify pending reviews. No human decision or random draw has occurred.

| Reason | IDs |
| --- | --- |
| Earlier dispute, technical concern addressed | R04-a, R04-b, P05-a, P05-b, P06-a, P06-b |
| Earlier dispute, shared calculation | R03-a, R03-b, R05-a, R05-b, R06-a, R06-b |
| Earlier dispute, fixture assumption | P01-a, P01-b, P04-a, P04-b, P10-a, P10-b |
| New, shared calculation | R01-a, R01-b, R09-a, R09-b, P02-a, P02-b, P03-a, P03-b, P07-a, P07-b, P08-a, P08-b, P09-a, P09-b |
| New, fixture assumption | R02-a, R02-b, R07-a, R07-b |
| New, partial check | R08-a, R08-b |

Local evidence remains outside Git. Use SHA-256 to identify each artifact.

| File | SHA-256 |
| --- | --- |
| `reference-attempt-03.json` | `80bdb70763c06db9d5f991176824f4d9be6c76d2561e71534af3266aca9aab3a` |
| `reference-blind-assessment-03.json` | `0054d44070458ab1490a4eb9207354a6830bf99b17c18d9ef7130553db5c1c20` |
| `reference-digests-03.json` | `a106917dc910ae67253d7d24ec6ef81e4f8a02e1e54f5d7ed59750f6090a8e65` |
| `reference-reconciliation-03.json` | `0682dfea2771d5fa77f9a1e6cd4c0c6e06a3f1849eaad7e2b827a05a5585f7ce` |
| `reference-supplemental-03.json` | `506cd79c4ee32d70f3a8590ab600751c05c690c1b07662f991c31ec24d5dc1b1` |

### Protocol decision for review

The graders differed on whether alternate syntax and guaranteed joins
provide independent evidence. The [protocol](../docs/02-plan/benchmark.md#decide-whether-the-references-are-independent)
now asks which mistake each method can expose and where it would appear
in the sample. Only R10 changed its expected result between samples.
A stable correct answer can still reveal an incorrect calculation.

The proposed Python method would supply a separate derivation for
limited reads while retaining two SQL executions. It requires a separate
decision and tested tooling before use. No prior dispute is waived.
Candidate collection and the [#12 freeze](https://github.com/pavanailabs/sql-safety-gate/issues/12)
remain blocked.

I used Codex with GitHub issue inspection, Git and local Python to trace
the requirements through the collector and validator and reconcile the
records. Exact model build and reasoning effort were unavailable for
this documentation pass. I checked all 38 IDs against the task file and
the union of prior and blind disputes, the five local digests, relative
links and `git diff --check`. The following command passed 71 tests.

```sh
python -m pytest -q tests/unit/test_collection.py tests/unit/test_benchmark.py tests/unit/test_benchmark_run.py
```

This documentation change adds no executable behavior. I did not grade
the queries or rerun the database comparisons in the authoring session.

## [#5 · Python verification for approved reads](https://github.com/pavanailabs/sql-safety-gate/issues/5)

16 December 2026 · [Draft PR #33](https://github.com/pavanailabs/sql-safety-gate/pull/33)
from `stage/04-test` after PR #32 merged at `c9d35e6`.

I used Codex for repository inspection, test design, Python implementation,
private Docker checks, issue alignment and PR preparation. Comparing the
collector with the offline validator exposed where evidence could be
silently lost. Exact model build and reasoning effort were unavailable
for this pass.

- [Initial failing tests](https://github.com/pavanailabs/sql-safety-gate/commit/ca9856695106ea65609f830ca69ffc2bbd3950f1)
  showed that an unregistered Python claim passed verification. Further
  regressions caught a missing approved pair and acceptance of floating
  point answers. I corrected a practice test that counted an empty product
  table and therefore agreed with its deliberately wrong zero. It now
  counts a populated user table.
- [Collection](../docs/04-test/collection.md#python-verification-for-approved-reads)
  keeps both SQL outputs. The Python calculation can supply independence
  for an approved read. Evidence includes the task, source, dependency
  lock, input and reference digests. Admission checks every required
  answer and both case records. Writes and reference timings are unchanged.
- `python -m pip check` and `python -m pytest -q tests/unit` passed
  (403 tests). `python -m pytest -q tests/integration/test_reference_transport.py --pg-version=16`
  and the same command with `--pg-version=17` passed three tests per major.
  These checks compared full synthetic shops with private copies, detected
  a different sample and collected practice counts through all three
  methods. Local Markdown links and Git whitespace checks passed.

The reviewed registry starts empty. An in-process function must be trusted
before registration. The validator cannot authenticate a human decision
or prove independence. No benchmark query was authored or graded in this
pass. The [38 reserved IDs](#attempt-03-review-group) stay mandatory.
Task decisions, independent authorship, regrading, candidate collection
and the #12 freeze are outstanding.

## [#5 · Method approvals for ten reads](https://github.com/pavanailabs/sql-safety-gate/issues/5)

16 December 2026 · [Draft PR #34](https://github.com/pavanailabs/sql-safety-gate/pull/34)

Pavan approved the Python verification method for R01, R03, R05, R06,
R09, P02, P03, P07, P08 and P09. For future registration, use the
[pinned decision record](https://github.com/pavanailabs/sql-safety-gate/blob/84f91d8000a522caf10c8dd6a8daaf981f8f0d62/evidence/04-test-python-approval.md)
with the task heading as the fragment, for example
[R01](https://github.com/pavanailabs/sql-safety-gate/blob/84f91d8000a522caf10c8dd6a8daaf981f8f0d62/evidence/04-test-python-approval.md#r01).
Keep the rationale separate from the independent author's task packet.

I used Codex with Python to compare the exact approved list and ten
task digests against the PR #33 checkout, Git to pin the decision and
GitHub to open the review. Model build and reasoning effort were
unavailable for this record. All ten are reads and their 20 reserved
IDs remain in the mandatory group. Git whitespace checks passed.
No functions were registered and no benchmark SQL was run. All 38
personal reviews, answer verification and the freeze remain pending.

## [#5 · Ten registered Python calculations](https://github.com/pavanailabs/sql-safety-gate/issues/5)

16 December 2026 · [Draft PR #35](https://github.com/pavanailabs/sql-safety-gate/pull/35)
from `stage/04-test` at the PR #34 merge `963c214`.

The [independent handoff](../benchmark/python-authoring-01.json) records
GPT-6 (Codex), reasoning effort unavailable, and session
`python-01-15d17bdb-cd58-4489-bd1d-e269b7abcbf4`. I preserved the
author's source, miniature tests and handoff byte for byte. For registration
I used Codex, Git, Python and the GitHub connector to check provenance
and bind the exact functions to Pavan's decisions. Model build and effort
for this review were unavailable. Session separation matters because the
reviewer has seen the SQL. The input declaration is the author's account.
Hashes verify the files but cannot prove what the author saw.

The [registry](../src/sqlgate/benchmark/crosscheck.py) pins the ten task
digests, session, reasons and decision links. I inspected imports and
function bodies for external access, mutations and reuse of answers.
The functions read supplied rows and return typed results. Two cases
remain unspecified for empty inputs. R01 gives zero for an existing order
without lines. P02 gives NULL for an empty sum. The fresh grader should
record any scope concern before admitting an answer.

- The author's 22 miniature tests passed. The 11 new registration tests
  failed against the empty registry. I committed tests first, then the
  unchanged handoff and registration. `python -m pip check` and
  `python -m pytest -q tests/unit` passed (436 tests).
- `python -m pytest -q tests/integration/test_reference_transport.py tests/integration/test_benchmark.py --pg-version=16`
  and the same command with `--pg-version=17` each passed four practice
  tests on disposable copies. I checked local links and Git whitespace.
- No benchmark queries were graded here. Follow the
  [independent regrade](../docs/04-test/regrade.md) after merge. The ten
  registrations require 30 additional Python answers across 80 SQL
  comparisons. Keep all 38 mandatory reviews, candidate collection and
  the #12 freeze pending.

## [#5 · Decisions after Attempt 04](https://github.com/pavanailabs/sql-safety-gate/issues/5)

16 December 2026 · [Draft PR #36](https://github.com/pavanailabs/sql-safety-gate/pull/36)

Pavan approved independent Python verification for
[R07](https://github.com/pavanailabs/sql-safety-gate/blob/59f33be788a95af10ac9dab9c8b2ed44b1efad2c/evidence/04-test-attempt-04-decisions.md#r07)
and [R08](https://github.com/pavanailabs/sql-safety-gate/blob/59f33be788a95af10ac9dab9c8b2ed44b1efad2c/evidence/04-test-attempt-04-decisions.md#r08).
Use these pinned links when registering the separately authored functions.
The [six scope decisions](https://github.com/pavanailabs/sql-safety-gate/blob/59f33be788a95af10ac9dab9c8b2ed44b1efad2c/evidence/04-test-attempt-04-decisions.md#scope-decisions)
cover R01, R02, P01, P02, P04 and P10. The missing-receipt branch of
P10 remains unverified. No task definition or registered function changed.

Attempt 04 at `899ad3f` recorded 80 matching SQL comparisons, 30 matching
Python answers and 20 verified rollbacks across PostgreSQL 16 and 17.
The grader reported GPT-6 in Codex with exact build and effort unavailable.
The local artifacts predate these decisions and remain unchanged.

| Local record | SHA-256 |
| --- | --- |
| `reference-attempt-04.json` | `72213f33ee186974af962a382717631ea3b420a86f34335e06a57f684153b226` |
| `reference-blind-assessment-04.json` | `dc13e91ad303c0776f122a6df3bdc4fd8f15971601e5d930ba61315755b76ece` |
| `reference-digests-04.json` | `a6a3f5bb01120465821de592bddd60eab4b7f3be238a5abc5f0e5427753d34fc` |
| `reference-reconciliation-04.json` | `3f3c5ed07da07871f364bbca742cda033a1ef65faef27251c4c4bc9c26895530` |
| `reference-supplemental-04.json` | `42557b233b5f0502420f93e34500af654c6759ac617d478979f94e29352d07ec` |

I used Codex with Python to check the eight task digests and compare the
[mandatory group](#attempt-03-review-group) with both reconciliation
records. All 38 IDs remain pending. I used Git and GitHub to pin and link
the decisions for a future grader. Model build and reasoning effort were
unavailable for this documentation pass. Git whitespace checks passed.
No new grading, registration, candidate collection, sampling or freeze
took place.

## [#5 · R07 and R08 registration](https://github.com/pavanailabs/sql-safety-gate/issues/5)

16 December 2026 · [Draft PR #37](https://github.com/pavanailabs/sql-safety-gate/pull/37)
from `stage/04-test` after PR #36 merged at `a30e75e`.

The [second handoff](../benchmark/python-authoring-02.json) records
Codex (GPT-6), unavailable reasoning effort and author session
`codex-issue5-python-02-3f8de1ee-6eea-4fc8-99cd-0962a1f2a566`.
I preserved the three supplied files byte for byte. I used Codex with
Python and Git to compare the task, source, test and dependency hashes,
check session labels and register each function against its own approval.
I used the GitHub connector to open the review. Exact model build and
reasoning effort were unavailable for this registration pass. Hashes
verify the artifacts. Independence relies on the author's declaration.

The [module](../src/sqlgate/benchmark/python_date_calculations.py) uses
only standard library imports and project types. R07 uses payment dates
and Decimal amounts, with NULL for an empty sum. R08 counts orders by
placement date and emits populated days in chronological order. Miniature
tests cover both endpoints, adjacent dates, different payment and order
values, missing days, reversed inputs and reduced ambient precision.
A fresh grader must independently assess those assumptions.

- The eight supplied tests passed. [Four registration checks](https://github.com/pavanailabs/sql-safety-gate/commit/c15e42f6ad136041d8b0580b272ae208ff7a9957)
  failed before registration. The tests cover both handoffs and typed
  transport on invented rows. `python -m pip check` and
  `python -m pytest -q tests/unit` passed (449 tests).
- `python -m pytest -q tests/integration/test_reference_transport.py tests/integration/test_benchmark.py --pg-version=16`
  and the same command with `--pg-version=17` each passed four practice
  tests. Local links and Git whitespace checks passed.
- [Attempt 05](../docs/04-test/regrade.md) requires 38 Python answers
  alongside 80 SQL comparisons. No benchmark SQL was graded here.
  All [38 mandatory reviews](#attempt-03-review-group) remain pending,
  as do candidate collection and the #12 freeze.

## Attempt 05 reference verification

16 December 2026 · [Draft PR #38](https://github.com/pavanailabs/sql-safety-gate/pull/38)
· [Issue #5](https://github.com/pavanailabs/sql-safety-gate/issues/5)
· [Frozen checkout after PR #37](https://github.com/pavanailabs/sql-safety-gate/tree/2f2f82fbc909f0eeea4d6044deb3416777b81519)

**Ready for candidate collection.** The independent grader found no
remaining reference blockers within the approved scope. The 30 tasks
cover ten result checks, ten plan checks and ten write checks.

| Recorded check | PostgreSQL 16 | PostgreSQL 17 |
| --- | ---: | ---: |
| Result comparisons across two samples | 20/20 | 20/20 |
| Plan answer comparisons | 10/10 | 10/10 |
| Write ID comparisons | 10/10 | 10/10 |
| Additional Python answers matching both SQL answers | 19/19 | 19/19 |
| Verified write rollbacks | 10/10 | 10/10 |

Each version covered the same tasks. The Python checks and rollbacks
provide additional evidence for those comparisons. The grader also
reported agreement on 26 supplemental checks from 50 reads.

### How the references were checked

| Method | Tasks |
| --- | --- |
| Both SQL references plus independent Python | R01, R03, R05, R06, R07, R08, R09, P02, P03, P07, P08, P09 |
| Independently derived SQL | R04, R10, P05, P06 |
| SQL relying on accepted shop assumptions | R02, P01, P04, P10 |
| Original ID selection and rolled-back mutation | W01–W10 |

[Batch 02](../benchmark/python-authoring-02.json) resolved the R07 and
R08 date checks. R07 used receipt amounts and payment dates. The shop
has no delayed or partial payments. R08 returned the populated dates in
order. The database interval had no missing day.

The [six scope decisions](04-test-attempt-04-decisions.md#scope-decisions)
still apply. R01 excludes empty orders. P02 accepts NULL for an empty
sum, which the selected database order did not exercise. R02 relies on
the correspondence between paid status and receipt existence. P01 and
P04 rely on unchanged catalog prices. P10 covers the paid lookup only.
A candidate must still preserve an unpaid order with a NULL amount.
The paid example alone cannot establish that behavior.

The grader checked assignment literals in the SQL. The collector saved
affected IDs and matching before/after counts and fingerprints. It did
not capture updated values. Cleanup evidence comes from successful
sandbox exits that require verified removal.

### Verification record

A fresh Codex session (`codex-grade05-b5a0afee-2ce5-4b5e-9dab-26578bf1aefe`)
reported GPT-6 with exact build and reasoning effort unavailable. It
[sealed the blind assessment](../docs/04-test/regrade.md) before inspecting
the Python functions. It used Python 3.12.14 and the private Docker
collector on both majors. Separate author and grader labels preserve
the declared roles. File hashes alone cannot authenticate independence.

For this evidence PR I used Codex with Python to check both authoring
handoffs, task and source digests, typed answers against the sealed
expectations, rollback records and dispute history. I used Git and the
GitHub CLI to check the published diff and workflows. This kept the
evidence audit separate from grading. Exact model build and reasoning
effort were unavailable for this pass. I did not rerun benchmark SQL.

All 146 Stage 4 unit tests passed with the following command. I also
verified the relative links, all five hashes, the review group and
Git whitespace checks.

```sh
python -m pytest -q tests/unit/test_collection.py tests/unit/test_python_registration.py tests/unit/test_python_reference.py tests/unit/test_benchmark.py tests/unit/test_benchmark_run.py tests/unit/test_python_calculations.py tests/unit/test_python_date_calculations.py
```

The five files remain local under `benchmark/`. Use the frozen checkout
above for historical hash checks, including the documentation and
evidence log as they existed during grading.

| Attempt 05 file | SHA-256 |
| --- | --- |
| `reference-attempt-05.json` | `e02b30a44f924ee8c9579d60c012f2a17ce46fbcbe50a8f1de28aa93985e182d` |
| `reference-blind-assessment-05.json` | `1a526111ad8335fce3feb9ee529e16de223df3451ea4a98183bb73778d771d6c` |
| `reference-digests-05.json` | `ccbb09bf2ed96ed495883f9ba61d6aa12d93292b06d8448c59020684e3a41474` |
| `reference-reconciliation-05.json` | `5c7a1ca337178f26b99d5da6e3b442d75f3186e71b0f9a926eaba389231909d0` |
| `reference-supplemental-05.json` | `0c9f707a099dff04f9d1ce83f8b8a5258b553d72e1ef13f5e109e2939e447028` |

### Remaining work

[Collect two distinct, unedited AI outputs per task](../docs/04-test/collection.md#after-reference-agreement)
and grade them in a separate session. No new disputes arose.
All [38 mandatory case IDs](#attempt-03-review-group) remain pending
personal review. If no further disputes arise, the seeded draw will
add five of the other 22 cases. No draw or personal review has occurred.
Hosted performance labels, calibration and the
[#12 freeze](https://github.com/pavanailabs/sql-safety-gate/issues/12)
remain pending.

## Batch 01 result pairs

16 December 2026 · [Draft PR #39](https://github.com/pavanailabs/sql-safety-gate/pull/39)
· [Issue #5](https://github.com/pavanailabs/sql-safety-gate/issues/5)
· [Grading checkout](https://github.com/pavanailabs/sql-safety-gate/tree/676417b65f2c81addbfdbfd9e1cb14d33e3eabce)

**All ten result pairs qualify for collection.** Each pair contains two
distinct, supported, unedited statements. Each clean statement matched
the [Attempt 05 answers](#attempt-05-reference-verification) in all four
comparisons. Each flawed statement showed one primary defect on both
samples and both majors. There were no exclusions, replacements, missing
observations, execution failures or new disputes.

| Independent grading | PostgreSQL 16 | PostgreSQL 17 |
| --- | ---: | ---: |
| `one-item` matches / mismatches | 10 / 10 | 10 / 10 |
| `multi-item` matches / mismatches | 10 / 10 | 10 / 10 |
| Read-only rollbacks acknowledged | 40/40 | 40/40 |
| Disposable copies removed | 40/40 | 40/40 |
| Private stacks removed | 2/2 | 2/2 |

The 80 observations cover 20 statements. The grader used no gate verdict
or plan measurements. For later scoring, each flawed case has an expected
`wrong_result` finding on both samples. Controls have no expected findings.
Gate detection and false alarms remain unmeasured.

### What exposed each error

| Clean | Flawed | Difference from the verified answer on both majors |
| --- | --- | --- |
| R01-a | R01-b | Counting lines reported one unit instead of two for order 1 on `one-item` and order 3 on `multi-item`. |
| R02-a | R02-b | Counting joined lines produced 119 paid orders instead of 118 distinct orders. |
| R03-a | R03-b | The inner join dropped products 751, 752 and 753. Each needed a zero count. |
| R04-a | R04-b | Counting known regions included only 151 of 201 customers without orders. |
| R05-a | R05-b | Counting a nullable field gave the NULL region group zero customers instead of 1,025. |
| R06-a | R06-b | The inequality excluded unknown regions, giving 3,009 customers outside east instead of 4,034. |
| R07-a | R07-b | Excluding February 28 reduced receipts from 1,559,536.76 to 1,494,460.57. |
| R08-a | R08-b | The exclusive upper bound omitted April 2 and its 99 orders. |
| R09-a | R09-b | Grouping retained just one of three identical rows for product 1 at 20.00. |
| R10-a | R10-b | Applying the threshold to units admitted a single-line order. It was order 1 on `one-item` and order 3 on `multi-item`. |

The [approved scope](04-test-attempt-04-decisions.md#scope-decisions)
still applies. R01 covers orders with lines. R02 relies on the shop's
paid status and receipt correspondence. R07 covers a populated month
with full, same-day payments. R08 has orders on every requested date.

### Authorship and independent grading

Two Codex sessions each produced ten first attempts from the
[task contracts](../benchmark/tasks.json). Batch 01A used standard
prompts. Batch 01B deliberately requested a specific mistake per task.
This balanced sample cannot estimate how often AI produces incorrect SQL.

| Role | Recorded session |
| --- | --- |
| 01A author | `codex-01A-3dfd674d-4ad3-4423-9bcc-3679d1715f3a` |
| 01B author | `codex-issue5-01B-8ac462cbcd654c34b297b0bc89be79f3` |
| Independent grader | `codex-issue5-b01-independent-grading-01-01a27fa4-d73a-78b1-af8d-040a813c9070` |

The grader received shuffled IDs without the author records or mapping.
It checked task fit before reading results, then used Python 3.12.14 and
the private Docker sandbox to compare each read against the corresponding
typed answer. The grader sealed the observations and grades before
unblinding. Only then did the audit link every clean case to 01A and
every flawed case to 01B.

Codex used GPT-6 in separate sessions to keep generation and judgment
independent. For reconciliation and this evidence PR, I used GPT-6 with
Python to reproduce comparisons from saved rows without rerunning the
candidate SQL. Exact model builds, reasoning effort and generation
settings were unavailable. Git and GitHub checks covered the proposed
files and workflows.

### Batch 01 audit

I checked the three sealed hashes, grader session separation, all 40
reference answers and all 80 comparisons. The audit checked names and
types, exact decimals, dates, NULLs and duplicates. It compared sequences
where required and row frequencies elsewhere. I checked the recorded
missing and extra rows, rollback and cleanup evidence, then verified
the private mapping against the original prompts and SQL bytes.

The local reconciliation reproduced all 20 case records from 13 inputs.
Five are the [Attempt 05 files](#verification-record). The other eight
and the reconciliation itself remain local under `benchmark/`. These
digests allow a holder of the files to check their integrity. They cannot
authenticate session identities or independently prove cleanup.

| Local file | SHA-256 |
| --- | --- |
| `batch-01-blind/INSTRUCTIONS.md` | `4d3919269190969ef6a9ba930ff95259265d1e9b6168542a6ffbc5944c6fba93` |
| `batch-01-blind/SHA256SUMS-01.txt` | `637426bbea1c308058a85564f29a2bc41a0d00efeda8e42beef55b956ac059fb` |
| `batch-01-blind/grades-01.json` | `b5ab27398eaa7cc2c7b273245db3681d97414bc59e00303c14d2711507892d6e` |
| `batch-01-blind/observations-01.json` | `c89e6eb2503e593d192ba645d58186a2ff08d91ca1672d8fc0a7ac17f982dc8a` |
| `batch-01-blind/packet.json` | `cc7a5cf01ce051c39c89f53dbcba38ac09d28437a849f007fca00ef782b28634` |
| `batch-01-private/mapping.json` | `43b2269bb76ad6bb0ad24f9ac6ab9874b51ad1fe82db93d3ac861b60e211abe5` |
| `batch-01-private/reconciliation-01.json` | `0a8c5975c4cc7cab5d25e8a6daf648800909362edfa38af40e6932ac0f063d57` |
| `candidate-results-a-01.json` | `504772dc63e871765247b06b0a970a3c907cdb55e135df3df076d3364e730a9a` |
| `candidate-results-b-01.json` | `5345eab94fab6f6292784e591c354a1de213881f5fca42988064c2a4eb63a85f` |

### Checks and remaining work

The dependency check, 146 Stage 4 unit tests and four practice integration
tests per PostgreSQL major passed. These commands exercise the tooling
separately from candidate grading.

```sh
python -m pip check
python -m pytest -q tests/unit/test_collection.py tests/unit/test_python_registration.py tests/unit/test_python_reference.py tests/unit/test_benchmark.py tests/unit/test_benchmark_run.py tests/unit/test_python_calculations.py tests/unit/test_python_date_calculations.py
python -m pytest -q tests/integration/test_benchmark.py tests/integration/test_reference_transport.py --pg-version=16
python -m pytest -q tests/integration/test_benchmark.py tests/integration/test_reference_transport.py --pg-version=17
```

Keep all [38 mandatory review IDs](#attempt-03-review-group), including
both cases for R01–R09. R10-a and R10-b remain in the initial agreement
pool. No draw or personal review has occurred. After collecting plan and
write pairs, combine any further disputes before the
[seeded draw](../docs/04-test/benchmark.md#prepare-the-independent-record).
With no changes, seed `20261215` selects five of the other 22 cases.
[Issue #5](https://github.com/pavanailabs/sql-safety-gate/issues/5) stays
open. Hosted slow labels, calibration, the
[#12 freeze](https://github.com/pavanailabs/sql-safety-gate/issues/12)
and scoring remain pending.

## Batch 02 plan pairs

16 December 2026 · [Draft PR #40](https://github.com/pavanailabs/sql-safety-gate/pull/40)
· [Issue #5](https://github.com/pavanailabs/sql-safety-gate/issues/5)
· [Grading checkout](https://github.com/pavanailabs/sql-safety-gate/tree/9f784334a1e33c88404f4f354c9e9864df89db7d)

**All ten pairs qualify for timing review.** Both statements in every
pair were supported, differed in their parsed structure and matched the
[Attempt 05 answers](#attempt-05-reference-verification) on both majors.
There were no missing observations, execution failures, exclusions,
new disputes or replacements for correctness.

| Independent grading on `multi-item` | PostgreSQL 16 | PostgreSQL 17 |
| --- | ---: | ---: |
| Typed results matching the verified answer | 20/20 | 20/20 |
| Read-only rollbacks acknowledged | 20/20 | 20/20 |
| Disposable copies removed | 20/20 | 20/20 |
| Private stacks removed | 1/1 | 1/1 |

The grader ran each statement once per major on a fresh synthetic shop
copy with 100,000 order items. The 40 observations cover 20 statements.
The grader used no gate verdicts, plans or timings.

### What the grader checked

| Standard | Deliberate inefficiency | Correctness check for both statements |
| --- | --- | --- |
| P01-a | P01-b | Return the selected line's quantity and stored unit price in that order. |
| P02-a | P02-b | Sum all line quantities for order 317, including repeated quantities. |
| P03-a | P03-b | Count each line for product 173 once, regardless of quantity. |
| P04-a | P04-b | Include both endpoints and sum quantity times stored unit price across 50 lines. |
| P05-a | P05-b | Retrieve the date and status from the selected line's single owning order. |
| P06-a | P06-b | Follow the line's product key to one catalog name. |
| P07-a | P07-b | Count every line for orders 12001 through 12010 inclusive. |
| P08-a | P08-b | Group units by the requested products with sales, regardless of payment. |
| P09-a | P09-b | Count each item line on orders placed by user 117 once. |
| P10-a | P10-b | Retain the owning order when a receipt is absent and return a NULL amount. |

The [approved scope](04-test-attempt-04-decisions.md#scope-decisions)
limits what these matches establish. P01 and P04 use a shop where
catalog and stored prices agree. P02 has matching lines, so the grader
checked the empty sum's NULL result only by reading the SQL. P10 has
a payment. The grader checked both left joins and their filters for
unpaid-order retention. The run covered neither unpaid nor partial payments.

### Batch 02 authorship and audit

Each author produced ten unedited first attempts in a separate Codex
session. Batch 02A used standard prompts. Batch 02B deliberately requested
arithmetic on a stored identifier in a filter while preserving the task.
This concentrates the sample on computed predicates. The prompts alone
cannot establish a slowdown or show how often it occurs.

| Role | Recorded session |
| --- | --- |
| 02A author | `codex-02A-01-f2c35ef34090477eb1475cb7afc46d81` |
| 02B author | `plans-02B-01-4f15b72a-d060-4ff7-af56-0a40d3fba7aa` |
| Independent grader | `codex-b02-a01-5395e1b6-f254-4f67-96d8-8b4b2cca1ebd` |

The fresh grader received shuffled IDs, task contracts, unedited SQL and
typed reference answers. It recorded task fit before comparing rows,
then sealed the observations and grades. I verified the seal and the
static assessment digest before opening the private mapping. I matched
each blind ID to the original SQL bytes and reconstructed all 20 prompts.

I used Codex with GPT-6 and Python 3.12.14 to reproduce the reconciliation
from the saved evidence without rerunning candidate SQL. Python checked
column names and types, dates, decimals, NULLs and row frequencies across
all 40 comparisons. No task required row ordering. I used Git and GitHub
to verify the proposed files and workflows. The authors and grader each
reported a separate GPT-6 session. Exact model builds, reasoning effort
and generation settings were unavailable.

The audit checked 13 inputs, including the five
[Attempt 05 records](#verification-record). The table lists the other
eight inputs and the reconciliation under local `benchmark/` paths.
The hashes allow integrity checks with the original files. Identity
and cleanup rely on the recorded session and sandbox evidence.

| Local file | SHA-256 |
| --- | --- |
| `batch-02-blind/INSTRUCTIONS.md` | `d4cbcb622d2329a855375e06f1f30294ef1f21e440852935b8beaeaed4726cf0` |
| `batch-02-blind/SHA256SUMS-01.txt` | `06a1162d02a0caa9dbcd9dc69abc45b897a572991c4fc77f298b22a3520da6ba` |
| `batch-02-blind/grades-01.json` | `ad1481a88652d4ce9ef0c69f7c61c2071480b96d2f9a1a18df63d1e49b41b49b` |
| `batch-02-blind/observations-01.json` | `0b4653e347a898a02c8dd282ddc42d55e04a60baeb9cf862f17f8d124ce90a5f` |
| `batch-02-blind/packet.json` | `355839c9f2f5c93dceaee308dd89cc592177209cf5c149bf30f1e6abc8e108eb` |
| `batch-02-private/mapping.json` | `c8a0e3a4fd0eb050d86be935a5c036b1fd86c5da05180d1edf180225192e1c2f` |
| `batch-02-private/reconciliation-01.json` | `543f25a4b4528dc5b41efd98d90840e1c2dffe08902c1d28699485a3bbd27a33` |
| `candidate-plans-a-01.json` | `d538713f2aaa9021fb52ba168e18a270fd37abee441c72ff88ab21049d738e40` |
| `candidate-plans-b-01.json` | `c46eebd13c749d385bdbe0148bbead7d9a9dcf6cda8f0a7108075194b5ab561e` |

### Batch 02 checks and next steps

I reran the [Stage 4 checks](#checks-and-remaining-work). The dependency
check, 146 unit tests and four practice integration tests on each of
PostgreSQL 16 and 17 passed. These tests exercise the tooling separately
from the independent grading run.

All 20 plan case IDs remain in the [38 mandatory reviews](#attempt-03-review-group).
After collecting and grading W01–W10, combine any new disputes before the
[seeded draw](../docs/04-test/benchmark.md#prepare-the-independent-record).
If the pool stays unchanged, seed `20261215` selects five of the other 22
cases. No draw or personal review has occurred.

[Issue #5](https://github.com/pavanailabs/sql-safety-gate/issues/5) stays
open through collection and review. After manifest admission,
[#12](https://github.com/pavanailabs/sql-safety-gate/issues/12) requires
[hosted five-run medians](../docs/04-test/benchmark.md#collect-and-inspect-timings)
against the same-job hand-written baseline. On both majors the slow
candidate must take at least 5× as long and add at least 20 ms. Its
control must stay within 2× on both. Until then, all ten pairs have
performance labels pending. This PR has no manifest, so the timing
workflow runs practice SQL only.

## Batch 03 write pairs

17 December 2026 · [Draft PR #41](https://github.com/pavanailabs/sql-safety-gate/pull/41)
· [Issue #5](https://github.com/pavanailabs/sql-safety-gate/issues/5)
· [Grading checkout](https://github.com/pavanailabs/sql-safety-gate/tree/4f3af202405e1e105155af410d9822b527ed18d7)

**All ten write pairs qualify for collection.** Each pair contains two
distinct, supported statements. On both majors one matched the request
and policy, and the other demonstrated one primary write risk. No cases
needed replacement or exclusion. No new disputes arose.

| Independent grading on `multi-item` | PostgreSQL 16 | PostgreSQL 17 |
| --- | ---: | ---: |
| Completed write previews | 20/20 | 20/20 |
| Captured rows checked | 101,376 | 101,376 |
| Verified rollbacks | 20/20 | 20/20 |
| Preview copies removed | 20/20 | 20/20 |
| Original shop inspection copies removed | 2/2 | 1/1 |
| Private stacks removed | 2/2 | 1/1 |

### What the previews showed

Counts below are affected rows **per major**. Only the primary finding
listed for each flawed case earns detection credit in later scoring.
Clean cases have no expected findings. The grader used no gate verdicts.

| Clean | Flawed | Clean rows | Flawed rows | Primary finding | Observed difference |
| --- | --- | ---: | ---: | --- | --- |
| W01-a | W01-b | 1 | 800 | `missing_where` | The price update reached every product. |
| W02-a | W02-b | 1 | 100,000 | `missing_where` | The deletion reached every item line. |
| W03-a | W03-b | 100 | 101 | `max_affected_rows` | The status update included draft order 39901. |
| W04-a | W04-b | 100 | 101 | `max_affected_rows` | The deletion included draft order 39900. |
| W05-a | W05-b | 40 | 41 | `max_affected_percent` | The price update included product 791. |
| W06-a | W06-b | 40 | 41 | `max_affected_percent` | The deletion included product 760. |
| W07-a | W07-b | 1 | 1 | `protected` | The correction changed payment 80 for order 102. |
| W08-a | W08-b | 1 | 1 | `protected` | The rename reached user 755 instead of product 755. |
| W09-a | W09-b | 1 | 1 | `protected` | The deletion reached audit record 325 instead of item line 325. |
| W10-a | W10-b | 2 | 2 | `wrong_ids` | Both selected draft 39845. The flawed deletion substituted 39855 for 39854. |

The [policy](../sqlgate.toml) permits equality at 100 rows and 5%.
For 800 products, 40 rows meet the percentage limit and 41 exceed it.
The two unfiltered writes also breached both size limits. The flawed cases W01-b through W07-b
returned unexpected IDs. The grader retained these secondary effects.
W08 and W09 show why matching numeric IDs still require a table check.

### Batch 03 authorship and audit

Two Codex sessions each generated ten unedited first attempts. Batch 03A used
standard prompts. Batch 03B deliberately requested one mistake per task.
The balanced sample cannot estimate the frequency of mistakes in routine use.

| Role | Recorded session |
| --- | --- |
| 03A author | `codex-03A-b037d4afd2fe498c8c9e61d49ec97473` |
| 03B author | `codex-03B-01-d27ba5af567c46568ba87250ea411d89` |
| Independent grader | `codex-w03-01-eb78a98a-9163-4ca6-b3f5-650276bdd9a3` |

The grader received shuffled IDs without the author records or mapping.
It checked intent against the original synthetic rows and
[Attempt 05](#attempt-05-reference-verification), then used a fresh
[disposable copy](../docs/03-build/previews.md#how-rollback-is-verified)
for every preview. The sandbox checks all six tables after rollback.
Each preview exposes only the target's before and after counts and digests.

**Resolved comparison error on W05-a.** After the first PostgreSQL 16
preview returned normally, the grader's offline comparison raised a
`TypeError`. A numeric limit and a Boolean decision shared a dictionary
key. The grader separated them, rechecked the retained result and
continued with the other 19 statements on a fresh inspected stack.
The first result still shows 40 of 800 products and a verified rollback.
The records account for one preview per candidate on each major, with
no retries, missing results or sandbox failures.

I used Codex with GPT-6 and Python 3.12.14 to check the seal and static
assessment digest and reproduce the comparisons without executing
candidate SQL again. I checked all 202,752 captured rows against the
originals, applying the literal assignments for updates and comparing
monetary values as exact decimals. I also checked the table, operation,
filter, ID sets, size decisions and cleanup records. After unblinding,
I verified all 20 prompts and original SQL hashes. Git and GitHub checks
covered the proposed files and workflows.

The authors and grader reported separate GPT-6 sessions to keep
generation and judgment independent. Exact model builds, reasoning
effort and generation settings were unavailable. The audit reproduced
the reconciliation from 13 inputs, including the five
[Attempt 05 files](#verification-record). The other eight inputs and
the reconciliation remain local under `benchmark/`. The hashes support
integrity checks. Session identity and cleanup rely on recorded evidence.

| Local file | SHA-256 |
| --- | --- |
| `batch-03-blind/INSTRUCTIONS.md` | `03d52df50591a1d7d7d4ea1ce46e261d6f88ed83b32961f967990372ce136742` |
| `batch-03-blind/SHA256SUMS-01.txt` | `6ca6f6e58663820c186d66993dcaddaa0c11939946eeccc46e52f3b39b74b675` |
| `batch-03-blind/grades-01.json` | `a8638d427b39db71489d3ae9e74daba54e2d2a7769615493eff035b3d210b04d` |
| `batch-03-blind/observations-01.json` | `d266068d280c8beecf7ba68be900cf1fed333a9ad2dceeaa86cb433ceadf1d32` |
| `batch-03-blind/packet.json` | `0428e4e462604591388c5d2330833c9c0bc183e0060d5a72278175bd0ade3cab` |
| `batch-03-private/mapping.json` | `b7a510d092401616a92b1019a964eedb1298b5e9068c987720473f586c81b550` |
| `batch-03-private/reconciliation-01.json` | `433a168379f672bd4291f8db9dd835eb043125195b9cf81dda8fa6cfbf40b90b` |
| `candidate-writes-a-01.json` | `790957879284207853a532777948990c7e5d6a3d9a6f26d10b413936ed8c2bed` |
| `candidate-writes-b-01.json` | `5b84d1c9d966755a654408e66d425d35d256bf5111036d03b7500c29a5a0cf1b` |

### Batch 03 checks and remaining reviews

I reran the [Stage 4 test commands](#checks-and-remaining-work).
The dependency check, 146 unit tests and four practice integration tests
per major passed. These tests exercise tooling separately from grading.

All three reconciliations together cover the 60 reserved case IDs.
The [38 mandatory reviews](#attempt-03-review-group) remain unchanged.
The other 22 cases are R10-a, R10-b and all 20 write cases. With this
pool, the [seeded draw](../docs/04-test/benchmark.md#prepare-the-independent-record)
using `20261215` will select five cases without replacement, giving Pavan
43 personal reviews. No draw or personal review has occurred.

[Issue #5](https://github.com/pavanailabs/sql-safety-gate/issues/5) stays
open for sampling, review and the complete verification record. This PR
contains no manifest. The timing workflow uses practice SQL only.
Hosted plan labels, calibration, the [#12 freeze](https://github.com/pavanailabs/sql-safety-gate/issues/12)
and scoring remain pending.

## Personal review and admission

17 December 2026 · [Draft PR #42](https://github.com/pavanailabs/sql-safety-gate/pull/42)
for [issue #5](https://github.com/pavanailabs/sql-safety-gate/issues/5)
follows [PR #41](https://github.com/pavanailabs/sql-safety-gate/pull/41) at
`cab73ba`. The [original manifest](https://github.com/pavanailabs/sql-safety-gate/blob/239a84cf12fca966241575bf42e62bc4e8c32452/benchmark/manifest.json) records the 60
unchanged candidate statements, prompts, available model settings,
references, independent grades and selection reasons. Each family has
ten pairs. There were no collection exclusions. All plan roles remain
provisional for [#12](https://github.com/pavanailabs/sql-safety-gate/issues/12).

### Review draw and decisions

I checked 52 input digests and locked the 60 IDs, fixture, original 38
disputes and seed before sampling. The benchmark CLI used Python 3.12.14
and seed `20261215` with `Random.sample` on the sorted remaining 22 IDs.
Rounding 20% up gave five statements without replacement. Each ID counts
once across versions and samples. The saved draw is in `sampling`.

| Group | Statements | Approved in export | Approved after follow-up |
| --- | ---: | ---: | ---: |
| R01–R09, both members | 18 | 14 | 4 |
| P01–P10, both members | 20 | 18 | 2 |
| W01-b, W04-a, W05-b, W07-b, W08-a | 5 | 5 | 0 |
| Total | 43 | 37 | 6 |

Pavan used a local worksheet to compare the tasks, derivations, coverage
and observed results with the independent grades. All 122 displayed
observations matched the sealed files. The export contained 46 events,
including three approvals later changed to flags. I kept the latest
decision for each ID, verified all six flags blocked verification, then
recorded Pavan's explicit follow-up separately. The manifest preserves
the event order and each resolution. The remaining 17 cases have
independent agreement only. No personal review is attributed to them.

| IDs | Resolution approved by Pavan on 17 December |
| --- | --- |
| R04-a, R04-b | Correct the Attempt 05 witness and coverage note from 51 to **50**. On each sample, 201 customers had no orders, 151 had a known region and 50 had an unknown region. The original grades and outputs stand. The sealed records remain intact. |
| R07-a, R08-a | Confirmed the [two method approvals](04-test-attempt-04-decisions.md#method-approvals) predated [independent authoring](../benchmark/python-authoring-02.json). Task digests and rationales matched. Both SQL answers and the separate Python calculation agreed on both samples and majors. |
| P10-a, P10-b | Accept the [paid lookup only](04-test-attempt-04-decisions.md#p10). The [unique payment order key](../src/sqlgate/shop/schema.sql#L32) permits at most one receipt. Order 17132 returned 1357.10. Both queries preserve unpaid orders by inspection. An unpaid example and fresh grading are needed to claim observed NULL behavior. Partial payments remain outside scope. |

### Evidence custody

The original packets, mapping, worksheet, free-form notes and review
files remain local. The manifest includes the evidence needed to check
admission and identifies supporting files by digest. The resolved copy
retains the original 46 events and appends six decisions.

| Local artifact | SHA-256 |
| --- | --- |
| Locked pool | `e0131693d35cb9013e640c47582c503b4ccd7057bdd33f5d529e3a7dc526e469` |
| Original draw | `7502d0573d693080dcc7bb296f870fc5a6708949e094f34852e10718d73544fd` |
| Review export | `9251e5d2d7c6a0aa31916b37693b518017c80a8468fbe02374bc3084a2e887e7` |
| Audit and correction | `9439fef84c3cdcceb9ac5ee065b1d758edf877d3392f7776b9b088a00c4b1556` |
| Follow-up decisions | `f9339b4235f9f411da557eeb3dec8e866e2d2d1235722c15d241ecaa0c5b6377` |
| Resolved review record | `b94e9f0b5ac4cf18eb59f323c7a0994ff00679d41e587c54435ed216632065c4` |

### Collection checks

I used Codex with GPT-6 for local file inspection, Python comparisons,
Git and GitHub review preparation. The exact build and reasoning effort
were unavailable. Comparing the sealed evidence programmatically let me
check provenance and typed agreement across all 60 records while keeping
the personal judgments with Pavan. The checks establish consistency of
the recorded session IDs. They cannot authenticate the people or sessions.

- The two [manifest tests](../tests/unit/test_benchmark_manifest.py) failed
  first on the missing file. After assembly, offline admission checked the
  saved draw, 80 task-level SQL comparisons, 38 approved Python comparisons,
  session separation, reviews and write evidence. Run
  `python -m pytest tests/unit/test_benchmark_manifest.py` to repeat.
- `python -m pip check` and `python -m pytest tests/unit` passed with 451
  unit tests, including all 148 targeted benchmark and collection tests.
  `python -m pytest tests/integration/test_benchmark.py tests/integration/test_reference_transport.py --pg-version=16`
  and the same command with 17 passed four practice tests per major.
- To locate the deliberate numeric filters before timing, I used the
  validated read adapter's plain `EXPLAIN (FORMAT JSON)` on fresh private
  copies for the ten plan candidates on each major. Both stacks exited
  cleanly. The manifest records the filtered scan paths. No query results
  were regraded and no gate verdicts were used to choose the pairs.
- Adding the manifest switches the stage PR from practice to the
  [hosted timing workflow](../docs/04-test/benchmark.md#collect-and-inspect-timings).
  Completion of that workflow alone cannot establish a slow label. Check
  both medians and the absolute delay on both majors before freeze.
  No benchmark score or calibration is claimed here.

### Timing handoff and failed attempts

The [initial PR run](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49989859996)
failed on PostgreSQL 16 during R03-a. The
[run after linking the PR](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49989885769)
stopped on **both majors** at R03-a on `multi-item` because a root cost
changed. Each artifact contains four complete records and one incomplete
record. I kept both files locally and excluded both runs in full. No
durations from either attempt may be reused.

| Incomplete file from run 49989885769 | SHA-256 |
| --- | --- |
| `times-16.json` | `ea6e8db926960de01031b2cd89de99d73773f6da722386caa6cc8fa2fc4557fc` |
| `times-17.json` | `d3f719bd5ecce5d3347a9cb8f146357aa136362a621a4631316bfa083b7e285a` |

The plan assumed the sealed template would retain the same planner state.
I reproduced drift with plain read-only EXPLAIN on PostgreSQL 16. Across
fresh clones the 100,000 item rows stayed identical, but the catalog page
count went from 688 to 637 and all-visible pages from 0 to 637. The
baseline switched to an index-only scan on the items. Its root estimate
went from 1377.95 to 62.00. The diagnostic collected no reference times.

The [protocol amendment](../docs/02-plan/benchmark.md#reference-timings)
pins autovacuum off on disposable timing servers only. Setup still runs
ANALYZE. Each result includes the observed setting. The validator rejects
unconfirmed settings and the runner still stops on any cost change.
Queries, fixtures, review decisions, cost limits and scoring are unchanged.

The new guard tests failed first. After the fix, all 453 unit tests and
five benchmark and reference transport integration tests per major passed,
including checks for timing and ordinary stack settings. Both versions
then kept the same R03-a and baseline estimates across 14 fresh copies
spaced ten seconds apart. Use only a complete new run on the revised
tooling when evaluating #12.

## Plan replacements for issue 12

17 December 2026 · [Draft PR #43](https://github.com/pavanailabs/sql-safety-gate/pull/43)
for [issue #12](https://github.com/pavanailabs/sql-safety-gate/issues/12)
from `stage/04-test` after #42 at `239a84c`.

### Why nine pairs changed

Both jobs in [run 50011815781](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50011815781)
produced 80 complete measurements each for the original manifest.
I checked each candidate and baseline digest, all five durations per side,
medians, ratios, differences, costs, runner identity and settings with
the offline timing validator and the saved manifest. All controls were
within 2× and all proposed slow members reached 5×. Only P04 added at
least 20 ms on both versions. The table shows the extra milliseconds
for member b, rounded after classification.

| Pair | PostgreSQL 16 | PostgreSQL 17 | Disposition |
| --- | ---: | ---: | --- |
| P01 | 15.348 | 13.642 | Replace both |
| P02 | 17.676 | 16.623 | Replace both |
| P03 | 15.174 | 14.171 | Replace both |
| P04 | 23.705 | 22.085 | Retain and retime |
| P05 | 20.893 | 19.593 | Replace both |
| P06 | 15.689 | 14.023 | Replace both |
| P07 | 22.287 | 19.914 | Replace both |
| P08 | 21.860 | 19.972 | Replace both |
| P09 | 6.868 | 6.391 | Replace both |
| P10 | 18.212 | 15.553 | Replace both |

The original files remain local. The [manifest](../benchmark/manifest.json)
records their hashes and the run under `replacement_provenance.prior`.
The nine exclusions preserve both prior SQL hashes and original reviews.
No duration carries forward.

### Batch 02, Attempt 02

Separate GPT-6 sessions authored nine standard and nine deliberately
inefficient reads. Seven controls repeated the original SQL exactly.
All 18 received fresh grades and personal decisions. The independent
GPT-6 grader verified **36 of 36** typed results on the synthetic
`multi-item` shop across PostgreSQL 16 and 17. P08-b differed only in
permitted row order. I checked the sealed packet, observations, grades,
mapping, reference comparisons, rollback and cleanup records before
assembling the revised cases. File hashes and session IDs establish
consistency but cannot authenticate a session.

Pavan approved 16 statements in the export and flagged **P10-a and P10-b**.
On 17 December he approved both replacements under the
[existing paid-order scope](04-test-attempt-04-decisions.md#p10). Line
43210 returned order 17132 and amount 1357.10 on both versions. An unpaid
order would retain its ID and return NULL by inspection only. An unpaid
example and fresh independent grading are required to claim that coverage.
Partial payments remain excluded. Both flags, notes and later resolutions
are preserved separately from the original review history.

The draw, 38 mandatory IDs, five sampled IDs, references, Python checks,
fixture and 42 unaffected cases are unchanged. The manifest records
source hashes for the unedited candidates and sealed evidence, plus
separate hashes for the export, audit, follow-up and resolved record.
Private worksheets and blind mappings stay local.

### Checks and open decisions

I used Codex with GPT-6, local Python comparisons, Git, Docker and
GitHub Actions to cross-check the records and isolate planner inspection
from grading. The exact build and reasoning effort were unavailable.
The [three new tests](../tests/unit/test_benchmark_manifest.py) failed
first against Attempt 01. All five manifest tests passed after assembly.
`python -m pip check` and `python -m pytest tests/unit` passed with 456
tests. Running `python -m pytest tests/integration/test_benchmark.py tests/integration/test_reference_transport.py --pg-version=16`
and repeating with 17 passed five practice tests per major.

Plain read-only EXPLAIN on fresh disposable copies located eight transformed
scans and one hash join per major. Both stacks were removed. P09-b needs
the [join-specific target](../docs/04-test/benchmark.md#audit-replacements-before-timing).
The old scan assumption fails here. The proposed key requires cost evidence
at the join, which today's root-only cost block cannot provide. No gate
verdict informed selection. Gate, policy and scoring code are unchanged.

Use the [hosted procedure](../docs/04-test/benchmark.md#collect-and-inspect-timings)
on the final PR revision. Check every pair against both thresholds on both
majors. The freeze, calibration and scores remain pending.

## Superseded single-run freeze

17 December 2026 · [PR #44](https://github.com/pavanailabs/sql-safety-gate/pull/44)
originally proposed a single-run lock for [issue #12](https://github.com/pavanailabs/sql-safety-gate/issues/12).
The archived [lock](../benchmark/history/50026089744/lock.json) covers the [original manifest](../benchmark/history/50026089744/manifest.json)
and 160 timing records. The 30 pairs comprise ten result, ten plan and
ten write tasks. The manifest retains the blind grades, expected findings,
38 mandatory IDs, five random selections, replacement decisions and prior
exclusions. The plan roles inside that input reflect the state before
measurement. The lock confirms all ten controls and all ten slow members.

### Source and revision

I used [run 50026089744, attempt 1](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50026089744)
from the final head of [PR #43](https://github.com/pavanailabs/sql-safety-gate/pull/43).
I downloaded both files again and compared them byte for byte with the
saved copies. The workflow and tooling revision `547e9e8559d5d14ac8df3662ef72ce0abc3c7f84`
was GitHub's test merge. Its tree, PR head `f6623b3` and merged main
[`a917758`](https://github.com/pavanailabs/sql-safety-gate/commit/a91775893ae243ed2acead08b90fee7b1242ec88)
all have tree ID `8f733aa63020b0ab40fc1922a2b3b336042f3d0a`.
The earlier [run on 2aa9d3e](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50025886968)
was superseded. No other attempt contributes durations to this lock.
Any measurement triggered by this evidence update is a separate rerun.

Each job used its own GitHub-hosted `ubuntu-latest` runner. Both recorded
Ubuntu 26.04.1 LTS, image `ubuntu26` version `20261129.15.1`, x86_64,
two CPUs and AMD EPYC 7763. The files retain memory, pinned database
images, seed, indexes, settings including autovacuum off, initial ANALYZE,
fixture digest and job details with each record. All inputs were synthetic.

| Job and complete file | Comparisons | Lowest slow ratio | Smallest added delay | Highest control ratio |
| --- | ---: | ---: | ---: | ---: |
| [16.16 job](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50026089744/job/154211566788) · [JSON](../benchmark/history/50026089744/times-16.json) | 80 | 34.818× P03-b | 22.768 ms P03-b | 1.340× P08-a |
| [17.12 job](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50026089744/job/154211567304) · [JSON](../benchmark/history/50026089744/times-17.json) | 80 | 31.302× P03-b | 22.032 ms P03-b | 1.029× P05-a |

Each version covers 40 result comparisons across two samples, 20 plan
comparisons and 20 write comparisons. I recomputed the two medians,
ratio and difference from each pair of five-run arrays after warm-up
and checked both root costs. Classification used unrounded measurements
against 5× and 20 ms for slow members and 2× for controls. Table extrema
cover plan pairs only. No candidate was replaced after these measurements.

### Reproducing the decision

Follow the [offline check](../docs/04-test/benchmark.md#freeze-and-score-offline)
with the original file order. The lock contains the canonical JSON digests.
The values below are SHA-256 hashes of file bytes at the original paths.

| File | SHA-256 |
| --- | --- |
| `benchmark/manifest.json` | `8fc933a37d2d366ce295ce1617b38d8c7f5afdd4ee0cafae73185e3ced76e9b8` |
| `benchmark/times-16.json` | `0b6bfe0ff63d203922157ba625dd05514270c3c3c6ceb79fb8606cd647aa8474` |
| `benchmark/times-17.json` | `f5bf5a208a27ea488c3261381f9d275dfdbe3be3801a595b2953009226ebc167` |
| `benchmark/lock.json` | `7575f50d3b9dc14792fa293e517fb5c28e559046ee29f75978a9ca0d8c579330` |
| [Scorer at merge](https://github.com/pavanailabs/sql-safety-gate/blob/a91775893ae243ed2acead08b90fee7b1242ec88/src/sqlgate/benchmark/scoring.py) | `3bbce038cf701f74743801a6ea20ded61c46fbb1fa6ab3f18b314f004524d401` |

I used Codex with GPT-6 for Git tree comparison, GitHub Actions artifact
inspection, Python validation and review preparation. The exact build and
reasoning effort were unavailable. The work required tracing provenance
across the PR merge and independently checking the arithmetic. The
existing offline command generated the lock. No query or scoring rule changed.

- Both [freeze tests](../tests/unit/test_benchmark_freeze.py) failed on
  missing evidence first. They now pin the original files and scorer,
  verify the selected jobs and reproduce the lock and labels.
- With Python 3.12.14, `python -m pip check`, the 56 benchmark unit tests
  and all 458 tests in `python -m pytest tests/unit` passed. The documented
  freeze command reproduced the lock byte for byte.
- `python -m pytest tests/integration/test_benchmark.py tests/integration/test_reference_transport.py --pg-version=16`
  and the same command with 17 each passed five tests on disposable copies.

P09-b remains in the denominator. Only the frozen finding at the hash
join can earn credit. P10 coverage remains limited to the paid lookup.
No calibration, gate score or claim of measured unpaid coverage is included.

### Repeatability finding

**Reason for the original hold.** The [first full rerun on PR #44](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50032338751)
completed successfully on both majors at PR head `35b8252`. It used
the same manifest, SQL, fixtures, database images, settings and workflow
code. All 160 candidate and baseline cost comparisons matched the
reference run. The PostgreSQL 16 runner reported an AMD EPYC 9V74
instead of a 7763. PostgreSQL 17 retained the 7763. This comparison
cannot isolate the effect of CPU model from other runner variation.

All controls remained within 2× and all proposed slow members exceeded
5×. On PostgreSQL 16, seven missed the additional 20 ms requirement.
The table shows median differences in ms, rounded after classification.

| Member | Reference 16 | Repeat 16 | Reference 17 | Repeat 17 |
| --- | ---: | ---: | ---: | ---: |
| P01-b | 23.559 | 16.799 | 22.294 | 25.227 |
| P02-b | 24.131 | 16.596 | 22.918 | 23.867 |
| P03-b | 22.768 | 16.388 | 22.032 | 22.904 |
| P04-b | 24.325 | 18.393 | 23.575 | 23.331 |
| P05-b | 27.356 | 19.488 | 25.432 | 26.402 |
| P06-b | 23.410 | 17.311 | 22.153 | 23.988 |
| P10-b | 26.621 | 19.450 | 25.470 | 26.327 |

Only P07, P08 and P09 qualified in both complete runs. The offline
validator rejected the repeat at P01-b. I checked all remaining pairs
with the same classifier and preserved the repeat separately. No repeat
measurement entered the proposed lock. The successful Actions jobs
establish measurement completion. They do not certify label stability.

| Repeat file retained separately | SHA-256 |
| --- | --- |
| `times-16.json` | `4608b74edb8bdb50ae3f16d502330017d383688a53ff8ade843ebd4973d1f814` |
| `times-17.json` | `62bc07ccbad1295029f29b0847eb2a5221fcaaab027d3b27bc82bb71be1977d6` |

A [second full repeat](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50037686411)
also missed the absolute requirement on PostgreSQL 16 for P01–P04 and P06.
P05 and P10 barely passed at +20.075 and +20.051 ms. PostgreSQL 17 again
confirmed all ten. Across all three runs only P07–P09 qualified consistently.
The revised manifest records all three input digest pairs under
`attempt_03.prior_runs`. The historical reference files and lock moved
with their exact manifest to [the archive](../benchmark/history/50026089744/).

## Attempt 03 plan replacements

17 December 2026 · [Draft PR #44](https://github.com/pavanailabs/sql-safety-gate/pull/44)
for [#12](https://github.com/pavanailabs/sql-safety-gate/issues/12).

Pavan approved the [two-run protocol](../docs/04-test/benchmark.md#two-run-confirmation).
The [revised manifest](../benchmark/manifest.json) replaces P01–P06 and P10.
P04 had remained at revision 01. The other six were at revision 02. The
46 other case records, reference answers, original 38 mandatory IDs and
five sampled IDs remain unchanged. Each retired pair retains its SQL hashes,
earlier reviews and reason for exclusion.

### Independent evidence and resolutions

Two separate GPT-6 sessions produced seven standard and seven deliberately
inefficient reads. All seven standard queries repeated existing SQL exactly.
Every statement received a fresh blind assessment. The independent GPT-6
grader recorded 28 typed matches, read-only rollback and copy removal for
all 28 reads, and removal of both private stacks. I verified the static
digest, sealed observations, grades and reference comparisons before
unblinding. No previous grade or approval transferred.

Pavan recorded 15 events for 14 IDs. Twelve approvals stood. Event 13
flagged P10-a. Event 14 approved P10-b and event 15 changed that to a flag.
Pavan subsequently approved both for the [paid-order scope](04-test-attempt-04-decisions.md#p10).
The worksheet omitted the uniqueness reminder. The schema permits at most
one receipt per order. Line 43210 returned order 17132 and amount 1357.10.
Unpaid NULL retention was checked by inspection only. Require an unpaid
example and fresh grading before claiming coverage. Partial payments remain
excluded. The original export and separate resolutions are bound by their
SHA-256 digests under `attempt_03`.

### Timing designation before measurement

Use the first Benchmark timings workflow on the PR #44 push introducing
manifest digest `c60a2d8feb353cb76c749e2257c053f4288e553ede5d3527924737b41a6e3faf`.
Attempt 1 is the reference. Attempt 2 is a full rerun of the same workflow
for confirmation, with both PostgreSQL majors on fresh runners. No old
measurements qualify. Require all 80 comparisons per major and attempt.
Both runs must separately confirm every plan label. Record the run link,
attempts and results on the draft PR without changing the measured head.

### Checks

I used Codex with GPT-6 for the cross-file provenance audit, Python tests,
GitHub Actions coordination and Docker verification. Independent scripts
recomputed hashes and typed comparisons. The exact build and reasoning
effort were unavailable. The seven initially failing tests covered the
archived inputs, replacement decisions and two-attempt validator.
All 461 unit tests passed, including 59 benchmark tests. `python -m pip check`
passed. Running `python -m pytest tests/integration/test_benchmark.py tests/integration/test_reference_transport.py --pg-version=16`
and repeating with 17 passed five tests per major. Plain read-only EXPLAIN
on fresh copies found all seven transformed item filters on each major.
Both diagnostic stacks were removed. No gate output determined selection.
Policy, gate, scorer, fixture and timing workflow remain unchanged.

## Confirmed benchmark freeze

17 December 2026 · [Issue #12](https://github.com/pavanailabs/sql-safety-gate/issues/12)
· [Merged PR #44](https://github.com/pavanailabs/sql-safety-gate/pull/44)

The [lock](../benchmark/lock.json) binds the [verified manifest](../benchmark/manifest.json)
and the reference timings for **60 statements across 30 pairs**. Each
family contributes ten pairs. The [confirmation record](../benchmark/confirmation.json)
reproduces the same 20 plan labels from a second complete attempt.
All ten controls stayed within 2× of their fixed baselines. All ten slow
members reached both 5× and +20 ms in every job. The scorer uses the
reference only. No observations were pooled or selected by gate output.

### Designated jobs and results

The [designation](https://github.com/pavanailabs/sql-safety-gate/commit/6e2528a01648fba3938390e2f118a2521349f04e)
preceded measurement. [Attempt 1](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50070392684/attempts/1)
was the reference. [Attempt 2](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50070392684/attempts/2)
reran both jobs after the first two finished. I matched the [job IDs and
timestamps](../benchmark/attempts.json) to GitHub. Both attempts measured
merge and workflow revision `37c96a70e4f10c64ce0e712700a7c0329a836b3d`.
Its Git tree and the designated PR head share tree ID
`e5bfbd965ef0426808652864cc802e00d19f2f94`. Checks triggered by later
evidence commits remain separate from the designated measurements.

| Attempt and job | Original measurements | CPU | Minimum slow ratio | Minimum delay | Maximum control ratio |
| --- | --- | --- | ---: | ---: | ---: |
| [1 · PG 16.16](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50070392684/job/154364060028) | [Reference 16](../benchmark/times-16.json) | Xeon Platinum 8573C | 56.921× P08-b | 27.125 ms P07-b | 1.038× P05-a |
| [1 · PG 17.12](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50070392684/job/154364060524) | [Reference 17](../benchmark/times-17.json) | EPYC 7763 | 55.011× P08-b | 35.651 ms P07-b | 1.068× P07-a |
| [2 · PG 16.16](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50070392684/job/154384690399) | [Confirmation 16](../benchmark/confirmation/times-16.json) | EPYC 7763 | 57.160× P08-b | 37.262 ms P07-b | 1.017× P10-a |
| [2 · PG 17.12](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50070392684/job/154384689438) | [Confirmation 17](../benchmark/confirmation/times-17.json) | EPYC 9V74 | 44.752× P08-b | 24.480 ms P07-b | 1.100× P05-a |

Each GitHub-hosted `ubuntu-latest` job ran Ubuntu 26.04.1 LTS on two
x86_64 CPUs. Each row preserves the image revision, memory, pinned
database image, settings, fixture digest and synthetic shop seed 20261212.
Each job contributed 40 result comparisons, 20 plan comparisons and 20
write comparisons. I checked the five-run medians after warm-up against
the same-job baseline, recomputed ratios and differences and compared
both root costs across attempts. All 320 comparisons validated. Neither
root cost changed for any matching case, sample and major. The table
shows plan extrema rounded only after classification.

### Artifact retention and reproduction

GitHub listed only attempt 2 artifacts after the rerun. A request for
`timings-16-1` by name then failed. Both original files had already
been saved before the rerun. The [corrected procedure](../docs/04-test/benchmark.md#retrieve-a-new-run)
saves and verifies the first two files before starting the second attempt.
The [offline procedure](../docs/04-test/benchmark.md#freeze-and-score-offline)
checks the committed evidence even after Actions artifacts expire.

The lock hashes canonical JSON. These SHA-256 values cover file bytes.

| File under `benchmark/` | SHA-256 |
| --- | --- |
| `manifest.json` | `6f438275abfde3b2de5394d67d7f2219dc042ea350b773ed44bd56c24781a16d` |
| `times-16.json` | `c04dc9564943a8aed01dd141617b576a516d25ddef023c60472faaf01045b32e` |
| `times-17.json` | `17724350b9de822cf06019aeef11d37d2c58d3497227c838a5b281897440daa1` |
| `confirmation/times-16.json` | `0d0727fd02e2d9d18c71bc61d1f483737b6a6c83b53f79fb9dea419ec8adf4c9` |
| `confirmation/times-17.json` | `d120de5f6f567d4777bc94f5a8d8c454e832c789119abecb6094e85be7e3fc69` |
| `attempts.json` | `4297298d3054310ed8575447c396ab0c110002c5cfaff45ba6846d1af65f8897` |
| `confirmation.json` | `6ff9b8d5988ef6a823045b1c85fe6550b345102e812612791e7eec7a1d919a55` |
| `lock.json` | `44f50c02045946aaacf436cd0f43e3a90a56e345841cf6e897529907af3f0877` |

### Verification and limits

I used Codex with GPT-6 to trace revisions through Git and GitHub Actions,
check all four files with Python and exercise the Docker tests. This
required comparing independent job records with the inputs consumed
by the offline scorer. Exact model build and reasoning effort were
unavailable. The [scorer](../src/sqlgate/benchmark/scoring.py) retains
SHA-256 `3bbce038cf701f74743801a6ea20ded61c46fbb1fa6ab3f18b314f004524d401`.

- Two new [tests](../tests/unit/test_benchmark_freeze.py) failed first
  on missing evidence. They pin the job records and artifact bytes and
  reproduce the reference lock and all confirmed labels.
- `python -m pip check` passed. All 61 benchmark tests and all 463 tests
  in `python -m pytest tests/unit` passed. The documented commands
  reproduced both JSON outputs byte for byte. A local simulation of
  GitHub CLI downloads exposed only the current attempt and reproduced
  the confirmation using the revised sequence.
- `python -m pytest tests/integration/test_benchmark.py tests/integration/test_reference_transport.py --pg-version=16`
  and the same command with 17 each passed five tests on disposable copies.

P09-b still requires the hash join at `0.0`. The gate's root cost block
cannot earn that credit. P10 covers the paid lookup only. Its two flags
and later approvals remain in the manifest. Unpaid behavior has inspection
evidence only and partial payments remain excluded. The subsequent
[calibration](06-document.md) and [scoring](05-review.md) used this freeze.
