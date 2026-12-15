"""Static validation of one PostgreSQL statement against the packaged shop."""

from dataclasses import dataclass
from datetime import date
from importlib.resources import files
from typing import NoReturn

from pglast import ast, enums, parse_sql
from pglast.parser import ParseError


@dataclass(frozen=True)
class Statement:
    sql: str
    kind: str
    sources: tuple[tuple[str, str], ...]  # (visible alias, actual table) in join order
    target: str | None
    missing_where: bool


def _catalog() -> tuple[dict[str, dict[str, str]], dict[tuple[str, str], str]]:
    """The shop DDL uses inline references to single-column primary keys."""
    columns = {}
    references = {}
    schema = files("sqlgate.shop").joinpath("schema.sql").read_text(encoding="utf-8")
    for raw in parse_sql(schema):
        if not isinstance(raw.stmt, ast.CreateStmt):
            continue
        table = raw.stmt.relation.relname
        columns[table] = {}
        for col in raw.stmt.tableElts:
            columns[table][col.colname] = col.typeName.names[-1].sval
            for constraint in col.constraints or ():
                if constraint.pktable:
                    references[table, col.colname] = constraint.pktable.relname
    return columns, references


_COLUMNS, _FK = _catalog()


def _reject(reason: str) -> NoReturn:
    raise ValueError(f"query.sql: {reason}")


def _only(node: ast.Node, *allowed: str) -> None:
    """Reject populated clauses outside the allowlist, including nested ones."""
    for field in node:
        if field != "location" and field not in allowed and getattr(node, field):
            _reject(f"unsupported {type(node).__name__}.{field}")


def _date(text: str) -> None:
    try:
        if date.fromisoformat(text).isoformat() == text:
            return
    except ValueError:
        pass
    _reject("date literals must use YYYY-MM-DD")


def _literal(node: ast.Node, expected: str | None = None) -> str:
    if isinstance(node, ast.TypeCast):
        typ = node.typeName
        if (len(typ.names) != 1 or typ.names[0].sval != "date" or typ.typmods
                or typ.arrayBounds or typ.setof or typ.pct_type
                or not isinstance(node.arg, ast.A_Const)
                or not isinstance(node.arg.val, ast.String)):
            _reject("unsupported cast")
        _date(node.arg.val.sval)
        return "date"
    if not isinstance(node, ast.A_Const):
        _reject(f"expected a literal, found {type(node).__name__}")
    if node.isnull:
        return "null"
    if isinstance(node.val, ast.String):
        if expected == "date":
            _date(node.val.sval)
        return "string"
    if isinstance(node.val, ast.Boolean):
        return "bool"
    if isinstance(node.val, (ast.Integer, ast.Float)):
        return "numeric"
    _reject("unsupported literal")


