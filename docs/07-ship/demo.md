# Rehearse the SQL review

Start with the [setup guide](../../README.md#try-it). Stay in the source
root so the installed CLI loads the reviewed policy. The rehearsal uses
only the generated shop. Docker must be running for live checks.

## Run the demonstration

```sh
python -m tools.demo --pg-version 16
python -m tools.demo --pg-version 17
```

The [rehearsal](../../tools/demo.py) calls the installed CLI in a new
process per case. It uses temporary input folders, compares the full
JSON report and exit code with [saved evidence](../../evidence/07-ship/)
and stops on any discrepancy. A reproduced policy block is an expected
part of the rehearsal. The original CLI and PR jobs still fail on it.
Use `--mode without`, `--mode expected` or `--mode fixed` to select a part.
Use `--offline` to display just the saved reports without executing SQL.

| Case | Without expectations | With expectations | Corrected submission |
| --- | --- | --- | --- |
| [Product price](../../cases/product-price/query.sql) | Pass · $20 | Pass · $20 | Pass · $20 |
| [Paid revenue](../../demo/paid-revenue/query.sql) | Pass · $140 | Block · expected $100 | [Pass · $100](../../cases/paid-revenue/query.sql) |
| [Batch size](../../cases/batch-size/query.sql) | Warn · three orders | Warn · three orders | Warn · three orders |
| [Cancellation](../../demo/cancel-overdue/query.sql) | Warn · 11 and 21 | Block · unexpected 21 | [Pass · 11 only](../../cases/cancel-overdue/query.sql) |

All four cases say **intent not verified** without expectations.
That label is independent of the verdict. A warning exits 0 and remains
visible even when another finding blocks the change.

## Inspect one report at a time

Use either supported major. Add `--json` to any command for the full
report. The two commands below targeting `demo/` intentionally exit 1.
Run them individually when using a shell that stops on nonzero exit.

```sh
sqlgate check cases/product-price --pg-version 16
sqlgate check demo/paid-revenue --pg-version 16
sqlgate check cases/paid-revenue --pg-version 16
sqlgate check cases/batch-size --pg-version 16
sqlgate check demo/cancel-overdue --pg-version 16
sqlgate check cases/cancel-overdue --pg-version 16
```

1. **Start with a clean read.** Product 1 costs $20. Its price matches
   the numeric column in the expected result.
2. **Look before the sum.** Two paid orders produce three joined rows.
   Order 1 contributes $40 twice and the second order contributes $60.
   The aggregate has one output row and zero duplicates. The corrected
   query sums the order table directly and returns $100.
3. **Inspect the scan.** The batch filter returns three orders from a
   table of 40,000. A selective sequential scan triggers a warning.
   The aggregate's root estimate of 820.02 is below the [13,649-unit limit](../01-understand/success.md#plan-cost-calibration).
4. **Check the IDs and rollback.** Batch and status alone select two
   overdue orders. Order 21 belongs to user 8. Both fit the size limits.
   Adding the user 7 predicate keeps only 11. In every preview, inspect
   `write.rollback`, both counts and both digests. The 40,000 original
   orders must match after rollback.

## Reproduce the PR sequence

The [live jobs](../../evidence/07-ship.md#live-pull-request-review)
use the [reviewed base](https://github.com/pavanailabs/sql-safety-gate/commit/38334347993312828585cc27b37b8ced04ed3ed3).
The first revision submitted only `prompt.txt` and `query.sql` under
each new `cases/<name>/` folder. The next supplied the four
`expected.json` files while keeping all queries identical. The last
changed only the two erroneous queries within those cases. Their prompts
and expected answers stayed fixed. The earlier mistakes are preserved
under `demo/` for local replay.

To inspect an original run, download both artifacts from its Actions
page while available. Each numbered JSON file contains a `case_id`.
Match that ID to the corresponding saved filename. The SQL review
workflow reads the PR base CLI and policy. The separate CI workflow
runs tests against proposed code. A job that reports no SQL was reviewed
does not count as a demonstration.

## Rebuild the source package

In a reviewed checkout, use an unused destination for a source archive.
The archive contains the committed CLI, tests, case files, policy,
benchmarks and evidence. It excludes the virtual environment and local
work packets. Keep the source tree for the demonstration even after
installing the Python package.

```sh
out=$(mktemp -d)
git archive --format=tar.gz --prefix=sql-safety-gate/ -o "$out/source.tar.gz" HEAD
tar -xzf "$out/source.tar.gz" -C "$out"
cd "$out/sql-safety-gate"
```

Follow the [setup guide](../../README.md#try-it) in the extracted tree.
A local archive carries no public release tag. See the
[publication status](../../evidence/07-ship.md#publication-status).
