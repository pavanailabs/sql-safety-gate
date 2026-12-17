"""Admission checks for independent evidence. No SQL is executed by the verifier."""

from datetime import date
from decimal import Decimal
from math import ceil
from random import Random

from sqlgate.benchmark import crosscheck
from sqlgate.benchmark.scoring import MAJORS, Record, check_key
from sqlgate.benchmark.timing import classify, digest, validate_run
from sqlgate.inputs import ExpectedIDs, ExpectedRows, _expectations
from sqlgate.postgres import parse_statement, same_statement
from sqlgate.report import _fixture_revision
from sqlgate.results import ReadResult, compare


def draw(ids: list[str], disputed: list[str], seed: int) -> Record:
    pool = sorted(set(ids) - set(disputed))
    if (len(set(ids)) != len(ids) or len(set(disputed)) != len(disputed)
            or not set(disputed) <= set(ids) or type(seed) is not int):
        raise ValueError("invalid sampling frame or seed")
    return dict(seed=seed, method="Python 3.12 Random.sample on sorted IDs",
                mandatory=sorted(disputed), pool=pool,
                random=sorted(Random(seed).sample(pool, (len(pool) + 4)//5)))


def _required(record: Record, *keys: str) -> None:
    for key in keys:
        if not isinstance(record.get(key), str) or not record[key].strip():
            raise ValueError(f"missing {key}")


def _agree(answers: list[str], write: bool) -> bool:
    if not isinstance(answers, list) or len(answers) != 2 or not all(isinstance(a, str) for a in answers):
        raise ValueError("need two reference outputs")
    a, b = (_expectations(raw, write) for raw in answers)
    if isinstance(a, ExpectedIDs):
        return a == b
    assert isinstance(b, ExpectedRows)
    return a.ordered == b.ordered and not compare(ReadResult(b.columns, b.rows), a).blocked


def _python_check(case: Record) -> None:
    pair = case.get("pair")
    if pair not in crosscheck.APPROVED:
        if "python_check" in case:
            raise ValueError("unapproved Python evidence")
        return

    task = crosscheck.tasks().get(pair)
    check = case.get("python_check")
    if (not task or not isinstance(check, dict) or case["id"] not in task["case_ids"]
            or any(case[k] != task[k] for k in ("task", "family", "samples"))):
        raise ValueError("missing Python evidence or changed task")
    _required(check, "grader")
    expected = crosscheck.metadata(task, case["references"], check["grader"])
    runs = check.get("runs")
    if (not isinstance(runs, dict) or set(runs) != set(case["outputs"])
            or check != dict(expected, runs=runs)
            or expected["author"].strip() == case["grader"].strip()
            or case["candidate"]["session"].strip() in
            {expected["author"].strip(), check["grader"].strip()}
            or case["references"][0].get("hand_written") is not True
            or any(parse_statement(r["sql"]).kind != "select" for r in case["references"])):
        raise ValueError("incomplete or stale Python provenance")
    for key, run in runs.items():
        sample = key.split("/")[1]
        if (not isinstance(run, dict) or set(run) != {"input_digest", "answer"}
                or run["input_digest"] != crosscheck.expected_digest(sample)
                or not _agree([case["outputs"][key][0], run["answer"]], False)):
            raise ValueError("wrong Python input or answer")
        answer = _expectations(run["answer"], False)
        if (not isinstance(answer, ExpectedRows) or answer.ordered != task["ordered"]
                or [list(c) for c in answer.columns] != task["columns"]):
            raise ValueError("Python answer violates task contract")


def verify(case: Record, reason: str) -> None:
    _required(case, "grader", "verifier", "method")
    refs = case.get("references", [])
    if len(refs) != 2:
        raise ValueError("need both references")
    for query in [case["candidate"], *refs]:
        _required(query, "sql", "session")
        if query["session"].strip() == case["grader"].strip():
            raise ValueError("author cannot grade")
        parse_statement(query["sql"])
    if same_statement(refs[0]["sql"], refs[1]["sql"]):
        raise ValueError("identical references")
    required = {f"{v}/{s}" for v in MAJORS for s in case["samples"]}
    outputs = case.get("outputs", {})
    if set(outputs) != required or not all(_agree(a, case["family"] == "write")
                                           for a in outputs.values()):
        raise ValueError("incomplete or conflicting reference answers")
    _python_check(case)
    if reason == "agreement":
        return
    review = case.get("review", {})
    _required(review, "date", "method")
    date.fromisoformat(review["date"])
    if review.get("reviewer") != "Pavan" or review.get("decision") != "approved":
        raise ValueError("independent review required")
    if reason == "dispute":
        _required(review, "correction", "rerun", "original_outputs")
    elif reason != "sample":
        raise ValueError("unknown review reason")


def admit(manifest: Record) -> None:
    """Require the complete #5 collection and saved draw before official timing."""
    cases = manifest.get("cases", [])
    check_key(cases)
    _required(manifest, "fixture_revision", "dataset_revision")
    if not isinstance(manifest.get("exclusions"), list):
        raise ValueError("missing exclusion log")
    sampling = manifest.get("sampling", {})
    if sampling != draw([c["id"] for c in cases], manifest["disputed"], sampling.get("seed")):
        raise ValueError("sampling record changed")
    if crosscheck.APPROVED and (
        manifest["fixture_revision"] != _fixture_revision()
        or not crosscheck.APPROVED.keys() <= {case["pair"] for case in cases}
    ):
        raise ValueError("missing approved pair or stale Python fixture")
    pairs = {}
    for case in cases:
        key = case["id"]
        reason = ("dispute" if key in sampling["mandatory"] else
                  "sample" if key in sampling["random"] else "agreement")
        if case.get("selection") != reason:
            raise ValueError("incorrect review selection")
        verify(case, reason)
        _required(case, "task", "revision", "grade_evidence")
        candidate, refs = case["candidate"], case["references"]
        _required(candidate, "model", "prompt", "settings")
        if (not candidate.get("attempts") or type(candidate.get("deliberate")) is not bool
                or refs[0].get("hand_written") is not True):
            raise ValueError("missing generation or baseline evidence")
        _required(refs[0], "id")
        if (any(s not in ("multi-item", "one-item") for s in case["samples"])
                or case["family"] == "plan" and case["samples"] != ["multi-item"]):
            raise ValueError("need full shop fixtures")
        write = case["family"] == "write"
        for query in [candidate, refs[0]]:
            if bool(parse_statement(query["sql"]).target) != write:
                raise ValueError("wrong statement family")
        if write:
            _required(case, "rollback_evidence", "policy_evidence")
        if case["pair"] in pairs:
            other = pairs[case["pair"]]
            if (same_statement(other["candidate"]["sql"], candidate["sql"])
                    or case.get("python_check") != other.get("python_check")
                    or any(case[k] != other[k] for k in ("task", "references", "outputs"))):
                raise ValueError("pair must share its task and answers with distinct candidates")
        pairs[case["pair"]] = case


def controls(manifest: Record, lock: Record) -> list[Record]:
    """Select by the reviewed manifest and locked plan labels before timing."""
    admit(manifest)
    labels = {case["id"]: "slow" if case["flawed"] else "control"
              for case in manifest["cases"] if case["family"] == "plan"}
    if (lock.get("manifest_digest") != digest(manifest) or lock.get("cases") != 60
            or lock.get("labels") != labels):
        raise ValueError("benchmark lock mismatch")
    _required(lock, "timing_digest", "tooling")
    return [case for case in manifest["cases"] if not case["flawed"]]


def _matched(manifest: Record, cases: list[Record],
             runs: list[Record]) -> dict[tuple[str, str, str], Record]:
    """Bind exactly one complete measurement to each requested case, major and sample."""
    revision = digest(manifest)
    jobs, timings = {}, {}
    for record in runs:
        validate_run(record)
        runner = record["runner"]
        major = runner["major"]
        index = record["id"], major, record["sample"]
        if (index in timings or record["manifest_digest"] != revision
                or runner["fixture_revision"] != manifest["fixture_revision"]
                or jobs.setdefault(major, runner) != runner):
            raise ValueError("duplicate timing or revision mismatch")
        timings[index] = record
    for case in cases:
        key = case["id"]
        baseline = case["references"][0]
        for sample in case["samples"]:
            for major in MAJORS:
                row = timings.get((key, major, sample))
                if (not row or row["baseline_id"] != baseline["id"]
                        or row["baseline_digest"] != digest(baseline["sql"])
                        or row["query_digest"] != digest(case["candidate"]["sql"])):
                    raise ValueError(f"missing or mismatched timing for {key}")
    if (len(timings) != len(MAJORS) * sum(len(c["samples"]) for c in cases)
            or len({r["commit"] for r in jobs.values()}) != 1):
        raise ValueError("unexpected measurements or different tooling")
    return timings


def calibrate(manifest: Record, lock: Record, runs: list[Record]) -> Record:
    """Take the largest safe candidate root across both versions and all samples."""
    cases = controls(manifest, lock)
    timings = _matched(manifest, cases, runs)
    jobs = {row["runner"]["major"]: row["runner"] for row in runs}
    shared = ("run_url", "attempt", "workflow", "settings", "indexes", "statistics")
    if (any(jobs["16"][key] != jobs["17"][key] for key in shared)
            or any(not job["job"].endswith("-" + major) for major, job in jobs.items())):
        raise ValueError("need matching planner settings and both jobs from one attempt")
    versions = {}
    for major in MAJORS:
        costs = {case["id"]: {
            sample: timings[case["id"], major, sample]["candidate_cost"]
            for sample in case["samples"]} for case in cases}
        peaks = {key: max(map(Decimal, values.values())) for key, values in costs.items()}
        maximum = max(peaks.values())
        versions[major] = dict(costs=costs, maximum=str(maximum),
                               winners=sorted(k for k, cost in peaks.items() if cost == maximum))
    largest = max(Decimal(v["maximum"]) for v in versions.values())
    return dict(manifest_digest=lock["manifest_digest"], run_url=jobs["16"]["run_url"],
                attempt=jobs["16"]["attempt"], versions=versions, max_total_cost=ceil(largest * 10))


def freeze(manifest: Record, runs: list[Record]) -> Record:
    admit(manifest)
    timings = _matched(manifest, manifest["cases"], runs)
    labels = {}
    for case in manifest["cases"]:
        if case["family"] != "plan":
            continue
        key = case["id"]
        for sample in case["samples"]:
            measurements = {}
            for major in MAJORS:
                row = timings[key, major, sample]
                measurements[major] = row["candidate_ns"], row["baseline_ns"]
            label = classify(measurements)
            if label != ("slow" if case["flawed"] else "control"):
                raise ValueError(f"exclude and replace {key} ({label}) before freeze")
            labels[key] = label
    return dict(manifest_digest=digest(manifest), timing_digest=digest(runs), labels=labels,
                tooling=runs[0]["runner"]["commit"], cases=len(manifest["cases"]))


def confirm(manifest: Record, reference: list[Record], confirmation: list[Record],
            run_url: str) -> Record:
    """Verify the first attempt and a full rerun of the same hosted workflow."""
    # Validate each set separately. Both must match the same proposed labels.
    first = freeze(manifest, reference)
    second = freeze(manifest, confirmation)
    if first["tooling"] != second["tooling"]:
        raise ValueError("confirmation used different tooling")
    workflow = reference[0]["runner"]["workflow"]
    for attempt, rows in (("1", reference), ("2", confirmation)):
        for row in rows:
            runner = row["runner"]
            if (runner["run_url"] != run_url or runner["attempt"] != attempt
                    or runner["workflow"] != workflow):
                raise ValueError("need both majors from the designated workflow attempt")
    return dict(run_url=run_url, reference=first, confirmation=second)
