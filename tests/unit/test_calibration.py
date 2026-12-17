"""Reproduce the published control costs without executing benchmark SQL."""

from decimal import Decimal
from math import ceil
from pathlib import Path

from sqlgate.benchmark.__main__ import load
from sqlgate.benchmark.verify import calibrate
from sqlgate.policy import load_policy

BENCHMARK = Path("benchmark")
EVIDENCE = BENCHMARK / "calibration"


def test_published_calibration_matches_policy_and_all_control_samples():
    manifest = load(BENCHMARK / "manifest.json")
    lock = load(BENCHMARK / "lock.json")
    expected = {(c["id"], sample) for c in manifest["cases"] if not c["flawed"]
                for sample in c["samples"]}
    runs = []
    for major in ("16", "17"):
        rows = load(EVIDENCE / f"times-{major}.json")
        assert len(rows) == len(expected) == 40
        assert {(row["id"], row["sample"]) for row in rows} == expected
        for row in rows:
            runner = row["runner"]
            assert runner["major"] == major and runner["job"] == f"measure-{major}"
            assert runner["attempt"] == "1"
            assert runner["run_url"] == "https://github.com/pavanailabs/sql-safety-gate/actions/runs/50095477419"
        runs.extend(rows)
    result = calibrate(manifest, lock, runs)
    assert result == load(EVIDENCE / "summary.json")
    limit = load_policy(Path("sqlgate.toml")).max_total_cost
    costs = [Decimal(row["candidate_cost"]) for row in runs]
    assert limit == result["max_total_cost"] == ceil(10 * max(costs))
    assert all(cost <= limit for cost in costs)
