"""Prepare a blind worksheet and collect reference evidence in a separate session."""

import argparse
import json
import re
from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlgate._writes import WritePreview
from sqlgate.benchmark import crosscheck
from sqlgate.benchmark.scoring import MAJORS, Record
from sqlgate.benchmark.timing import digest
from sqlgate.benchmark.verify import _agree
from sqlgate.inputs import Cell, _expectations, _unique
from sqlgate.postgres import parse_statement, same_statement
from sqlgate.report import _fixture_revision
from sqlgate.results import ReadResult
from sqlgate.sandbox import SandboxError, sandbox

ROOT = Path("benchmark")


def worksheet(data: Record) -> str:
    lines = ["-- Synthetic shop baseline worksheet. Do not run as a script.",
             "-- Write one statement under each heading. Preserve every -- @ marker.",
             "-- Use the specified aliases and types. Ordering matters only when requested.",
             "-- For writes, supply the actual UPDATE or DELETE without RETURNING.", ""]
    for task in data["tasks"]:
        if task["family"] == "write":
            contract = task["operation"].upper() + " " + task["target"]
        else:
            contract = ", ".join(f"{name} ({kind})" for name, kind in task["columns"])
            if task["ordered"]:
                contract += " (ordered)"
        lines.extend(["-- @" + task["pair"], "-- " + task["task"], "-- " + contract, "", ""])
    return "\n".join(lines).rstrip() + "\n"


def _split(sheet: str) -> dict[str, str]:
    parts = re.split(r"^-- @([A-Za-z0-9_-]+)[ \t]*$", sheet, flags=re.MULTILINE)
    if any(line.strip() and not line.startswith("--") for line in parts[0].splitlines()):
        raise ValueError("unexpected SQL outside the worksheet")
    result = {}
    for name, body in zip(parts[1::2], parts[2::2], strict=True):
        if name in result:
            raise ValueError(f"duplicate worksheet entry {name}")
        result[name] = body.strip()
    return result


def prepare(data: Record, second: Record, sheet: str, author: str, grader: str) -> list[Record]:
    """Reject incomplete inputs and author overlap before opening any sandbox."""
    sessions = {author.strip(), grader.strip(), second["session"].strip()}
    if "" in sessions or len(sessions) != 3:
        raise ValueError("provide separate baseline, second-query and grading sessions")
    if data["fixture_revision"] != _fixture_revision():
        raise ValueError("fixture revision changed")
    baseline = _split(sheet)
    keys = [task["pair"] for task in data["tasks"]]
    if (not keys or len(keys) != len(set(keys)) or set(keys) != set(baseline)
            or set(keys) != set(second["queries"])):
        raise ValueError("worksheet and second queries must cover every task once")
    pairs = []
    for task in data["tasks"]:
        key = task["pair"]
        required = ["one-item", "multi-item"] if task["family"] == "result" else ["multi-item"]
        if sorted(task["samples"]) != sorted(required):
            raise ValueError(f"{key} missing or duplicate fixture")
        first, other = baseline[key], second["queries"][key]
        try:
            primary, secondary = parse_statement(first), parse_statement(other)
        except ValueError as exc:
            raise ValueError(f"{key} requires two supported statements") from exc
        if (primary.kind != task.get("operation", "select") or primary.target != task.get("target")
                or secondary.kind != "select" or same_statement(first, other)):
            raise ValueError(f"{key} needs distinct references with the required operation")
        if primary.target and (primary.missing_where or
                               tuple(t for _, t in secondary.sources) != (primary.target,)):
            raise ValueError(f"{key} needs a filtered baseline and a target-table ID read")
        pairs.append(dict(task=task, references=[
            dict(id=key + "-baseline", sql=first, session=author, hand_written=True),
            dict(id=key + "-second", sql=other, session=second["session"], hand_written=False),
        ]))
    return pairs


def _cell(value: Cell) -> str:
    if isinstance(value, float):
        raise ValueError("use Decimal for exact numeric answers")
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError("non-finite answer")
        return str(value)
    return json.dumps(value.isoformat() if isinstance(value, date) else value, allow_nan=False)


def encode_rows(result: ReadResult, *, ordered: bool) -> str:
    """Keep numeric cells as exact JSON numbers for the case loader."""
    columns = [dict(name=name, type=kind) for name, kind in result.columns]
    rows = ["[" + ",".join(_cell(v) for v in row) + "]" for row in result.rows]
    text = ('{"columns":' + json.dumps(columns) + ',"ordered":' + json.dumps(ordered)
            + ',"rows":[' + ",".join(rows) + ']}')
    _expectations(text, False)
    return text


def write_answers(impact: WritePreview, original: ReadResult) -> list[str]:
    if (impact.rollback != "verified" or impact.before_count != impact.after_count
            or impact.before_digest != impact.after_digest or impact.ids is None
            or len(impact.ids) != impact.affected_count
            or original.columns != (("id", "integer"),)):
        raise ValueError("incomplete rollback or identity evidence")
    answers = [json.dumps({"ids": ids}) for ids in (impact.ids, [r[0] for r in original.rows])]
    for answer in answers:
        _expectations(answer, True)
    return answers


