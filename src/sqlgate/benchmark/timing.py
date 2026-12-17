"""Alternate two fixed queries in one job. Never use estimated cost to label speed."""

import hashlib
import json
from collections.abc import Callable
from decimal import Decimal, InvalidOperation
from statistics import median

from sqlgate._seed import IMAGES
from sqlgate.benchmark.scoring import MAJORS, Record
from sqlgate.shop import SEED


def digest(value: object) -> str:
    raw = json.dumps(value, allow_nan=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def _middle(times: list[int]) -> int:
    if (not isinstance(times, list) or len(times) != 5
            or any(type(t) is not int or t <= 0 for t in times)):
        raise ValueError("need five positive integer durations in ns")
    return median(times)


def classify(runs: dict[str, tuple[list[int], list[int]]]) -> str:
    if set(runs) != set(MAJORS):
        raise ValueError("both majors required")
    medians = [(_middle(c), _middle(b)) for c, b in runs.values()]
    if all(c >= 5*b and c-b >= 20_000_000 for c, b in medians):
        return "slow"
    if all(c <= 2*b for c, b in medians):
        return "control"
    return "unstable"


def _summary(candidate: list[int], baseline: list[int]) -> Record:
    c, b = _middle(candidate), _middle(baseline)
    return dict(candidate_ns=candidate, baseline_ns=baseline, candidate_ms=c/1e6,
                baseline_ms=b/1e6, ratio=c/b, difference_ms=(c-b)/1e6)


def measure(execute: Callable[[str], tuple[int, str]], candidate: str, baseline: str,
            *, progress: Record | None = None) -> Record:
    result = {} if progress is None else progress
    result.update(candidate_ns=[], baseline_ns=[])
    for round_number in range(6):
        for name, query in (("candidate", candidate), ("baseline", baseline)):
            elapsed, cost = execute(query)
            if result.setdefault(name + "_cost", cost) != cost:
                raise ValueError("plan cost changed during timing")
            if round_number:
                result[name + "_ns"].append(elapsed)
    result.update(_summary(result["candidate_ns"], result["baseline_ns"]))
    return result


def validate_run(record: Record) -> None:
    """Reject partial, mixed or edited measurements before admitting a pair."""
    runner = record.get("runner")
    if (not runner or runner != record.get("baseline_runner") or record.get("error")
            or record.get("status") != "complete" or record.get("practice") is not False
            or not all(record.get(k) for k in ("id", "baseline_id", "sample", "query_digest",
                                               "baseline_digest", "manifest_digest"))):
        raise ValueError("incomplete or unmatched timing run")
    required = ("image_os", "image_version", "os", "arch", "cpu", "cpus", "memory_kib",
                "run_url", "job", "attempt", "commit", "workflow", "fixture_revision",
                "postgres", "settings", "indexes", "statistics")
    major = runner.get("major")
    if (not all(runner.get(k) for k in required) or runner.get("label") != "ubuntu-latest"
            or major not in MAJORS or runner.get("image") != IMAGES[major]
            or not runner["postgres"].startswith(major + ".") or runner.get("seed") != SEED):
        raise ValueError("runner metadata incomplete")
    if not isinstance(runner["settings"], dict) or runner["settings"].get("autovacuum") != "off":
        raise ValueError("reference measurements require autovacuum off")
    computed = _summary(record.get("candidate_ns"), record.get("baseline_ns"))
    if any(record.get(key) != value for key, value in computed.items()):
        raise ValueError("inconsistent timing summary")
    for key in ("candidate_cost", "baseline_cost"):
        try:
            cost = Decimal(str(record.get(key)))
        except InvalidOperation:
            raise ValueError("missing cost") from None
        if not cost.is_finite() or cost < 0:
            raise ValueError("invalid root cost")
