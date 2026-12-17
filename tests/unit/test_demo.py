"""Keep the rehearsed synthetic changes runnable with the reviewed CLI."""

from pathlib import Path

import pytest

from sqlgate.inputs import load_review

CASES = ("product-price", "paid-revenue", "batch-size", "cancel-overdue")


@pytest.mark.parametrize("name", CASES)
def test_demo_cases_are_supported_on_the_synthetic_shop(name):
    review = load_review(Path("cases") / name, Path("sqlgate.toml"))
    assert review.prompt.strip()
    assert review.statement.kind == ("update" if name == "cancel-overdue" else "select")
    if name == "cancel-overdue":
        assert review.statement.target == "orders"
        assert not review.statement.missing_where


@pytest.mark.parametrize("name,answer", list(zip(CASES, (20, 100, 3, 11), strict=True)))
def test_demo_expectations_pin_the_business_answers(name, answer):
    from sqlgate.inputs import ExpectedIDs, ExpectedRows

    expected = load_review(Path("cases") / name, Path("sqlgate.toml")).expected
    if name == "cancel-overdue":
        assert isinstance(expected, ExpectedIDs) and expected.ids == {answer}
    else:
        assert isinstance(expected, ExpectedRows) and expected.rows == ((answer,),)


@pytest.mark.parametrize("major", ["16", "17"])
@pytest.mark.parametrize("mode", ["without", "expected", "fixed"])
def test_preserved_demo_reports(tmp_path, major, mode):
    from tools.demo import prepare, saved

    for name in CASES:
        folder = prepare(tmp_path, name, mode)
        review = load_review(folder, Path("sqlgate.toml"))
        assert (review.expected is None) == (mode == "without")
        record = saved(major, mode, name)
        assert record["case_id"] == name and record["pg_version"] == major
        assert record["policy_digest"] == review.policy.digest
        block = mode == "expected" and name in ("paid-revenue", "cancel-overdue")
        assert record["exit_code"] == int(block)
        assert (record["verdict"] == "block") == block
        assert (record["intent"] == "intent not verified") == (mode == "without")
        if name == "product-price":
            assert record["verdict"] == "pass" and record["result"]["rows"] == [["20.00"]]
        elif name == "batch-size":
            assert record["verdict"] == "warn" and record["result"]["rows"] == [[3]]
            assert record["findings"][0]["code"] == "selective_full_scan"
        elif name == "paid-revenue":
            assert record["result"]["rows"] == [["100.00" if mode == "fixed" else "140.00"]]
            if block:
                assert record["comparison"]["missing"] == [["100.00"]]
                assert record["comparison"]["extra"] == [["140.00"]]
        else:
            impact = record["write"]
            assert impact["ids"] == ([11] if mode == "fixed" else [11, 21])
            assert impact["rollback"] == "verified"
            assert impact["before_count"] == impact["after_count"] == 40000
            assert impact["before_digest"] == impact["after_digest"]
            if block:
                assert record["comparison"]["unexpected_ids"] == [21]


def test_live_rehearsal_rejects_report_or_exit_drift(monkeypatch):
    from subprocess import CompletedProcess
    from tools import demo

    record = {"case_id": "example", "exit_code": 0}
    for code, text in [(1, '{"case_id":"example","exit_code":0}'), (0, '{}')]:
        monkeypatch.setattr(demo.subprocess, "run",
                            lambda *args, **kwargs: CompletedProcess([], code, stdout=text))
        with pytest.raises(ValueError):
            demo.run(Path("example"), "16", record)
