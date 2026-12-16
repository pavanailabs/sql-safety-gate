"""Check the reviewed handoff and registry without running benchmark queries."""

from hashlib import sha256
import json
from pathlib import Path

import pytest

from sqlgate.benchmark import crosscheck, python_calculations
from sqlgate.benchmark.timing import digest
from sqlgate.shop import Shop


PAIRS = "R01 R03 R05 R06 R09 P02 P03 P07 P08 P09".split()
DECISION = ("https://github.com/pavanailabs/sql-safety-gate/blob/"
            "84f91d8000a522caf10c8dd6a8daaf981f8f0d62/evidence/04-test-python-approval.md")
HANDOFF = json.loads(Path("benchmark/python-authoring-01.json").read_text())


def test_authoring_inputs_and_scope():
    assert HANDOFF["frozen_checkout"] == "963c214709cdc4b154421ddf72b36371993b0b90"
    assert HANDOFF["approved_task_ids"] == PAIRS
    assert set(HANDOFF["calculations"]) == set(crosscheck.APPROVED) == set(PAIRS)
    for key, file in [
        ("task_file", "benchmark/tasks.json"),
        ("calculation_source", "src/sqlgate/benchmark/python_calculations.py"),
        ("test_source", "tests/unit/test_python_calculations.py"),
    ]:
        assert HANDOFF[key] == file
        assert sha256(Path(file).read_bytes()).hexdigest() == HANDOFF[key + "_sha256"]
    assert sha256(Path("requirements-dev.txt").read_bytes()).hexdigest() == HANDOFF["requirements_dev_sha256"]


@pytest.mark.parametrize("pair", PAIRS)
def test_registration_matches_approved_task_and_author(pair):
    task = crosscheck.tasks()[pair]
    assert task["family"] in ("result", "plan")
    approval = crosscheck.APPROVED[pair]
    assert approval.task_digest == digest(task)
    assert approval.author == HANDOFF["author_session"]
    assert approval.decision == DECISION + "#" + pair.lower()
    decision = Path("evidence/04-test-python-approval.md").read_text()
    section = decision.split("## " + pair + "\n")[1].split("\n## ")[0]
    assert approval.task_digest in section and approval.reason.strip() in section
    assert HANDOFF["calculations"][pair]["function"] == pair.lower()
    assert approval.calculate is getattr(python_calculations, pair.lower())
    empty = Shop([], [], [], [], [], [])
    assert approval.calculate(empty).columns == tuple(map(tuple, task["columns"]))
    refs = [{"session": "practice-a"}, {"session": "practice-b"}]
    info = crosscheck.metadata(task, refs, "practice-grader")
    assert info["source"] == HANDOFF["calculation_source_sha256"]
    assert info["dependency"] == HANDOFF["requirements_dev_sha256"]
    with pytest.raises(ValueError):
        crosscheck.metadata(task, refs, HANDOFF["author_session"])
