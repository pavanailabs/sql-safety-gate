# Stage 4 benchmark procedure

[Issue #12](https://github.com/pavanailabs/sql-safety-gate/issues/12)
depends on the [#5 collection](https://github.com/pavanailabs/sql-safety-gate/issues/5).
[Attempt 05](../../evidence/04-test.md#attempt-05-reference-verification)
verified the references for **30 of 30 tasks**.
Independent graders have checked **30 of 30 candidate pairs** across
[results](../../evidence/04-test.md#batch-01-result-pairs),
[plans](../../evidence/04-test.md#batch-02-plan-pairs) and
[writes](../../evidence/04-test.md#batch-03-write-pairs).
Both statements in each plan pair returned the correct rows on both
majors. The [proposed lock](../../benchmark/lock.json) confirms all ten
plan pairs for the selected run. A [separate repeat](../../evidence/04-test.md#repeatability-finding)
confirmed only three across both majors. Resolve the discrepancy before
using the lock for calibration or scoring.

Pavan completed the [43 original reviews](../../evidence/04-test.md#personal-review-and-admission)
and reviewed [18 replacements](../../evidence/04-test.md#plan-replacements-for-issue-12).
Only P04 met both slow thresholds in the original run. The revised
[offline manifest](../../benchmark/manifest.json) was measured in full,
including P04. See the [freeze record](../../evidence/04-test.md#formal-benchmark-freeze)
for the selected run, threshold margins and scope limitations.

## Run the tooling tests

Use the [development environment](../../AGENTS.md#set-up-and-test) from the
repository root. Scoring tests use invented judgments. The manifest
and lock tests inspect the frozen synthetic evidence offline. The database test
times practice reads, updates and deletes on fresh copies and checks
removal, unchanged counts and an execution error.

```sh
python -m pytest tests/unit/test_benchmark.py tests/unit/test_benchmark_run.py tests/unit/test_benchmark_manifest.py tests/unit/test_benchmark_freeze.py
python -m pytest tests/integration/test_benchmark.py --pg-version=16
python -m pytest tests/integration/test_benchmark.py --pg-version=17
python -m sqlgate.benchmark --help
```

## Prepare the independent record

Start with the tasks, permitted targets, samples and two references per
task. Keep their authors separate from graders. A fresh session must run
the frozen queries without seeing proposed grades and compare independent
outputs on both majors. A session that edits a query cannot grade it.
Keep every original disagreement, correction and rerun. Establish the
answers before collecting candidates. Retain raw, unedited AI output,
including attempts and reasons for exclusions. Never select by gate output.

Use a working JSON file outside `cases/` until the record is ready.
The top-level object has `dataset_revision`, `fixture_revision` (shop
digest in the gate's report), `cases`, `exclusions` and `disputed`
(the original list of disputed case IDs). Lock that list and the seed
before drawing. For example, with a preselected seed of 20261215 run

```sh
python -m sqlgate.benchmark sample working.json 20261215 > draw.json
```

Copy the complete draw object into `sampling`. It records the sorted
agreement pool, mandatory group, method, seed and random selection.
Sampling uses Python 3.12 and rounds up 20% of the initially agreeing
**statements**. Never substitute a corrected dispute for a random draw.
Pavan must review each dispute and each selected agreement.

### One record per statement

Use 10 pairs per family. The [validator](../../src/sqlgate/benchmark/verify.py)
expects these fields in each element of `cases`.

| Fields | Meaning |
| --- | --- |
| `id`, `pair`, `task`, `revision`, `family`, `flawed` | Unique case ID, shared pair ID, task including permitted scope, statement revision, `result`, `plan` or `write`, and a Boolean. The plan assignment is provisional until both timing jobs confirm it. |
| `samples`, `findings` | Full sample names. Results require both `one-item` and `multi-item`. Plans use `multi-item`. Controls have an empty findings list. Each accepted reason has `sample`, gate `code` and for plans an exact node `path`. Use optional `major` for a version-specific path. |
| `candidate` | Object with `sql`, author `session`, `model` including version, `prompt` including variants, `settings` as text, `attempts` and Boolean `deliberate` for deliberate error prompting. |
| `references` | Two objects with `sql` and author `session`. The first also has `id` and `hand_written` set to true. It is the fixed baseline and must perform the correct write for a write task. Both members of the pair share references. |
| `outputs` | For every major and sample, e.g. `16/one-item`, provide an array of two JSON **strings** in the [expected answer format](../03-build/validation.md#case-files), in reference order. Strings preserve numeric precision. Keep the same verified evidence on both members. |
| `python_check` | Required only for [registered reads](collection.md#python-verification-for-approved-reads). Copy the complete record unchanged to both cases in addition to the two SQL outputs. |
| `grader`, `verifier`, `method`, `grade_evidence` | Independent grading session ID, actual verifier, comparison method and immutable record of the candidate's correctness or error. Include evidence of correct answers for both plan candidates. Writes also need `rollback_evidence` and `policy_evidence` for original counts, permitted target, intended IDs and risk. |
| `selection`, `review` | Use `agreement`, `sample` or `dispute`. The latter two require an actual review with `reviewer` Pavan, ISO `date`, `method` and `decision` approved. Disputes also require `original_outputs`, `correction` and `rerun` evidence as text or immutable links. |

Inspect the underlying records. A program can check structure, session
IDs, parsed query differences and typed agreement. It cannot authenticate
a review, prove independent reasoning or establish the business rule.
Resolve disputes before putting the completed record in
`benchmark/manifest.json`. Keep this offline answer key out of gate inputs.

### Check the collected evidence

Run `python -m pytest tests/unit/test_benchmark_manifest.py` to check
admission, the original draw, the correspondence to the tasks and the
review history. The tests parse the collected SQL without executing it.
The private author and grading packets stay local. Use `sources_sha256`
to match their bytes to the file names in the manifest. The part after
`#` in each grade or observation source locates the statement in that file.

For a personal review, `export_history` lists the original events in
sequence. Use `decision` for the final outcome. A later `resolution`
explains each superseded flag. The other 17 statements use `agreement`
and retain their independent grader and method without a personal review.

### Audit replacements before timing

Use the [original manifest](https://github.com/pavanailabs/sql-safety-gate/blob/239a84cf12fca966241575bf42e62bc4e8c32452/benchmark/manifest.json)
to check Attempt 01. Each entry in `exclusions` preserves the retired pair's
SQL hashes, review records and the proposed slow member's median differences.
The original 46 events comprise those archived reviews and the reviews of
the unchanged cases. Keep the original draw. A new attempt requires new
grading and review even when an author independently returns identical SQL.

Attempt 02 starts its own event sequence at 1. Match each new review's
SQL hash to the active candidate. Check its notes and any resolution against
the export and follow-up digests under `replacement_provenance`. The
`prior` entry identifies the earlier timing inputs. Reusing those durations
would mix manifest revisions.

For plan pairs, `flawed` identifies the proposed slow member for timing.
Use plain read-only EXPLAIN to locate the transformed predicate separately
on each version. Record `scan_targets` for a filtered scan or `join_targets`
for a predicate involving both inputs. Neither the estimate nor the prompt
establishes a slowdown.

P09-b puts its predicate on a hash join at `0.0` on both majors. A scan
warning on either input would identify the wrong operation. The frozen
answer key requires a cost block at the join itself. The current gate
reports cost blocks at the root (`0`), so it cannot earn this credit.
Timing confirmed the slowdown. Keep the case in the denominator and
require the recorded code and path for credit. Do not
change the gate or relax path matching to improve the score.

## Collect and inspect timings

The [timing workflow](../../.github/workflows/benchmark.yml) runs separate
read-only GitHub Actions jobs on `ubuntu-latest`. On the same repository's
`stage/04-test` PR, a manifest triggers admission checks before timing.
Without it, the jobs time the existing [practice read](../../cases/batch-count/query.sql)
against itself. A practice artifact cannot be frozen. Check that the
reviewed revision matches the job before accepting any result.

Each query runs once to warm up. The worker then alternates candidate
and fixed reference five times on separate clones. It times execution
through fetch in nanoseconds, excluding setup, EXPLAIN, formatting,
rollback and removal. Reads use the read-only role. Writes use the
[forced-rollback protocol](../03-build/previews.md). Costs come from
the original statement. Artifacts retain both arrays, costs, medians,
difference, ratio and runner and database details. Inspect the two
`timings-<major>-<attempt>` artifacts. Compare the runner, workflow
revision, job and attempt with the Actions run. Preserve failed attempts
and rerun complete pairs. Never splice different attempts together.

Timing jobs need the same planner statistics and visibility information
from the first copy through the last. Sealing the shop against ordinary
connections still allowed background maintenance to change the template.
The timing runner therefore starts its disposable PostgreSQL server with
`autovacuum=off` before loading the synthetic data. The initial `ANALYZE`
with statistics target 500 still runs. Check the observed setting in
`runner.settings.autovacuum` on both majors. A missing or enabled setting
invalidates the run. Any change in either query's root cost within a
measurement still stops the job. Keep ordinary reviews at their defaults.

Rerun both jobs from the original Actions run or, after the workflow
and verified manifest reach main, dispatch from the reviewed revision.

```sh
gh workflow run benchmark.yml --ref main -f reference=true
```

A slow query must take at least 5× the reference time **and** add at
least 20 ms on each version. A control must be within 2× on each.
The [label check](../../src/sqlgate/benchmark/timing.py) rejects an
unstable or reversed assignment. Record the exclusion, replace the
pair through independent verification and collect fresh evidence.

### Proposed clarification for conflicting runs

A reproducible lock establishes what one measured run showed. Repeating
the measurements on another hosted runner can change a classification.
The current rule checks both majors within a run. It does not specify
how a conflicting second run affects an unmerged freeze.

For review under #12, I propose designating a reference run and one
independent confirmation run before measuring. Require the same control
and slow labels on both majors in both complete runs. Keep the existing
2×, 5× and 20 ms limits. If they disagree, preserve both records, replace
the affected pairs through independent collection and review, then
measure the revised manifest again. Never select the most favourable run.
This proposal does not change the single-run validator.

## Freeze and score offline

The measured manifest records the proposed assignments as they stood
before timing. Keep those bytes intact. Read the confirmed labels from
[lock.json](../../benchmark/lock.json). Its manifest digest covers the
60 statements, expected findings and verification evidence. Its timing
digest covers the concatenated arrays in order, [16](../../benchmark/times-16.json)
then [17](../../benchmark/times-17.json). Both digests use the
[canonical JSON encoding](../../src/sqlgate/benchmark/timing.py).
The `tooling` field identifies the measured Git revision.

Reproduce the lock from the repository root with Python 3.12. The
following check runs offline, writes only to a temporary file and
compares the complete output with the committed lock.

```sh
(
  set -eu
  check=$(mktemp)
  trap 'rm -f "$check"' EXIT
  python -m sqlgate.benchmark freeze benchmark/manifest.json \
    benchmark/times-16.json benchmark/times-17.json > "$check"
  cmp benchmark/lock.json "$check"
)
```

A successful comparison prints nothing. If verification fails, investigate
the inputs before using the lock. Keep any new hosted run separate. Its
durations, runner identity and digest can change even on the same source.
Never mix attempts or replace the measured files to make a rerun pass.

[Issue #13](https://github.com/pavanailabs/sql-safety-gate/issues/13)
calibrates the policy using only the frozen controls. After calibration,
[issue #14](https://github.com/pavanailabs/sql-safety-gate/issues/14)
uses the [frozen scorer](https://github.com/pavanailabs/sql-safety-gate/blob/a91775893ae243ed2acead08b90fee7b1242ec88/src/sqlgate/benchmark/scoring.py)
with separate gate reports. For example, run the following with the
first PostgreSQL 16 reports saved in `reports.json`.

```sh
python -m sqlgate.benchmark score benchmark/manifest.json \
  benchmark/times-16.json benchmark/times-17.json benchmark/lock.json reports.json 16 first
```

Give the gate only a normal case with expected rows or IDs for the chosen
fixture. Save gate JSON objects in an array, adding `sample` and `mode`
to each **after** execution. Keep the first attempt immutable. Repeat
on fresh stacks as `repeat`, then omit expectations for `without`.
Run the scorer separately for 16 and 17 and all three modes.
[Scoring](../../src/sqlgate/benchmark/scoring.py) counts a statement once
across fixtures. Missing or incomplete checks count as misses on flawed
cases and alarms on controls. Duplicate reports are rejected. Independently
audit the revision, rollback and isolation evidence before publishing.
No score is a substitute for that audit.
