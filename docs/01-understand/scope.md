# A one-month build

An engineer reviews AI-written SQL in a pull request. A **GitHub Action**
reports what the statement did on synthetic data and whether it blocks the
change. The author can run the same checks **locally with a CLI** before
pushing. Both use the same sample data, configuration and decision rules.

## Database and inputs

Test **PostgreSQL 16 and 17** in separate Docker jobs in CI. Keep the
PostgreSQL-specific parsing, execution and plan interpretation separate from
the shared reporting and policy rules so another engine can be added later.
No other engine is in scope this month.

Start with one prompt and one SQL statement per review. Support deterministic
reads and single-table updates and deletes on the sample schema. Expected
result rows and intended record IDs are optional.

## What the reviewer sees

Run the statement on the sample database even when the author supplies only
the prompt and SQL. Report the PostgreSQL version, relevant limits, findings
and verdict. Include the following evidence where applicable.

| Evidence | Report |
| --- | --- |
| Result shape | Row count, result column names and types, null count per column and duplicate row count beyond the first occurrence. |
| Join fan-out | Show how many rows enter and leave each supported join and which input keys repeat. Distinguish rows multiplied before aggregation from duplicate final rows. |
| Query plan | Show the estimated plan, operations, tables, estimated rows and total cost. Explain suspicious scans or joins. |
| Write impact | Report the affected count and identify the sample rows updated or deleted, including their IDs. Show rollback status. |
| Expectations | When supplied, compare actual rows or IDs with the expected ones. Show missing, extra or changed rows. Preserve duplicate counts. |

Without expected results or IDs, label the report **intent not verified**.
This label is independent of the verdict. Missing expectations alone do
not fail the check. A prompt describes the task but cannot establish the
correct answer. Mark inapplicable fields explicitly. If execution fails,
show the error and which measurements are unavailable.

## Review policy

| Finding | Decision |
| --- | --- |
| Error during setup, parsing, planning, execution, comparison or cleanup, including a timeout | Block |
| Actual results or affected IDs differ from supplied expectations | Block |
| An update or delete lacks a WHERE clause | Block, even if no rows match |
| A write affects more rows than the configured limit | Block |
| A write targets a protected table | Block, even with a filter |
| Estimated total plan cost exceeds a configured hard limit | Block |
| Suspicious plan with no hard limit or a cost at or below that limit | Warn and allow the check to succeed unless another rule blocks |
| No blocking finding or warning | Pass |

Show all findings. Any block fails the check. A value exactly at either
limit is allowed by that rule. Use the top-level estimated total cost in
[PostgreSQL planner units](https://www.postgresql.org/docs/16/using-explain.html).
Nulls, duplicates and join fan-out are observations. Their presence alone
doesn't establish an error. The demo's [configuration values](problem.md#open-questions-for-the-project-owner)
remain open.

## Write previews and isolation

1. Create a fresh, disposable copy of the invented sample database for each write. Never accept a real database as a target. If the isolated copy cannot be established, block without running the statement.
2. Start a transaction controlled by the gate. Execute the submitted update or delete on that copy. Capture the affected count and [rows changed](https://www.postgresql.org/docs/17/dml-returning.html) for the report before rolling back. Use actual affected rows for the row limit, even when no IDs were supplied.
3. Roll back on success, policy failure or error. Verify the original sample rows are intact and destroy the copy. If rollback cannot be confirmed, fail the check and discard the copy. Never commit a preview.

## Risks and boundaries

- **Untrusted SQL.** Limit the supported syntax and database permissions. Reject batches, transaction control and unsupported operations as errors. Restrict reads to read-only transactions. Bound execution time and resources. Isolation matters because [some effects can survive rollback](https://www.postgresql.org/docs/17/functions-sequence.html).
- **False confidence.** A plausible answer can pass on a convenient sample. Vary the records and display the limits of the comparison. Keep the intent label visible on a passing check.
- **Misleading estimates.** Different data distributions and PostgreSQL versions can yield different plans. Compare warnings with [independent timings](success.md#establishing-slow-cases) on synthetic data and report each version separately.
- **Scope creep.** Exclude real data, secrets, shared database connections, schema migrations, other write types, stored procedures, triggers, cascades, automatic fixes and a hosted service.

## Four weekly milestones

1. Prepare synthetic examples and the Docker test matrix. Agree on demo policy settings and begin collecting benchmark pairs.
2. Run the same checks in the local CLI and GitHub Action. Show the [revenue example](problem.md) with and without expectations.
3. Add plan findings, transactional write previews and blocking rules. Demonstrate the extra invitation and verify rollback after failure.
4. Freeze and run the [benchmark](success.md) on both versions. Compare local and PR reports. Publish misses, false alarms and limitations alongside the demo.
