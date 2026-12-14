# Validate a review case

After [setup](../../AGENTS.md#set-up-and-test), use a reviewed checkout.
The CLI reads `sqlgate.toml` from the current working directory. Keep
proposed case files in a separate directory. For example, from the repo
root in a POSIX shell, create a small synthetic case.

```sh
case_dir=$(mktemp -d)
printf '%s\n' 'List overdue orders for user 7 in batch 9001.' > "$case_dir/prompt.txt"
printf '%s\n' "SELECT id FROM orders WHERE user_id = 7 AND batch_id = 9001 AND status = 'overdue'" > "$case_dir/query.sql"
sqlgate check "$case_dir" --pg-version 16
sqlgate check "$case_dir" --pg-version 17
```

**Both commands currently exit 2.** The CLI identifies invalid inputs or
reports static findings and an incomplete review. It never connects to a
database. The version selects the intended server. Both versions share
the same static parser. A valid parse cannot establish that the server
will accept the types or grouping, or that the result will be correct.

## Case files

Use a flat directory of regular UTF-8 files. The [loader](../../src/sqlgate/inputs.py)
rejects symlinked case files, empty or NUL-containing input and extra
entries, including policy and connection files. Each of `prompt.txt`
and `query.sql` is required and limited to 64 KiB. Optional
`expected.json` is limited to 8 MiB. Oversized files fail validation
without truncation.

Omit `expected.json` to get **intent not verified**. To supply the expected
read result for the example, save the following as `expected.json`.

```json
{
  "columns": [{"name": "id", "type": "integer"}],
  "rows": [[11]],
  "ordered": false
}
```

Read expectations need a nonempty list of named, typed columns and a
list of rows in column order. Keep duplicate rows. Each cell can be
`null`. Supported types are `integer`, `bigint`, `numeric` (JSON number),
`text`, `boolean` and `date` (YYYY-MM-DD string). Only `"ordered": true`
requests order-sensitive comparison. An empty `rows` list explicitly
expects zero rows.

For an update or delete, use `{"ids": [11]}` to specify the intended
records. IDs are distinct 32-bit integers. `{"ids": []}` expects no
changes. A read cannot supply IDs and a write cannot supply rows.
The [read comparator](reads.md) accepts loaded read expectations. Write
comparisons will accompany the write preview work.

## Policy and SQL

The [policy reader](../../src/sqlgate/policy.py) checks the four required
[settings](../02-plan/decisions/004-configuration.md) and records a SHA-256
digest of the original bytes. No case option overrides them. Callers of
`load_review` must pass a separate trusted policy path. The planned
[review Action](../02-plan/decisions/006-review-interface.md) must source
that file and its tooling from the PR base. The current CI tests proposed
tooling and grants no SQL review verdict.

The [PostgreSQL adapter](../../src/sqlgate/postgres.py) parses one statement
with pglast. It resolves names against the [shop schema](../../src/sqlgate/shop/schema.sql),
including quoted identifiers, aliases and an optional `public` schema.

- Reads support projections and wildcards, numeric arithmetic, filters,
  grouping by columns, HAVING, ordering and simple `count`, `sum`, `avg`,
  `min` and `max` aggregates. Use explicit inner or left joins with one
  equality between a declared foreign key and its referenced ID.
- Predicates support comparisons, AND, OR, NOT, null checks and literal
  IN lists. Use fixed ISO dates such as `DATE '2025-01-01'`.
- Updates assign literals to non-key columns. Deletes and updates have one
  target. Missing WHERE and protected writes remain visible as findings
  even without expectations. No write is executed during validation.
- Unsupported constructs include batches, transaction control, CTEs,
  subqueries, locks, window functions, set operations, LIMIT, other casts,
  arbitrary functions, UPDATE FROM, DELETE USING and RETURNING.

The [server grammar test](../../tests/integration/test_grammar.py) sends
only fixed synthetic examples to the restricted worker on fresh copies.
It uses PREPARE and DEALLOCATE in a read-only transaction. It never calls
EXECUTE. The [read tests](reads.md) exercise execution separately. Write previews
remain future work.
