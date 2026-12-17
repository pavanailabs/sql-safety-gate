"""The published review must remain traceable to every frozen observation."""

from copy import deepcopy
from pathlib import Path

import pytest


def test_read_audit_preserves_types_nulls_duplicates_and_unordered_rows():
    from tools.scorecard import check_read

    expected = '{"columns":[{"name":"n","type":"numeric"}],"rows":[[1.1],[1.1],[null]]}'
    actual = dict(columns=[["n", "numeric"]], rows=[[None], ["1.10"], ["1.1"]],
                  row_count=3, duplicates=1, null_counts=[1])
    check_read(actual, expected)
    for changed in (dict(actual, duplicates=0), dict(actual, row_count=2),
                    dict(actual, columns=[["n", "text"]]), dict(actual, null_counts=[0]),
                    dict(actual, rows=[[None], ["1.1"], ["1.2"]])):
        with pytest.raises(ValueError):
            check_read(changed, expected)
    with pytest.raises(ValueError):
        check_read(actual, expected.replace('{"columns"', '{"ordered":true,"columns"'))


def test_replay_changes_are_reported_without_changing_first_verdict():
    from tools.scorecard import differences

    first = dict(case_id="example", sample="one-item", verdict="block", exit_code=1,
                 intent="expectation mismatch", comparison={"failed": True},
                 result={"row_count": 1}, plan={"root_cost": "1"}, write="inapplicable",
                 findings=[{"code": "wrong_result"}])
    replay = dict(first, verdict="pass", exit_code=0, intent="intent not verified",
                  comparison="inapplicable", findings=[])
    assert differences(first, replay, "without") == []
    assert "verdict" in differences(first, replay, "repeat")
    for field in ("result", "plan", "write"):
        assert field in differences(first, dict(replay, **{field: {}}), "without")
    assert first["verdict"] == "block"


def test_each_stack_and_case_must_have_its_own_disposal_evidence():
    from tools.scorecard import check_isolation

    audit = dict(major="16", mode="first",
                 stacks=[dict(project="a", sample="one-item", removed=True)],
                 copies=[dict(case_id="one", copy="x", project="a", sample="one-item",
                              snapshots=["digest"], removed=True)])
    reports = [dict(case_id="one", sample="one-item", write="inapplicable")]
    check_isolation(audit, reports, set(), set())
    for projects, copies in (({"a"}, set()), (set(), {"x"})):
        with pytest.raises(ValueError):
            check_isolation(audit, reports, projects, copies)
    for bad in (dict(audit, copies=[]), dict(audit, copies=audit["copies"] * 2),
                dict(audit, stacks=[dict(audit["stacks"][0], removed=False)]),
                dict(audit, copies=[dict(audit["copies"][0], project="elsewhere")])):
        with pytest.raises(ValueError):
            check_isolation(deepcopy(bad), reports, set(), set())


def test_offline_scorecards_match_published_evidence():
    from tools.scorecard import build
    from sqlgate.benchmark.__main__ import load

    root = Path("benchmark/evaluation")
    result = build(root)
    assert result == load(root / "scorecards.json")
    for major in ("16", "17"):
        for mode in ("first", "repeat", "without"):
            item = result[major][mode]
            assert len(item["verdicts"]) == 60
            assert item["score"]["flawed"] == item["score"]["clean"] == 30
            assert item["reports"] == 80 and item["verified_previews"] == 20


def test_published_timing_index_covers_each_frozen_comparison_once():
    import csv
    from io import StringIO
    from tools.scorecard import timing_index

    text = timing_index()
    rows = list(csv.DictReader(StringIO(text)))
    assert len(rows) == len({(r["major"], r["id"], r["sample"]) for r in rows}) == 160
    assert {r["major"] for r in rows} == {"16", "17"}
    assert all(r["attempt"] == "1" and r["label"] == "ubuntu-latest" for r in rows)
    assert text == Path("benchmark/evaluation/timings.csv").read_text()
