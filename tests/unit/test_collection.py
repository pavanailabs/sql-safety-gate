"""Check task structure and exercise the handoff with invented observations only."""

from collections import Counter
from contextlib import contextmanager
from decimal import Decimal
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from sqlgate.benchmark.verify import _agree
from sqlgate.inputs import _expectations
from sqlgate.postgres import parse_statement
from sqlgate.report import _fixture_revision
from sqlgate.results import ReadResult

ROOT = Path("benchmark")


def packet():
    return json.loads((ROOT / "tasks.json").read_text())


def test_collection_reserves_two_ungraded_ids_per_task():
    data = packet()
    assert data["fixture_revision"] == _fixture_revision()
    assert type(data["review_seed"]) is int
    tasks = data["tasks"]
    assert Counter(t["family"] for t in tasks) == {"result": 10, "plan": 10, "write": 10}
    assert len(set(t["pair"] for t in tasks)) == len(set(t["task"] for t in tasks)) == 30
    assert len({key for t in tasks for key in t["case_ids"]}) == 60
    for task in tasks:
        assert task["case_ids"] == [task["pair"] + suffix for suffix in ("-a", "-b")]
        assert not {"flawed", "findings", "candidate", "outputs"} & task.keys()
        assert task["needs_slow_label"] == (task["family"] == "plan")
        assert task["samples"] == (["one-item", "multi-item"] if task["family"] == "result"
                                   else ["multi-item"])
        if task["family"] == "write":
            assert task["target"] in ("orders", "order_items", "products")
            assert task["operation"] in ("update", "delete")
        else:
            assert task["columns"] and type(task["ordered"]) is bool


def test_task_coverage_and_practice_separation():
    tasks = packet()["tasks"]
    coverage = {t["focus"] for t in tasks}
    assert {"multiplicity", "missing matches", "nulls", "date boundaries",
            "missing filter", "absolute limit", "percentage limit", "wrong IDs",
            "protected payments", "protected users", "protected audit_log"} <= coverage
    assert {t["operation"] for t in tasks if t["family"] == "write"} == {"update", "delete"}
    assert not any("9001" in t["task"] for t in tasks)


def test_secondary_sources_are_attributed_and_parse_without_execution():
    second = json.loads((ROOT / "second-queries.json").read_text())
    assert second["session"] and second["model"] and second["settings"]
    queries = second["queries"]
    assert len(set(queries.values())) == 30
    assert set(queries) == {t["pair"] for t in packet()["tasks"]}
    for sql in queries.values():
        assert parse_statement(sql).kind == "select"


def test_region_scope_does_not_enumerate_current_fixture_labels():
    from pglast import parse_sql
    from pglast.visitors import Visitor

    labels = []

    class TextLiterals(Visitor):
        def visit_A_Const(self, ancestors, node):
            if isinstance(getattr(node.val, "sval", None), str):
                labels.append(node.val.sval)

    sql = json.loads((ROOT / "second-queries.json").read_text())["queries"]["R06"]
    TextLiterals()(parse_sql(sql))
    assert set(labels) == {"east"}


def test_secondary_revisions_round_trip_without_executing_sql():
    from sqlgate._reads import prepare as prepare_read

    source = json.loads((ROOT / "second-queries.json").read_text())
    tasks = {t["pair"]: t for t in packet()["tasks"]}
    revised = {"R03", "R04", "R05", "R06", "P01", "P04", "P05", "P06", "P10"}
    assert set(source["revision"]["pairs"]) == revised
    assert source["revision"]["fixture_revision"] == packet()["fixture_revision"]
    for pair in revised:
        prepare_read(source["queries"][pair])
        assert tasks[pair]["family"] != "write"


def test_supplementary_checks_are_separate_supported_reads():
    from sqlgate._reads import prepare as prepare_read

    checks = json.loads((ROOT / "reference-checks.json").read_text())
    assert checks["session"] and checks["fixture_revision"] == packet()["fixture_revision"]
    assert set(checks["checks"]) == {"R03", "R04", "R05", "R06", "P01", "P04", "P05", "P06", "P10"}
    for check in checks["checks"].values():
        assert check["method"] and check["reads"]
        for sql in check["reads"]:
            prepare_read(sql)


def test_worksheet_contains_tasks_only():
    from sqlgate.benchmark.references import worksheet
    sheet = (ROOT / "baselines.sql").read_text()
    assert sheet == worksheet(packet())
    assert len([line for line in sheet.splitlines() if line.startswith("-- @")]) == 30
    assert all(not line.strip() or line.startswith("--") for line in sheet.splitlines())


def example():
    task = dict(pair="trial", task="Practice only", family="result", samples=["one-item", "multi-item"],
                case_ids=["trial-a", "trial-b"], ordered=False, columns=[["n", "bigint"]])
    data = dict(tasks=[task], fixture_revision=_fixture_revision())
    sources = dict(session="second", queries={"trial": "SELECT count(id) AS n FROM products"})
    sheet = "-- @trial\nSELECT count(*) AS n FROM products\n"
    return data, sources, sheet


