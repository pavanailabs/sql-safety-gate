# Review a synthetic SQL case

Run the [setup commands](../../AGENTS.md#set-up-and-test) in a reviewed
checkout. Keep Docker running. The CLI reads `sqlgate.toml` from the
current directory. Give it a separate [case directory](../03-build/validation.md)
containing only invented shop data. It accepts no database address.

## Reproduce the extra $40

From the repository root, run these commands in a POSIX shell.

```sh
work=$(mktemp -d)
mkdir "$work/paid-day"
printf '%s\n' 'Sum paid revenue for January 1.' > "$work/paid-day/prompt.txt"
cat > "$work/paid-day/query.sql" <<'SQL'
SELECT sum(o.total) AS revenue
FROM orders o JOIN order_items i ON i.order_id = o.id
WHERE o.ordered_on = DATE '2025-01-01' AND o.status = 'paid'
SQL
sqlgate check "$work/paid-day" --pg-version 16
sqlgate check "$work/paid-day" --pg-version 17
```

The [multi-item shop](../03-build/shop.md) produces one row worth $140
and zero duplicate output rows. Look at **Before aggregation**. Two
distinct orders produced three rows and order 1 repeated. With no
expected answer the result check exits 0 and says **intent not verified**.
A successful read alone cannot establish that the total is correct.

Now add the expected $100. Save full reports outside the case directory.

```sh
cat > "$work/paid-day/expected.json" <<'JSON'
{"columns":[{"name":"revenue","type":"numeric"}],"rows":[[100]]}
JSON
for pg in 16 17; do
  review_exit=0
  sqlgate check "$work/paid-day" --pg-version "$pg" --json > "$work/$pg.json" || review_exit=$?
  printf 'PostgreSQL %s exit %s\n' "$pg" "$review_exit"
done
```

Each invocation should exit 1 and report $100 missing and $140 extra.
For an incomplete case, omit the required query file in a new directory.
The following command should exit 2 without starting Docker.

```sh
mkdir "$work/incomplete"
cp "$work/paid-day/prompt.txt" "$work/incomplete/"
sqlgate check "$work/incomplete" --pg-version 16 --json
```

## Read the report

| Exit | Verdict | Interpretation |
| --- | --- | --- |
| 0 | pass or warn | All current checks completed with no block. A warning still needs review. |
| 1 | block | An expectation mismatch or other policy block failed the check. |
| 2 | incomplete | Invalid input, unsupported review, execution, cleanup or publication failure. |

The [engine](../../src/sqlgate/report.py) keeps earlier findings when a
later error takes precedence. A missing expectation remains **intent not
verified** even on failure. An explicit empty result is an expectation.
The CLI writes terminal failures to stderr. With `--json`, the version 1
case report goes to stdout even for a failed check. Argument parsing
errors exit 2 before there is a case report.

JSON includes the case name, PostgreSQL major, package version, seed,
fixture and policy digests, limits, findings, verdict and exit code.
Use the column types to read values. Numeric decimals are exact strings
in the report and dates are ISO strings. Inputs in `expected.json` still
use JSON numbers for numeric columns. Full rows, [join observations](../03-build/reads.md)
and differences are retained. Terminal and Markdown summaries show up to
five entries per list, five joins and 512 characters per line. The job
summary includes the first 20 cases. Display limits never affect comparisons.

Read reviews include [estimated plans](../03-build/plans.md), warnings,
the root cost check and measured results.
[Write previews](../03-build/previews.md) show affected rows, both size
limits, the effective allowance and rollback status. Missing filters,
protected targets, exceeded limits and unexpected or missing IDs block
the review. Unconfirmed rollback or cleanup makes it incomplete.

## Pull request workflow

The [SQL review workflow](../../.github/workflows/sql-review.yml) runs two
independent read-only jobs for every pull request. Each compares the base
commit to the proposed merge. Put a case in `cases/<name>/` with
`prompt.txt`, `query.sql` and optional `expected.json`. A change to any
file selects the whole case. Removing required files, including deleting
a selected directory, yields an incomplete review. A PR with no case
changes reports **no SQL was reviewed** and publishes a status file.

The workflow checks out the base into `trusted` and the proposed merge
into `proposed`. It installs and runs only the base package from
`trusted`. The [job adapter](../../src/sqlgate/action.py) reads regular,
size-checked blobs at the merge revision into temporary directories.
It rejects links, nested entries and unexpected files. Neither proposed
Python code nor the proposed policy is used to decide a case. The
workflow requests only read access to contents, persists no checkout
credentials and requires no supplied secrets. Review workflow changes
themselves before trusting a check. The separate [CI workflow](../../.github/workflows/ci.yml)
tests proposed code.

The Action allows five minutes per CLI case. On timeout it sends SIGTERM
to allow sandbox cleanup, then kills the process if it is still running
after one minute. The case is incomplete (exit 2) and cleanup is unconfirmed.

Open the job summaries and download `sqlgate-16` and `sqlgate-17` from
the run. Each contains numbered JSON files with the case IDs. Both jobs
attempt upload even after failure. Either failed job fails the workflow.
For local parity, install the same base revision, use its policy and run
the CLI on the same case content with the same folder name and major.
The [parity test](../../tests/integration/test_report_parity.py) compares
the complete JSON objects for both examples.

[PR #47](https://github.com/pavanailabs/sql-safety-gate/pull/47)
demonstrates the [planned base-revision review](../02-plan/decisions/006-review-interface.md)
on real changes to four synthetic cases. Compare the
[successful, blocked and corrected jobs](../../evidence/07-ship.md#live-pull-request-review)
or [replay the demo](../07-ship/demo.md). A no-case run cannot
demonstrate a live block.
