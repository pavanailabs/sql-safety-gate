import re
from pathlib import Path
from typing import Any

import yaml


def load_workflow() -> dict[str, Any]:
    path = Path(__file__).resolve().parents[2] / ".github/workflows/ci.yml"
    assert path.is_file(), "Missing CI workflow"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_ci_covers_every_pr_and_pushes_to_main() -> None:
    events = load_workflow()["on"]
    assert events == {"pull_request": None, "push": {"branches": ["main"]}}


def test_ci_runs_three_independent_checks() -> None:
    jobs = load_workflow()["jobs"]
    strategy = jobs["integration"]["strategy"]
    assert strategy["fail-fast"] is False
    assert sorted(strategy["matrix"]["postgres"]) == ["16", "17"]

    for job_id, args in [
        ("unit", "tests/unit"),
        ("integration", "tests/integration --pg-version=${{ matrix.postgres }}"),
    ]:
        job = jobs[job_id]
        assert not job.get("needs")
        assert not job.get("continue-on-error")
        assert any(
            f"python -m pytest {args}" in step.get("run", "").splitlines()
            and not step.get("continue-on-error")
            for step in job["steps"]
        )


def test_ci_limits_permissions_and_pins_actions() -> None:
    workflow = load_workflow()
    assert workflow["permissions"] == {"contents": "read"}
    for job in workflow["jobs"].values():
        assert job["runs-on"] == "ubuntu-latest"
        assert "permissions" not in job
        for step in job["steps"]:
            if "uses" in step:
                action, ref = step["uses"].split("@")
                assert re.fullmatch(r"[0-9a-f]{40}", ref)
                if action == "actions/checkout":
                    assert step["with"]["persist-credentials"] is False