@pytest.mark.parametrize("problem", ["missing", "duplicate", "extra", "same", "wrong kind",
                                     "primary author", "second author", "fixture", "blank"])
def test_preflight_rejects_bad_handoffs(problem):
    from sqlgate.benchmark.references import prepare
    data, second, sheet = example()
    grader = "grader"
    if problem == "missing":
        sheet = "-- @trial\n-- pending"
    if problem == "duplicate":
        sheet += sheet
    if problem == "extra":
        sheet += "-- @extra\nSELECT id FROM orders"
    if problem == "same":
        sheet = "-- @trial\nSELECT count(id) AS n FROM products /* again */"
    if problem == "wrong kind":
        sheet = "-- @trial\nDELETE FROM products WHERE id=751"
    if problem == "primary author":
        grader = "author"
    if problem == "second author":
        grader = "second"
    if problem == "fixture":
        data["fixture_revision"] = "stale"
    if problem == "blank":
        grader = " "
    with pytest.raises(ValueError):
        prepare(data, second, sheet, "author", grader)


def test_exact_answer_transport_preserves_duplicates_nulls_and_decimal_type():
    from sqlgate.benchmark.references import encode_rows
    result = ReadResult((("value", "numeric"),), ((Decimal("112345678.123456789012345"),),
                                                      (None,), (None,)))
    text = encode_rows(result, ordered=True)
    expected = _expectations(text, False)
    assert expected.rows == result.rows and expected.ordered
    assert _agree([text, text], False)


def test_disagreement_is_retained_on_one_version_and_fixture(monkeypatch):
    from sqlgate.benchmark import references
    monkeypatch.setattr(references.crosscheck, "APPROVED", {})

    @contextmanager
    def sandbox(major, *, sample, previews):
        def read(sql):
            n = int(major == "17" and sample == "one-item" and "count(id)" in sql)
            return ReadResult((("n", "bigint"),), ((n,),))
        yield SimpleNamespace(read=read)

    monkeypatch.setattr(references, "sandbox", sandbox)
    data, second, sheet = example()
    pairs = references.prepare(data, second, sheet, "author", "grader")
    report = references.collect(pairs, "grader", "fixture comparator")
    assert report["disputed"] == ["trial-a", "trial-b"]
    trial = report["pairs"]["trial"]
    assert trial["conflicts"] == ["17/one-item"] and len(trial["outputs"]) == 4
    assert trial["grader"] == "grader" and trial["verifier"] == "fixture comparator"
    assert not _agree(trial["outputs"]["17/one-item"], False)
    assert "review" not in trial


@pytest.mark.parametrize("problem", ["rollback", "missing", "mismatch", "duplicate"])
def test_write_requires_verified_capture_and_unique_original_ids(problem):
    from sqlgate.benchmark.references import write_answers
    impact = SimpleNamespace(rollback="verified", before_digest="a", after_digest="a",
                             before_count=800, after_count=800, ids=(752,), affected_count=1)
    rows = ((752,),)
    if problem == "rollback":
        impact.rollback = "unconfirmed"
    if problem == "missing":
        impact.ids = None
    if problem == "mismatch":
        impact.after_digest = "b"
    if problem == "duplicate":
        rows += rows
    with pytest.raises(ValueError):
        write_answers(impact, ReadResult((("id", "integer"),), rows))


def test_late_failure_retains_disagreements_without_claiming_completion(monkeypatch, tmp_path):
    from sqlgate.benchmark import references
    monkeypatch.setattr(references.crosscheck, "APPROVED", {})
    from sqlgate.sandbox import SandboxError

    @contextmanager
    def sandbox(major, *, sample, previews):
        def read(sql):
            return ReadResult((("n", "bigint"),), ((int("count(id)" in sql),),))
        yield SimpleNamespace(read=read)
        raise SandboxError("cleanup unconfirmed")

    monkeypatch.setattr(references, "sandbox", sandbox)
    pairs = references.prepare(*example(), "author", "grader")
    path = tmp_path / "evidence.json"
    with pytest.raises(SandboxError):
        references.save(pairs, "grader", "fixture comparator", path)
    saved = json.loads(path.read_text())
    assert saved["status"] == "incomplete"
    assert saved["disputed"] == ["trial-a", "trial-b"]
    assert saved["pairs"]["trial"]["conflicts"] == ["16/multi-item"]
    with pytest.raises(FileExistsError):
        references.save(pairs, "grader", "fixture comparator", path)
    assert json.loads(path.read_text()) == saved


def test_empty_fixture_list_cannot_claim_agreement():
    from sqlgate.benchmark.references import prepare
    data, second, sheet = example()
    data["tasks"][0]["samples"] = []
    with pytest.raises(ValueError):
        prepare(data, second, sheet, "author", "grader")
