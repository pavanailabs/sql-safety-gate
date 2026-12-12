# Should I approve this SQL change?

An engineer opens a pull request containing an AI-written query for paid
revenue. The query returns one plausible number. What would tell the reviewer
that it counted an order twice?

**sql-safety-gate** gives the reviewer evidence in the pull request through
a GitHub Action. Before pushing, the author can run the same checks with a
local CLI. Both use a disposable PostgreSQL database with invented data to
show what the statement returns, how much work it might do and which records
it could change.

## Who has the problem?

| Person | Decision under time pressure | Cost of a mistake |
| --- | --- | --- |
| Analyst preparing a report | Can I use this total in a decision? | A plausible error gets published and reused. |
| Developer adding a lookup | Will this still be cheap when the table grows? | A frequently used request slows down for everyone. |
| Engineer reviewing a cleanup | Does the filter select only the intended records? | Another customer's data could be changed or deleted. |

## Where review can fail

Reading the SQL can catch a missing filter. Trying it on a handful of rows can
show that it runs. Neither step alone checks a business rule that the reviewer
hasn't made explicit. A small sample can also hide a costly scan, and trying a
write on a shared database can cause the very damage under review.

These are working hypotheses for the challenge. Both examples below use
invented records.

### The extra $40

For one day in the sample shop, a paid order worth $40 has two line items.
The only other paid order that day is worth $60 and has one. The assistant
joins orders to items and adds the order total on every joined row. The
report shows **$140** because it adds $40 twice. A test with one item per
order would have passed.

With an expected total of **$100**, the mismatch blocks the change. With
only the prompt and SQL, the report shows one result row and no duplicate
output rows. The join still expanded two orders into three rows before the
sum. That fan-out gives the reviewer a lead, even though the database can't
choose the revenue rule. The report says **intent not verified**.

### The cancellation that crosses accounts

An engineer wants to cancel overdue orders for customer 7 in a particular
batch. That customer's order 11 is overdue and order 12 is paid. Customer 8
also has an overdue order, 21. The proposed update filters by batch and
overdue status but omits the customer.

On a disposable copy of the shop, the gate updates **orders 11 and 21**
inside a transaction, reports both rows and rolls back. Two out of 40,000
orders is below both write limits. With only the prompt and SQL, the report
says **intent not verified** and the reviewer can spot customer 8. Supplying
11 as the only expected ID makes the extra order a blocking mismatch.

## Decisions for the first demo

1. The primary user is the engineer reviewing a pull request. The GitHub Action and local CLI share the checks.
2. Expected results and record IDs are optional. Without them, show the observations and label the report **intent not verified**.
3. Support PostgreSQL 16 and 17 in Docker CI. Leave room to add engines later.
4. Preview updates and deletes in transactions on disposable copies of synthetic data only. Always roll back.
5. Block errors, expectation mismatches and updates or deletes without a WHERE clause. Limit each update or delete to the smaller of 100 rows and 5% of its table. Block every write to `payments`, `audit_log` or `users`.
6. Start with a hard plan-cost limit of 100,000. A higher estimated cost blocks the change. Other suspicious plans warn. Calibrate the limit against safe benchmark queries once the shop exists.

See the [shop and review policy](scope.md), [shared settings](../../sqlgate.toml)
and [benchmark design](success.md).

## Open questions for the project owner

All Stage 1 questions are answered. The final plan-cost limit depends on
[measurements during the build](success.md#plan-cost-calibration).
