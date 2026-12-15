"""Convert a plain PostgreSQL JSON plan into deterministic operation evidence."""

import json
from dataclasses import replace
from decimal import Decimal
from typing import Any

from sqlgate._compose import SandboxError
from sqlgate.plans import Node, Plan


def decode_plan(output: str, sizes: dict[str, int]) -> Plan:
    try:
        original = json.loads(output, parse_float=Decimal)
        if not isinstance(original, list) or len(original) != 1:
            raise ValueError
        nodes: list[Node] = []
        _visit(original[0]["Plan"], "0", sizes, nodes)
        return Plan(original, tuple(nodes))
    except (ValueError, KeyError, TypeError, ArithmeticError, RecursionError):
        raise SandboxError("Incomplete PostgreSQL plan") from None


def _visit(raw: dict[str, Any], path: str, sizes: dict[str, int], nodes: list[Node]) -> None:
    if not isinstance(raw, dict):
        raise ValueError
    operation, rows, cost = raw["Node Type"], raw["Plan Rows"], raw["Total Cost"]
    relation, alias = raw.get("Relation Name"), raw.get("Alias")
    children = raw.get("Plans", [])
    if (not isinstance(operation, str) or not operation
            or type(rows) is not int or rows < 0
            or type(cost) not in (int, Decimal) or not Decimal(cost).is_finite() or cost < 0
            or not isinstance(children, list)
            or (relation is not None and relation not in sizes)
            or (operation == "Seq Scan" and relation is None)
            or (alias is not None and not isinstance(alias, str))
            or ("Filter" in raw and not isinstance(raw["Filter"], str))
            or "Actual Rows" in raw):
        raise ValueError

    # Only direct join inputs count. A Materialize or Memoize between a loop
    # and a scan changes how often PostgreSQL might need to scan the table.
    index = len(nodes)
    node = Node(path, operation, rows, Decimal(cost), relation, alias,
                sizes[relation] if relation else None, "Filter" in raw)
    nodes.append(node)
    inputs = {}
    for i, child in enumerate(children):
        position = len(nodes)
        _visit(child, f"{path}.{i}", sizes, nodes)
        role = child.get("Parent Relationship")
        if role in ("Outer", "Inner"):
            if role in inputs:
                raise ValueError
            inputs[role] = position
    if operation in ("Hash Join", "Merge Join", "Nested Loop"):
        nodes[index] = replace(node, outer=inputs["Outer"], inner=inputs["Inner"])
