# 005 · Parse a bounded PostgreSQL subset and measure joins

## Options and choice

Keyword searches cannot reliably distinguish a WHERE in a comment from
one on an update. Sending arbitrary SQL to the server gives no opportunity
to enforce scope before execution. Choose a [PostgreSQL parse tree](https://pglast.readthedocs.io/en/latest/)
and an explicit allowlist, followed by planning on the selected server.

## Supported first slice

Accept one deterministic read over shop tables, including filtering,
grouping, ordering, simple aggregates and explicit inner or left equality
joins on shop keys. Support single-table updates and deletes with simple
predicates and literal assignments to non-key columns. A missing WHERE
is a policy finding. Parse quoted names and aliases before checking the
resolved relation. Limit functions and operators to the supported built-ins.

Reject unknown nodes, unrecognized relations, recursive or modifying CTEs,
locking reads, subqueries, DDL, transaction statements and ambiguous writes.
Report unsupported syntax as a blocking error. Keep the benchmark inside
this subset. Additional SQL forms require tests on both server versions.

## Measurements and trade-offs

Use [plain EXPLAIN](https://www.postgresql.org/docs/16/sql-explain.html) in
JSON format on the original statement. Keep estimated costs separate from
observed row counts. Read the result in a read-only, repeatable snapshot.
Derive bounded diagnostic reads from the same parsed joins. Count both
inputs and the output at each join before grouping, track repeated input
IDs and report the final filtered count before aggregation. Distinguish
join expansion from duplicate result rows. A one-to-many join may be intended.

The extra reads cost time. Apply the same sandbox limits and fail an
incomplete measurement explicitly. Do not silently replace actual fan-out
with estimates. The sandbox remains necessary even after parsing.
