# What existing SQL checks can tell a reviewer

The strongest overlap is with database-backed review tools and tests that
compare actual results with expected rows. The following comparison uses the
tools' published documentation. It isn't a hands-on ranking.

| Tool or method | Evidence it provides | What the reviewer still needs for this use case |
| --- | --- | --- |
| [SQLFluff structure rules](https://docs.sqlfluff.com/en/stable/reference/rules/structure.html) | Spots suspicious SQL structure, including constant conditions and some unused joins. | A join can use both tables and still multiply order totals. An example with multiple items exposes the error. |
| [PostgreSQL EXPLAIN](https://www.postgresql.org/docs/current/using-explain.html) | Shows the planner's choices, estimated row counts and costs. Costs use planner units, not milliseconds. | A reason to care about this plan for this task. Scanning a small table can be appropriate. |
| [sqlc vet](https://docs.sqlc.dev/en/v1.31.1/howto/vet.html) | Runs configurable rules on queries in a sqlc project. With a database connection, rules can inspect PostgreSQL or MySQL plans. | A test that the selected rows answer the original question, alongside the plan check. |
| [dbt unit tests](https://docs.getdbt.com/docs/build/unit-tests) | Checks a SQL model in a dbt project against expected output using small, static inputs. | A way to check a one-off statement before adopting it as a model, including the scope of a proposed write. |
| [Atlas migration linting](https://atlasgo.io/versioned/lint) | Replays migrations on a development database and identifies risks such as destructive schema changes and table locks. | A separate check for a reporting query or a cancellation that targets the wrong customer without changing the schema. |
| [Bytebase SQL Review](https://docs.bytebase.com/sql-review/review-rules) | Can require a filter and use plan estimates to enforce affected-row limits on updates and deletes. | The identity of the intended records. A change affecting one row can still affect the wrong one. |

## The gap worth testing

An engineer reviewing AI-written SQL in a pull request may have only the
prompt and the statement. Can the reviewer spot a mistaken join or a
cancellation affecting the wrong customer from the report alone?

For the [two examples](problem.md), the GitHub Action and local CLI should
show the same evidence. The join expands two orders into three rows. The
update affects two customers' orders in a transaction on a disposable
shop copy, then rolls back. Both reports say **intent not verified** when
the author supplies no expected answer. Adding the expected total or IDs
turns the discrepancy into a blocking finding.

The gap to test is whether combining those observations with the query plan
and [explicit blocking rules](scope.md#review-policy) helps engineers decide
on a change without first turning the statement into a model or migration.

## A lesson for the benchmark

[Zhong, Yu and Klein's work on text-to-SQL evaluation](https://aclanthology.org/2020.emnlp-main.29/)
compares query results across multiple databases. Two different queries can
agree on one dataset by accident. We'll borrow that idea for the
[proposed benchmark](success.md) by creating our own contrasting samples,
such as one-item and multi-item orders. No external dataset is needed.
