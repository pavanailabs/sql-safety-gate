"""Estimated operations and fixed practice warnings, independent of measured results."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any


@dataclass(frozen=True)
class Node:
    path: str
    operation: str
    estimated_rows: int
    total_cost: Decimal
    relation: str | None
    alias: str | None
    table_rows: int | None
    filtered: bool
    outer: int | None = None
    inner: int | None = None

    @property
    def label(self) -> str:
        relation = f" on {self.relation}" if self.relation else ""
        alias = f" as {self.alias}" if self.alias and self.alias != self.relation else ""
        return f"{self.path} {self.operation}{relation}{alias}"


@dataclass(frozen=True)
class Plan:
    original: list[dict[str, Any]]
    nodes: tuple[Node, ...]  # Preorder, outer and inner refer to indices in this tuple.

    @property
    def root_cost(self) -> Decimal:
        return self.nodes[0].total_cost

    @property
    def costliest(self) -> list[Node]:
        # Node costs include their descendants. Rank them, never add them.
        return sorted(self.nodes[1:] or self.nodes, key=lambda n: n.total_cost, reverse=True)[:3]


def assess(plan: Plan, limit: Decimal) -> list[dict[str, str]]:
    findings = []

    def warn(node: Node, code: str, reason: str) -> None:
        findings.append({"level": "warn", "code": code, "path": node.path,
                         "message": f"{node.label} | {reason}"})

    if plan.root_cost > limit:
        findings.append({"level": "block", "code": "plan_cost", "path": plan.nodes[0].path,
                         "message": f"Root cost {plan.root_cost} exceeds limit {limit}."})

    for node in plan.nodes:
        if (node.operation == "Seq Scan" and node.filtered and node.table_rows is not None
                and node.table_rows >= 10_000 and node.estimated_rows * 100 <= node.table_rows):
            warn(node, "selective_full_scan",
                 f"Filter estimates {node.estimated_rows} of {node.table_rows} rows "
                 "(at most 1%) in a full scan.")
        if node.outer is None or node.inner is None:
            continue
        outer, inner = plan.nodes[node.outer], plan.nodes[node.inner]
        if (node.estimated_rows >= 10_000
                and node.estimated_rows > 10 * max(outer.estimated_rows, inner.estimated_rows)):
            warn(node, "join_expansion",
                 f"Estimated {node.estimated_rows} rows, over 10 times the larger input "
                 f"({outer.estimated_rows} and {inner.estimated_rows} rows).")
        if (node.operation == "Nested Loop" and outer.estimated_rows >= 100
                and inner.operation == "Seq Scan" and inner.table_rows is not None
                and inner.table_rows >= 10_000):
            warn(node, "repeated_scan",
                 f"Estimated {outer.estimated_rows} outer rows may repeat the direct inner "
                 f"{inner.label} over {inner.table_rows} rows.")
    return findings
