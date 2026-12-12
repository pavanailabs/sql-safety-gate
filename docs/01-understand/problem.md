# Can I trust this SQL before I run it?

An analyst asks an AI assistant for paid revenue. The query runs, returns one
number and looks plausible. What would tell the analyst that it counted one
order twice?

That's the decision point for **sql-safety-gate**. Between receiving a query
and using it on a shared database, the person responsible for the result needs
evidence about what it returns, how much work it might do and which records it
could change.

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

The analyst can supply the rule “count each paid order once” and the expected
total of **$100**. A comparison on this sample gives the reviewer a concrete
discrepancy to investigate. The database alone can't choose the revenue rule.

### The cleanup that crosses accounts

An engineer wants to delete expired invitations for workspace A. Invitation 11
is expired in A, 12 is active in A and 21 is expired in B. The proposed delete
filters by expiry and omits the workspace. It has a filter and still reaches
another workspace.

A read-only preview on these records should show **expected 11, matched 11
and 21**. That is enough to stop the change without deleting anything. On a
larger sample, a plan for the lookup can separately show whether checking one
workspace would scan the entire table.

## Open questions for the project owner

1. Who should the first demo help most, an analyst checking an answer or an engineer reviewing a change? Is the first decision local or in a pull request?
2. Can we expect users to provide example results or intended record IDs? What should they see when they only have a prompt and SQL?
3. Is PostgreSQL the right first database for the teams you have in mind? Is there a specific version or another engine the demo needs?
4. Should the first month include previews of updates and deletes, or should every proposed write stop for manual review?
5. Which findings should block a change? In particular, should a suspicious plan alone ever block an otherwise correct query?
