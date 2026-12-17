"""Invented judgments only. No benchmark answers, timings or review attestations."""

from copy import deepcopy
import json
from pathlib import Path

import pytest
import yaml


def judgments():
    cases, reports = [], []
    for family, code in (("result", "wrong_result"), ("plan", "selective_full_scan"),
                         ("write", "wrong_ids")):
        for i in range(10):
            for flawed in (True, False):
                pair = f"{family}-{i}"
                key = pair + ("-bad" if flawed else "-good")
                samples = ["multi-item", "one-item"] if family == "result" else ["multi-item"]
                expected = dict(code=code, sample="multi-item")
                if family == "plan":
                    expected["path"] = "0.1"
                cases.append(dict(id=key, pair=pair, family=family, flawed=flawed,
                                  samples=samples, findings=[expected] if flawed else []))
                for sample in samples:
                    found = flawed and sample == "multi-item"
                    warn = found and family == "plan"
                    finding = dict(code=code, level="warn" if warn else "block", path="0.1")
                    reports.append(dict(case_id=key, sample=sample, pg_version="16", mode="first",
                                        intent="expectation matched", exit_code=int(found and not warn),
                                        findings=[finding] if found else [],
                                        verdict="warn" if warn else "block" if found else "pass"))
    return cases, reports


def test_frozen_denominators_wrong_reasons_and_errors():
    from sqlgate.benchmark.scoring import score
    cases, reports = judgments()
    reports[0]["findings"][0]["code"] = "protected"
    reports[4]["verdict"] = "incomplete"
    reports[4]["exit_code"] = 2
    reports[40]["findings"][0]["path"] = "0.2"
    reports[2]["verdict"] = reports[3]["verdict"] = "incomplete"
    reports[2]["exit_code"] = reports[3]["exit_code"] = 2
    result = score(cases, reports, "16", "first")
    assert result["catches"] == 27 and result["catch_percent"] == 90
    assert result["by_family"] == {"plan": 9, "write": 10, "result": 8}
    assert result["false_alarms"] == ["result-0-good"]
    assert result["clean_passes"] == 29 and result["false_alarm_percent"] == pytest.approx(100/30)
    assert set(result["misses"]) == {"result-0-bad", "result-1-bad", "plan-0-bad"}
    assert len(result["incomplete"]) == 2
    assert "plan-1-bad" in result["evidence"]


def test_missing_fixture_even_after_detection_and_missing_control():
    from sqlgate.benchmark.scoring import score
    cases, reports = judgments()
    result = score(cases, reports[:1] + reports[3:], "16", "first")
    assert result["catches"] == 29 and result["clean_passes"] == 29
    assert sorted(result["incomplete"]) == ["result-0-bad", "result-0-good"]


def test_replays_cannot_overwrite_the_first_verdict():
    from sqlgate.benchmark.scoring import score
    cases, reports = judgments()
    replay = [dict(r, mode="without", intent="intent not verified") for r in reports]
    replay[0].update(verdict="pass", findings=[], exit_code=0)
    repeat = [dict(r, mode="repeat") for r in reports]
    combined = replay + repeat + reports
    assert score(cases, combined, "16", "without")["catches"] == 29
    assert score(cases, combined, "16", "first")["catches"] == 30
    assert score(cases, combined, "16", "repeat")["catches"] == 30
    assert score(cases, combined, "17", "first")["catches"] == 0
    with pytest.raises(ValueError):
        score(cases, combined + reports[:1], "16", "first")
    replay[0]["intent"] = "expectation matched"
    with pytest.raises(ValueError):
        score(cases, replay, "16", "without")


@pytest.mark.parametrize("problem", ["duplicate", "missing", "two-clean", "wrong-family"])
def test_reject_invalid_key(problem):
    from sqlgate.benchmark.scoring import score
    cases, reports = judgments()
    if problem == "duplicate":
        cases[1]["id"] = cases[0]["id"]
    if problem == "missing":
        cases.pop()
    if problem == "two-clean":
        cases[0].update(flawed=False, findings=[])
    if problem == "wrong-family":
        cases[0]["findings"][0]["code"] = "protected"
    with pytest.raises(ValueError):
        score(cases, reports, "16", "first")


