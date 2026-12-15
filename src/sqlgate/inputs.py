"""Read one flat, untrusted case and a separate reviewed policy."""

import json
import os
import stat
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from sqlgate.policy import Policy, load_policy
from sqlgate.postgres import Statement, parse_statement

Cell = int | Decimal | date | str | bool | None
_TYPES = {"integer", "bigint", "numeric", "text", "date", "boolean"}
_MAX_BYTES = {"prompt.txt": 65536, "query.sql": 65536, "expected.json": 8 * 1024 * 1024}


@dataclass(frozen=True)
class ExpectedRows:
    columns: tuple[tuple[str, str], ...]
    rows: tuple[tuple[Cell, ...], ...]
    ordered: bool


@dataclass(frozen=True)
class ExpectedIDs:
    ids: frozenset[int]


@dataclass(frozen=True)
class Review:
    case_id: str
    prompt: str
    statement: Statement
    expected: ExpectedRows | ExpectedIDs | None
    policy: Policy

    @property
    def protected_write(self) -> bool:
        return self.statement.target in self.policy.protected_tables


def _read(directory: int, name: str) -> str:
    # Open relative to the same directory even if its path is replaced.
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise ValueError(f"{name}: expected a regular file")
            limit = _MAX_BYTES[name]
            with os.fdopen(fd, "rb", closefd=False) as stream:
                raw = stream.read(limit + 1)
        finally:
            os.close(fd)
        text = raw.decode("utf-8")
    except (OSError, UnicodeError):
        raise ValueError(f"{name}: missing or unreadable UTF-8 file") from None
    if len(raw) > limit or not text.strip() or "\x00" in text:
        raise ValueError(f"{name}: empty, oversized or NUL-containing file")
    return text


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("duplicate key")
    return data


def _valid_text(value: object) -> bool:
    # JSON escapes can introduce NUL or lone surrogates after UTF-8 decoding.
    if not isinstance(value, str) or "\x00" in value:
        return False
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _cell(value: object, kind: str) -> Cell:
    if value is None:
        return None
    if kind in ("integer", "bigint") and type(value) is int:
        bits = 31 if kind == "integer" else 63
        if -(2 ** bits) <= value < 2 ** bits:
            return value
    if kind == "numeric" and type(value) in (int, Decimal):
        number = Decimal(value)
        if number.is_finite():
            return number
    if kind == "boolean" and isinstance(value, bool):
        return value
    if isinstance(value, str) and _valid_text(value):
        if kind == "text":
            return value
        if kind == "date":
            parsed = date.fromisoformat(value)
            if parsed.isoformat() == value:
                return parsed
    raise ValueError("wrong cell type")


def _expectations(text: str, write: bool) -> ExpectedRows | ExpectedIDs:
    try:
        data = json.loads(text, object_pairs_hook=_unique, parse_float=Decimal)
    except (ValueError, RecursionError, InvalidOperation):
        raise ValueError("expected.json: invalid JSON or duplicate field") from None
    if not isinstance(data, dict):
        raise ValueError("expected.json: expected an object")
    if write:
        ids = data.get("ids")
        if (set(data) != {"ids"} or not isinstance(ids, list)
                or any(type(i) is not int or not -(2**31) <= i < 2**31 for i in ids)
                or len(set(ids)) != len(ids)):
            raise ValueError("expected.json: ids must be distinct integers")
        return ExpectedIDs(frozenset(ids))

    if data.keys() - {"columns", "rows", "ordered"}:
        raise ValueError("expected.json: unknown result field")
    ordered = data.get("ordered", False)
    if type(ordered) is not bool:
        raise ValueError("expected.json: ordered must be boolean")
    if not isinstance(data.get("columns"), list) or not data["columns"]:
        raise ValueError("expected.json: columns must be a nonempty list")
    columns = []
    for index, col in enumerate(data["columns"]):
        if (not isinstance(col, dict) or col.keys() != {"name", "type"}
                or not _valid_text(col["name"]) or not col["name"].strip()
                or not isinstance(col["type"], str) or col["type"] not in _TYPES):
            raise ValueError(f"expected.json: invalid columns[{index}]")
        columns.append((col["name"], col["type"]))
    if not isinstance(data.get("rows"), list):
        raise ValueError("expected.json: rows must be a list")
    rows = []
    for index, row in enumerate(data["rows"]):
        if not isinstance(row, list) or len(row) != len(columns):
            raise ValueError(f"expected.json: wrong width for rows[{index}]")
        try:
            rows.append(tuple(_cell(v, kind) for v, (_, kind) in zip(row, columns, strict=True)))
        except ValueError:
            raise ValueError(f"expected.json: type mismatch in rows[{index}]") from None
    return ExpectedRows(tuple(columns), tuple(rows), ordered)


def load_review(folder: Path, policy_path: Path) -> Review:
    return load_case(folder, load_policy(policy_path))


def load_case(folder: Path, policy: Policy) -> Review:
    try:
        directory = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError:
        raise ValueError("case directory: missing, linked or unreadable") from None
    try:
        names = set(os.listdir(directory))
        if names - _MAX_BYTES.keys():
            raise ValueError("case directory: unexpected file or external setting")
        prompt = _read(directory, "prompt.txt")
        statement = parse_statement(_read(directory, "query.sql"))
        expected = None
        if "expected.json" in names:
            expected = _expectations(_read(directory, "expected.json"), statement.target is not None)
        return Review(folder.name, prompt, statement, expected, policy)
    finally:
        os.close(directory)
