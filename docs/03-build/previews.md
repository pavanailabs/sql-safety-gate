# Preview an update or delete

Run the [setup commands](../../AGENTS.md#set-up-and-test) from a reviewed
checkout. A preview also needs Docker's image builder. The first build
can download the pinned Python and PostgreSQL images and Python wheels.
Docker can cache the worker image. The build has no repository context
and uses no case data. The running worker and database have only their
private network.

## Try the synthetic example

From the repository root, use a temporary directory. This example
previews cancelling one invented order and writes the reports outside
the case directory.

```sh
work=$(mktemp -d)
mkdir "$work/preview"
printf '%s\n' 'Preview cancelling order 11.' > "$work/preview/prompt.txt"
printf '%s\n' "UPDATE orders SET status='cancelled' WHERE id=11;" > "$work/preview/query.sql"
for pg in 16 17; do
  review_exit=0
  sqlgate check "$work/preview" --pg-version "$pg" --json > "$work/$pg.json" || review_exit=$?
  printf 'PostgreSQL %s exit %s\n' "$pg" "$review_exit"
done
```

Inspect `write` in each JSON report. For this sample, `affected_count`
is 1, `ids` is `[11]` and the captured row has status `cancelled`.
The original 40,000 orders and their digest must match after rollback.
The reported post-update row is evidence of the preview only.

Both commands should exit 0 with **intent not verified**. A successful
preview alone cannot establish which orders the author meant to cancel.

## Catch the unexpected cancellation

Use the [batch example](../01-understand/problem.md) with the intended
order ID. Keep a second copy of the case without an expectation.

```sh
work=$(mktemp -d)
for name in expected unverified; do
  mkdir "$work/$name"
  printf '%s\n' 'Cancel overdue orders for user 7 in batch 9001.' > "$work/$name/prompt.txt"
  printf '%s\n' "UPDATE orders SET status='cancelled' WHERE batch_id=9001 AND status='overdue';" > "$work/$name/query.sql"
done
printf '%s\n' '{"ids":[11]}' > "$work/expected/expected.json"
for pg in 16 17; do
  for name in expected unverified; do
    review_exit=0
    sqlgate check "$work/$name" --pg-version "$pg" --json > "$work/$name-$pg.json" || review_exit=$?
    printf 'PostgreSQL %s %s exit %s\n' "$pg" "$name" "$review_exit"
  done
done
```

Both cases capture orders 11 and 21, or 0.005% of 40,000 orders.
Order 21 belongs to user 8. The first review exits 1 and lists 21 in
`comparison.unexpected_ids`. The second exits 0 with **intent not verified**.
In both reports, check that `write.rollback` is `verified` and that the
before and after counts and digests agree.

## How write scope is checked

- With the [default policy](../../sqlgate.toml), a write can affect at
  most 100 rows and at most 5% of the original table. Each limit allows
  equality. The percentage check compares products before rounding.
  The whole-row allowance is 40 for 800 products and 100 for 40,000 orders.
  For an empty table, zero changes pass both limits and the percentage
  is undefined (`null` in JSON).
- Missing a top-level `WHERE` or targeting a protected table blocks
  even when zero rows match. Supplying matching IDs cannot override a block.
- The comparison uses every affected ID, regardless of display limits
  and order. `{"ids":[]}` expects zero changes. Without `expected.json`,
  the size, target, filter, plan and rollback checks still apply.
- Incomplete evidence or failed cleanup takes precedence over any block
  and exits 2. Earlier findings remain in the report.

## How rollback is verified

1. The [adapter](../../src/sqlgate/_writes.py) validates a single update
   or delete. It checks that rendering preserves the parsed statement
   and adds its own `RETURNING *` projection. The case cannot supply one.
2. The [stack owner](../../src/sqlgate/sandbox.py) creates a unique
   [disposable copy](sandbox.md) and records counts and ordered digests
   using the read-only observer. Setup grants `sqlgate_preview` access
   to that copy with SELECT and the requested operation on the target.
   Setup never receives candidate SQL.
3. The [worker](../../src/sqlgate/_preview_worker.py) checks the copy,
   cluster, major version, role and privileges. Inside a Psycopg
   `transaction(force_rollback=True)` it obtains the original
   [estimated plan](plans.md) before executing the augmented statement
   once. It captures updated rows or deleted originals and checks the
   driver count. The report orders records by primary key.
4. The worker checks the explicit rollback status and an idle, live
   connection. It closes the session. A fresh observer connection checks
   all six tables against the pre-write state, even after a worker error.
   Matching fingerprints alone cannot confirm a lost rollback acknowledgement.
5. The owner drops the clone and checks removal. A failed preview,
   mismatch, lost session or unconfirmed cleanup fails the check and
   disallows stack reuse. A missing count stays unknown.

Use `sandbox("16", previews=True)` or the 17 equivalent for the
Python API. Inside the context, `stack.preview(query)` returns the
verified observations after copy removal. A regular read stack rejects
previews. Exercise the protocol with
[unit failures](../../tests/unit/test_write_protocol.py) and
[database checks](../../tests/integration/test_write_previews.py).

```sh
python -m pytest tests/unit/test_write_protocol.py tests/unit/test_write_limits.py
python -m pytest tests/integration/test_write_previews.py tests/integration/test_write_policy.py --pg-version=16
python -m pytest tests/integration/test_write_previews.py tests/integration/test_write_policy.py --pg-version=17
```