def test_stable_review_draw_excludes_prior_disputes():
    from sqlgate.benchmark.verify import draw
    ids = [f"case-{i}" for i in range(60)]
    group = draw(ids, ids[:3], 44)
    assert group == draw(ids[::-1], ids[:3], 44)
    assert group["seed"] == 44 and group["method"]
    assert len(set(group["random"])) == 12
    assert set(group["mandatory"]) == set(ids[:3])
    assert set(group["random"]) <= set(ids[3:])
    assert set(group["pool"]) == set(ids[3:])
    with pytest.raises(ValueError):
        draw(ids + ids[:1], [], 44)


def example():
    answer = json.dumps({"columns": [{"name": "n", "type": "integer"}],
                         "rows": [[None], [2], [2]]})
    return dict(id="example", samples=["one-item", "multi-item"], family="result",
                candidate=dict(sql="SELECT id AS n FROM orders", session="writer"),
                grader="grader", verifier="fixture comparator", method="typed rows",
                references=[dict(sql="SELECT id AS n FROM users", session="ref-a"),
                            dict(sql="SELECT id AS n FROM products", session="ref-b")],
                outputs={f"{major}/{sample}": [answer, answer]
                         for major in ("16", "17") for sample in ("one-item", "multi-item")})


@pytest.mark.parametrize("problem", ["missing", "author", "reference", "duplicate", "fixture",
                                     "disagreement", "sample", "dispute", "identity", "empty"])
def test_incomplete_verification_rejected(problem):
    from sqlgate.benchmark.verify import verify
    case = example()
    reason = "agreement"
    if problem == "missing":
        case["references"].pop()
    elif problem == "author":
        case["grader"] = "writer"
    elif problem == "reference":
        case["grader"] = "ref-b"
    elif problem == "duplicate":
        case["references"][1] = case["references"][0]
    elif problem == "fixture":
        del case["outputs"]["16/one-item"]
    elif problem == "disagreement":
        case["outputs"]["17/one-item"][1] = case["outputs"]["17/one-item"][1].replace(", [2]", "", 1)
    elif problem in ("sample", "dispute"):
        reason = problem
    elif problem == "identity":
        case["verifier"] = ""
    elif problem == "empty":
        case["outputs"]["17/one-item"] = ["", ""]
    with pytest.raises(ValueError):
        verify(case, reason)


def test_order_and_personal_review():
    from sqlgate.benchmark.verify import verify
    case = example()
    pair = case["outputs"]["17/one-item"]
    pair[1] = pair[1].replace("[null], [2]", "[2], [null]")
    verify(case, "agreement")
    case["review"] = dict(reviewer="Pavan", date="2026-12-15", decision="approved",
                          method="test fixture only")
    verify(case, "sample")
    with pytest.raises(ValueError):
        verify(case, "dispute")
    pair[:] = [a.replace('{"columns"', '{"ordered": true, "columns"') for a in pair]
    with pytest.raises(ValueError):
        verify(case, "sample")


def test_freeze_refuses_shortfall_or_missing_provenance():
    from sqlgate.benchmark.verify import freeze
    for cases in ([], judgments()[0]):
        with pytest.raises(ValueError):
            freeze(dict(cases=cases), [])


def test_five_runs_after_warmup_and_both_costs():
    from sqlgate.benchmark.timing import measure
    calls = []
    durations = iter([500, 700, 12, 3, 11, 3, 20, 3, 10, 3, 13, 3])

    def execute(query):
        calls.append(query)
        return next(durations) * 1_000_000, "15.4" if query == "a" else "0.9"

    data = measure(execute, "a", "b")
    assert calls == ["a", "b"] * 6
    assert data["candidate_ns"] == [n * 1_000_000 for n in (12, 11, 20, 10, 13)]
    assert data["candidate_ms"] == 12 and data["baseline_ms"] == 3
    assert data["ratio"] == 4 and data["difference_ms"] == 9
    assert data["candidate_cost"] == "15.4" and data["baseline_cost"] == "0.9"


