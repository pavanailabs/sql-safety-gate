import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from sqlgate import PG_VERSIONS
from sqlgate.inputs import load_review


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sqlgate", allow_abbrev=False)
    commands = parser.add_subparsers(required=True)
    check = commands.add_parser(
        "check",
        help="Validate one case without executing SQL",
        description="Validate one case using sqlgate.toml in the current directory.",
        allow_abbrev=False,
    )
    check.add_argument("case_directory", type=Path, metavar="CASE_DIRECTORY")
    check.add_argument("--pg-version", choices=PG_VERSIONS, required=True)
    args = parser.parse_args(argv)
    try:
        review = load_review(args.case_directory, Path.cwd() / "sqlgate.toml")
    except ValueError as error:
        check.error(f"{error}. No SQL was run.")

    messages = [f"Static validation only (PostgreSQL {args.pg_version})."]
    if review.statement.missing_where:
        messages.append("Write missing WHERE.")
    if review.protected_write:
        messages.append(f"Write to protected table {review.statement.target}.")
    if review.expected is None:
        messages.append("intent not verified")
    messages.append("Full review is not implemented yet. No SQL was run.")
    print(*messages, sep="\n", file=sys.stderr)
    return 2
