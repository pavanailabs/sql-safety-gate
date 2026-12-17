"""Replay the four synthetic PR examples and compare complete CLI reports."""

import argparse
import json
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import Any

CASES = ("product-price", "paid-revenue", "batch-size", "cancel-overdue")
MODES = ("without", "expected", "fixed")
Report = dict[str, Any]


def prepare(root: Path, name: str, mode: str) -> Path:
    source = Path("cases") / name
    if mode != "fixed" and name in ("paid-revenue", "cancel-overdue"):
        source = Path("demo") / name
    folder = root / name
    folder.mkdir()
    for filename in ("prompt.txt", "query.sql", "expected.json"):
        if mode != "without" or filename != "expected.json":
            copyfile(source / filename, folder / filename)
    return folder


def saved(major: str, mode: str, name: str) -> Report:
    path = Path("evidence/07-ship") / mode / major / f"{name}.json"
    return json.loads(path.read_text())


def run(folder: Path, major: str, expected: Report) -> Report:
    proc = subprocess.run(
        [sys.executable, "-I", "-m", "sqlgate.cli", "check", folder,
         "--pg-version", major, "--json"], capture_output=True, text=True,
    )
    actual = json.loads(proc.stdout)
    if proc.returncode == 2:
        raise ValueError(f"{folder.name} incomplete: {actual['findings']}")
    if proc.returncode != expected["exit_code"] or actual != expected:
        raise ValueError(f"{folder.name} differs from the saved review. Inspect with sqlgate check.")
    return actual


def observation(record: Report) -> str:
    if isinstance(record["write"], dict):
        write = record["write"]
        return f"orders {write['ids']}, rollback {write['rollback']}"
    if record["case_id"] == "batch-size":
        return f"{record['result']['rows'][0][0]} orders, root cost {record['plan']['root_cost']}"
    return "$" + str(record["result"]["rows"][0][0])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pg-version", required=True, choices=("16", "17"))
    parser.add_argument("--offline", action="store_true", help="Display saved reports only")
    parser.add_argument("--mode", choices=MODES, help="Run only one part of the rehearsal")
    args = parser.parse_args()
    print(f"PostgreSQL {args.pg_version} | " + ("saved reports" if args.offline else "live CLI"))
    try:
        for mode in (args.mode,) if args.mode else MODES:
            print(f"\n{mode.upper()}", flush=True)
            for name in CASES:
                record = saved(args.pg_version, mode, name)
                if not args.offline:
                    with TemporaryDirectory() as tmp:
                        folder = prepare(Path(tmp), name, mode)
                        record = run(folder, args.pg_version, record)
                print(f"{name:16} {record['verdict']:6} {record['intent']:21} "
                      f"{observation(record)}", flush=True)
    except (OSError, ValueError) as error:
        print(f"Rehearsal stopped: {error}", file=sys.stderr)
        return 1
    if not args.offline:
        print("\nAll selected reports and exits match the saved evidence.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
