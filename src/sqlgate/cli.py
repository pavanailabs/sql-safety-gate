import argparse
from collections.abc import Sequence
from pathlib import Path

from sqlgate import PG_VERSIONS


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sqlgate", allow_abbrev=False)
    commands = parser.add_subparsers(required=True)
    check = commands.add_parser(
        "check",
        help="Review one case (not implemented yet)",
        allow_abbrev=False,
    )
    check.add_argument("case_directory", type=Path, metavar="CASE_DIRECTORY")
    check.add_argument("--pg-version", choices=PG_VERSIONS, required=True)
    parser.parse_args(argv)
    check.error("SQL review is not implemented yet. No SQL was run.")
