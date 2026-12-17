"""Reproduce the published control costs without executing benchmark SQL."""

from decimal import Decimal
from hashlib import sha256
from math import ceil
from pathlib import Path

from sqlgate.benchmark.__main__ import load
from sqlgate.benchmark.verify import calibrate
from sqlgate.policy import load_policy

BENCHMARK = Path("benchmark")
EVIDENCE = BENCHMARK / "calibration"
MERGE = "96d514c8a801bda6db2d48a58736f84870dadeec"
ARTIFACTS = {
    "16": "f40004938fc26af42b23f1011d3898d7cf64769584490a520c75a846069e9f3b",
    "17": "e8d6ef20eff9d0cf74a7a2e94c6f5da8f02a4aed6fe0f6c5ebd689d50447ee9d",
}


def test_published_calibration_matches_policy_and_all_control_samples():
    manifest = load(BENCHMARK / "manifest.json")
    lock = load(BENCHMARK / "lock.json")
    expected = {(c["id"], sample) for c in manifest["cases"] if not c["flawed"]
                for sample in c["samples"]}
    runs = []
    for major in ("16", "17"):
        path = EVIDENCE / f"times-{major}.json"
        assert sha256(path.read_bytes()).hexdigest() == ARTIFACTS[major]
        rows = load(path)
        assert len(rows) == len(expected) == 40
        assert {(row["id"], row["sample"]) for row in rows} == expected
        for row in rows:
            runner = row["runner"]
            assert runner["major"] == major and runner["job"] == f"measure-{major}"
            assert runner["commit"] == runner["workflow"] == MERGE
            assert runner["attempt"] == "1"
            assert runner["run_url"] == "https://github.com/pavanailabs/sql-safety-gate/actions/runs/50095477419"
        runs.extend(rows)
    result = calibrate(manifest, lock, runs)
    assert result == load(EVIDENCE / "summary.json")
    limit = load_policy(Path("sqlgate.toml")).max_total_cost
    costs = [Decimal(row["candidate_cost"]) for row in runs]
    assert limit == result["max_total_cost"] == ceil(10 * max(costs))
    assert all(cost <= limit for cost in costs)
