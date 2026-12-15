"""Exercise the same entry points as the installed CLI and the review workflow."""

import hashlib
import json
import subprocess
import sys
import sysconfig
from pathlib import Path


def test_cli_and_action_agree_on_paid_day(pg_version, postgres_version, tmp_path):
    assert postgres_version.startswith(f"postgres (PostgreSQL) {pg_version}.")
    repo = tmp_path / "proposed"
    repo.mkdir()

    def git(*args):
        return subprocess.check_output(["git", "-C", repo, *args], text=True).strip()

    def commit():
        git("add", ".")
        git("-c", "user.name=Shop", "-c", "user.email=shop@example.invalid",
            "commit", "-qm", "synthetic cases")
        return git("rev-parse", "HEAD")

    git("init", "-q")
    (repo / "sqlgate.toml").write_bytes(Path("sqlgate.toml").read_bytes())
    base = commit()
    (repo / "sqlgate.toml").write_text("invalid proposed policy")
    (repo / "sqlgate.py").write_text("raise RuntimeError('untrusted script')")
    query = """SELECT sum(o.total) AS revenue FROM orders o
               JOIN order_items i ON i.order_id = o.id
               WHERE o.ordered_on = DATE '2025-01-01' AND o.status='paid'"""
    for name in ("expected", "unverified"):
        folder = repo / "cases" / name
        folder.mkdir(parents=True)
        (folder / "prompt.txt").write_text("Total paid revenue for January 1.")
        (folder / "query.sql").write_text(query)
        if name == "expected":
            (folder / "expected.json").write_text(
                '{"columns":[{"name":"revenue","type":"numeric"}],"rows":[[100]]}'
            )
    head = commit()
    summary, output = tmp_path / "summary", tmp_path / "output"
    job = subprocess.run(
        [sys.executable, "-I", "-m", "sqlgate.action", repo, base, head, pg_version,
         output, summary], text=True, capture_output=True, timeout=300,
    )
    assert job.returncode == 1, job.stderr
    reports = [json.loads(p.read_text()) for p in output.glob("*.json")]
    assert {r["case_id"] for r in reports} == {"expected", "unverified"}
    for record in reports:
        case = record["case_id"]
        cli = subprocess.run(
            [Path(sysconfig.get_path("scripts")) / "sqlgate", "check", repo / "cases" / case,
             "--pg-version", pg_version, "--json"], text=True, capture_output=True, timeout=180,
        )
        assert cli.returncode == (1 if case == "expected" else 0), cli.stderr
        assert json.loads(cli.stdout) == record
        assert record["policy_digest"] == hashlib.sha256(Path("sqlgate.toml").read_bytes()).hexdigest()
        assert record["intent"] == ("expectation mismatch" if case == "expected"
                                    else "intent not verified")
        assert record["plan"]["root_cost"] == record["plan"]["original"][0]["Plan"]["Total Cost"]
        assert any(n["relation"] == "orders" for n in record["plan"]["nodes"])
        assert not any(f["code"] == "join_expansion" for f in record["findings"])
        assert record["result"]["duplicates"] == 0
        assert record["result"]["filtered"]["rows"] == 3
        assert record["result"]["filtered"]["sources"][0]["repeated"] == [1]
    text = summary.read_text()
    assert all(s in text for s in ("intent not verified", "expectation mismatch", "100", "140"))