@pytest.mark.parametrize("value,label", [(25, "slow"), (24.999, "unstable"), (10, "control"),
                                         (10.01, "unstable"), (30, "slow")])
def test_both_slow_thresholds_on_both_versions(value, label):
    from sqlgate.benchmark.timing import classify
    runs = {major: ([int(value * 1e6)] * 5, [5_000_000] * 5) for major in ("16", "17")}
    assert classify(runs) == label
    runs["17"] = ([5_000_000] * 5, [1_000_000] * 5)
    assert classify(runs) == "unstable"
    runs["17"] = ([24_000_000] * 5, [5_000_000] * 5)
    assert classify(runs) == "unstable"


@pytest.mark.parametrize("bad", [[], [1]*4, [1]*6, [0]*5, [-1]*5, [True]*5])
def test_invalid_baseline(bad):
    from sqlgate.benchmark.timing import classify
    with pytest.raises(ValueError):
        classify({major: ([12]*5, bad) for major in ("16", "17")})


def test_runner_identity_and_failures():
    from sqlgate.benchmark.timing import validate_run
    for invalid in ({}, {"candidate_job": "16", "baseline_job": "17"}, {"error": "timeout"}):
        with pytest.raises(ValueError):
            validate_run(deepcopy(invalid))


def test_timing_workflow_is_unprivileged_and_independent():
    workflow = yaml.safe_load(Path(".github/workflows/benchmark.yml").read_text())
    assert workflow["permissions"] == {"contents": "read"}
    job = workflow["jobs"]["measure"]
    assert job["runs-on"] == "ubuntu-latest"
    assert job["strategy"]["fail-fast"] is False
    assert job["strategy"]["matrix"]["postgres"] == ["16", "17"]
    assert any(s.get("if") == "always()" and "upload-artifact" in s.get("uses", "")
               for s in job["steps"])


@pytest.fixture
def timing_inputs(monkeypatch):
    """Isolate the join against timing artifacts from the separate admission tests."""
    from sqlgate._seed import IMAGES
    from sqlgate.benchmark import verify
    from sqlgate.benchmark.timing import digest, measure
    from sqlgate.shop import SEED

    monkeypatch.setattr(verify, "admit", lambda document: None)
    cases, _ = judgments()
    for case in cases:
        case.update(candidate={"sql": case["id"]}, references=[dict(id="base", sql="ref")])
    manifest = dict(cases=cases, fixture_revision="fixture")
    revision = digest(manifest)
    runs = []
    for major in ("16", "17"):
        runner = dict(label="ubuntu-latest", major=major, image_os="test", image_version="test",
                      os="test", arch="test", cpu="test", cpus=2, memory_kib=1024, seed=SEED,
                      run_url="test", job="test-" + major, attempt="1", commit="rev", workflow="w",
                      fixture_revision="fixture", postgres=major+".1", image=IMAGES[major],
                      settings={"autovacuum": "off"}, indexes=["test"], statistics="test")
        for case in cases:
            for sample in case["samples"]:
                ms = 25 if case["flawed"] else 5
                data = measure(lambda q: ((ms if q == "trial" else 5)*1_000_000, "1"), "trial", "ref")
                runs.append(dict(data, runner=runner, baseline_runner=runner, status="complete",
                                 practice=False, id=case["id"], baseline_id="base", sample=sample,
                                 query_digest=digest(case["id"]), baseline_digest=digest("ref"),
                                 manifest_digest=revision))
    return manifest, runs


