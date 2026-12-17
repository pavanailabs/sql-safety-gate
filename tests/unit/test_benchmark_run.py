"""Exercise the timing file boundary with invented metadata only."""

import json

import pytest

from sqlgate._seed import IMAGES
from sqlgate.shop import SEED


def environment():
    return dict(label="ubuntu-latest", major="16", image_os="test", image_version="version",
                os="test", arch="arch", cpu="test", cpus=2, memory_kib=1024, seed=SEED,
                run_url="example", job="test-16", attempt="1", commit="rev", workflow="revision",
                fixture_revision="fixture", postgres="16.1", image=IMAGES["16"],
                settings={"statement_timeout": "30s", "autovacuum": "off"},
                indexes=["example"], statistics="test")


def timing():
    from sqlgate.benchmark.timing import measure
    data = measure(lambda _: (1_000_000, "5.0"), "a", "b")
    return dict(data, runner=environment(), baseline_runner=environment(), status="complete",
                practice=False, id="trial", baseline_id="reference", sample="one-item",
                query_digest="q", baseline_digest="b", manifest_digest="m")


@pytest.mark.parametrize("key", ["job", "attempt", "image_version", "run_url", "cpu", "commit"])
def test_modified_baseline_context(key):
    from sqlgate.benchmark.timing import validate_run
    run = timing()
    validate_run(run)
    run["baseline_runner"][key] = "different"
    with pytest.raises(ValueError):
        validate_run(run)


@pytest.mark.parametrize("settings", [{"autovacuum": "on"}, {"statement_timeout": "30s"}])
def test_reference_timings_require_pinned_maintenance(settings):
    from sqlgate.benchmark.timing import validate_run

    run = timing()
    for key in ("runner", "baseline_runner"):
        run[key]["settings"] = settings
    with pytest.raises(ValueError, match="autovacuum"):
        validate_run(run)


def test_gate_runner_only_receives_sql_and_persists_failure(tmp_path, monkeypatch):
    from contextlib import contextmanager
    from sqlgate.benchmark import runner
    from sqlgate.sandbox import SandboxError

    queries = []

    class Worker:
        def measure(self, sql):
            queries.append(sql)
            if len(queries) == 4:
                raise SandboxError("private driver detail")
            return 1_000_000, "1"

    @contextmanager
    def fake(*args, **kwargs):
        assert kwargs.get("timing") is True
        yield Worker()

    monkeypatch.setattr(runner, "sandbox", fake)
    monkeypatch.setattr(runner, "metadata", lambda *args: environment())
    path = tmp_path / "results.json"
    with pytest.raises(SandboxError):
        runner.run("16", path)
    records = json.loads(path.read_text())
    assert len(queries) == 4 and all(q.strip().startswith("SELECT") for q in queries)
    assert records[0]["status"] == "incomplete"
    assert records[0]["candidate_ns"] == [1_000_000]
    assert "private driver detail" not in path.read_text()


def test_no_claim_without_materials(tmp_path):
    import subprocess
    import sys

    path = tmp_path / "absent.json"
    path.write_text('{"cases":[]}')
    proc = subprocess.run([sys.executable, "-m", "sqlgate.benchmark", "freeze",
                           str(path), str(path), str(path)], text=True, capture_output=True)
    assert proc.returncode == 2 and "60 unique cases" in proc.stderr and not proc.stdout


def test_stage_branch_can_time_verified_manifest_before_merge():
    from pathlib import Path
    import yaml

    workflow = yaml.safe_load(Path(".github/workflows/benchmark.yml").read_text())
    assert "benchmark/manifest.json" in workflow["on"]["pull_request"]["paths"]
    step, = [s for s in workflow["jobs"]["measure"]["steps"] if "sqlgate.benchmark" in s.get("run", "")]
    condition = step["env"]["STAGE_BRANCH"]
    assert "github.event.pull_request.head.repo.full_name == github.repository" in condition
    assert "github.head_ref == 'stage/04-test'" in condition
    assert 'test -f benchmark/manifest.json' in step["run"]