class _Scope:
    def __init__(self) -> None:
        self.sources: dict[str, str] = {}

    def table(self, node: ast.Node) -> str:
        if not isinstance(node, ast.RangeVar):
            _reject(f"unsupported relation {type(node).__name__}")
        if (node.catalogname or node.schemaname not in (None, "public")
                or node.relname not in _COLUMNS or not node.inh):
            _reject("unknown or unsupported shop relation")
        if node.alias and node.alias.colnames:
            _reject("column aliases on relations")
        name = node.alias.aliasname if node.alias else node.relname
        if name in self.sources:
            _reject("duplicate table alias")
        self.sources[name] = node.relname
        return name

    def column(self, node: ast.Node) -> tuple[str, str]:
        if not isinstance(node, ast.ColumnRef):
            _reject("expected a shop column")
        if not all(isinstance(f, ast.String) for f in node.fields):
            _reject("unexpected wildcard")
        *prefix, name = [f.sval for f in node.fields]
        matches = [
            alias for alias, table in self.sources.items()
            if (not prefix or prefix == [alias]) and name in _COLUMNS[table]
        ]
        if len(matches) != 1:
            _reject("unknown or ambiguous column")
        return matches[0], name

    def source(self, node: ast.Node) -> None:
        if not isinstance(node, ast.JoinExpr):
            self.table(node)
            return
        _only(node, "jointype", "larg", "rarg", "quals")
        if node.jointype not in (enums.JoinType.JOIN_INNER, enums.JoinType.JOIN_LEFT):
            _reject("unsupported join type")
        self.source(node.larg)
        right = self.table(node.rarg)
        on = node.quals
        if (not isinstance(on, ast.A_Expr) or on.kind != enums.A_Expr_Kind.AEXPR_OP
                or len(on.name) != 1 or on.name[0].sval != "="):
            _reject("join requires ON with a single key equality")
        a, x = self.column(on.lexpr)
        b, y = self.column(on.rexpr)
        ta, tb = self.sources[a], self.sources[b]
        if a == b or right not in (a, b) or not (
            (y == "id" and _FK.get((ta, x)) == tb)
            or (x == "id" and _FK.get((tb, y)) == ta)
        ):
            _reject("join must connect the new table by a shop foreign key")

    def value(self, node: ast.Node, aggregates: bool = False) -> str:
        if isinstance(node, ast.ColumnRef):
            alias, name = self.column(node)
            return _COLUMNS[self.sources[alias]][name]
        if isinstance(node, ast.FuncCall) and aggregates:
            _only(node, "funcname", "args", "agg_star", "agg_distinct")
            name = tuple(f.sval for f in node.funcname)
            if name == ("count",) and node.agg_star and not node.args:
                return "numeric"
            if (len(name) != 1 or name[0] not in {"count", "sum", "avg", "min", "max"}
                    or node.agg_star or len(node.args or ()) != 1):
                _reject("unsupported aggregate")
            kind = self.value(node.args[0])
            return kind if name[0] in ("min", "max") else "numeric"
        if (isinstance(node, ast.A_Expr) and node.kind == enums.A_Expr_Kind.AEXPR_OP
                and len(node.name) == 1 and node.name[0].sval in {"+", "-", "*", "/"}):
            for operand in (node.lexpr, node.rexpr):
                if self.value(operand, aggregates) not in ("int4", "numeric"):
                    _reject("arithmetic requires numeric operands")
            return "numeric"
        return _literal(node)

    def predicate(self, node: ast.Node, aggregates: bool = False) -> None:
        if isinstance(node, ast.BoolExpr):
            for arg in node.args:
                self.predicate(arg, aggregates)
        elif isinstance(node, ast.NullTest):
            self.value(node.arg, aggregates)
        elif isinstance(node, ast.A_Const) and isinstance(node.val, ast.Boolean):
            return
        elif isinstance(node, ast.A_Expr) and len(node.name or ()) == 1:
            op = node.name[0].sval
            left = self.value(node.lexpr, aggregates)
            if node.kind == enums.A_Expr_Kind.AEXPR_IN and op in ("=", "<>"):
                for item in node.rexpr:
                    _literal(item, left)
            elif node.kind == enums.A_Expr_Kind.AEXPR_OP and op in ("=", "<>", "<", "<=", ">", ">="):
                right = self.value(node.rexpr, aggregates)
                if left == "date" and right == "string":
                    _date(node.rexpr.val.sval)
                if right == "date" and left == "string":
                    _date(node.lexpr.val.sval)
            else:
                _reject("unsupported predicate operator")
        else:
            _reject(f"unsupported predicate {type(node).__name__}")

    def select(self, stmt: ast.SelectStmt) -> None:
        _only(stmt, "targetList", "fromClause", "whereClause", "groupClause",
              "havingClause", "sortClause")
        if len(stmt.fromClause or ()) != 1 or not stmt.targetList:
            _reject("expected one shop source or explicit join tree")
        self.source(stmt.fromClause[0])
        outputs = []
        for target in stmt.targetList:
            _only(target, "name", "val")
            value = target.val
            if isinstance(value, ast.ColumnRef) and isinstance(value.fields[-1], ast.A_Star):
                fields = value.fields
                if len(fields) > 1 and (len(fields) != 2 or fields[0].sval not in self.sources):
                    _reject("unknown wildcard source")
            else:
                self.value(value, aggregates=True)
            outputs.append(target.name)
        for col in stmt.groupClause or ():
            self.column(col)
        if stmt.havingClause:
            self.predicate(stmt.havingClause, aggregates=True)
        for sort in stmt.sortClause or ():
            _only(sort, "node", "sortby_dir", "sortby_nulls")
            col = sort.node
            if (isinstance(col, ast.ColumnRef) and len(col.fields) == 1
                    and isinstance(col.fields[0], ast.String)
                    and outputs.count(col.fields[0].sval) == 1):
                continue
            self.value(col, aggregates=True)

    def write(self, stmt: ast.UpdateStmt | ast.DeleteStmt) -> str:
        _only(stmt, "relation", "targetList", "whereClause")
        table = self.sources[self.table(stmt.relation)]
        if isinstance(stmt, ast.UpdateStmt):
            assigned = set()
            for item in stmt.targetList:
                _only(item, "name", "val")
                name = item.name
                if (name not in _COLUMNS[table] or name in assigned
                        or name == "id" or (table, name) in _FK):
                    _reject("unknown, repeated or key assignment")
                _literal(item.val, _COLUMNS[table][name])
                assigned.add(name)
        return table


def same_statement(left: str, right: str) -> bool:
    """Compare validated statement trees independently of comments and spacing."""
    return parse_sql(left)[0].stmt == parse_sql(right)[0].stmt


def parse_statement(query: str) -> Statement:
    if not query or "\x00" in query or len(query) > 65536:
        _reject("empty, oversized or NUL-containing SQL")
    try:
        statements = parse_sql(query)
        if len(statements) != 1:
            _reject("expected exactly one statement")
        stmt = statements[0].stmt
        scope = _Scope()
        if isinstance(stmt, ast.SelectStmt):
            scope.select(stmt)
            kind, target = "select", None
        elif isinstance(stmt, (ast.UpdateStmt, ast.DeleteStmt)):
            target = scope.write(stmt)
            kind = "update" if isinstance(stmt, ast.UpdateStmt) else "delete"
        else:
            _reject(f"unsupported statement {type(stmt).__name__}")
        if stmt.whereClause:
            scope.predicate(stmt.whereClause)
    except (ParseError, RecursionError, UnicodeError):
        _reject("invalid or excessively nested PostgreSQL syntax")
    return Statement(query, kind, tuple(scope.sources.items()), target,
                     target is not None and stmt.whereClause is None)
