import json
from contextlib import contextmanager
from datetime import date
from decimal import Decimal

import pytest

from sqlgate.results import Fanout, ReadResult, Source


@pytest.mark.parametrize("levels,verdict,code", [
    ([], "pass", 0), (["warn"], "warn", 0), (["block", "warn"], "block", 1),
    (["warn", "error", "block"], "incomplete", 2),
])
def test_priority(levels, verdict, code):
    from sqlgate.report import decide

    assert decide(levels) == (verdict, code)


def run_read(tmp_path, monkeypatch, capsys, *, expected=None, failure=False):
    from sqlgate import cli, report

    class Worker:
        def read(self, query):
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
    assert record["plan"] == "unavailable" and record["write"] == "inapplicable"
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
