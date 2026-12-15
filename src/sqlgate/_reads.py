"""PostgreSQL read protocol for a single verified shop copy."""

import csv
import json
import re
from dataclasses import dataclass
from decimal import Decimal
from io import StringIO

from pglast import ast, parse_sql
from pglast.stream import RawStream
from psycopg import sql

from sqlgate._compose import SandboxError
from sqlgate.inputs import _TYPES, _cell
from sqlgate.postgres import parse_statement
from sqlgate.results import Fanout, Join, ReadResult, Source
from sqlgate.shop import Shop

MAX_ROWS = 200_000


def _diagnostic(source: ast.Node, aliases: list[str], where: ast.Node | None = None) -> str:
    """Measure one join prefix or the final filtered input, before GROUP BY."""
    keys = [f"k{i}" for i in range(len(aliases))]
    projection = ", ".join(
        f"{sql.Identifier(alias, 'id').as_string()} AS {key}"
        for alias, key in zip(aliases, keys, strict=True)
    )
    # The full tuple identifies one left input row even after earlier joins.
    left = ", ".join(keys[:-1]) or keys[0]
    summaries = ", ".join(f"""
        (SELECT json_build_array(count(*),
            coalesce(json_agg({key} ORDER BY {key}) FILTER (WHERE n > 1), '[]'))
         FROM (SELECT {key}, count(*) n FROM observed
               WHERE {key} IS NOT NULL GROUP BY {key}) counts)""" for key in keys)
    predicate = " WHERE " + RawStream()(where) if where else ""
    return f"""
        WITH observed AS MATERIALIZED (
            SELECT {projection} FROM {RawStream()(source)}{predicate}
            LIMIT {MAX_ROWS + 1}
        )
        SELECT json_build_array(count(*), count(DISTINCT ({left})), {summaries})
        FROM observed
    """


def _encoded(query: str) -> str:
    # Only hex digits enter the psql script. Never splice file text into client commands.
    return f"SELECT convert_from(decode('{query.encode().hex()}', 'hex'), 'UTF8')"


@dataclass(frozen=True)
class ReadQuery:
    sources: tuple[tuple[str, str], ...]
    has_filter: bool
    script: str
    explain: str


def prepare(query: str) -> ReadQuery:
    statement = parse_statement(query)
    if statement.kind != "select":
        raise ValueError("query.sql: expected a read")
    tree = parse_sql(query)[0].stmt
    candidate = RawStream()(tree)
    if parse_sql(candidate)[0].stmt != tree:
        raise ValueError("query.sql: cannot preserve read syntax")
    aliases = [alias for alias, _ in statement.sources]
    source = tree.fromClause[0]
    joins = []
    while isinstance(source, ast.JoinExpr):
        joins.append(source)
        source = source.larg
    diagnostics = [_diagnostic(node, aliases[:i]) for i, node in enumerate(reversed(joins), 2)]
    if tree.whereClause or not joins:
        diagnostics.append(_diagnostic(tree.fromClause[0], aliases, tree.whereClause))

    # Describe even an empty result. JSON preserves nulls and distinguishes exact
    # numbers from strings. Use a separate count to detect incomplete transport.
    script = rf"""
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
\echo columns
\pset format csv
{_encoded(candidate)} AS candidate \gset
:candidate
\gdesc
\r
\echo rows
\pset format unaligned
SELECT row_to_json(r.*) FROM (
:candidate
) AS r LIMIT {MAX_ROWS + 1}
\g
\echo count :ROW_COUNT
"""
    for diagnostic in diagnostics:
        script += _encoded(diagnostic) + " \\gexec\n"
    script += "ROLLBACK;\n\\echo done\n"
    # Plan the validated statement itself, before any row wrapper or diagnostics.
    explain = _encoded("EXPLAIN (FORMAT JSON) " + candidate)
    return ReadQuery(statement.sources, tree.whereClause is not None, script,
                     f"BEGIN READ ONLY;\n{explain} \\gexec\nROLLBACK;\n")


def _bounded(count: int) -> int:
    if type(count) is not int or count < 0:
        raise ValueError("invalid row count")
    if count > MAX_ROWS:
        raise SandboxError("read measurement exceeded row limit")
    return count


def _fanout(line: str, inputs: list[tuple[str, int]]) -> tuple[Fanout, int]:
    count, kept, *groups = json.loads(line)
    _bounded(count)
    if type(kept) is not int or not 0 <= kept <= count:
        raise ValueError("invalid surviving input count")
    sources = []
    for (alias, size), (distinct, repeated) in zip(inputs, groups, strict=True):
        if (type(distinct) is not int or not 0 <= distinct <= min(size, count)
                or not isinstance(repeated, list)
                or len(repeated) > min(distinct, count - distinct)
                or any(type(key) is not int for key in repeated)
                or repeated != sorted(set(repeated))):
            raise ValueError("invalid source counts or repeated IDs")
        sources.append(Source(alias, distinct, tuple(repeated)))
    return Fanout(count, tuple(sources)), kept


def decode(output: str, statement: ReadQuery, counts: tuple[int, ...]) -> ReadResult:
    try:
        return _decode(StringIO(output), statement, counts)
    except (ValueError, TypeError, csv.Error, ArithmeticError):
        raise SandboxError("Incomplete PostgreSQL read measurements") from None


def _decode(stream: StringIO, statement: ReadQuery, counts: tuple[int, ...]) -> ReadResult:
    if stream.readline() != "columns\n":
        raise ValueError("missing metadata")
    columns = []
    for record in csv.reader(stream, strict=True):
        if record == ["rows"]:
            break
        name, kind = record
        kind = re.sub(r"^numeric\(\d+,\d+\)$", "numeric", kind)
        if kind not in _TYPES:
            raise ValueError("unrecognized column type")
        columns.append((name, kind))
    if not columns:
        raise ValueError("missing columns")

    names = [name for name, _ in columns]
    rows = []
    for line in stream:
        if line.startswith("count "):
            if int(line[6:]) != len(rows):
                raise ValueError("inconsistent row count")
            break
        _bounded(len(rows) + 1)
        # Preserve duplicate names by decoding ordered pairs instead of a dict.
        pairs = json.loads(line, parse_float=Decimal, object_pairs_hook=list)
        if [key for key, _ in pairs] != names:
            raise ValueError("inconsistent row metadata")
        rows.append(tuple(_cell(value, kind)
                          for (_, value), (_, kind) in zip(pairs, columns, strict=True)))
    else:
        raise ValueError("missing row count")

    sizes = dict(zip(Shop._fields, counts, strict=True))
    inputs = [(alias, sizes[table]) for alias, table in statement.sources]
    left = inputs[0][1]
    joins = []
    for i, (_, right) in enumerate(inputs[1:], 2):
        output_rows, kept = _fanout(stream.readline(), inputs[:i])
        if kept > left:
            raise ValueError("inconsistent left input count")
        joins.append(Join(left, right, output_rows, left - kept,
                          right - output_rows.sources[-1].distinct))
        left = output_rows.rows
    if statement.has_filter or not joins:
        filtered, _ = _fanout(stream.readline(), inputs)
        if filtered.rows > left:
            raise ValueError("inconsistent filtered count")
    else:
        filtered = joins[-1].output
    if stream.read() != "done":
        raise ValueError("missing rollback acknowledgement")
    return ReadResult(tuple(columns), tuple(rows), tuple(joins), filtered)
