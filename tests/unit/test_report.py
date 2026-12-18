import json
from contextlib import contextmanager
from datetime import date
from decimal import Decimal
from importlib.metadata import PackageNotFoundError
from unittest.mock import Mock

import pytest

from sqlgate.results import Fanout, ReadResult, Source


@pytest.mark.parametrize("levels,verdict,code", [
    ([], "pass", 0), (["warn"], "warn", 0), (["block", "warn"], "block", 1),
    (["warn", "error", "block"], "incomplete", 2),
])
def test_priority(levels, verdict, code):
    from sqlgate.report import decide

    assert decide(levels) == (verdict, code)


@pytest.mark.parametrize("lookup,error,field", [
    ("version", PackageNotFoundError("private diagnostic"), "engine_version"),
    ("_fixture_revision", OSError("private diagnostic"), "fixture_revision"),
])
def test_missing_metadata_is_incomplete_before_execution(lookup, error, field, monkeypatch, capsys):
    from sqlgate import cli, report

    monkeypatch.setattr(report, lookup, Mock(side_effect=error))
    stack = Mock()
    monkeypatch.setattr(report, "sandbox", stack)
    code = cli.main(["check", "cases/product-price", "--pg-version", "16", "--json"])
    captured = capsys.readouterr()
    record = json.loads(captured.out)
    assert code == record["exit_code"] == 2
    assert record["verdict"] == "incomplete" and record[field] == "unavailable"
    assert record["findings"][0]["level"] == "error"
    assert "metadata" in record["findings"][0]["message"]
    assert "private diagnostic" not in captured.out and not captured.err
    stack.assert_not_called()


def run_read(tmp_path, monkeypatch, capsys, *, expected=None, failure=False):
    from sqlgate import cli, report

    class Worker:
        def read(self, query, *, on_plan):
            from sqlgate._explain import decode_plan

            on_plan(decode_plan(
                '[{"Plan":{"Node Type":"Aggregate","Plan Rows":12,"Total Cost":4.12}}]', {}
            ))
            return ReadResult(
                (("total", "numeric"), ("day", "date")),
                ((Decimal("140.000000000000000001"), date(2025, 1, 1)),) * 12,
                filtered=Fanout(3, (Source("o", 2, (1,)),)),
            )

    @contextmanager
    def fake(version):
        assert version == "16"
        yield Worker()
        if failure:
            raise RuntimeError("private diagnostic")

    monkeypatch.setattr(report, "sandbox", fake)
    folder = tmp_path / "case<script>\n::error::`x`"
    folder.mkdir()
    (folder / "prompt.txt").write_text("Sum paid orders.")
    (folder / "query.sql").write_text("SELECT sum(total), ordered_on FROM orders GROUP BY ordered_on")
    if expected is not None:
        (folder / "expected.json").write_text(json.dumps(expected))
    code = cli.main(["check", str(folder), "--pg-version", "16", "--json"])
    return code, json.loads(capsys.readouterr().out)


def test_missing_intent_full_evidence_and_escaped_bounded_summary(tmp_path, monkeypatch, capsys):
    from sqlgate.report import markdown, terminal

    code, record = run_read(tmp_path, monkeypatch, capsys)
    assert code == 0 and record["verdict"] == "pass"
    assert record["intent"] == "intent not verified"
    assert record["schema_version"] == 1 and record["engine_version"] and record["fixture_revision"]
    assert record["plan"]["root_cost"] == "4.12" and record["write"] == "inapplicable"
    result = record["result"]
    assert result["row_count"] == 12 and result["duplicates"] == 11
    assert len(result["rows"]) == 12
    assert result["rows"][0] == ["140.000000000000000001", "2025-01-01"]
    for summary in (markdown(record), terminal(record)):
        assert "intent not verified" in summary
        assert "\n::error" not in summary
        assert 0 < summary.count("140.000000000000000001") < 12
        assert "12" in summary and "11" in summary
    assert "<script>" not in markdown(record) and "&lt;script&gt;" in markdown(record)


def test_mismatch_preserves_diff_and_blocks(tmp_path, monkeypatch, capsys):
    expected = {"columns": [{"name": "total", "type": "numeric"},
                            {"name": "day", "type": "date"}], "rows": []}
    code, record = run_read(tmp_path, monkeypatch, capsys, expected=expected)
    assert (code, record["verdict"], record["intent"]) == (1, "block", "expectation mismatch")
    assert record["findings"][0]["code"] == "wrong_result"
    assert len(record["comparison"]["extra"]) == 12


def test_cleanup_failure_preserves_prior_findings_and_no_raw_exception(tmp_path, monkeypatch, capsys):
    expected = {"columns": [{"name": "x", "type": "integer"}], "rows": []}
    code, record = run_read(tmp_path, monkeypatch, capsys, expected=expected, failure=True)
    assert code == 2 and record["verdict"] == "incomplete"
    assert [f["level"] for f in record["findings"]] == ["block", "error"]
    assert "private diagnostic" not in json.dumps(record)
    assert "cleanup" in record["findings"][-1]["message"]


def test_failed_read_retains_plan_findings_and_escapes_alias(tmp_path, monkeypatch):
    from sqlgate import report

    class Worker:
        def read(self, query, *, on_plan):
            from sqlgate._explain import decode_plan

            on_plan(decode_plan(json.dumps([{"Plan": {
                "Node Type": "Seq Scan", "Relation Name": "orders", "Alias": "<shop>",
                "Filter": "(batch_id = 9001)", "Plan Rows": 3, "Total Cost": 100001,
            }}]), {"orders": 40000}))
            raise RuntimeError("private diagnostics")

    @contextmanager
    def fake(major):
        yield Worker()

    monkeypatch.setattr(report, "sandbox", fake)
    (tmp_path / "prompt.txt").write_text("Look up the reserved batch.")
    (tmp_path / "query.sql").write_text('SELECT id FROM orders "<shop>" WHERE batch_id=9001')
    record = report.review(tmp_path, "17")
    assert record["exit_code"] == 2
    assert record["result"] == "unavailable" and record["plan"]["root_cost"] == 100001
    assert {f["code"] for f in record["findings"]} == {"plan_cost", "selective_full_scan", "read"}
    assert "&lt;shop&gt;" in report.markdown(record)
    assert "<shop>" not in report.markdown(record)