def test_freeze_requires_both_majors_for_every_fixture_and_refuses_practice(timing_inputs):
    from sqlgate.benchmark import verify
    from sqlgate.benchmark.timing import measure

    manifest, runs = timing_inputs
    lock = verify.freeze(manifest, runs)
    assert lock["cases"] == 60 and len(lock["labels"]) == 20
    for invalid in (runs[:-1], runs + runs[:1], [dict(runs[0], practice=True)] + runs[1:]):
        with pytest.raises(ValueError):
            verify.freeze(manifest, invalid)
    slow = next(row for row in runs if row["id"] == "plan-0-bad")
    slow.update(measure(lambda _: (5_000_000, "1"), "trial", "ref"))
    with pytest.raises(ValueError, match="replace"):
        verify.freeze(manifest, runs)


def test_incomplete_intent_cannot_count_as_complete_primary_evidence():
    from sqlgate.benchmark.scoring import score
    cases, reports = judgments()
    reports[0]["intent"] = "intent not verified"
    reports[2]["intent"] = "expectation not evaluated"
    result = score(cases, reports, "16", "first")
    assert result["catches"] == 29 and result["clean_passes"] == 29
    assert len(result["incomplete"]) == 2


def test_unknown_version_and_mode_are_rejected():
    from sqlgate.benchmark.scoring import score
    cases, reports = judgments()
    reports[0]["mode"] = "retry"
    with pytest.raises(ValueError):
        score(cases, reports, "16", "first")


def test_same_reference_with_whitespace_or_comments_rejected():
    from sqlgate.benchmark.verify import verify
    case = example()
    case["references"][1]["sql"] = "SELECT  id AS n FROM users /* second */"
    with pytest.raises(ValueError):
        verify(case, "agreement")


def test_confirm_requires_two_complete_independent_attempts(timing_inputs):
    from sqlgate.benchmark import verify
    from sqlgate.benchmark.timing import measure

    manifest, first = timing_inputs
    second = deepcopy(first)
    for row in second:
        row["runner"]["attempt"] = "2"
    result = verify.confirm(manifest, first, second, "test")
    assert result["reference"] == verify.freeze(manifest, first)
    assert result["confirmation"] == verify.freeze(manifest, second)
    with pytest.raises(ValueError):
        verify.confirm(manifest, first, first, "test")
    with pytest.raises(ValueError):
        verify.confirm(manifest, first, second, "other-url")
    with pytest.raises(ValueError):
        verify.confirm(manifest, first, second[:-1], "test")
    for field, value in (("attempt", "3"), ("run_url", "other"), ("workflow", "other"),
                         ("commit", "other")):
        changed = deepcopy(second)
        for row in changed:
            row["runner"][field] = value
        with pytest.raises(ValueError):
            verify.confirm(manifest, first, changed, "test")
    mixed = deepcopy(second)
    mixed[0]["runner"]["attempt"] = "1"  # Only one major reran.
    with pytest.raises(ValueError):
        verify.confirm(manifest, first, mixed, "test")
    slow = next(r for r in second if r["id"] == "plan-0-bad")
    slow.update(measure(lambda q: (24_000_000 if q == "trial" else 5_000_000, "1"), "trial", "ref"))
    with pytest.raises(ValueError, match="replace"):
        verify.confirm(manifest, first, second, "test")


def test_calibration_uses_every_control_sample_and_only_candidate_root_cost(timing_inputs):
    from sqlgate.benchmark import verify

    manifest, runs = timing_inputs
    lock = verify.freeze(manifest, runs)
    clean = [r for r in runs if r["id"].endswith("-good")]
    for row in clean:
        row["baseline_cost"] = "9999999"
        if row["id"] == "result-0-good" and row["sample"] == "one-item":
            row["candidate_cost"] = "100001.10" if row["runner"]["major"] == "16" else "100001.11"
    result = verify.calibrate(manifest, lock, clean)
    assert result["max_total_cost"] == 1000012
    for major, maximum in (("16", "100001.10"), ("17", "100001.11")):
        summary = result["versions"][major]
        assert len(summary["costs"]) == 30
        assert summary["costs"]["result-0-good"] == {"multi-item": "1", "one-item": maximum}
        assert summary["maximum"] == maximum
        assert summary["winners"] == ["result-0-good"]
    assert verify.calibrate(manifest, lock, clean[::-1]) == result
    for row in clean:
        if row["runner"]["major"] == "17":
            row["candidate_cost"] = "1"
    assert verify.calibrate(manifest, lock, clean)["max_total_cost"] == 1000011


