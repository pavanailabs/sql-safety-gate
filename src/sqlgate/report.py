"""Build one versioned review record for all output formats."""

import hashlib
import html
import json
from dataclasses import asdict
from datetime import date
from decimal import Decimal
from importlib.metadata import version
from importlib.resources import files
from pathlib import Path
from typing import Any

from sqlgate._writes import WritePreview
from sqlgate.inputs import ExpectedRows, load_case
from sqlgate.plans import Plan, assess
from sqlgate.policy import load_policy
from sqlgate.results import compare
from sqlgate.sandbox import SandboxError, sandbox
from sqlgate.shop import SEED

Report = dict[str, Any]
UNAVAILABLE = "unavailable"
NA = "inapplicable"


def decide(levels: list[str]) -> tuple[str, int]:
    if "error" in levels:
        return "incomplete", 2
    if "block" in levels:
        return "block", 1
    return ("warn" if "warn" in levels else "pass"), 0


def _fixture_revision() -> str:
    shop = files("sqlgate.shop")
    digest = hashlib.sha256()
    for filename in ("__init__.py", "schema.sql"):
        digest.update(shop.joinpath(filename).read_bytes())
    return digest.hexdigest()


def review(folder: Path, major: str, *, rejection: str | None = None) -> Report:
    findings = []

    def add(level: str, code: str, message: str) -> None:
        findings.append({"level": level, "code": code, "message": message})

    record = {
        "schema_version": 1, "engine_version": version("sql-safety-gate"),
        "case_id": folder.name, "pg_version": major,
        "fixture_revision": _fixture_revision(), "seed": SEED,
        "policy_digest": UNAVAILABLE, "limits": UNAVAILABLE, "findings": findings,
        "intent": "intent not verified", "result": UNAVAILABLE, "plan": UNAVAILABLE,
        "write": UNAVAILABLE, "comparison": UNAVAILABLE,
    }
    step = "validation"
    try:
        policy = load_policy(Path.cwd() / "sqlgate.toml")
        record["policy_digest"] = policy.digest
        record["limits"] = {
            "max_total_cost": policy.max_total_cost,
            "max_affected_rows": policy.max_affected_rows,
            "max_affected_percent": policy.max_affected_percent,
            "protected_tables": sorted(policy.protected_tables),
        }
        if rejection:
            raise ValueError(rejection)
        case = load_case(folder, policy)
        if case.expected is not None:
            record["intent"] = "expectation not evaluated"

        def observe(plan: Plan) -> None:
            nonlocal step
            record["plan"] = {
                "original": plan.original, "root_cost": plan.root_cost,
                "nodes": [{**asdict(node), "label": node.label} for node in plan.nodes],
                "costliest": [node.path for node in plan.costliest],
            }
            findings.extend(assess(plan, policy.max_total_cost))
            step = "write preview" if case.statement.target else "read"

        if case.statement.target:
            record["result"] = NA
            if case.statement.missing_where:
                add("block", "missing_where", "Write missing WHERE.")
            if case.protected_write:
                add("block", "protected", f"Write to protected table {case.statement.target}.")

            def capture(impact: WritePreview) -> None:
                record["write"] = asdict(impact)

            step = "sandbox setup"
            with sandbox(major, previews=True) as stack:
                step = "write preview"
                stack.preview(case.statement.sql, on_plan=observe, on_impact=capture)
                if record["plan"] == UNAVAILABLE or record["write"] == UNAVAILABLE:
                    raise SandboxError("Missing preview evidence")
                step = "cleanup"
            # A verified rollback alone cannot approve the scope of a write.
            add("error", "write_policy", "Write limits and expected ID checks are pending.")
        else:
            record["write"] = NA

            step = "sandbox setup"
            with sandbox(major) as stack:
                step = "planning"
                result = stack.read(case.statement.sql, on_plan=observe)
                if record["plan"] == UNAVAILABLE:
                    raise SandboxError("Missing plan evidence")
                step = "comparison"
                expected = case.expected
                if expected is not None and not isinstance(expected, ExpectedRows):
                    raise ValueError("invalid read expectation")
                diff = compare(result, expected)
                record["intent"] = diff.intent
                record["result"] = {
                    "columns": result.columns, "rows": result.rows,
                    "row_count": result.row_count, "null_counts": result.null_counts,
                    "duplicates": result.duplicates,
                    "joins": [asdict(join) for join in result.joins],
                    "filtered": asdict(result.filtered) if result.filtered else UNAVAILABLE,
                }
                record["comparison"] = NA if expected is None else {
                    **asdict(diff), "expected": asdict(expected),
                }
                if diff.blocked:
                    add("block", "wrong_result", "Result differs from the expected answer.")
                step = "cleanup"
    except ValueError as error:
        if step == "validation":
            add("error", step, f"{error}. No SQL was run.")
        else:
            add("error", step, f"Failed during {step}.")
    except SandboxError as error:
        add("error", step, f"Failed during {step}. {error}")
    except Exception:
        # Do not forward raw driver errors, paths or exception traces to PR output.
        add("error", step, f"Failed during {step}.")
    record["verdict"], record["exit_code"] = decide([f["level"] for f in findings])
    return record


