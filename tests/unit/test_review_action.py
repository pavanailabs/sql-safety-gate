import json
import re
import subprocess
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import yaml


def test_read_only_pinned_workflow_checks_each_version_and_keeps_failures():
    path = Path(".github/workflows/sql-review.yml")
    flow = yaml.safe_load(path.read_text())
    assert flow["on"] == {"pull_request": None}
    assert flow["permissions"] == {"contents": "read"}
    job, = flow["jobs"].values()
    assert "permissions" not in job and not job.get("continue-on-error")
    assert job["strategy"] == {"fail-fast": False, "matrix": {"postgres": ["16", "17"]}}
    assert "secrets." not in path.read_text()
    checkouts = []
    for step in job["steps"]:
        assert not step.get("continue-on-error")
        if "uses" in step:
            name, ref = step["uses"].split("@")
            assert re.fullmatch("[0-9a-f]{40}", ref)
            if name == "actions/checkout":
                checkouts.append(step["with"])
                assert step["with"]["persist-credentials"] is False
            if name == "actions/upload-artifact":
                assert step["if"] == "always()" and "matrix.postgres" in step["with"]["name"]
    assert len(checkouts) == 2
    assert checkouts[0]["ref"] == "${{ github.event.pull_request.base.sha }}"
    assert checkouts[0]["path"] == "trusted" and checkouts[1]["path"] == "proposed"
    assert "actions/upload-artifact@" in path.read_text()
    assert "python -I -m sqlgate.action" in path.read_text()
    assert "GITHUB_STEP_SUMMARY" in path.read_text()


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True).strip()


def test_changed_only_missing_file_symlink_and_no_cases(tmp_path):
    from sqlgate.action import review_changes

    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    old = repo / "cases/old"
    old.mkdir(parents=True)
    (old / "prompt.txt").write_text("Old prompt")
    (old / "query.sql").write_text("SELECT id FROM orders")
    (repo / "cases/unchanged").mkdir()
    (repo / "cases/unchanged/query.sql").write_text("invalid")

    def commit():
        git(repo, "add", ".")
        git(repo, "-c", "user.name=Shop", "-c", "user.email=shop@example.invalid",
            "commit", "-qm", "fixture")
        return git(repo, "rev-parse", "HEAD")

    base = commit()
    (repo / "sqlgate.toml").write_text("invalid proposed policy")
    other = commit()
    summary = tmp_path / "summary"
    assert review_changes(repo, base, other, "16", tmp_path / "empty", summary) == 0
    assert "no SQL was reviewed" in summary.read_text()
    (old / "query.sql").unlink()
    (repo / "cases/link").symlink_to("old")
    (repo / "cases/deleted").mkdir()
    (repo / "cases/deleted/prompt.txt").write_text("Missing SQL")
    new = commit()
    out = tmp_path / "reports"
    assert review_changes(repo, base, new, "16", out, summary) == 2
    reports = [json.loads(p.read_text()) for p in out.glob("*.json")]
    assert {r["case_id"] for r in reports} == {"old", "link", "deleted"}
    assert all(r["verdict"] == "incomplete" and r["policy_digest"] for r in reports)


def test_summary_failure_retains_all_json_and_fails_job(tmp_path, monkeypatch):
    from sqlgate import action

    monkeypatch.setattr(action, "_changes", lambda *_: {"a": [], "b": []})
    out = tmp_path / "reports"
    # A directory cannot be opened as a summary file.
    assert action.review_changes(tmp_path, "base", "head", "17", out, tmp_path) == 2
    assert {json.loads(p.read_text())["case_id"] for p in out.glob("*.json")} == {"a", "b"}


@pytest.mark.parametrize("stuck", [False, True])
def test_cli_timeout_allows_cleanup_and_reports_incomplete(tmp_path, monkeypatch, stuck):
    from sqlgate import action

    monkeypatch.setattr(action, "_changes", lambda *_: {"slow": []})
    child = MagicMock()
    child.__enter__.return_value = child
    monkeypatch.setattr(subprocess, "Popen", lambda *args, **kwargs: child)
    timeout = subprocess.TimeoutExpired("private diagnostic", 300, output=b"partial")
    child.communicate.side_effect = [timeout, timeout if stuck else (b"", b"")]
    summary = tmp_path / "summary"
    out = tmp_path / "reports"
    assert action.review_changes(tmp_path, "base", "head", "17", out, summary) == 2
    record = json.loads((out / "case-1.json").read_text())
    assert record["case_id"] == "slow" and record["exit_code"] == 2
    assert record["verdict"] == "incomplete"
    assert "timed out" in record["findings"][0]["message"] and "timed out" in summary.read_text()
    assert "No SQL was run" not in summary.read_text()
    assert "private diagnostic" not in summary.read_text()
    assert [call.kwargs["timeout"] for call in child.communicate.call_args_list] == [300, 60]
    child.terminate.assert_called_once_with()
    if stuck:
        child.kill.assert_called_once_with()
    else:
        child.kill.assert_not_called()


def test_summary_links_to_artifact_even_on_block():
    workflow = yaml.safe_load(Path(".github/workflows/sql-review.yml").read_text())
    steps = workflow["jobs"]["review"]["steps"]
    upload = next(s for s in steps if "upload-artifact@" in s.get("uses", ""))
    link = steps[-1]
    assert link["if"].startswith("always()")
    assert f"steps.{upload['id']}.outputs.artifact-url" in str(link["env"])
    assert "GITHUB_STEP_SUMMARY" in link["run"]