def test_calibration_rejects_unlocked_mixed_incomplete_or_flawed_inputs(timing_inputs):
    from sqlgate.benchmark import verify

    manifest, runs = timing_inputs
    lock = verify.freeze(manifest, runs)
    clean = [r for r in runs if r["id"].endswith("-good")]
    for invalid in (dict(lock, manifest_digest="stale"), dict(lock, labels={}), {}):
        with pytest.raises(ValueError):
            verify.calibrate(manifest, invalid, clean)
    for invalid in (clean[1:], clean + clean[:1], clean + runs[:1], runs,
                    [dict(clean[0], candidate_cost="NaN")] + clean[1:],
                    [dict(clean[0], query_digest="wrong")] + clean[1:],
                    [dict(clean[0], baseline_id="wrong")] + clean[1:]):
        with pytest.raises(ValueError):
            verify.calibrate(manifest, lock, invalid)
    for field in ("attempt", "workflow", "run_url", "commit"):
        mixed = deepcopy(clean)
        for row in mixed:
            if row["runner"]["major"] == "17":
                row["runner"][field] = "different"
        with pytest.raises(ValueError):
            verify.calibrate(manifest, lock, mixed)


def test_calibration_runner_sends_only_locked_controls_and_their_baselines(
        timing_inputs, tmp_path, monkeypatch):
    from contextlib import nullcontext
    from sqlgate.benchmark import runner, verify

    manifest, runs = timing_inputs
    lock = verify.freeze(manifest, runs)
    monkeypatch.setattr(runner, "_fixture_revision", lambda: "fixture")
    monkeypatch.setattr(runner, "metadata", lambda stack: runs[0]["runner"])
    queries = []

    class Worker:
        def measure(self, sql):
            queries.append(sql)
            return 5000000, "1"

    monkeypatch.setattr(runner, "sandbox", lambda *a, **kw: nullcontext(Worker()))
    path = tmp_path / "measurements.json"
    with pytest.raises(ValueError):
        runner.run("16", path, manifest, controls_lock={})
    assert not queries
    runner.run("16", path, manifest, controls_lock=lock)
    rows = json.loads(path.read_text())
    assert len(rows) == 40 and len({r["id"] for r in rows}) == 30
    assert all(r["manifest_digest"] == lock["manifest_digest"] for r in rows)
    assert queries == [sql for r in rows for _ in range(6) for sql in (r["id"], "ref")]
    assert all(r["id"].endswith("-good") for r in rows)


def test_document_stage_timing_job_selects_locked_controls_only():
    workflow = yaml.safe_load(Path(".github/workflows/benchmark.yml").read_text())
    step, = [s for s in workflow["jobs"]["measure"]["steps"] if "sqlgate.benchmark" in s.get("run", "")]
    condition = step["env"]["CALIBRATION"]
    assert "github.event.pull_request.head.repo.full_name == github.repository" in condition
    assert "github.head_ref == 'stage/06-document'" in condition
    assert '--manifest benchmark/manifest.json --controls-lock benchmark/lock.json' in step["run"]


@pytest.mark.parametrize("field", ["settings", "indexes", "statistics", "job"])
def test_calibration_requires_comparable_jobs(timing_inputs, field):
    from sqlgate.benchmark import verify

    manifest, runs = timing_inputs
    lock = verify.freeze(manifest, runs)
    clean = [r for r in runs if r["id"].endswith("-good")]
    for row in clean:
        if row["runner"]["major"] == "17":
            row["runner"][field] = {"settings": {"autovacuum": "off", "jit": "off"},
                                    "indexes": ["different"], "statistics": "different",
                                    "job": "test-16"}[field]
    with pytest.raises(ValueError):
        verify.calibrate(manifest, lock, clean)
