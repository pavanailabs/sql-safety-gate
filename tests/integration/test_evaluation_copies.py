"""Real practice cases only. Never run a scored case in the test suite."""

import gzip
import json
from pathlib import Path


def test_fresh_samples_and_verified_rollback(pg_version, postgres_version, tmp_path):
    from tools.evaluate import run_mode

    assert postgres_version.startswith(f"postgres (PostgreSQL) {pg_version}.")
    read = dict(id="read", task="Count orders in batch 9001.", samples=["one-item", "multi-item"],
                candidate={"sql": Path("cases/batch-count/query.sql").read_text()})
    write = dict(id="write", task="Delete one draft order.", samples=["multi-item"],
                 candidate={"sql": "DELETE FROM orders WHERE id = 40000"})
    run_mode(pg_version, "without", [read, write], tmp_path)
    with gzip.open(tmp_path / "without.json.gz", "rt") as stream:
        reports = json.load(stream)
    assert len(reports) == 3
    assert all(r["intent"] == "intent not verified" and r["exit_code"] == 0 for r in reports)
    assert {(r["case_id"], r["sample"]) for r in reports} == {
        ("read", "one-item"), ("read", "multi-item"), ("write", "multi-item")}
    audit = json.loads((tmp_path / "without-audit.json").read_text())
    assert len(audit["stacks"]) == 2 and all(s["removed"] for s in audit["stacks"])
    assert len({r["copy"] for r in audit["copies"] if r["removed"]}) == 3
    preview, = [r for r in audit["copies"] if r["case_id"] == "write"]
    assert preview["preview"] == preview["copy"] and preview["rolled_back"]
    before, after = preview["snapshots"]
    assert before == after
