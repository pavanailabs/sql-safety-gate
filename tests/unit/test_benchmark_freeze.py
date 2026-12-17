"""Reproduce the two-run freeze and the historical proposal offline without running any candidate SQL."""

from hashlib import sha256
from pathlib import Path

from sqlgate.benchmark.__main__ import load
from sqlgate.benchmark.verify import confirm, freeze

BENCHMARK = Path("benchmark")
RUN = "https://github.com/pavanailabs/sql-safety-gate/actions/runs/50070392684"
MEASURED_COMMIT = "37c96a70e4f10c64ce0e712700a7c0329a836b3d"
ARCHIVE = Path("benchmark/history/50026089744")
ARCHIVED_COMMIT = "547e9e8559d5d14ac8df3662ef72ce0abc3c7f84"
ARCHIVED_RUN = "https://github.com/pavanailabs/sql-safety-gate/actions/runs/50026089744"


def test_original_hosted_artifacts_and_scorer():
    # The lock hashes parsed JSON. Also preserve the exact hosted files and scoring rules.
    files = {
        "benchmark/history/50026089744/times-16.json": "0b6bfe0ff63d203922157ba625dd05514270c3c3c6ceb79fb8606cd647aa8474",
        "benchmark/history/50026089744/times-17.json": "f5bf5a208a27ea488c3261381f9d275dfdbe3be3801a595b2953009226ebc167",
        "src/sqlgate/benchmark/scoring.py": "3bbce038cf701f74743801a6ea20ded61c46fbb1fa6ab3f18b314f004524d401",
    }
    for name, expected in files.items():
        assert sha256(Path(name).read_bytes()).hexdigest() == expected, name


def test_archived_lock_reproduces_only_the_previous_manifest():
    manifest = load(ARCHIVE / "manifest.json")
    lock = load(ARCHIVE / "lock.json")
    runs = []
    for major in ("16", "17"):
        rows = load(ARCHIVE / f"times-{major}.json")
        assert len(rows) == 80
        for row in rows:
            runner = row["runner"]
            assert runner["major"] == major and runner["job"] == f"measure-{major}"
            assert runner["run_url"] == ARCHIVED_RUN and runner["attempt"] == "1"
            assert runner["commit"] == runner["workflow"] == ARCHIVED_COMMIT
        runs.extend(rows)

    assert freeze(manifest, runs) == lock
    assert manifest != load(Path("benchmark/manifest.json"))
    assert lock["cases"] == 60
    assert lock["labels"] == {
        f"P{pair:02}-{member}": label
        for pair in range(1, 11)
        for member, label in (("a", "control"), ("b", "slow"))
    }


def test_designated_jobs_and_original_timing_files():
    attempts = load(BENCHMARK / "attempts.json")
    assert [a["attempt"] for a in attempts] == [1, 2]
    job_ids = set()
    for attempt in attempts:
        assert attempt["headSha"] == "6e2528a01648fba3938390e2f118a2521349f04e"
        assert attempt["workflowName"] == "Benchmark timings"
        assert attempt["event"] == "pull_request" and attempt["conclusion"] == "success"
        jobs = attempt["jobs"]
        assert len(jobs) == 2 and all(j["conclusion"] == "success" for j in jobs)
        assert {j["name"] for j in jobs} == {"Measure on PostgreSQL 16", "Measure on PostgreSQL 17"}
        job_ids.update(j["databaseId"] for j in jobs)
    assert job_ids == {154364060028, 154364060524, 154384689438, 154384690399}
    assert max(j["completedAt"] for j in attempts[0]["jobs"]) <= min(
        j["startedAt"] for j in attempts[1]["jobs"])

    files = {
        "times-16.json": "c04dc9564943a8aed01dd141617b576a516d25ddef023c60472faaf01045b32e",
        "times-17.json": "17724350b9de822cf06019aeef11d37d2c58d3497227c838a5b281897440daa1",
        "confirmation/times-16.json": "0d0727fd02e2d9d18c71bc61d1f483737b6a6c83b53f79fb9dea419ec8adf4c9",
        "confirmation/times-17.json": "d120de5f6f567d4777bc94f5a8d8c454e832c789119abecb6094e85be7e3fc69",
        "confirmation.json": "6ff9b8d5988ef6a823045b1c85fe6550b345102e812612791e7eec7a1d919a55",
        "attempts.json": "4297298d3054310ed8575447c396ab0c110002c5cfaff45ba6846d1af65f8897",
    }
    for name, expected in files.items():
        assert sha256((BENCHMARK / name).read_bytes()).hexdigest() == expected, name


def test_active_lock_uses_reference_and_both_attempts_confirm_every_label():
    manifest = load(BENCHMARK / "manifest.json")
    lock = load(BENCHMARK / "lock.json")
    attempts = []
    for folder in (BENCHMARK, BENCHMARK / "confirmation"):
        rows = []
        for major in ("16", "17"):
            measurements = load(folder / f"times-{major}.json")
            assert len(measurements) == 80
            for row in measurements:
                runner = row["runner"]
                assert runner["major"] == major and runner["job"] == f"measure-{major}"
                assert runner["commit"] == runner["workflow"] == MEASURED_COMMIT
            rows.extend(measurements)
        attempts.append(rows)

    result = confirm(manifest, attempts[0], attempts[1], RUN)
    assert result == load(BENCHMARK / "confirmation.json")
    assert result["reference"] == lock
    assert lock["timing_digest"] != result["confirmation"]["timing_digest"]
    assert lock["cases"] == result["confirmation"]["cases"] == 60
    assert lock["labels"] == result["confirmation"]["labels"] == {
        f"P{pair:02}-{member}": label
        for pair in range(1, 11)
        for member, label in (("a", "control"), ("b", "slow"))
    }
