# Private PostgreSQL case copies

After [setup](../../AGENTS.md#set-up-and-test), run the isolation tests
on both supported versions from the repository root.

```sh
python -m pytest tests/integration/test_case_copies.py --pg-version=16
python -m pytest tests/integration/test_case_copies.py --pg-version=17
```

The [stack owner](../../src/sqlgate/sandbox.py) accepts a version and a
[shop sample](shop.md). It rejects external targets before invoking Docker.
This example compares the starting rows of two independent copies.

```python
from sqlgate.sandbox import sandbox

with sandbox("16", sample="multi-item") as stack:
    with stack.case() as first:
        print(first.counts)
    with stack.case() as second:
        assert first.database != second.database
        assert first.digests == second.digests
```

## What happens during a run

1. The host sends a [generated Compose configuration](../../src/sqlgate/_compose.py)
   to Docker under a unique project name. Only the server and worker join
   the internal network. Neither exposes a host port or mounts host data.
   Both have read-only roots, temporary storage, dropped capabilities
   and CPU, process and memory limits. Write stacks add pinned Python
   and Psycopg to the worker image. The owner verifies its image ID.
2. Setup connects by local peer authentication inside the server. It loads
   the six tables, runs `ANALYZE`, records counts and ordered row digests,
   disconnects and disables connections to the shop database.
3. Each case rechecks the network and containers. The owner rejects an
   open or occupied template, a leftover case or concurrent use. It clones
   the shop with connections disabled, restricts access, then opens the copy.
4. The worker uses the inspected server address and the `sqlgate` role.
   This read-only role needs no secret
   and can connect only to the current copy. It has SELECT on the shop
   tables. A fixed read-only check verifies the cluster, PostgreSQL major,
   copy name, privileges and all six table counts and digests before the
   context returns its observations.
5. The worker disconnects before the owner drops the copy. A failure
   invalidates the stack. On exit, Compose removes the project and the
   owner checks for remaining containers, volumes and networks by label.
   Unconfirmed cleanup raises an error.

## Limits

Use [stack.read](reads.md) for validated reads. Only stacks created
with `previews=True` also permit the restricted `sqlgate_preview` role
for [write previews](previews.md). Setup never runs candidate SQL.
A fresh read-only session verifies the synthetic shop after rollback.

The [integration tests](../../tests/integration/test_case_copies.py)
cover exceptions, SIGINT and SIGTERM during a live case. Use the main
thread for signal handling. An uncatchable kill, host loss or unavailable
Docker daemon can prevent cleanup. Treat that run as incomplete and
inspect only the affected Compose project before retrying.
