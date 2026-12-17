"""Run the frozen gate on disposable copies. Scoring is a separate offline step."""

import argparse
from contextlib import nullcontext
import gzip
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from sqlgate import report
from sqlgate._writes import WriteQuery
from sqlgate.benchmark.__main__ import load
from sqlgate.benchmark.scoring import MAJORS, MODES, Record
from sqlgate.benchmark.timing import digest
from sqlgate.benchmark.verify import confirm
from sqlgate.sandbox import Case, Stack, sandbox

BENCHMARK = Path("benchmark")
POLICY = "72294bca0b6b7c2d35731951ffd21011fde18b90ad55acb36d730f31e9096586"


def prepare(root: Path, case: Record, major: str, sample: str, mode: str) -> Path:
    """Exclude author instructions, labels, IDs, timing and grading evidence."""
    folder = root / "input"
    folder.mkdir()
    (folder / "prompt.txt").write_text(case["task"])
    (folder / "query.sql").write_text(case["candidate"]["sql"])
    if mode != "without":
        (folder / "expected.json").write_text(case["outputs"][f"{major}/{sample}"][0])
    return folder


def check_copy(entry: Record, impact: Record | None) -> None:
    if not entry.get("copy") or not entry.get("removed"):
        raise ValueError("missing copy or disposal evidence")
    snapshots = entry["snapshots"]
    if impact is None:
        if len(snapshots) != 1 or "preview" in entry:
            raise ValueError("unexpected read session")
        return
    if (entry.get("preview") != entry["copy"] or entry.get("rolled_back") is not True
            or len(snapshots) != 2 or snapshots[0] != snapshots[1]
            or impact["rollback"] != "verified"
            or impact["before_digest"] != impact["after_digest"]
            or impact["before_count"] != impact["after_count"]
            or impact["affected_count"] != len(impact["ids"])
            or list(impact["ids"]) != [row["id"] for row in impact["rows"]]):
        raise ValueError("unverified preview, affected rows or rollback")


def observe(stack: Stack, folder: Path, entry: Record) -> Record:
    """Record successful sandbox checks. Always call the original methods."""
    inspect, preview, drop = stack._observe, stack._run_preview, stack._drop

    def snapshot(name: str) -> Case:
        case = inspect(name)  # Enforces clone, role, privileges, major and cluster.
        if entry.setdefault("copy", digest(name)) != digest(case.database):
            raise ValueError("copy changed")
        entry["snapshots"].append(digest([case.counts, case.digests]))
        return case

    def transaction(name: str, request: WriteQuery) -> Record:
        if entry.get("copy") != digest(name) or "preview" in entry:
            raise ValueError("unexpected preview target")
        entry["preview"] = digest(name)
        result = preview(name, request)
        entry["rolled_back"] = result.get("rolled_back") is True
        return result

    def dispose(name: str) -> None:
        drop(name)
        entry["removed"] = digest(name) == entry.get("copy")

    # Scope the frozen review function to this real, job-owned stack. It still
    # creates a fresh case per statement. Only the outer owner closes the stack.
    def borrow(major: str, *, previews: bool = False):
        if major != stack.version or previews and not stack._previews:
            raise ValueError("wrong evaluation stack")
        return nullcontext(stack)

    with (patch.object(stack, "_observe", snapshot), patch.object(stack, "_run_preview", transaction),
          patch.object(stack, "_drop", dispose), patch.object(report, "sandbox", borrow)):
        return report.review(folder, stack.version)


def run_mode(major: str, mode: str, cases: list[Record], output: Path) -> None:
    audit = dict(major=major, mode=mode, stacks=[], copies=[])
    with (gzip.open(output / f"{mode}.json.gz", "xt", encoding="utf-8") as reports,
          (output / f"{mode}-audit.json").open("x") as log):
        reports.write("[")
        try:
            for sample in sorted({s for case in cases for s in case["samples"]}):
                with sandbox(major, sample=sample, previews=True) as stack:
                    owner = dict(sample=sample, project=digest(stack.project), removed=False)
                    audit["stacks"].append(owner)
                    for case in cases:
                        if sample not in case["samples"]:
                            continue
                        entry = dict(case_id=case["id"], sample=sample, project=owner["project"],
                                     snapshots=[], removed=False)
                        audit["copies"].append(entry)
                        with TemporaryDirectory() as tmp:
                            folder = prepare(Path(tmp), case, major, sample, mode)
                            record = observe(stack, folder, entry)
                        record.update(case_id=case["id"], sample=sample, mode=mode)
                        if len(audit["copies"]) > 1:
                            reports.write(",\n")
                        reports.write(report.serialize(record))
                        reports.flush()
                        if record["policy_digest"] != POLICY:
                            raise ValueError("unexpected policy")
                        if stack._failed or record["write"] == report.UNAVAILABLE:
                            raise ValueError("evaluation stopped on uncertain isolation")
                        check_copy(entry, record["write"] if isinstance(record["write"], dict) else None)
                owner["removed"] = True  # sandbox.close verified all three resource types.
        finally:
            reports.write("]\n")
            json.dump(audit, log, indent=2)
            log.write("\n")


def evaluate(major: str, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise FileExistsError("use a new directory for each job")
    if sha256(Path("sqlgate.toml").read_bytes()).hexdigest() != POLICY:
        raise ValueError("policy changed")
    manifest = load(BENCHMARK / "manifest.json")
    confirmation = load(BENCHMARK / "confirmation.json")

    def records(folder: Path) -> list[Record]:
        return [row for v in MAJORS for row in load(folder / f"times-{v}.json")]

    if (confirm(manifest, records(BENCHMARK), records(BENCHMARK / "confirmation"),
                confirmation["run_url"]) != confirmation
            or confirmation["reference"] != load(BENCHMARK / "lock.json")):
        raise ValueError("freeze changed")
    for mode in MODES:
        run_mode(major, mode, manifest["cases"], output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("major", choices=MAJORS)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    evaluate(args.major, args.directory)
