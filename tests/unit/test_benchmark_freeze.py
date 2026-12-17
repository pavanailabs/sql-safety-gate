"""Reproduce the superseded single-run proposal offline without running any candidate SQL."""

from hashlib import sha256
from pathlib import Path

from sqlgate.benchmark.__main__ import load
from sqlgate.benchmark.verify import freeze

ARCHIVE = Path("benchmark/history/50026089744")
MEASURED_COMMIT = "547e9e8559d5d14ac8df3662ef72ce0abc3c7f84"
RUN = "https://github.com/pavanailabs/sql-safety-gate/actions/runs/50026089744"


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
            assert runner["run_url"] == RUN and runner["attempt"] == "1"
            assert runner["commit"] == runner["workflow"] == MEASURED_COMMIT
        runs.extend(rows)

    assert freeze(manifest, runs) == lock
    assert manifest != load(Path("benchmark/manifest.json"))
    assert lock["cases"] == 60
    assert lock["labels"] == {
        f"P{pair:02}-{member}": label
        for pair in range(1, 11)
        for member, label in (("a", "control"), ("b", "slow"))
    }
