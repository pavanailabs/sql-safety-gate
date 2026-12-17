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
majors. Pavan completed the [43 original reviews](../../evidence/04-test.md#personal-review-and-admission),
[18 Attempt 02 reviews](../../evidence/04-test.md#plan-replacements-for-issue-12)
and [14 Attempt 03 reviews](../../evidence/04-test.md#attempt-03-plan-replacements).

The [lock](../../benchmark/lock.json) freezes [30 verified pairs](../../benchmark/manifest.json).
[Both attempts](../../benchmark/confirmation.json) confirmed every plan label
on PostgreSQL 16 and 17. [Reproduce the freeze offline](#freeze-and-score-offline)
using the committed files. The [previous lock](../../benchmark/history/50026089744/lock.json)
is historical. Seven earlier plan pairs failed to repeat on PostgreSQL 16.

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
| `id`, `pair`, `task`, `revision`, `family`, `flawed` | Unique case ID, shared pair ID, task including permitted scope, statement revision, `result`, `plan` or `write`, and a Boolean. The plan assignment is provisional until both majors confirm it in both attempts. |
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
To recover the original 46 events, select revision 01 from the archived
and active reviews. The [prior manifest](../../benchmark/history/50026089744/manifest.json)
retains the entire Attempt 02 collection. Keep the original draw. A new attempt requires new
grading and review even when an author independently returns identical SQL.

Each replacement export starts its event sequence at 1. Attempt 02 has
18 events. Attempt 03 has 15 events for 14 IDs, including a change from
approval to flag for P10-b. Keep both P10 flags and Pavan's later resolutions. Match each new review's
SQL hash to the active candidate. Check its notes and any resolution against
the export and follow-up digests under `replacement_provenance` for
Attempt 02 or `attempt_03` for Attempt 03. These also identify prior runs. Reusing those durations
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
Prior timing confirmed the slowdown. Keep the case in the denominator and
require the recorded code and path for credit. Do not
change the gate or relax path matching to improve the score.

## Collect and inspect timings

The [timing workflow](../../.github/workflows/benchmark.yml) runs separate
read-only GitHub Actions jobs on `ubuntu-latest`. On the same repository's
`stage/04-test` PR, a manifest triggers admission checks before timing.
For calibration on the same repository's `stage/06-document` PR, the
jobs require both the manifest and the [lock](../../benchmark/lock.json).
They time only the verified controls and their hand-written baselines.
Other PRs use the [practice read](../../cases/batch-count/query.sql)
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

For a new measurement after the reviewed workflow and manifest reach
main, dispatch from that revision. Keep the frozen run intact.

```sh
gh workflow run benchmark.yml --ref main -f reference=true
```

A slow query must take at least 5× the reference time **and** add at
least 20 ms on each version. A control must be within 2× on each.
The [label check](../../src/sqlgate/benchmark/timing.py) rejects an
unstable or reversed assignment. Record the exclusion, replace the
pair through independent verification and collect fresh evidence.

### Two-run confirmation

Pavan approved two complete measurements before freeze. The first
Benchmark timings run on the [Attempt 03 push](https://github.com/pavanailabs/sql-safety-gate/commit/6e2528a01648fba3938390e2f118a2521349f04e)
was [50070392684](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50070392684).
Attempt 1 supplied the reference. A full rerun on fresh hosted jobs
supplied attempt 2. See the [jobs](../../benchmark/attempts.json) and
[results](../../evidence/04-test.md#confirmed-benchmark-freeze).

#### Retrieve a new run

Record the new run URL, reviewed revision and both attempt numbers before
inspecting timings. **Save and verify both attempt 1 files before requesting
the rerun.** After the rerun on PR #44, the artifact list exposed only
attempt 2. Asking for `timings-16-1` by name no longer worked.

Set `RUN` to the new numeric run ID. Run these blocks in the same shell
from the repository root. Keep the printed directory and back it up.
For each attempt, check the head, workflow, two successful jobs and
timestamps against GitHub. For a PR, compare the measured merge tree
with the reviewed source. Retain any failed jobs and partial artifacts
separately and stop on a failed check.

```sh
out=$(mktemp -d)
printf 'Timing directory: %s\n' "$out"
save_attempt() (
  set -eu
  attempt=$1
  test -d "$out"
  test "$(gh run view "$RUN" --json attempt --jq .attempt)" = "$attempt"
  mkdir "$out/$attempt"
  gh run view "$RUN" --attempt "$attempt" \
    --json attempt,headSha,workflowName,event,conclusion,jobs > "$out/$attempt/run.json"
  for major in 16 17; do
    gh run download "$RUN" --name "timings-$major-$attempt" --dir "$out/$attempt"
  done
  cd "$out/$attempt"
  shasum -a 256 times-16.json times-17.json > SHA256SUMS
  shasum -a 256 -c SHA256SUMS
  cat run.json
)
gh run watch "$RUN" --exit-status && save_attempt 1
```

Verify that each file contains all 80 complete records for its major,
with the designated run URL, attempt, workflow and commit. Check the
saved hashes again before rerunning **all jobs**, regardless of the
observed slowdowns.

```sh
(cd "$out/1" && shasum -a 256 -c SHA256SUMS) && gh run rerun "$RUN"
```

Wait for GitHub to show attempt 2 before watching it. Repeat the same
job and file checks for attempt 2. Keep the input order shown here.

```sh
gh run watch "$RUN" --exit-status && save_attempt 2
```

```sh
(
  set -eu
  (cd "$out/1" && shasum -a 256 -c SHA256SUMS)
  (cd "$out/2" && shasum -a 256 -c SHA256SUMS)
  python -m sqlgate.benchmark confirm benchmark/manifest.json \
    "$out/1/times-16.json" "$out/1/times-17.json" \
    "$out/2/times-16.json" "$out/2/times-17.json" \
    --run-url "https://github.com/pavanailabs/sql-safety-gate/actions/runs/$RUN" \
    > "$out/confirmation.json"
)
```

Check the workflow and commit against GitHub. Each attempt must separately
pass all single-run checks on both majors. Each control must stay within
2× and each slow member must reach both 5× and +20 ms in all four jobs.
The command returns separate reference and confirmation records only on
success. It never pools durations. Retain incomplete attempts as failures.
If either complete run disagrees with the assignments, record the affected
pairs, replace them through independent review and time the entire revised
manifest again. Never select a more favorable run.

## Freeze and score offline

The single-run `freeze` command verifies one set of measurements. Before
publishing a new lock, require the two-run check above. Preserve both
sets of timings and the confirmation result with the reference lock.
Neither calibration nor scoring may use the archived proposal.

From the repository root, verify the [original file hashes](../../tests/unit/test_benchmark_freeze.py)
and reproduce both decisions byte for byte. The scorer uses only attempt 1.
Attempt 2 remains separate under [confirmation/](../../benchmark/confirmation/).
These commands need no GitHub access or database.

```sh
(
  set -eu
  python -m pytest tests/unit/test_benchmark_freeze.py
  check=$(mktemp)
  trap 'rm -f "$check"' EXIT
  python -m sqlgate.benchmark confirm benchmark/manifest.json \
    benchmark/times-16.json benchmark/times-17.json \
    benchmark/confirmation/times-16.json benchmark/confirmation/times-17.json \
    --run-url https://github.com/pavanailabs/sql-safety-gate/actions/runs/50070392684 > "$check"
  cmp benchmark/confirmation.json "$check"
  python -m sqlgate.benchmark freeze benchmark/manifest.json \
    benchmark/times-16.json benchmark/times-17.json > "$check"
  cmp benchmark/lock.json "$check"
)
```

Reproduce the historical reference only with its original manifest.

```sh
(
  set -eu
  old=benchmark/history/50026089744
  check=$(mktemp)
  trap 'rm -f "$check"' EXIT
  python -m sqlgate.benchmark freeze "$old/manifest.json" \
    "$old/times-16.json" "$old/times-17.json" > "$check"
  cmp "$old/lock.json" "$check"
)
```

### Reproduce the cost limit

[Issue #13](https://github.com/pavanailabs/sql-safety-gate/issues/13)
uses a separate [control run](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50095477419)
after the freeze. From the repository root with Python 3.12 and the
[development dependencies](../../AGENTS.md#set-up-and-test), reproduce the
[calibration record](../01-understand/success.md#plan-cost-calibration)
offline. Check the freeze first using the commands above.

```sh
(
  set -eu
  dir=benchmark/calibration
  check=$(mktemp)
  trap 'rm -f "$check"' EXIT
  python -m sqlgate.benchmark calibrate benchmark/manifest.json \
    "$dir/times-16.json" "$dir/times-17.json" benchmark/lock.json > "$check"
  cmp "$dir/summary.json" "$check"
  python -m pytest tests/unit/test_calibration.py tests/unit/test_plans.py
)
```

The [timing workflow](../../.github/workflows/benchmark.yml) supplies
`--manifest benchmark/manifest.json --controls-lock benchmark/lock.json`
to the hosted `time` command on this branch. It verifies admission and
the locked plan assignments before sending only control SQL and baseline
SQL to the worker. Each version runs 40 comparisons for 30 controls.
Each result control needs both samples. The larger estimate counts.
Keep every measured root, even above the provisional limit.

To recheck on fresh hosted copies, use the same-repository
`stage/06-document` PR's new timing run or rerun both jobs from the
designated control run after saving the original files. Follow the
[download procedure](#retrieve-a-new-run) for **one complete attempt**.
Use its two files together in `calibrate` and compare the per-version
costs, winners and shared limit. A new run or attempt has different
metadata. Keep it separate. Reject a failed job, missing sample, mixed
attempt, mismatched planner environment or extra statement. Never use
the full benchmark or practice files as calibration inputs.

Run `python -m pytest tests/integration/test_estimates.py --pg-version=16`
and repeat with 17 for a real suspicious plan just below, at and above
its limit. The unit tests also check both sides of the configured limit.

### Score after calibration

See the [evaluation guide](../05-review/evaluation.md) to reproduce
the [published scores](../../evidence/05-review.md) for each major
and mode using the retained reports.

[Issue #14](https://github.com/pavanailabs/sql-safety-gate/issues/14)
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
