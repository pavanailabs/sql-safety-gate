"""Audit saved reports offline, then apply the #12 scorer separately to each pass."""

import argparse
from collections import Counter
import csv
from decimal import Decimal
import gzip
from io import StringIO
import json
from pathlib import Path

from sqlgate.benchmark.__main__ import load
from sqlgate.benchmark.scoring import MAJORS, MODES, Record, score
from sqlgate.benchmark.timing import digest
from sqlgate.benchmark.verify import freeze
from sqlgate.inputs import _cell, _expectations, _unique
from sqlgate.results import ReadResult, compare
from tools.evaluate import BENCHMARK, POLICY, check_copy


def check_read(result: Record, observation: str) -> None:
    """Compare with the independent candidate observation, including wrong results."""
    expected = _expectations(observation, False)
    columns = tuple((name, kind) for name, kind in result["columns"])

    def decode(value: object, kind: str) -> object:
        # Report JSON encodes exact decimal cells as strings.
        return _cell(Decimal(value) if kind == "numeric" and value is not None else value, kind)

    actual = ReadResult(columns, tuple(
        tuple(decode(v, kind) for v, (_, kind) in zip(row, columns, strict=True))
        for row in result["rows"]))
    if (compare(actual, expected).blocked or actual.row_count != result["row_count"]
            or actual.duplicates != result["duplicates"]
            or list(actual.null_counts) != result["null_counts"]):
        raise ValueError("result differs from independent observation")


def check_write(impact: Record, preview: Record) -> None:
    for field in ("target", "operation", "before_count", "before_digest",
                  "after_count", "after_digest", "rollback"):
        if impact[field] != preview[field]:
            raise ValueError(f"preview mismatch: {field}")
    if (impact["affected_count"] != preview["affected"]
            or digest(impact["ids"]) != preview["ids_sha256"]
            or digest(impact["rows"]) != preview["rows_sha256"]):
        raise ValueError("affected rows differ from independent preview")


def differences(first: Record, other: Record, mode: str) -> list[str]:
    fields = ["result", "plan", "write"]
    if mode == "repeat":
        fields.extend(["verdict", "exit_code", "findings", "comparison", "intent"])
    return [field for field in fields if first[field] != other[field]]


def check_isolation(audit: Record, reports: list[Record],
                    projects: set[str], copies: set[str]) -> None:
    samples = {r["sample"] for r in reports}
    stacks = {}
    for stack in audit["stacks"]:
        project = stack["project"]
        if (not project or project in projects or not stack["removed"]
                or stack["sample"] in stacks):
            raise ValueError("reused or unverified stack")
        projects.add(project)
        stacks[stack["sample"]] = project
    if stacks.keys() != samples:
        raise ValueError("missing stack evidence")
    for entry, record in zip(audit["copies"], reports, strict=True):
        if (entry["copy"] in copies or entry["case_id"] != record["case_id"]
                or entry["sample"] != record["sample"]
                or entry["project"] != stacks[record["sample"]]):
            raise ValueError("reused or mismatched copy")
        copies.add(entry["copy"])
        impact = record["write"]
        check_copy(entry, None if impact == "inapplicable" else impact)


def build(root: Path) -> Record:
    manifest = load(BENCHMARK / "manifest.json")
    timings = [row for v in MAJORS for row in load(BENCHMARK / f"times-{v}.json")]
    if freeze(manifest, timings) != load(BENCHMARK / "lock.json"):
        raise ValueError("benchmark lock mismatch")
    cases = {c["id"]: c for c in manifest["cases"]}
    expected = {(k, s) for k, c in cases.items() for s in c["samples"]}
    projects, copies = set(), set()
    output = {}
    for major in MAJORS:
        output[major] = {}
        first = {}
        for mode in MODES:
            with gzip.open(root / major / f"{mode}.json.gz", "rt") as stream:
                reports = json.load(stream, object_pairs_hook=_unique)
            audit = load(root / major / f"{mode}-audit.json")
            if (audit["major"] != major or audit["mode"] != mode
                    or len(reports) != len(expected)
                    or {(r["case_id"], r["sample"]) for r in reports} != expected):
                raise ValueError("incomplete or mismatched evaluation")
            check_isolation(audit, reports, projects, copies)
            verdicts, changes = {}, {}
            priority = ["pass", "warn", "block", "incomplete"]
            previews = 0
            for record in reports:
                key, sample = record["case_id"], record["sample"]
                if (record["pg_version"] != major or record["mode"] != mode
                        or record["policy_digest"] != POLICY
                        or record["fixture_revision"] != manifest["fixture_revision"]):
                    raise ValueError("report revision or pass mismatch")
                if mode == "first":
                    first[key, sample] = record
                elif delta := differences(first[key, sample], record, mode):
                    changes[f"{key}/{sample}"] = delta
                case = cases[key]
                version = f"{major}/{sample}"
                if case["family"] == "write":
                    check_write(record["write"], case["previews"][version])
                    previews += 1
                else:
                    check_read(record["result"], case["observed_outputs"][version])
                verdicts[key] = max(verdicts.get(key, "pass"), record["verdict"], key=priority.index)
            output[major][mode] = dict(
                score=score(manifest["cases"], reports, major, mode),
                reports=len(reports), verified_previews=previews, verdicts=verdicts,
                counts=dict(Counter(verdicts.values())), differences_from_first=changes)
    return output


def timing_index() -> str:
    """Flatten the reference attempt for readers. Full settings stay in the source JSON."""
    measurements = ("id", "sample", "baseline_id", "candidate_ms", "baseline_ms",
                    "ratio", "difference_ms", "candidate_cost", "baseline_cost")
    environment = ("major", "postgres", "label", "os", "image_os", "image_version", "arch",
                   "cpu", "cpus", "memory_kib", "run_url", "job", "attempt", "commit",
                   "workflow", "seed", "fixture_revision", "image", "statistics")
    text = StringIO()
    table = csv.writer(text, lineterminator="\n")
    table.writerow((*measurements, *environment, "source", "array_index"))
    for major in MAJORS:
        source = BENCHMARK / f"times-{major}.json"
        for index, row in enumerate(load(source)):
            table.writerow((*(row[key] for key in measurements),
                            *(row["runner"][key] for key in environment), source, index))
    return text.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--timings", action="store_true")
    if parser.parse_args().timings:
        print(timing_index(), end="")
    else:
        print(json.dumps(build(BENCHMARK / "evaluation"), indent=2, allow_nan=False))
