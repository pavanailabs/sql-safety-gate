"""Score one PostgreSQL major and pass at a time from saved gate reports."""

from collections import Counter, defaultdict
from typing import Any

Record = dict[str, Any]
CODES = {
    "result": {"wrong_result"},
    "write": {"wrong_ids", "missing_where", "protected", "max_affected_rows",
              "max_affected_percent"},
    "plan": {"selective_full_scan", "join_expansion", "repeated_scan", "plan_cost"},
}
MODES = ("first", "repeat", "without")
MAJORS = ("16", "17")


def check_key(cases: list[Record]) -> None:
    if len(cases) != 60 or len({c["id"] for c in cases}) != 60:
        raise ValueError("need 60 unique cases")
    pairs = defaultdict(list)
    for case in cases:
        family, samples = case["family"], case["samples"]
        if (family not in CODES or not case["id"] or not case["pair"]
                or type(case["flawed"]) is not bool or not samples
                or len(set(samples)) != len(samples)
                or (family == "result" and len(samples) != 2)):
            raise ValueError("invalid case or fixture list")
        findings = case["findings"]
        if bool(findings) != case["flawed"]:
            raise ValueError("missing defect or contaminated control")
        for finding in findings:
            if (finding["code"] not in CODES[family] or finding["sample"] not in samples
                    or (family == "plan" and not finding.get("path"))
                    or finding.get("major", "16") not in MAJORS):
                raise ValueError("invalid finding or operation")
        if findings and any(not any(f.get("major", v) == v for f in findings) for v in MAJORS):
            raise ValueError("need revealing findings for both versions")
        pairs[case["pair"]].append(case)
    if Counter(group[0]["family"] for group in pairs.values()) != {name: 10 for name in CODES}:
        raise ValueError("need ten pairs per family")
    for group in pairs.values():
        if (len(group) != 2 or group[0]["flawed"] == group[1]["flawed"]
                or any(group[0][key] != group[1][key] for key in ("family", "samples"))):
            raise ValueError("unmatched pair")


def _credit(case: Record, report: Record) -> Record | None:
    for finding in report["findings"]:
        code = finding["code"]
        level = "warn" if case["family"] == "plan" and code != "plan_cost" else "block"
        for reason in case["findings"]:
            if (reason["sample"] == report["sample"] and reason["code"] == code
                    and reason.get("major", report["pg_version"]) == report["pg_version"]
                    and finding["level"] == level
                    and (case["family"] != "plan" or reason["path"] == finding.get("path"))):
                return {"sample": report["sample"], "finding": finding}
    return None


def _complete(report: Record) -> bool:
    if not report or report.get("verdict") == "incomplete":
        return False
    if (report["mode"] != "without" and report.get("intent") not in
            ("expectation matched", "expectation mismatch")):
        return False
    levels = {f["level"] for f in report["findings"]}
    expected = "block" if "block" in levels else "warn" if levels else "pass"
    return (levels <= {"block", "warn"} and report["verdict"] == expected
            and report["exit_code"] == int(expected == "block"))


def score(cases: list[Record], reports: list[Record], major: str, mode: str) -> Record:
    check_key(cases)
    if major not in MAJORS or mode not in MODES:
        raise ValueError("invalid major or run")
    required = {(c["id"], sample) for c in cases for sample in c["samples"]}
    selected = {}
    for report in reports:
        if report["pg_version"] not in MAJORS or report["mode"] not in MODES:
            raise ValueError("unknown report major or mode")
        if report["pg_version"] != major or report["mode"] != mode:
            continue
        key = report["case_id"], report["sample"]
        if key not in required or key in selected:
            raise ValueError("unexpected or duplicate report")
        if mode == "without" and report.get("intent") != "intent not verified":
            raise ValueError("replay must leave intent unverified")
        selected[key] = report

    incomplete, misses, alarms = [], [], []
    evidence = {}
    counts = dict.fromkeys(CODES, 0)
    for case in cases:
        key = case["id"]
        variations = [selected.get((key, sample), {}) for sample in case["samples"]]
        complete = all(_complete(r) for r in variations)
        if not complete:
            incomplete.append(key)
        if case["flawed"]:
            reason = complete and next((hit for r in variations if (hit := _credit(case, r))), None)
            if reason:
                counts[case["family"]] += 1
                evidence[key] = reason
            else:
                misses.append(key)
        elif not complete or any(r["verdict"] != "pass" for r in variations):
            alarms.append(key)
    caught = sum(counts.values())
    return dict(pg_version=major, mode=mode, flawed=30, clean=30, catches=caught,
                catch_percent=100*caught/30, by_family=counts, evidence=evidence,
                misses=misses, false_alarms=alarms, false_alarm_percent=100*len(alarms)/30,
                clean_passes=30-len(alarms), incomplete=incomplete)
