# Measure a read

A single revenue row can hide an extra $40. Run the
[read tests](../../tests/integration/test_reads.py) from the repository
root after [setup](../../AGENTS.md#set-up-and-test).

```sh
python -m pytest tests/integration/test_reads.py --pg-version=16
python -m pytest tests/integration/test_reads.py --pg-version=17
```

## Follow the money

The [two shop samples](shop.md) have the same paid orders on 1 January.
The query joins each order to its items and sums the **order** total.
Here is the evidence for the [worked example](../01-understand/problem.md).

| Sample | Distinct paid orders | Rows before SUM | Repeated order IDs | Revenue | Duplicate output rows |
| --- | ---: | ---: | --- | ---: | ---: |
| one-item | 2 | 2 | none | $100 | 0 |
| multi-item | 2 | 3 | 1 | $140 | 0 |

Splitting order 1 across two lines adds $40 twice. Both queries return
one row. Expecting $100 blocks the second result with $100 missing and
$140 extra. Without an expectation, both show **intent not verified**.
The repeated ID helps explain what happened. Repeating an ID can also
be intentional, so fan-out alone does not block a read.

## Use the Python API

This example runs on the private [sandbox](sandbox.md) with the default
multi-item sample. Repeat with `"17"` for the other version. Use the
[case loader](validation.md) for cases supplied as files.

```python
from decimal import Decimal
from sqlgate.inputs import ExpectedRows
from sqlgate.results import compare
from sqlgate.sandbox import sandbox

query = """
    SELECT sum(o.total) AS revenue
    FROM orders o JOIN order_items i ON i.order_id = o.id
    WHERE o.ordered_on = DATE '2025-01-01' AND o.status = 'paid'
"""
expected = ExpectedRows((("revenue", "numeric"),), ((Decimal(100),),), False)
with sandbox("16") as stack:
    result = stack.read(query)

print(result.rows, result.duplicates)
print(result.filtered)
print(compare(result, None).intent)
print(compare(result, expected))
```

The [runner](../../src/sqlgate/_reads.py) validates the full read before
cloning. The restricted worker describes the columns, fetches rows and
measures each join in one read-only, repeatable-read transaction.
It rolls back before the copy is dropped. The expected answer stays
outside the worker. The CLI still performs static validation until the
[shared report and Action](https://github.com/pavanailabs/sql-safety-gate/issues/8)
are available.

## Interpret the measurements

- `result.joins` follows SQL join order. Each entry counts its left and
  right inputs, output, lost input rows and repeated IDs by alias. The
  first inputs come from verified table counts. Each subsequent left
  input is the previous output. Its identity includes all earlier IDs.
  Null placeholders from left joins never count as source IDs.
- Before filtering, 40,000 orders join to 100,000 items, producing
  100,000 rows. The inner join loses 200 orders without items.
  `result.filtered` measures the rows **after WHERE, before grouping or
  HAVING**. This is where the two orders become visible in the example.
- The [comparator](../../src/sqlgate/results.py) checks column names,
  positions and types even for empty results. It counts nulls per
  position and full-row copies beyond the first. It preserves duplicate
  counts and reports a pure reorder only when `ordered` is true. An
  explicit empty expectation checks that there are zero rows.
- Each result, join output and filtered input has a 200,000-row resource
  limit. The worker asks for one extra row to detect overflow. A limit,
  timeout, inconsistent count, failed read or unconfirmed cleanup makes
  the run incomplete. Never compare a partial result or substitute an
  estimate. This bound is independent of plan and write policy.
