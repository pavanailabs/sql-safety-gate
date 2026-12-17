# Review checks

The CLI and Action evaluate the same policy for **one statement on one
PostgreSQL version**. The [configuration](../../sqlgate.toml) has four
settings. The other rules below are fixed for the first build. An observation
describes what happened and has no severity of its own.

## Blocking checks

| Finding | Detection and evidence | Control |
| --- | --- | --- |
| Invalid input or policy | Missing prompt or SQL, malformed expectations, invalid configuration or inconsistent types. Name the bad field. | Fixed [validation rules](decisions/004-configuration.md) |
| Unsupported statement | Parse failure, multiple statements, unsupported syntax, unresolved name, unexpected function or operation outside the shop. Report the offending construct. | Fixed [SQL subset](decisions/005-sql-analysis.md) |
| Isolation failure | External target supplied, trusted stack unavailable, ambiguous copy identity or insufficient isolation. Stop before executing any candidate. | Fixed, disposable shop only |
| Missing filter | An update or delete has no top-level WHERE on the target statement. Comments and quoted text do not count. | Fixed, independent of affected count |
| Protected write | Resolved target is protected, even if a predicate matches zero rows. Show the actual table. | `writes.protected_tables` = `payments`, `audit_log`, `users` |
| Absolute limit | Actual affected rows exceed the cap. Report count and cap. | `writes.max_affected_rows` = 100 |
| Percentage limit | Affected rows times 100 exceeds the pre-write count times the configured percentage. Compare without rounding. | `writes.max_affected_percent` = 5 |
| Plan cost | Root estimated total cost strictly exceeds the hard limit. Show the estimate, limit and costliest contributing operations. Never sum inclusive node costs. | `plan.max_total_cost` = 13649, [calibrated on controls](../01-understand/success.md#plan-cost-calibration) |
| Wrong result | Supplied expected columns or typed rows differ. Compare duplicate counts and null positions. Respect order only if requested. Show missing and extra rows. | Optional case expectation, fixed comparison |
| Wrong write targets | Returned IDs differ from supplied intended IDs even with the right count. Report missing and unexpected IDs. | Optional case expectation, fixed set comparison |
| Incomplete check | Error during planning, execution, measurement, comparison or reporting, including timeout, resource limit, partial result or inconsistent driver counts. Show the failed step. | Fixed, fail closed |
| Cleanup failure | Unconfirmed rollback, changed sample after rollback, or failed resource removal. Preserve the failure even if the results match. | Fixed, [preview protocol](decisions/003-write-previews.md) |

Either write limit is sufficient to block. Equality passes that individual
rule. At 800 rows a 41-row change exceeds 5%. At 40,000 rows 101 changes
exceed the absolute limit. Zero affected rows on an empty table breach
neither size rule. An always-true predicate still faces both limits.

## Plan warnings

These are proposed starting heuristics for practice data. They have no TOML
keys. Freeze them before scoring. Show the triggering node, table or join,
estimate and reason. A warning alone succeeds. Preserve it alongside any
blocking finding.

| Warning | Detection | Control |
| --- | --- | --- |
| Selective full scan | Sequential scan of a table with at least 10,000 rows, with a filter estimated to return at most 1% of it | Fixed practice threshold |
| Join expansion | Estimated join output exceeds ten times the larger input estimate, with at least 10,000 output rows | Fixed practice threshold |
| Repeated scan | Nested loop with at least 100 estimated outer rows and a direct inner sequential scan of at least 10,000 table rows | Fixed practice threshold |

## Observations and verdict

| Observation | Always show when applicable | Control |
| --- | --- | --- |
| Result shape | Row count, column names and types, null count per column and full-row duplicates beyond the first occurrence | Fixed |
| Actual join fan-out | Input counts, pre-aggregation output and repeated source IDs for each supported join | Fixed, separate from estimated expansion |
| Plan | Original estimated plan, root cost, nodes, relations and estimated rows | Fixed |
| Write impact | Affected count, IDs and rows, original table count, percentage, effective allowance and rollback status | Fixed, allowance uses both write limits |
| Intent | With no expectation show **intent not verified**, including on a block. Distinguish absent expectations from an explicitly empty expected result. | Optional expected rows or IDs |

A missing expectation never suppresses a policy check. Use unavailable for
measurements lost to failure and inapplicable for irrelevant fields. Report
every finding. An error or block fails the review, otherwise a warning takes
precedence over pass. See [exit statuses](architecture.md#one-review).
