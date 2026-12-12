# 003 · Measure actual writes and always roll back

## Options

A plan estimates how much work a write may do. A separate read of its
predicate approximates the target set. Executing the supported write inside
an isolated transaction gives actual affected IDs and database errors.
Choose execution because an equal count can conceal the wrong customer.

## Decision

On a [fresh copy](002-sandbox.md), use a restricted role with only the
required shop privileges. The runner owns the transaction and requires
[Psycopg forced rollback](https://www.psycopg.org/psycopg3/docs/basic/transactions.html).
Reject transaction control, batches, primary-key changes, user-supplied
returning clauses and writes outside the supported subset before execution.

1. Record a stable digest of the original target rows and an exact pre-write count. Collect the plain estimated plan of the original statement.
2. Add a runner-controlled [returning projection](https://www.postgresql.org/docs/17/dml-returning.html) to the validated syntax tree. Execute once. Capture new rows for updates, deleted rows for deletes and stable IDs for both. Count the returned rows and verify the driver count agrees.
3. Roll back regardless of the policy outcome, including when the filter is missing or the target is protected. A protected write always blocks approval, even if the disposable preview affects nothing.
4. Verify the count and digest through a fresh connection, then discard the copy. On execution failure attempt rollback and cleanup. On uncertain rollback, block and destroy the stack. Never commit.

## Consequences

The sample excludes triggers, cascades, sequence-changing functions and
external effects. [Sequence changes can outlive rollback](https://www.postgresql.org/docs/17/functions-sequence.html),
so rollback alone is insufficient. The cost of a fresh copy buys a clean
starting point even after interrupted previews.
