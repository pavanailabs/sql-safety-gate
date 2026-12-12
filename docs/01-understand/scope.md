# A one-month build

These recommendations depend on the answers to the
[open questions](problem.md#open-questions-for-the-project-owner).

## First database and workflow

Start with **PostgreSQL only**, on one pinned version. It can run the example
queries and expose [structured plans](https://www.postgresql.org/docs/current/sql-explain.html)
in the same engine. One dialect keeps parsing, result comparisons and plan
tests small enough to verify in a month. Revisit MySQL next if users need it.
SQLite and warehouse dialects would need separate validation.

The proposed command-line tool would check **one statement** against a local,
disposable PostgreSQL instance populated entirely with data we create. Supply expected
rows or intended keys when available. The report should show each check, its
evidence and the next action. It must never forward SQL to a shared database.

| In scope | Proposed behavior |
| --- | --- |
| Result checks | Run supported, deterministic reads on small samples. Show missing, extra or changed rows, including duplicate counts. Block mismatches. |
| Plan checks | Inspect the estimated plan for a read on a larger sample using plain EXPLAIN. Warn about a large full scan for a selective lookup or an unexpectedly large join. Show the table, plan operation and estimate. |
| Write previews | Handle single-table updates and deletes with simple filters on known columns. Block missing filters. For supported filters, construct a separate read of matching keys and block any difference from the intended set. Never send the proposed write to PostgreSQL. |
| Incomplete evidence | Mark the affected check unknown if expectations are missing, syntax is unsupported or a check fails. Explain what the reviewer needs to supply or inspect. Never turn an unknown into a pass. |

Show all findings. The overall verdict takes the highest priority finding in
the order **block, unknown, warning, pass**. A pass means every applicable
check passed on the supplied examples. A write preview covers only the target
keys, leaving the new values and downstream effects for human review.

## Boundaries and risks

| Risk | How to contain it |
| --- | --- |
| A purported read has side effects. | Allow only explicitly supported operations and functions after parsing the whole statement. Reject batches, locking reads and [writes inside WITH](https://www.postgresql.org/docs/current/queries-with.html#QUERIES-WITH-MODIFYING). Use an isolated instance, a restricted role and a [read-only transaction](https://www.postgresql.org/docs/current/sql-set-transaction.html). |
| A query ties up the database or floods the reviewer with rows. | Set [statement and lock timeouts](https://www.postgresql.org/docs/current/runtime-config-client.html) and cap returned rows. Treat a timeout or truncated comparison as unknown. |
| A plausible answer passes on a convenient sample. | Require explicit examples, vary the records and display what was actually compared. Never infer the business rule from the generated SQL. |
| A plan estimate misleads reviewers. | Keep plan findings advisory. Compare them with [independent timings](success.md#establishing-slow-cases) on synthetic data. Never use EXPLAIN ANALYZE for previews because it [runs the statement](https://www.postgresql.org/docs/current/sql-explain.html). |
| A preview misrepresents a complex write. | Exclude joins, subqueries and function calls in write filters. If the target set cannot be reproduced faithfully, stop for review. |

**Out of scope** are real company data, secrets, production connections,
executing writes, schema migrations, triggers and cascades, stored procedures,
automatic fixes, a hosted service and a mandatory CI integration. The demo
cannot certify arbitrary SQL or forecast production latency.

## Four weekly milestones

1. **Agree on the examples.** Resolve the first workflow and engine, define the supported statements and prepare synthetic samples and expected answers. Start collecting benchmark pairs separately from practice tasks.
2. **Check results safely.** Show how the extra line item inflates the total by $40, then check the correct query. Verify that unsupported statements and failed checks stop safely.
3. **Add plan warnings and write previews.** Demonstrate a costly lookup and the extra invitation in workspace B. Review and freeze the benchmark independently of rule tuning.
4. **Evaluate and explain.** Run the [benchmark](success.md), repeat it on a fresh instance and publish misses, false alarms and limitations with a reproducible local demo.

If safe write previews slip, stop all writes for manual review and report
the preview target as unmet. A blanket refusal earns no detection credit.
