"""Trusted, offline calculations for explicitly approved synthetic read tasks."""

from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from functools import lru_cache
from hashlib import md5, sha256
import inspect
import json
from pathlib import Path

from sqlgate.benchmark.scoring import Record
from sqlgate.benchmark.timing import digest
from sqlgate.inputs import _unique
from sqlgate.report import _fixture_revision
from sqlgate.results import ReadResult
from sqlgate.shop import Shop, build_shop


@dataclass(frozen=True)
class Approval:
    task_digest: str
    author: str
    decision: str
    reason: str
    calculate: Callable[[Shop], ReadResult]


# Reviewed source only. No manifest, worksheet or CLI argument selects a module.
APPROVED: dict[str, Approval] = {}


def tasks() -> dict[str, Record]:
    packet = json.loads(Path("benchmark/tasks.json").read_text(), object_pairs_hook=_unique)
    if packet["fixture_revision"] != _fixture_revision():
        raise ValueError("stale task fixture")
    return {task["pair"]: task for task in packet["tasks"]}


# Match row_to_json on the six pinned tables, including numeric(12,2) scale.
_COLUMNS = (
    ("id", "name", "region"),
    ("id", "name", "price"),
    ("id", "user_id", "ordered_on", "batch_id", "status", "total"),
    ("id", "order_id", "product_id", "quantity", "unit_price"),
    ("id", "order_id", "amount", "paid_on"),
    ("id", "user_id", "event", "occurred_on"),
)


def _cell(value: object) -> str:
    if isinstance(value, Decimal):
        return format(value, ".2f")
    if type(value) is int:
        return str(value)
    return json.dumps(value, ensure_ascii=False, default=str)


def fingerprints(shop: Shop) -> tuple[tuple[int, ...], tuple[str, ...]]:
    """Reproduce sandbox copy observations. MD5 is only for PostgreSQL parity."""
    hashes = []
    for table, columns in zip(shop, _COLUMNS, strict=True):
        keys = [f'"{name}":' for name in columns]
        combined = md5(usedforsecurity=False)
        for row in sorted(table, key=lambda r: r[0]):
            fields = (key + _cell(v) for key, v in zip(keys, row, strict=True))
            raw = "{" + ",".join(fields) + "}"
            combined.update(md5(raw.encode(), usedforsecurity=False).hexdigest().encode())
        hashes.append(combined.hexdigest())
    return tuple(map(len, shop)), tuple(hashes)


def input_digest(shop: Shop) -> str:
    return sha256(json.dumps(shop._asdict(), default=str, separators=(",", ":")).encode()).hexdigest()


@lru_cache(maxsize=2)
def _expected(sample: str, builder: Callable[[str], Shop]) -> str:
    return input_digest(builder(sample))


def expected_digest(sample: str) -> str:
    return _expected(sample, build_shop)


def metadata(task: Record, refs: list[Record], grader: str) -> Record:
    approved = APPROVED[task["pair"]]
    sessions = [approved.author, grader, *(r["session"] for r in refs)]
    if (len({s.strip() for s in sessions}) != 4 or any(not s.strip() for s in sessions)
            or not approved.decision.strip() or not approved.reason.strip()
            or task["family"] not in ("result", "plan") or digest(task) != approved.task_digest):
        raise ValueError("invalid Python approval, task or author separation")
    fn = approved.calculate
    return dict(pair=task["pair"], task_digest=approved.task_digest, references=digest(refs),
                grader=grader, author=approved.author, decision=approved.decision,
                reason=approved.reason, fixture=_fixture_revision(),
                function=fn.__qualname__, source=sha256(Path(inspect.getfile(fn)).read_bytes()).hexdigest(),
                dependency=sha256(Path("requirements-dev.txt").read_bytes()).hexdigest())
