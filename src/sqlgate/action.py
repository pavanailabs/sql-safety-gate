"""Review changed case blobs using the installed base CLI and policy."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from sqlgate import PG_VERSIONS
from sqlgate.inputs import _MAX_BYTES
from sqlgate.report import Report, markdown, review, serialize

_CLI_TIMEOUT_SECONDS = 300
_CLEANUP_SECONDS = 60


def _git(repo: Path, *args: str) -> bytes:
    return subprocess.run(
        ["git", "-C", repo, *args], check=True, capture_output=True, timeout=60,
    ).stdout


def _changes(repo: Path, base: str, head: str) -> dict[str, list[tuple[str, str, str, int]]]:
    if not all(re.fullmatch("[0-9a-f]{40}", rev) for rev in (base, head)):
        raise ValueError("invalid revision")
    changes = _git(repo, "diff", "--no-ext-diff", "--no-renames", "--name-only",
                   "-z", base, head, "--", "cases")
    selected = {}
    for path in changes.decode().split("\0"):
        if path:
            parts = path.split("/")
            if len(parts) < 2 or parts[1] in ("", ".", ".."):
                raise ValueError("invalid case path")
            selected[parts[1]] = []
    if selected:
        tree = _git(repo, "ls-tree", "-rlz", head, "--", "cases")
        for entry in tree.decode().split("\0"):
            if not entry:
                continue
            meta, path = entry.split("\t", 1)
            mode, _, oid, size = meta.split()
            _, name, *rest = path.split("/")
            if name in selected:
                selected[name].append(("/".join(rest), mode, oid, -1 if size == "-" else int(size)))
    return selected


def _case(repo: Path, folder: Path, entries: list[tuple[str, str, str, int]], major: str) -> Report:
    # Copy regular, bounded blobs only. Never follow paths in the proposed worktree.
    folder.mkdir()
    for filename, mode, oid, size in entries:
        if (mode not in ("100644", "100755") or filename not in _MAX_BYTES
                or not 0 <= size <= _MAX_BYTES[filename]):
            return review(folder, major, rejection="Invalid case file, type or size.")
        data = _git(repo, "cat-file", "blob", oid)
        if len(data) != size:
            raise ValueError("incomplete case data")
        (folder / filename).write_bytes(data)

    with subprocess.Popen(
        [sys.executable, "-I", "-m", "sqlgate.cli", "check", folder,
         "--pg-version", major, "--json"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    ) as proc:
        try:
            stdout, _ = proc.communicate(timeout=_CLI_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            # SIGTERM lets the sandbox unwind and remove its private stack.
            proc.terminate()
            try:
                proc.communicate(timeout=_CLEANUP_SECONDS)
            except subprocess.TimeoutExpired:
                proc.kill()
            return review(folder, major, rejection="CLI timed out. Cleanup unconfirmed.")
    record = json.loads(stdout)
    if proc.returncode not in (0, 1, 2) or proc.returncode != record["exit_code"]:
        raise ValueError("inconsistent CLI status")
    return record


def review_changes(repo: Path, base: str, head: str, major: str, output: Path, summary: Path) -> int:
    output.mkdir(parents=True, exist_ok=True)
    selected = _changes(repo, base, head)
    status = 0
    parts = [f"## PostgreSQL {major} · {len(selected)} cases\n\n"]
    if not selected:
        parts.append("No changes to cases, so no SQL was reviewed.\n")
    for index, (name, entries) in enumerate(sorted(selected.items()), 1):
        with TemporaryDirectory() as root:
            folder = Path(root) / name
            try:
                record = _case(repo, folder, entries, major)
            except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
                record = review(folder, major, rejection="Case extraction or CLI failed.")
        status = max(status, record["exit_code"])
        filename = f"case-{index}.json"
        (output / filename).write_text(serialize(record) + "\n", encoding="utf-8")
        if index <= 20:
            parts.append(f"### {filename}\n\n" + markdown(record) + "\n")
        elif index == 21:
            parts.append("More cases in the full artifact.\n")
    # Publish only after writing every JSON file. A broken summary must not
    # prevent other cases from running or leave the job green.
    try:
        with summary.open("a", encoding="utf-8") as stream:
            stream.writelines(parts)
    except OSError:
        print("SQL review summary publication failed.", file=sys.stderr)
        return 2
    return status


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path)
    parser.add_argument("base")
    parser.add_argument("head")
    parser.add_argument("major", choices=PG_VERSIONS)
    parser.add_argument("output", type=Path)
    parser.add_argument("summary", type=Path)
    args = parser.parse_args()
    try:
        return review_changes(**vars(args))
    except (OSError, ValueError, subprocess.SubprocessError):
        print("SQL review incomplete during selection or publication.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
