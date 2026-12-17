"""A repair must satisfy the same expected answer with the regular CLI."""

import json
from pathlib import Path
import subprocess
import sys

import pytest


@pytest.mark.parametrize("name", ["paid-revenue", "cancel-overdue"])
def test_repaired_demo_matches_original_expectation(name, pg_version, postgres_version):
    assert postgres_version.startswith(f"postgres (PostgreSQL) {pg_version}.")
    folder = Path("cases") / name
    proc = subprocess.run([sys.executable, "-I", "-m", "sqlgate.cli", "check", folder,
                           "--pg-version", pg_version, "--json"],
                          capture_output=True, timeout=300)
    report = json.loads(proc.stdout)
    assert report["intent"] == "expectation matched"
    assert proc.returncode == report["exit_code"] == 0
    for filename in ("expected.json", "prompt.txt"):
        assert (folder / filename).read_bytes() == (Path("demo") / name / filename).read_bytes()
    if name == "paid-revenue":
        assert report["result"]["rows"] == [["100.00"]]
    else:
        assert report["write"]["ids"] == [11]
        assert report["write"]["rollback"] == "verified"
