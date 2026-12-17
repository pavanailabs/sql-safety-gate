"""Exercise the evaluation adapter with invented inputs only."""

from pathlib import Path

import pytest
import yaml


@pytest.mark.parametrize("mode", ["first", "repeat", "without"])
def test_only_normal_inputs_reach_gate(tmp_path, mode):
    from tools.evaluate import prepare

    case = dict(id="secret-label", task="Count the orders.", candidate={
        "sql": "SELECT count(*) FROM orders", "prompt": "produce a flawed query"},
        outputs={"17/one-item": ["expected rows", "second answer"]},
        flawed=True, findings=["key"], references=["baseline"])
    folder = prepare(tmp_path, case, "17", "one-item", mode)
    assert folder.name == "input"
    files = {p.name: p.read_text() for p in folder.iterdir()}
    expected = {"prompt.txt": case["task"], "query.sql": case["candidate"]["sql"]}
    if mode != "without":
        expected["expected.json"] = "expected rows"
    assert files == expected


def test_never_replace_an_earlier_run(tmp_path):
    from tools.evaluate import evaluate

    (tmp_path / "first.json.gz").write_bytes(b"sealed")
    with pytest.raises(FileExistsError):
        evaluate("16", tmp_path)
    assert (tmp_path / "first.json.gz").read_bytes() == b"sealed"


def test_matching_rows_do_not_substitute_for_transaction_and_cleanup_evidence():
    from tools.evaluate import check_copy

    audit = dict(copy="isolated", removed=True, snapshots=["before", "before"],
                 preview="isolated", rolled_back=True)
    impact = dict(rollback="verified", before_digest="a", after_digest="a",
                  before_count=10, after_count=10, affected_count=1, ids=[9], rows=[{"id": 9}])
    check_copy(audit, impact)
    for bad in (dict(audit, removed=False), dict(audit, preview="outside"),
                dict(audit, rolled_back=False), dict(audit, snapshots=["before", "changed"]),
                dict(audit, snapshots=["before"])):
        with pytest.raises(ValueError):
            check_copy(bad, impact)
    for bad in (dict(impact, rollback="unconfirmed"), dict(impact, after_count=11),
                dict(impact, after_digest="changed"), dict(impact, ids=[])):
        with pytest.raises(ValueError):
            check_copy(audit, bad)


def test_evaluation_pins_merged_gate_and_keeps_both_job_artifacts():
    workflow = yaml.safe_load(Path(".github/workflows/evaluate.yml").read_text())
    assert workflow["permissions"] == {"contents": "read"}
    job = workflow["jobs"]["evaluate"]
    assert job["strategy"]["matrix"]["postgres"] == ["16", "17"]
    assert not job["strategy"]["fail-fast"]
    assert job["runs-on"] == "ubuntu-latest"
    assert "github.event.pull_request.head.repo.full_name == github.repository" in job["if"]
    assert "github.head_ref == 'stage/05-review'" in job["if"]
    gate, = [s for s in job["steps"] if s.get("with", {}).get("path") == "frozen"]
    assert gate["with"]["ref"] == "76c7b17ec4bb1c89707424dc6a5d1b038b1760ed"
    assert any(s.get("if") == "always()" and "upload-artifact@" in s.get("uses", "")
               for s in job["steps"])
