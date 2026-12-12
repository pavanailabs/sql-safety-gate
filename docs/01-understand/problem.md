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

One paid order is worth $40 and has two line items. Another is worth $60 and
has one. The assistant joins orders to items and adds the order total on every
joined row. The report shows **$140** because it adds $40 twice. A test with
one item per order would have passed.

With an expected total of **$100**, the mismatch blocks the change. With
only the prompt and SQL, the report shows one result row and no duplicate
output rows. The join still expanded two orders into three rows before the
sum. That fan-out gives the reviewer a lead, even though the database can't
choose the revenue rule. The report says **intent not verified**.

### The cleanup that crosses accounts

An engineer wants to delete expired invitations for workspace A. Invitation 11
is expired in A, 12 is active in A and 21 is expired in B. The proposed delete
filters by expiry and omits the workspace. It has a filter and still reaches
another workspace.

On a disposable copy of this sample, the gate deletes **11 and 21** inside
a transaction, reports two affected rows and rolls back. An expectation of
ID 11 alone blocks the change. Without expected IDs, a configured limit of
one row would also block it. A limit of two would allow it through the count
check, leaving the reviewer to notice workspace B.

## Decisions for the first demo

1. The primary user is the engineer reviewing a pull request. The GitHub Action and local CLI share the checks.
2. Expected results and record IDs are optional. Without them, show the observations and label the report **intent not verified**.
3. Support PostgreSQL 16 and 17 in Docker CI. Leave room to add engines later.
4. Preview updates and deletes in transactions on disposable copies of synthetic data only. Always roll back.
5. Block errors, expectation mismatches, updates or deletes without a WHERE clause, writes over the row limit, writes to protected tables and plans above a configured hard cost limit. Other suspicious plans warn.

See the [one-month scope](scope.md) for the report and the [success criteria](success.md) for how we'll test these decisions.

## Open questions for the project owner

1. What affected-row limit and which protected sample tables should the first demo use?
2. Should the demo configure a hard plan-cost limit? If so, what threshold should it use?