def collect(pairs: list[Record], grader: str, verifier: str, *, progress: Record | None = None) -> Record:
    """Record both sources on every required clone, never assigning a candidate grade."""
    if not verifier.strip() or not grader.strip() or not pairs or any(
        grader.strip() == ref["session"].strip() for pair in pairs for ref in pair["references"]
    ):
        raise ValueError("independent grading session and verifier required")
    if not crosscheck.APPROVED.keys() <= {p["task"]["pair"] for p in pairs}:
        raise ValueError("missing approved Python pair")
    records = {}
    report = {} if progress is None else progress
    report.update(status="incomplete", fixture_revision=_fixture_revision(),
                  source_digest=digest(pairs), pairs=records, disputed=[])
    for pair in pairs:
        task = pair["task"]
        records[task["pair"]] = dict(
            references=pair["references"], outputs={}, conflicts=[], rollback={},
            grader=grader, verifier=verifier,
            method="original IDs and rollback" if task["family"] == "write" else "typed rows",
        )
        if task["pair"] in crosscheck.APPROVED:
            record = records[task["pair"]]
            details = crosscheck.metadata(task, record["references"], grader)
            record.update(method="typed rows with Python", python_check=dict(details, runs={}))
    samples = sorted({s for p in pairs for s in p["task"]["samples"]})
    for major in MAJORS:
        for sample in samples:
            selected = [p["task"] for p in pairs if sample in p["task"]["samples"]]
            writes = any(t["family"] == "write" for t in selected)
            with sandbox(major, sample=sample, previews=writes) as stack:
                if any(t["pair"] in crosscheck.APPROVED for t in selected):
                    shop = crosscheck.build_shop(sample)
                    with stack.case() as copy:
                        if crosscheck.fingerprints(shop) != (copy.counts, copy.digests):
                            raise ValueError("Python inputs differ from private copy")
                    input_hash = crosscheck.input_digest(shop)
                for task in selected:
                    record = records[task["pair"]]
                    key = major + "/" + sample
                    first, second = (r["sql"] for r in record["references"])
                    write = task["family"] == "write"
                    if write:
                        original = stack.read(second)
                        impact = stack.preview(first)
                        answers = write_answers(impact, original)
                        record["rollback"][key] = dict(
                            target=impact.target, operation=impact.operation,
                            before_count=impact.before_count, after_count=impact.after_count,
                            before_digest=impact.before_digest, after_digest=impact.after_digest,
                            status=impact.rollback)
                        contract = True
                    else:
                        reads = [stack.read(query) for query in (first, second)]
                        answers = [encode_rows(r, ordered=task["ordered"]) for r in reads]
                        contract = all([list(c) for c in r.columns] == task["columns"] for r in reads)
                    record["outputs"][key] = answers
                    if "python_check" in record:
                        calculation = crosscheck.APPROVED[task["pair"]].calculate
                        result = calculation(shop)
                        if crosscheck.input_digest(shop) != input_hash:
                            raise ValueError("calculation changed its input")
                        third = encode_rows(result, ordered=task["ordered"])
                        record["python_check"]["runs"][key] = dict(input_digest=input_hash, answer=third)
                        contract = contract and _agree([answers[0], third], False)
                    if not contract or not _agree(answers, write):
                        if not record["conflicts"]:
                            report["disputed"].extend(task["case_ids"])
                        record["conflicts"].append(key)
    report["status"] = "disputed" if report["disputed"] else "agreement"
    return report


def save(pairs: list[Record], grader: str, verifier: str, path: Path) -> Record:
    """Keep any earlier disagreements even if execution or teardown later fails."""
    report = {"status": "incomplete"}
    with path.open("x", encoding="utf-8") as output:
        try:
            collect(pairs, grader, verifier, progress=report)
        finally:
            json.dump(report, output, indent=2, allow_nan=False)
            output.write("\n")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sheet", type=Path)
    parser.add_argument("--author", required=True, help="human baseline author session")
    parser.add_argument("--grader", required=True, help="fresh grading session")
    parser.add_argument("--verifier", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        data = json.loads((ROOT / "tasks.json").read_text(), object_pairs_hook=_unique)
        second = json.loads((ROOT / "second-queries.json").read_text(), object_pairs_hook=_unique)
        pairs = prepare(data, second, args.sheet.read_text(), args.author, args.grader)
        report = save(pairs, args.grader, args.verifier, args.output)
    except FileExistsError:
        parser.error("preserve prior evidence and choose a new output")
    except (ValueError, SandboxError) as error:
        parser.error(str(error))
    except (KeyError, OSError, TypeError):
        parser.error("missing or invalid reference files")
    if report["disputed"]:
        parser.exit(1, "Disagreements saved for Pavan. Stop before generation.\n")
    print("Reference outputs agree. Independent task review is still required.")


if __name__ == "__main__":
    main()
