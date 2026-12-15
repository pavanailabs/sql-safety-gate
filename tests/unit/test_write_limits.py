import json
from contextlib import nullcontext
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest

from sqlgate import report
from sqlgate._explain import decode_plan
from sqlgate._writes import WritePreview
from sqlgate.policy import load_policy
from sqlgate.sandbox import SandboxError


@pytest.mark.parametrize("size,affected,allowed,rule,over_rows,over_percent", [
    (0, 0, 0, "percent", False, False),
    (19, 1, 0, "percent", False, True),
    (20, 1, 1, "percent", False, False),
    (21, 1, 1, "percent", False, False),
    (21, 2, 1, "percent", False, True),
    (800, 39, 40, "percent", False, False),
    (800, 40, 40, "percent", False, False),
    (800, 41, 40, "percent", False, True),
    (2000, 99, 100, "both", False, False),
    (2000, 100, 100, "both", False, False),
    (2000, 101, 100, "both", True, True),
    (2001, 101, 100, "rows", True, True),
    (40000, 100, 100, "rows", False, False),
    (40000, 101, 100, "rows", True, False),
])
def test_independent_caps(size, affected, allowed, rule, over_rows, over_percent):
    from sqlgate.policy import write_limits

    limits = write_limits(load_policy(Path("sqlgate.toml")), size, affected)
    assert limits.effective_allowance == allowed and limits.limiting_rule == rule
    assert limits.exceeds_rows is over_rows and limits.exceeds_percent is over_percent
    assert limits.affected_percent == (Decimal(affected * 100) / size if size else None)


@pytest.mark.parametrize("percent,blocked", [
    ("4.999999999999999999999999999999999", True),
    ("5.000000000000000000000000000000000", False),
    ("5.000000000000000000000000000000001", False),
])
def test_fractional_limit_is_never_rounded_for_comparison(percent, blocked):
    from sqlgate.policy import write_limits

    policy = replace(load_policy(Path("sqlgate.toml")), max_affected_rows=1,
                     max_affected_percent=Decimal(percent))
    limits = write_limits(policy, 20, 1)
    assert limits.exceeds_percent is blocked and not limits.exceeds_rows
    assert limits.effective_allowance == (0 if blocked else 1)
    assert write_limits(policy, 1000, 2).exceeds_rows


def evaluate(tmp_path, monkeypatch, actual, expected, *, query="DELETE FROM orders WHERE id=1",
             size=40000, failed=False):
    (tmp_path / "prompt.txt").write_text("Review a synthetic write.")
    (tmp_path / "query.sql").write_text(query)
    if expected is not None:
        (tmp_path / "expected.json").write_text(json.dumps({"ids": expected}))

    class Worker:
        def preview(self, sql, *, on_plan, on_impact):
            on_plan(decode_plan('[{"Plan":{"Node Type":"ModifyTable","Total Cost":12,'
                                '"Plan Rows":0}}]', {}))
            rows = tuple({"id": i} for i in actual) if actual is not None else None
            on_impact(WritePreview("orders", "delete", size, "a", size, "a", "verified",
                                   len(actual) if rows is not None else None, actual, rows))
            if failed:
                raise SandboxError("Copy removal unconfirmed")

    monkeypatch.setattr(report, "sandbox", lambda *a, **kw: nullcontext(Worker()))
    return json.loads(report.serialize(report.review(tmp_path, "16")))


@pytest.mark.parametrize("actual,expected,missing,extra", [
    ((11, 21), [21, 11], [], []),
    ((21,), [11], [11], [21]),
    ((11, 21), [11], [], [21]),
    ((11,), [11, 21], [21], []),
    ((), [], [], []),
    ((11,), [], [], [11]),
    ((), [11], [11], []),
    ((3, 4, 5, 6, 7, 8), [3, 4, 5, 6, 7, 9], [9], [8]),
])
def test_ids_are_sets_and_comparison_uses_every_row(tmp_path, monkeypatch, actual, expected,
                                                    missing, extra):
    record = evaluate(tmp_path, monkeypatch, actual, expected)
    mismatch = bool(missing or extra)
    assert record["exit_code"] == (1 if mismatch else 0)
    assert record["intent"] == ("expectation mismatch" if mismatch else "expectation matched")
    diff = record["comparison"]
    assert diff["expected_ids"] == sorted(expected)
    assert diff["missing_ids"] == missing and diff["unexpected_ids"] == extra
    assert record["write"]["rollback"] == "verified"
    for output in (report.terminal(record), report.markdown(record)):
        assert "Missing IDs" in output and "Unexpected IDs" in output


def test_missing_where_blocks_even_on_empty_table(tmp_path, monkeypatch):
    record = evaluate(tmp_path, monkeypatch, (), None, size=0,
                      query="DELETE FROM orders /* WHERE false */")
    assert record["exit_code"] == 1 and record["intent"] == "intent not verified"
    assert [f["code"] for f in record["findings"]] == ["missing_where"]
    assert record["write"]["affected_percent"] is None
    assert "undefined" in report.terminal(record)


def test_cleanup_failure_keeps_every_block(tmp_path, monkeypatch):
    record = evaluate(tmp_path, monkeypatch, tuple(range(101)), [1], size=2000, failed=True)
    assert record["exit_code"] == 2 and record["verdict"] == "incomplete"
    assert {f["code"] for f in record["findings"] if f["level"] == "block"} == {
        "max_affected_rows", "max_affected_percent", "wrong_ids",
    }
    assert record["comparison"]["unexpected_ids"][-1] == 100


def test_missing_capture_cannot_match_empty_expectation(tmp_path, monkeypatch):
    record = evaluate(tmp_path, monkeypatch, None, [])
    assert record["exit_code"] == 2 and record["intent"] == "expectation not evaluated"
    assert record["comparison"] == "unavailable"
