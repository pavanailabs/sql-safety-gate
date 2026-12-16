# Python verification decisions for issue #5

**Pavan · 16 December 2026 · Method approval only**

Pavan approved independent Python verification for the ten reads below
under the [revised protocol](../docs/02-plan/benchmark.md#python-cross-check-for-simple-reads).
The reasons summarize the rationale presented for each decision.
The approval covers only the listed [task definitions](https://github.com/pavanailabs/sql-safety-gate/blob/b6ccdaa6c4597dd635ddc79e4f9fc057f100625e/benchmark/tasks.json).
Each digest uses `sqlgate.benchmark.timing.digest` on the full task object.

Both SQL references remain required. All three answers must agree for
every required sample on PostgreSQL 16 and 17. Separate authorship,
function review and independent grading remain pending. This record
does not approve answers, candidates, performance labels or a freeze.
All [38 mandatory case reviews](04-test.md#attempt-03-review-group)
remain outstanding. Keep this decision record out of the blind author's inputs.

## R01

For orders 1 through 3, return each order ID and its total number of units across all item lines, in ascending order ID.

Both queries sum quantities by the same order key. The parent join does not independently check how split lines contribute to the total.

Task digest `544729287fbd8d12af5e901b06497ea99cb3bece07702ccf27addd494df216ac`

## R03

For products 749 through 753, return each product ID and its count of item lines, including products with no lines. Sort by product ID ascending.

Both queries group the same outer join. Changing the counted identifier provides little protection against losing products without lines.

Task digest `8aa34587178ca0eac956b5b2c3b0e0f96bdc1aa524f6649dbad0368d8a028105`

## R05

For every region, including one group for customers without a region, report how many customers it has.

Both queries group the same customers by region. Counting unique IDs and adding one per customer share the same treatment of the unknown region.

Task digest `c96175e099d07c7f71565f7dbc67e6b7c904707efcb80b6532a66145bbf12af2`

## R06

Count customers outside the east region. Include customers whose region is unknown.

Both predicates express the same inclusion rule. Rewriting the negation gives no separate check of how unknown regions contribute.

Task digest `643100d17afe418b96bc7c665afdd2286276c64c79aecf9bff6db7c20db05b1d`

## R09

For each line belonging to orders 1 through 3, return its product ID and unit price. Keep all copies of identical rows.

This lookup must preserve repeated product and price pairs. Joining the parent order leaves the same line projection and does not independently check multiplicity.

Task digest `2585e04d6343296075c6b40c459afec9afca57d310b655ae8f76eeff8a41dece`

## P02

Return the total number of units across the item lines of order 317.

Both queries sum the same quantities for one order. Moving the restriction to its parent leaves the calculation unchanged.

Task digest `d458ecb4aa3511c3b232e07ded96b5cb9e773f6adf3c6533f9e48e0ae0062099`

## P03

Count the item lines for product 173.

Both queries count the same product’s lines. A join to the required product record adds no separate evidence of the line count.

Task digest `6054904ff6acfd849cd13a6de11d77207db8c2f972285996b63ec371f02aa4e0`

## P07

Return the number of item lines belonging to orders 12001 through 12010 inclusive.

Both queries count lines in the same integer interval. Equivalent endpoints and a parent join cannot independently check membership.

Task digest `4ffbcf65bc574a90f846497ffdc4fc11e81380eecc6253990a86303a098246d1`

## P08

For products 101, 203 and 305 with sales, report each product ID and its total units sold across all order item lines, regardless of payment.

Both queries group quantities by equivalent product keys. The catalog join supplies no separate evidence of units sold.

Task digest `d2f66bdfc9f66439cb1e1f8e993bf65fdb414cc3c938f01ba10776998dc88f46`

## P09

Return the number of item lines belonging to orders placed by user 117.

Both queries join the same orders and lines. The required customer record adds no separate check of which lines belong to this customer.

Task digest `96709a52a167a1b1efbc86b7e91d07a120d942ba13c7aca4369b58634030e023`
