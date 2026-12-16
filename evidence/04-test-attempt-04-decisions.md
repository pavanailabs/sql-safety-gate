# Issue #5 decisions after Attempt 04

**Pavan · 16 December 2026**

These decisions apply to the [frozen task definitions](https://github.com/pavanailabs/sql-safety-gate/blob/899ad3fce055a5dffd4d21454c4a9ffc772f54c2/benchmark/tasks.json)
and synthetic shop used for Attempt 04. Each task digest uses
`sqlgate.benchmark.timing.digest` on the full task object.

## Method approvals

Pavan approved [independent Python verification](../docs/02-plan/benchmark.md#python-cross-check-for-simple-reads)
for R07 and R08. Both SQL references remain mandatory. All three methods
must agree on both required samples on PostgreSQL 16 and 17. Separate
authorship, registration and independent regrading are pending. Keep this
record out of the independent author's inputs.

## R07

Return the exact sum of receipts paid in February 2025, including its first and last days.

Both SQL references use the same February boundaries. Substituting order totals for receipt amounts does not independently check which dates qualify.

Task digest `e636a8a89739aea4444d72298dba0f82394283fcc990836f943d7f5fc070dcf8`

## R08

Count orders placed from March 31 through April 2, 2025 inclusive, broken down by order date in chronological order.

Listing the three dates instead of using a range leaves the same grouping and daily count. The SQL subset offers no materially different check of those daily counts.

Task digest `267ad04700f0a893c010179ff5d343b89f68a554160dfb45f27d39b2121375b9`

## Scope decisions

Pavan accepted the following limits and conventions for six tasks.

## R01

For orders 1 through 3, return each order ID and its total number of units across all item lines, in ascending order ID.

Limit the claim to orders 1–3 on the pinned samples, where all three have lines. For an existing order without lines, Python returns zero and both SQL references omit the row. That case remains outside the verified scope.

Task digest `544729287fbd8d12af5e901b06497ea99cb3bece07702ccf27addd494df216ac`

## R02

Count paid orders containing product 1. Count each order once even if that product appears on multiple lines.

Accept receipt existence as evidence of paid status on the frozen shop. Each paid order has exactly one receipt and no other order has one. The split lines still require counting each qualifying order once. Recheck the relationship if the fixture changes.

Task digest `e16fa53ce3e0b3d872aff04b67818e432024c25413d4a1955e85e58846098fbd`

## P01

Return the quantity and unit price of item line 54321.

Accept the catalog price as a cross-check of the stored unit price only on the frozen shop. Every item line has one matching product at the same price. Historical price changes remain unverified.

Task digest `6744e797fcfb353bfeecf8496f0ae86b1aafcf271a594f9d188af887dc279ea8`

## P02

Return the total number of units across the item lines of order 317.

Accept NULL for a scalar sum with no matching lines, consistent with PostgreSQL SUM. Order 317 has lines on the required sample, so the database comparison did not exercise this convention.

Task digest `d458ecb4aa3511c3b232e07ded96b5cb9e773f6adf3c6533f9e48e0ae0062099`

## P04

Sum the extended prices (quantity times unit price) for item lines 10401 through 10450 inclusive.

Accept catalog prices for the frozen range because each of the 50 lines has one matching product with an equal stored price. Discounts and price changes remain outside the verified scope.

Task digest `b994d05485612a88fd07440ae230ece6e0abf73d342a142fc2a32b10af43a7e7`

## P10

For the order owning item line 43210, return its order ID and the receipt amount. Show a null amount if it has no payment.

Accept the paid-order lookup for plan performance on the frozen shop. The receipt matches the order total for the order owning line 43210. The task still requires a NULL amount for an unpaid order. Missing-receipt behavior remains unverified and needs an unpaid example and fresh grading before claiming coverage. Partial payments are outside this evidence.

Task digest `83868950a20c6386fa1afcd922df24d8a3eb399055fee79f9d8a3ceabea12e14`

## Review status

Preserve all [38 mandatory case IDs](https://github.com/pavanailabs/sql-safety-gate/blob/899ad3fce055a5dffd4d21454c4a9ffc772f54c2/evidence/04-test.md#attempt-03-review-group),
including both reserved IDs for every task above. All personal case
reviews remain pending. No candidates, timing labels, random sample or
benchmark freeze are approved by these decisions.
