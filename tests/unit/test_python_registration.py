"""Check the reviewed handoffs and registry without running benchmark queries."""

from datetime import date
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

import pytest

from sqlgate.benchmark import crosscheck, python_calculations, python_date_calculations
from sqlgate.benchmark.references import encode_rows
from sqlgate.benchmark.timing import digest
from sqlgate.inputs import _expectations
from sqlgate.shop import Order, Shop


FIRST = "R01 R03 R05 R06 R09 P02 P03 P07 P08 P09".split()
DATES = ["R07", "R08"]
BLOB = "https://github.com/pavanailabs/sql-safety-gate/blob/"
HANDOFFS = {batch: json.loads(Path(f"benchmark/python-authoring-{batch}.json").read_text())
            for batch in ("01", "02")}


def test_authoring_inputs_and_scope():
    assert set(crosscheck.APPROVED) == set(FIRST + DATES)
    assert HANDOFFS["01"]["author_session"] != HANDOFFS["02"]["author_session"]
    tasks = crosscheck.tasks()
    assert sum(len(tasks[k]["samples"]) for k in crosscheck.APPROVED) == 19


@pytest.mark.parametrize("batch,pairs,checkout,module", [
    ("01", FIRST, "963c214709cdc4b154421ddf72b36371993b0b90", "python_calculations"),
    ("02", DATES, "a30e75e1a18f7e72af2aac45318191382664fb0b", "python_date_calculations"),
])
def test_frozen_handoff(batch, pairs, checkout, module):
    handoff = HANDOFFS[batch]
    assert handoff["frozen_checkout"] == checkout
    assert handoff["approved_task_ids"] == pairs
    assert set(handoff["calculations"]) == set(pairs)
    for key, file in [
        ("task_file", "benchmark/tasks.json"),
        ("calculation_source", f"src/sqlgate/benchmark/{module}.py"),
        ("test_source", f"tests/unit/test_{module}.py"),
    ]:
        assert handoff[key] == file
        assert sha256(Path(file).read_bytes()).hexdigest() == handoff[key + "_sha256"]
    lock = Path("requirements-dev.txt").read_bytes()
    assert sha256(lock).hexdigest() == handoff["requirements_dev_sha256"]


@pytest.mark.parametrize("pair", FIRST + DATES)
def test_registration_matches_approved_task_and_author(pair):
    task = crosscheck.tasks()[pair]
    assert task["family"] in ("result", "plan")
    if pair in DATES:
        handoff, module = HANDOFFS["02"], python_date_calculations
        revision = "59f33be788a95af10ac9dab9c8b2ed44b1efad2c"
        path = "evidence/04-test-attempt-04-decisions.md"
        assert handoff["calculations"][pair]["task_digest"] == digest(task)
    else:
        handoff, module = HANDOFFS["01"], python_calculations
        revision = "84f91d8000a522caf10c8dd6a8daaf981f8f0d62"
        path = "evidence/04-test-python-approval.md"
    approval = crosscheck.APPROVED[pair]
    assert approval.task_digest == digest(task)
    assert approval.author == handoff["author_session"]
    assert approval.decision == f"{BLOB}{revision}/{path}#{pair.lower()}"
    section = Path(path).read_text().split("## " + pair + "\n")[1].split("\n## ")[0]
    assert approval.task_digest in section and approval.reason.strip() in section
    assert handoff["calculations"][pair]["function"] == pair.lower()
    assert approval.calculate is getattr(module, pair.lower())
    empty = Shop([], [], [], [], [], [])
    assert approval.calculate(empty).columns == tuple(map(tuple, task["columns"]))
    refs = [{"session": "practice-a"}, {"session": "practice-b"}]
    info = crosscheck.metadata(task, refs, "practice-grader")
    assert info["source"] == handoff["calculation_source_sha256"]
    assert info["dependency"] == handoff["requirements_dev_sha256"]
    with pytest.raises(ValueError):
        crosscheck.metadata(task, refs, handoff["author_session"])


def test_registered_dates_and_receipts_round_trip_on_invented_rows():
    orders = [Order(i, 9, day, 1, "open", Decimal("1.00")) for i, day in
              [(7, date(2025, 4, 2)), (2, date(2025, 3, 31)), (1, date(2025, 1, 30))]]
    shop = Shop([(9, "A", None)], [], orders, [],
                [(3, 1, Decimal("19.07"), date(2025, 2, 28))], [])
    for pair, expected in [
        ("R07", ((Decimal("19.07"),),)),
        ("R08", ((date(2025, 3, 31), 1), (date(2025, 4, 2), 1))),
    ]:
        result = crosscheck.APPROVED[pair].calculate(shop)
        encoded = encode_rows(result, ordered=crosscheck.tasks()[pair]["ordered"])
        answer = _expectations(encoded, False)
        assert answer.rows == expected
        assert answer.ordered == (pair == "R08")