def _encode(value: object) -> str:
    if isinstance(value, (Decimal, date)):
        return str(value)
    raise TypeError("unsupported report value")


def serialize(record: Report) -> str:
    return json.dumps(record, default=_encode, ensure_ascii=True, allow_nan=False)


def _sample(values: list) -> str:
    shown = json.dumps(values[:5], default=_encode, ensure_ascii=True)
    return shown if len(values) <= 5 else f"{shown} (5 of {len(values)})"


def _fanout(data: dict) -> str:
    sources = [
        f"{s['alias']} distinct {s['distinct']} repeated {_sample(s['repeated'])}"
        for s in data["sources"][:5]
    ]
    return f"{data['rows']} rows. " + " / ".join(sources)


def terminal(record: Report) -> str:
    lines = [
        f"{record['verdict'].upper()} | {record['case_id']} | PostgreSQL {record['pg_version']}",
        f"Intent | {record['intent']}",
        f"Policy SHA-256 | {record['policy_digest']}",
    ]
    plan = record["plan"]
    if isinstance(plan, dict):
        lines.append(f"Plan | {plan['nodes'][0]['label']} | Root cost {plan['root_cost']} "
                     f"planner units | Limit {record['limits']['max_total_cost']}")
        nodes = {node["path"]: node for node in plan["nodes"]}
        for path in plan["costliest"]:
            node = nodes[path]
            lines.append(f"Estimate | {node['label']} | {node['estimated_rows']} rows, "
                         f"inclusive cost {node['total_cost']}")
    else:
        lines.append(f"Plan | {plan}")
    write = record["write"]
    if isinstance(write, dict):
        lines.append(f"Write | {write['operation']} on {write['target']} | "
                     f"{write['before_count']} original rows | Rollback {write['rollback']}")
        if write["affected_count"] is not None:
            lines.append(f"Affected | {write['affected_count']} rows | IDs {_sample(write['ids'])}")
            lines.append(f"Records | {_sample(write['rows'])}")
        else:
            lines.append("Affected | unavailable")
    else:
        lines.append(f"Write | {write}")
    lines.extend(f"{f['level']} | {f['message']}" for f in record["findings"])
    result = record["result"]
    if isinstance(result, dict):
        lines.extend([
            f"Output | {result['row_count']} rows, {result['duplicates']} duplicate rows",
            f"Columns | {_sample(result['columns'])} | Nulls | {_sample(result['null_counts'])}",
            f"Rows | {_sample(result['rows'])}",
        ])
        for i, join in enumerate(result["joins"][:5], 1):
            lines.append(f"Join {i} | {join['left_rows']} left, {join['right_rows']} right, "
                         f"lost {join['lost_left']} left and {join['lost_right']} right, "
                         + _fanout(join["output"]))
        if isinstance(result["filtered"], dict):
            lines.append("Before aggregation | " + _fanout(result["filtered"]))
    else:
        lines.append(f"Result | {result}")
    diff = record["comparison"]
    if isinstance(diff, dict):
        if diff["column_mismatch"]:
            lines.append(f"Expected columns | {_sample(diff['expected']['columns'])}")
        if diff["order_mismatch"]:
            lines.append("Row order differs.")
        lines.extend([f"Missing | {_sample(diff['missing'])}", f"Extra | {_sample(diff['extra'])}"])
    # Keep untrusted names on their own logical line and neutralize control characters.
    safe = []
    for line in lines:
        text = "".join(c if c.isprintable() else ascii(c)[1:-1] for c in line)
        safe.append(text if len(text) <= 512 else text[:509] + "...")
    return "\n".join(safe)


def markdown(record: Report) -> str:
    return "<pre>" + html.escape(terminal(record)) + "</pre>\n"
