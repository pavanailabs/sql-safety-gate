import json
import subprocess
import sysconfig
from pathlib import Path

import pytest


def sqlgate(*args: str) -> subprocess.CompletedProcess[str]:
    executable = Path(sysconfig.get_path("scripts")) / "sqlgate"
    assert executable.is_file(), "The package must install the sqlgate command"
    return subprocess.run(
        [executable, *args], capture_output=True, text=True, timeout=10
    )


def test_installed_check_help() -> None:
    result = sqlgate("check", "--help")
    assert result.returncode == 0
    assert "CASE_DIRECTORY" in result.stdout
    assert "--pg-version {16,17}" in result.stdout


@pytest.mark.parametrize("major", ["16", "17"])
def test_incomplete_input_has_json_evidence(major: str, tmp_path: Path) -> None:
    (tmp_path / "prompt.txt").write_text("List shop orders.")
    result = sqlgate("check", str(tmp_path), "--pg-version", major, "--json")
    assert result.returncode == 2
    report = json.loads(result.stdout)
    assert report["verdict"] == "incomplete" and report["pg_version"] == major
    assert report["intent"] == "intent not verified"
    assert report["result"] == "unavailable" and len(report["policy_digest"]) == 64
    assert "query.sql" in report["findings"][0]["message"]


@pytest.mark.parametrize(
    ("args", "message"),
    [
        ([], "--pg-version"),
        (["--pg-version", "15"], "invalid choice"),
        (["--pg-version", "16", "--host", "example.invalid"], "unrecognized"),
    ],
)
def test_check_rejects_invalid_targets(args: list[str], message: str) -> None:
    result = sqlgate("check", "sample-case", *args)
    assert result.returncode == 2
    assert message in result.stderr


def test_check_validates_before_execution(tmp_path: Path) -> None:
    (tmp_path / "prompt.txt").write_text("List shop orders.")
    query = tmp_path / "query.sql"
    query.write_text("SELECT id FROM orders; COMMIT")
    rejected = sqlgate("check", str(tmp_path), "--pg-version", "16")
    assert rejected.returncode == 2
    assert "query.sql" in rejected.stderr
    assert "intent not verified" in rejected.stderr
    assert "No SQL was run" in rejected.stderr


def test_check_reports_both_write_findings_without_a_preview(tmp_path: Path) -> None:
    (tmp_path / "prompt.txt").write_text("Check a cleanup.")
    (tmp_path / "query.sql").write_text("DELETE FROM users /* WHERE */")
    (tmp_path / "expected.json").write_text('{"ids":[]}')
    result = sqlgate("check", str(tmp_path), "--pg-version", "17")
    assert result.returncode == 2
    assert "protected" in result.stderr and "users" in result.stderr
    assert "missing WHERE" in result.stderr
    assert "intent not verified" not in result.stderr
    assert "No SQL was run" in result.stderr
