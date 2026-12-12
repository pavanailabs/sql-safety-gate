# The synthetic shop

The [generator](../../src/sqlgate/shop/__init__.py) uses its own Python 3.12
random generator with seed `20261212`. All names are fictional and all dates
fall in 2025. The [schema](../../src/sqlgate/shop/schema.sql) uses integer
primary keys, exact decimal amounts and foreign keys without cascades.
Each table has an `id` column.

| Table | Full sample rows | Relationships and useful cases |
| --- | ---: | --- |
| `users` | 5,000 | Some regions are null. Users 4801–5000 have no orders. |
| `products` | 800 | Products 751–800 have no sales, leaving room for the 40 and 41 row delete cases. |
| `orders` | 40,000 | `user_id` references users. Drafts 39801–40000 have no items or payments. |
| `order_items` | 100,000 | `order_id` and `product_id` reference orders and products. Quantity times unit price contributes to the order total. |
| `payments` | 32,000 | Each paid order has one payment for its full amount. Other orders have none. |
| `audit_log` | 50,000 | Each event references a user by `user_id`. |

## Reproduce both examples

After [setup](../../AGENTS.md#set-up-and-test), run both commands from the
repository root. They need Docker and accept no database address.

```sh
python -m pytest tests/integration --pg-version=16
python -m pytest tests/integration --pg-version=17
```

The [fixture checks](../../tests/integration/test_shop.py) use the
[Stage 1 examples](../01-understand/problem.md) as the expected outcomes.

| Sample | Paid orders on 1 January 2025 | Lines for orders 1 and 2 | Sum of order totals after joining items |
| --- | --- | --- | ---: |
| `one-item` | $40 and $60 | One each | $100 |
| `multi-item` (default) | $40 and $60 | Two and one | $140 |

Order 1 contains two $20 units. Splitting them across two lines makes
the join count its $40 total twice. Order 3 on another day takes the
opposite split so both samples keep 100,000 lines. The tests sum paid
orders and independently sum their receipts. Both must give $100.
They also reconcile every order total with its line items.

Batch `9001` contains orders 11 and 12 for user 7 and order 21 for user 8.
Orders 11 and 21 are overdue. Order 12 is paid. The tests compare the
overdue filter for user 7 with a separate lookup of that user's orders
without payments in this batch. Both give only 11. Omitting the user
filter includes 21. An unpaid order need not be overdue outside this
reserved example. These checks issue no candidate updates or deletes.

## Boundary samples and isolation

Use `build_shop()` from `sqlgate.shop` to generate rows in memory. Pass
`"one-item"` for the alternate full sample or `"orders-0"`, `"orders-19"`,
`"orders-20"`, `"orders-21"` or `"orders-2000"` for a boundary sample.
Each boundary sample contains one user and exactly that many draft orders.
The other four tables are empty. This makes the entire orders table the
denominator and leaves every order deletable without cascading changes.

The [test fixture](../../tests/integration/conftest.py) starts a fresh
network-disabled container per sample. PostgreSQL uses a local socket
and temporary in-memory storage. The fixture loads rows with `COPY`,
sets the statistics target to 500 for `ANALYZE`, runs the checks in a
read-only transaction and verifies removal. The fixture is for trusted
tests only. [Issue #4](https://github.com/pavanailabs/sql-safety-gate/issues/4)
covers the review stack and disposable case copies. Benchmark queries
still require [separate grading](../02-plan/benchmark.md#verify-expected-answers).
