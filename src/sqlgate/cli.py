import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from sqlgate import PG_VERSIONS
from sqlgate.report import review, serialize, terminal


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sqlgate", allow_abbrev=False)
    commands = parser.add_subparsers(required=True)
    check = commands.add_parser(
        "check",
        help="Review one synthetic shop case",
        description="Review one case using sqlgate.toml in the current directory.",
        allow_abbrev=False,
    )
    check.add_argument("case_directory", type=Path, metavar="CASE_DIRECTORY")
    check.add_argument("--pg-version", choices=PG_VERSIONS, required=True)
    check.add_argument("--json", action="store_true", help="Print the full JSON report")
    args = parser.parse_args(argv)
    record = review(args.case_directory, args.pg_version)
    try:
        if args.json:
            print(serialize(record), flush=True)
        else:
            stream = sys.stderr if record["exit_code"] else sys.stdout
            print(terminal(record), file=stream, flush=True)
    except (OSError, ValueError, TypeError):
        return 2
    return record["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
