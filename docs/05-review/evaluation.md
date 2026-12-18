# Reproduce the frozen evaluation

[Issue #14](https://github.com/pavanailabs/sql-safety-gate/issues/14) uses
the [PR #45 merge](https://github.com/pavanailabs/sql-safety-gate/commit/76c7b17ec4bb1c89707424dc6a5d1b038b1760ed)
for the gate, fixture, calibrated policy, manifest and scorer. The
[stage evidence](../../evidence/05-review.md) identifies the designated
hosts, outcomes, misses, false alarms and limitations.

## Check the published results offline

Use the [development environment](../../AGENTS.md#set-up-and-test) at
the root of this PR. The following commands need no Docker or network.
They compare temporary output with the checked-in files. Keep both
timing files from the original **reference** attempt in version order.

```sh
(
  set -eu
  (cd benchmark/evaluation && shasum -a 256 -c SHA256SUMS)
  python -m pytest tests/unit/test_benchmark_manifest.py tests/unit/test_benchmark_freeze.py \
    tests/unit/test_calibration.py tests/unit/test_scorecard.py
  out=$(mktemp -d)
  trap 'rm -rf "$out"' EXIT
  python -m tools.scorecard > "$out/scorecards.json"
  python -m tools.scorecard --timings > "$out/timings.csv"
  cmp "$out/scorecards.json" benchmark/evaluation/scorecards.json
  cmp "$out/timings.csv" benchmark/evaluation/timings.csv
  for major in 16 17; do
    for mode in first repeat without; do
      gzip -dc "benchmark/evaluation/$major/$mode.json.gz" > "$out/reports.json"
      python -m sqlgate.benchmark score benchmark/manifest.json \
        benchmark/times-16.json benchmark/times-17.json benchmark/lock.json \
        "$out/reports.json" "$major" "$mode" > "$out/$major-$mode.json"
      python - "$out" "$major" "$mode" <<'PY'
import json, sys
from pathlib import Path
out, major, mode = sys.argv[1:]
cards = json.loads(Path("benchmark/evaluation/scorecards.json").read_text())
actual = json.loads((Path(out) / f"{major}-{mode}.json").read_text())
if actual != cards[major][mode]["score"]:
    raise SystemExit("score mismatch")
print(major, mode, actual["catches"], actual["false_alarms"])
PY
    done
  done
)
```

Each compressed file is one JSON array of 80 complete case/sample slots.
Locate a report by `case_id` and `sample` inside the version and mode.
The adjacent `*-audit.json` records the matching stack and copy checks.
Use `score.evidence` in the [scorecards](../../benchmark/evaluation/scorecards.json)
to find the sample, code, message and operation path that earned a catch.
The `verdicts` map shows the most severe status per statement across
samples. Detection credit always comes from the frozen scorer. A block
on a different operation can still be a miss.

The [timing index](../../benchmark/evaluation/timings.csv) gives every
candidate and fixed baseline median in milliseconds, ratio, difference,
root costs and job details. Use `source` and the zero-based `array_index`
to inspect the original five durations per side, planner settings and
indexes in the [16](../../benchmark/times-16.json) or
[17](../../benchmark/times-17.json) file. Timing and evaluation use
different jobs. The evaluation never substitutes its own durations.
The [calibration jobs](../../evidence/06-document.md) are separate too.

## How execution is separated from scoring

The [read-only workflow](../../.github/workflows/evaluate.yml) checks
out the frozen revision separately from the [evaluation adapter](../../tools/evaluate.py).
It runs the adapter with the installed frozen package and the frozen
working directory. The only case files are the business task, unedited
candidate SQL and, when applicable, the independently verified expected
rows or IDs. The generation prompt may request a deliberate error, so
it stays outside the gate. All input folders have the same neutral name.
The adapter attaches the real case ID, sample and mode after the review.

Each major runs `first`, then `repeat` with expectations, then `without`
with just task and SQL. Each pass creates a new private stack for each
sample. The [evaluation adapter](../../tools/evaluate.py) uses
`unittest.mock.patch` to share that stack across cases for the same sample
and pass, while the CLI starts a separate stack per case.
The real sandbox still creates, checks and removes
a fresh copy per statement. The owner verifies stack teardown before
recording removal. Reads use the normal read-only protocol. Previews
use the [restricted rollback worker](../03-build/previews.md).

The adapter records hashed project and copy names, fingerprints of all
six tables before execution and after each write, the preview destination
and the worker's rollback acknowledgement. The [offline audit](../../tools/scorecard.py)
checks identity, uniqueness, cleanup and before/after equality. It compares
typed result rows with the independently graded observations, including
incorrect outputs. For writes it compares target, operation, table counts,
digests, affected IDs and full returned rows to the independent previews.
The same scorer runs once per major and mode. The repeat compares full
findings, verdict, exit, intent, comparison and observations. The replay
compares result, plan and write evidence, allowing expectation-dependent
findings and verdicts to change.

## Keep the first attempt intact

The workflow runs on opening the same-repository `stage/05-review` PR.
Evidence pushes do not refresh the designated reports. Use a fresh
directory when retrieving the two original artifacts while available.

```sh
(
  set -eu
  out=$(mktemp -d)
  echo "$out"
  for major in 16 17; do
    gh run download 50103426714 --name "evaluation-$major-1" --dir "$out/$major"
    diff -qr "$out/$major" "benchmark/evaluation/$major"
  done
)
```

After merge, a separate reproduction can use
`gh workflow run evaluate.yml --ref main`. Record its own run ID and
retain its artifacts apart from the original reports. A new run cannot
replace a first verdict. Preserve incomplete or failed jobs. The
[scoring rules](../02-plan/benchmark.md#score-the-first-run) retain
the full denominator even when evidence is missing. Stop on isolation
or cleanup uncertainty and investigate before any further execution.
