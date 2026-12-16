"""Exercise the optional third calculation on invented practice rows only."""

from contextlib import contextmanager
from copy import deepcopy
import json
from types import SimpleNamespace

import pytest

from sqlgate.benchmark import references
from sqlgate.benchmark.timing import digest
from sqlgate.benchmark.verify import verify
from sqlgate.results import ReadResult
from sqlgate.shop import build_shop


def count_products(shop):
    return ReadResult((("n", "bigint"),), ((len(shop.products),),))


def wrong_count(shop):
    return ReadResult((("n", "bigint"),), ((0,),))


@pytest.fixture
def practice(monkeypatch):
    from sqlgate.benchmark import crosscheck as cc

    task = dict(pair="trial", family="result", task="Practice product count",
                samples=["one-item", "multi-item"], case_ids=["trial-a", "trial-b"],
                columns=[["n", "bigint"]], ordered=False)
    pair = dict(task=task, references=[
        dict(sql="SELECT count(*) AS n FROM products", session="primary", hand_written=True),
        dict(sql="SELECT count(id) AS n FROM products", session="second")])
    shop = build_shop("orders-19")
    monkeypatch.setattr(cc, "build_shop", lambda sample: deepcopy(shop))
    monkeypatch.setattr(cc, "tasks", lambda: {"trial": task})
    monkeypatch.setitem(cc.APPROVED, "trial", cc.Approval(
        digest(task), "calculator", "practice decision", "limited SQL", count_products))

    @contextmanager
    def sandbox(major, *, sample, previews):
        @contextmanager
        def case():
            counts, digests = cc.fingerprints(shop)
            yield SimpleNamespace(counts=counts, digests=digests)
        yield SimpleNamespace(case=case, read=lambda sql: count_products(shop))

    monkeypatch.setattr(references, "sandbox", sandbox)
    return pair


def collected(pair):
    report = references.collect([pair], "grader", "practice verifier")
    record = report["pairs"]["trial"]
    assert report["status"] == "agreement"
    return dict(record, **pair["task"], id="trial-a",
                candidate=dict(sql="SELECT count(id) AS n FROM users", session="candidate"))


def test_three_way_collection_and_admission(practice):
    case = collected(practice)
    assert len(case["python_check"]["runs"]) == 4
    verify(case, "agreement")


@pytest.mark.parametrize("problem", ["missing", "sample", "input", "source", "fixture",
                                     "dependency", "author", "candidate", "wrong", "task",
                                     "sql", "write", "unapproved", "grader", "pair"])
def test_bad_python_evidence(practice, problem, monkeypatch):
    from sqlgate.benchmark import crosscheck as cc
    case = collected(practice)
    check = case["python_check"]
    runs = check["runs"]
    key = "17/one-item"
    if problem == "missing":
        del case["python_check"]
    elif problem == "sample":
        del runs[key]
    elif problem == "input":
        runs[key]["input_digest"] = "0" * 64
    elif problem == "wrong":
        runs[key]["answer"] = runs[key]["answer"].replace("[1]", "[2]")
    elif problem == "candidate":
        case["candidate"]["session"] = " calculator "
    elif problem == "grader":
        case["grader"] = "calculator"
    elif problem == "task":
        case["task"] = "other task"
    elif problem == "sql":
        case["references"][0]["sql"] = "SELECT count(*) AS n FROM users"
    elif problem == "write":
        case["family"] = "write"
    elif problem == "unapproved":
        monkeypatch.delitem(cc.APPROVED, "trial")
    elif problem == "pair":
        case["pair"] = "other"
    else:
        assert problem in check
        check[problem] = "stale"
    with pytest.raises(ValueError):
        verify(case, "agreement")


def test_dispute_preserved_even_when_both_sql_outputs_agree(practice, tmp_path, monkeypatch):
    from dataclasses import replace
    from sqlgate.benchmark import crosscheck as cc
    monkeypatch.setitem(cc.APPROVED, "trial", replace(cc.APPROVED["trial"], calculate=wrong_count))
    path = tmp_path / "trial.json"
    references.save([practice], "grader", "fixture comparator", path)
    report = json.loads(path.read_text())
    record = report["pairs"]["trial"]
    assert report["status"] == "disputed" and report["disputed"] == ["trial-a", "trial-b"]
    assert len(record["conflicts"]) == 4
    assert len(record["python_check"]["runs"]) == 4
    assert all(a == b for a, b in record["outputs"].values())


@pytest.mark.parametrize("problem", ["primary", "second", "grader", "stale", "copy"])
def test_fail_closed_before_claiming_agreement(practice, problem, monkeypatch):
    from dataclasses import replace
    from sqlgate.benchmark import crosscheck as cc
    if problem == "copy":
        monkeypatch.setattr(cc, "build_shop", lambda sample: build_shop("orders-20"))
    elif problem == "stale":
        practice["task"]["ordered"] = True
    else:
        monkeypatch.setitem(cc.APPROVED, "trial", replace(cc.APPROVED["trial"], author=problem))
    with pytest.raises(ValueError):
        references.collect([practice], "grader", "practice")


def test_unregistered_python_claim_cannot_be_ignored():
    answer = references.encode_rows(count_products(build_shop("orders-19")), ordered=False)
    case = dict(pair="practice", family="plan", samples=["multi-item"], grader="grader",
                verifier="practice", method="test", python_check={},
                references=[dict(sql="SELECT count(*) AS n FROM products", session="a"),
                            dict(sql="SELECT count(id) AS n FROM products", session="b")],
                candidate=dict(sql="SELECT count(id) AS n FROM users", session="writer"),
                outputs={v + "/multi-item": [answer, answer] for v in ("16", "17")})
    with pytest.raises(ValueError):
        verify(case, "agreement")
