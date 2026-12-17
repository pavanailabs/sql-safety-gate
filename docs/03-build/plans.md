# Read a PostgreSQL estimate

After [setup](../../AGENTS.md#set-up-and-test), run the
[reserved batch case](../../cases/batch-count/query.sql) from the repository root.

```sh
sqlgate check cases/batch-count --pg-version 16
sqlgate check cases/batch-count --pg-version 17
sqlgate check cases/batch-count --pg-version 16 --json
```

The sample query counts orders in batch 9001. In the local example,
PostgreSQL estimated that 3 of 40,000 orders would pass a sequential
scan's filter. The scan cost 820.00 planner units and the aggregate
above it cost 820.02 including that scan. **Only 820.02 counts toward
the limit.** With the [calibrated limit](../01-understand/success.md#plan-cost-calibration)
of 13,649 the verdict remains `warn` and the exit code is 0. The case has no expected answer, so the
report also says **intent not verified**.

The actual read returned one row containing 3. A small result can
still require a full scan. Costs are estimates in PostgreSQL planner
units. Use the [benchmark protocol](../02-plan/benchmark.md) for timing
and calibration. Estimates can change across versions and revisions.

## What triggers a finding

The [plan checks](../../src/sqlgate/plans.py) apply the
[fixed practice thresholds](../02-plan/checks.md#plan-warnings).

| Finding | Evidence |
| --- | --- |
| Selective full scan | A filtered sequential scan of at least 10,000 table rows estimates at most 1% will pass. |
| Join expansion | The join estimates at least 10,000 rows and more than ten times the larger direct input estimate. |
| Repeated scan | A nested loop estimates at least 100 outer rows and its direct inner input sequentially scans a table of at least 10,000 rows. An intervening Materialize or Memoize does not qualify. |
| Hard block | Root total cost strictly exceeds `plan.max_total_cost` in the [reviewed policy](../../sqlgate.toml). Equality is allowed. |

Warnings survive alongside blocks. A policy block exits 1. Missing or
invalid plan evidence makes a read review incomplete and exits 2.
A later read or cleanup error keeps earlier plan findings.

## Follow the evidence

The restricted worker sends plain `EXPLAIN (FORMAT JSON)` for the
validated SELECT before running that read on the same disposable copy.
It uses a separate read-only transaction for planning. The plan excludes
the result transport wrapper, row cap and diagnostic queries. The
worker never uses EXPLAIN ANALYZE. The six verified shop counts supply
table sizes. Measured [join fan-out](reads.md) stays in the result
section and never triggers an estimated expansion warning.

The JSON report contains the PostgreSQL tree under `plan.original`,
the exact `plan.root_cost`, and flattened `plan.nodes` in traversal order.
Decimal costs serialize as strings. Node path `0` is the root, `0.0` its
first child. Join input indices follow PostgreSQL's Outer and Inner
labels. The summary shows up to three costliest descendants by inclusive
cost, or the root for a one-node tree. See `plan.costliest` for their
paths. The [boundary test](../../tests/integration/test_estimates.py)
checks the observed cost and its neighbors without changing shared policy.

[Write previews](previews.md) plan the validated update or delete before
adding the runner's returning projection to the executed statement.
