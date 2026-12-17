import json
from decimal import Decimal
from unittest.mock import Mock

import pytest


def scan(rows=100, *, kind="Seq Scan", filtered=True, table="orders"):
    node = {"Node Type": kind, "Plan Rows": rows, "Total Cost": 25,
            "Relation Name": table, "Alias": "o"}
    if filtered:
        node["Filter"] = "(batch_id = 9001)"
    return node


def join(kind, rows, outer, inner):
    return {"Node Type": kind, "Total Cost": 80, "Plan Rows": rows, "Plans": [
        {**outer, "Parent Relationship": "Outer"},
        {**inner, "Parent Relationship": "Inner"},
    ]}


def measure(node, size=10000):
    from sqlgate._explain import decode_plan

    return decode_plan(json.dumps([{"Plan": node}]), {"orders": size, "users": 5000})


def codes(node, size=10000):
    from sqlgate.plans import assess

    return [item["code"] for item in assess(measure(node, size), Decimal("100"))]


@pytest.mark.parametrize("size,rows,filtered,kind,warning", [
    (9999, 99, True, "Seq Scan", False),
    (10000, 99, True, "Seq Scan", True),
    (10000, 100, True, "Seq Scan", True),
    (10000, 101, True, "Seq Scan", False),
    (10099, 101, True, "Seq Scan", False),
    (10000, 1, False, "Seq Scan", False),
    (10000, 1, True, "Index Scan", False),
])
def test_selective_scan_needs_real_table_size_and_filter(size, rows, filtered, kind, warning):
    assert codes(scan(rows, kind=kind, filtered=filtered), size) == (
        ["selective_full_scan"] if warning else [])


@pytest.mark.parametrize("kind", ["Merge Join", "Hash Join", "Nested Loop"])
@pytest.mark.parametrize("left,right,rows,warning", [
    (998, 999, 9999, False), (998, 999, 10000, True),
    (1000, 200, 10000, False), (200, 1000, 10000, False),
    (1000, 200, 10001, True), (1001, 200, 10001, False),
])
def test_join_expansion_uses_larger_direct_input(kind, left, right, rows, warning):
    node = join(kind, rows, scan(left, filtered=False), scan(right, table="users"))
    assert codes(node) == (["join_expansion"] if warning else [])


@pytest.mark.parametrize("outer,size,direct,warning", [
    (99, 10000, True, False), (100, 9999, True, False),
    (100, 10000, True, True), (101, 10001, True, True),
    (100, 10000, False, False),
])
def test_repeated_scan_requires_a_direct_inner_scan(outer, size, direct, warning):
    inner = scan(3, filtered=False)
    if not direct:
        inner = {"Node Type": "Materialize", "Total Cost": 26, "Plan Rows": 3,
                 "Plans": [{**inner, "Parent Relationship": "Outer"}]}
    node = join("Nested Loop", 10, scan(outer, table="users"), inner)
    node["Plans"].reverse()  # Follow PostgreSQL's input labels.
    assert codes(node, size) == (["repeated_scan"] if warning else [])


@pytest.mark.parametrize("limit,blocked", [("80.01", False), ("80", False), ("79.99", True)])
def test_cost_uses_only_root_and_preserves_each_warning(limit, blocked):
    from sqlgate.plans import assess

    node = join("Nested Loop", 20000, scan(100, table="users"), scan())
    plan = measure(node)
    findings = assess(plan, Decimal(limit))
    assert plan.root_cost == 80
    assert [f["code"] for f in findings if f["level"] == "block"] == (
        ["plan_cost"] if blocked else [])
    warnings = [f for f in findings if f["level"] == "warn"]
    assert {f["code"] for f in warnings} == {
        "repeated_scan", "selective_full_scan", "join_expansion",
    }
    assert all(f["path"] and f["message"] for f in findings)
    assert any("orders" in f["message"] and "10000" in f["message"] for f in warnings)
    assert plan.original == [{"Plan": node}]
    assert len(plan.nodes) == 3 and plan.nodes[0].estimated_rows == 20000


@pytest.mark.parametrize("raw", [
    "", "[]", '[{"Plan": {}}]', '[{"Plan": null}]', '[{"Plan": {}}, {"Plan": {}}]',
    json.dumps([{"Plan": {**scan(), "Total Cost": -1}}]),
    json.dumps([{"Plan": {**scan(), "Plan Rows": True}}]),
    json.dumps([{"Plan": {**scan(), "Total Cost": float("nan")}}]),
    json.dumps([{"Plan": {**scan(), "Plans": [None]}}]),
    json.dumps([{"Plan": scan(table="missing")}]),
    json.dumps([{"Plan": {"Node Type": "Nested Loop", "Plan Rows": 1, "Total Cost": 1}}]),
])
def test_bad_plans_never_become_a_pass(raw):
    from sqlgate._explain import decode_plan
    from sqlgate.sandbox import SandboxError

    with pytest.raises(SandboxError, match="plan"):
        decode_plan(raw, {"orders": 10000})


def test_incomplete_plan_stops_worker_before_candidate_execution(monkeypatch):
    from sqlgate.sandbox import Case, SandboxError, Stack

    stack = Stack("16", "orders-0")
    case = Case("case_" + "a" * 32, "sqlgate", [], True, False, (1, 0, 0, 0, 0, 0), ())
    monkeypatch.setattr(stack, "_clone", Mock(return_value=case))
    monkeypatch.setattr(stack, "_drop", Mock())
    monkeypatch.setattr(stack, "close", Mock())
    worker = Mock(return_value="[]")
    monkeypatch.setattr(stack, "_worker", worker)
    with pytest.raises(SandboxError, match="plan"):
        stack.read("SELECT id FROM orders", on_plan=Mock())
    worker.assert_called_once()
    assert worker.call_args.args[0] == case.database


def test_example_case_uses_the_unindexed_batch_filter():
    from pathlib import Path
    from sqlgate.inputs import load_review

    case = load_review(Path("cases/batch-count"), Path("sqlgate.toml"))
    assert case.expected is None
    assert case.statement.kind == "select" and case.statement.sources == (("orders", "orders"),)
    assert "batch_id = 9001" in case.statement.sql


@pytest.mark.parametrize("cost,blocked", [(13648.99, False), (13649, False), (13649.01, True)])
def test_calibrated_boundary_keeps_scan_warning(cost, blocked):
    from pathlib import Path
    from sqlgate.plans import assess
    from sqlgate.policy import load_policy

    limit = load_policy(Path("sqlgate.toml")).max_total_cost
    findings = assess(measure({**scan(), "Total Cost": cost}), limit)
    assert [f["code"] for f in findings if f["level"] == "warn"] == ["selective_full_scan"]
    assert [f["code"] for f in findings if f["level"] == "block"] == (
        ["plan_cost"] if blocked else [])
