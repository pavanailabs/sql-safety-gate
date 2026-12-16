"""Trusted, offline calculations for explicitly approved synthetic read tasks."""

from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from functools import lru_cache
from hashlib import md5, sha256
import inspect
import json
from pathlib import Path

from sqlgate.benchmark import python_calculations, python_date_calculations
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
_AUTHOR = "python-01-15d17bdb-cd58-4489-bd1d-e269b7abcbf4"
_DECISION = ("https://github.com/pavanailabs/sql-safety-gate/blob/"
             "84f91d8000a522caf10c8dd6a8daaf981f8f0d62/evidence/04-test-python-approval.md")
_DATE_AUTHOR = "codex-issue5-python-02-3f8de1ee-6eea-4fc8-99cd-0962a1f2a566"
_DATE_DECISION = ("https://github.com/pavanailabs/sql-safety-gate/blob/"
                  "59f33be788a95af10ac9dab9c8b2ed44b1efad2c/evidence/04-test-attempt-04-decisions.md")

APPROVED: dict[str, Approval] = {
    "R01": Approval(
        "544729287fbd8d12af5e901b06497ea99cb3bece07702ccf27addd494df216ac",
        _AUTHOR, _DECISION + "#r01",
        "Both queries sum quantities by the same order key. The parent join does not "
        "independently check how split lines contribute to the total.",
        python_calculations.r01,
    ),
    "R03": Approval(
        "8aa34587178ca0eac956b5b2c3b0e0f96bdc1aa524f6649dbad0368d8a028105",
        _AUTHOR, _DECISION + "#r03",
        "Both queries group the same outer join. Changing the counted identifier provides "
        "little protection against losing products without lines.",
        python_calculations.r03,
    ),
    "R05": Approval(
        "c96175e099d07c7f71565f7dbc67e6b7c904707efcb80b6532a66145bbf12af2",
        _AUTHOR, _DECISION + "#r05",
        "Both queries group the same customers by region. Counting unique IDs and adding one "
        "per customer share the same treatment of the unknown region.",
        python_calculations.r05,
    ),
    "R06": Approval(
        "643100d17afe418b96bc7c665afdd2286276c64c79aecf9bff6db7c20db05b1d",
        _AUTHOR, _DECISION + "#r06",
        "Both predicates express the same inclusion rule. Rewriting the negation gives no "
        "separate check of how unknown regions contribute.",
        python_calculations.r06,
    ),
    "R07": Approval(
        "e636a8a89739aea4444d72298dba0f82394283fcc990836f943d7f5fc070dcf8",
        _DATE_AUTHOR, _DATE_DECISION + "#r07",
        "Both SQL references use the same February boundaries. Substituting order totals "
        "for receipt amounts does not independently check which dates qualify.",
        python_date_calculations.r07,
    ),
    "R08": Approval(
        "267ad04700f0a893c010179ff5d343b89f68a554160dfb45f27d39b2121375b9",
        _DATE_AUTHOR, _DATE_DECISION + "#r08",
        "Listing the three dates instead of using a range leaves the same grouping and "
        "daily count. The SQL subset offers no materially different check of those daily counts.",
        python_date_calculations.r08,
    ),
    "R09": Approval(
        "2585e04d6343296075c6b40c459afec9afca57d310b655ae8f76eeff8a41dece",
        _AUTHOR, _DECISION + "#r09",
        "This lookup must preserve repeated product and price pairs. Joining the parent order "
        "leaves the same line projection and does not independently check multiplicity.",
        python_calculations.r09,
    ),
    "P02": Approval(
        "d458ecb4aa3511c3b232e07ded96b5cb9e773f6adf3c6533f9e48e0ae0062099",
        _AUTHOR, _DECISION + "#p02",
        "Both queries sum the same quantities for one order. Moving the restriction to its "
        "parent leaves the calculation unchanged.",
        python_calculations.p02,
    ),
    "P03": Approval(
        "6054904ff6acfd849cd13a6de11d77207db8c2f972285996b63ec371f02aa4e0",
        _AUTHOR, _DECISION + "#p03",
        "Both queries count the same product’s lines. A join to the required product record "
        "adds no separate evidence of the line count.",
        python_calculations.p03,
    ),
    "P07": Approval(
        "4ffbcf65bc574a90f846497ffdc4fc11e81380eecc6253990a86303a098246d1",
        _AUTHOR, _DECISION + "#p07",
        "Both queries count lines in the same integer interval. Equivalent endpoints and a "
        "parent join cannot independently check membership.",
        python_calculations.p07,
    ),
    "P08": Approval(
        "d2f66bdfc9f66439cb1e1f8e993bf65fdb414cc3c938f01ba10776998dc88f46",
        _AUTHOR, _DECISION + "#p08",
        "Both queries group quantities by equivalent product keys. The catalog join supplies "
        "no separate evidence of units sold.",
        python_calculations.p08,
    ),
    "P09": Approval(
        "96709a52a167a1b1efbc86b7e91d07a120d942ba13c7aca4369b58634030e023",
        _AUTHOR, _DECISION + "#p09",
        "Both queries join the same orders and lines. The required customer record adds no "
        "separate check of which lines belong to this customer.",
        python_calculations.p09,
    ),
}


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
