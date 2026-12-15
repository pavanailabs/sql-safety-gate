"""Validate the original write and add exactly one runner-owned RETURNING projection."""

from dataclasses import dataclass

from pglast import ast, parse_sql
from pglast.stream import RawStream

from sqlgate._compose import SandboxError
from sqlgate.postgres import parse_statement


@dataclass(frozen=True)
class WriteQuery:
    target: str
    operation: str
    original: str
    capture: str


@dataclass(frozen=True)
class WritePreview:
    target: str
    operation: str
    before_count: int
    before_digest: str
    after_count: int
    after_digest: str
    rollback: str
    affected_count: int | None
    ids: tuple[int, ...] | None
    rows: tuple[dict[str, object], ...] | None


def prepare(query: str) -> WriteQuery:
    statement = parse_statement(query)
    if not statement.target:
        raise ValueError("query.sql: expected an update or delete")
    tree = parse_sql(query)[0].stmt
    original = RawStream()(tree)
    if parse_sql(original)[0].stmt != tree:
        raise ValueError("query.sql: cannot preserve write syntax")
    tree.returningList = (ast.ResTarget(val=ast.ColumnRef(fields=(ast.A_Star(),))),)
    capture = RawStream()(tree)
    if parse_sql(capture)[0].stmt != tree:
        raise ValueError("query.sql: cannot preserve preview syntax")
    return WriteQuery(statement.target, statement.kind, original, capture)


def evidence(request: WriteQuery, response: dict, before: tuple[int, str],
             after: tuple[int, str], unchanged: bool) -> WritePreview:
    verified = response.get("rolled_back") is True and unchanged and before == after
    count, rows = response.get("count"), response.get("rows")
    ids = None
    if rows is not None or count is not None or not response.get("error"):
        if (type(count) is not int or not isinstance(rows, list)
                or count != len(rows) or count > before[0]
                or any(not isinstance(r, dict) or type(r.get("id")) is not int for r in rows)):
            raise SandboxError("Invalid preview row count or identity")
        rows = tuple(sorted(rows, key=lambda row: row["id"]))
        ids = tuple(row["id"] for row in rows)
        if len(set(ids)) != count:
            raise SandboxError("Duplicate preview identity")
    return WritePreview(request.target, request.operation, *before, *after,
                        "verified" if verified else "unconfirmed", count, ids, rows)
