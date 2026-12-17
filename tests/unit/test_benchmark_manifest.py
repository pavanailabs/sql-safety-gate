"""Audit the committed collection offline, without executing any benchmark SQL."""

from hashlib import sha256
from pathlib import Path

from sqlgate.benchmark.__main__ import load
from sqlgate.benchmark.verify import admit


def test_manifest_preserves_collected_tasks_and_authorship():
    manifest = load(Path("benchmark/manifest.json"))
    admit(manifest)
    packet = load(Path("benchmark/tasks.json"))
    tasks = {i: task for task in packet["tasks"] for i in task["case_ids"]}
    assert manifest["sampling"]["seed"] == packet["review_seed"]
    assert manifest["fixture_revision"] == packet["fixture_revision"]
    assert {c["id"] for c in manifest["cases"]} == tasks.keys()

    authors, graders = set(), set()
    for case in manifest["cases"]:
        task = tasks[case["id"]]
        for field in ("pair", "family", "task", "samples"):
            assert case[field] == task[field]
        candidate = case["candidate"]
        for field in ("sql", "prompt"):
            assert sha256(candidate[field].encode()).hexdigest() == candidate[field + "_sha256"]
        authors.add(candidate["session"])
        authors.update(ref["session"] for ref in case["references"])
        if "python_check" in case:
            authors.add(case["python_check"]["author"])
        graders.update([case["grader"], case["reference_grader"]])
    assert authors.isdisjoint(graders)


def test_personal_reviews_retain_the_draw_and_superseded_flags():
    manifest = load(Path("benchmark/manifest.json"))
    draw = manifest["sampling"]
    assert len(draw["mandatory"]) == 38
    assert draw["random"] == ["W01-b", "W04-a", "W05-b", "W07-b", "W08-a"]
    reviews = {c["id"]: c["review"] for c in manifest["cases"] if "review" in c}
    assert reviews.keys() == set(draw["mandatory"] + draw["random"])
    flagged = {"R04-a", "R04-b", "R07-a", "R08-a", "P10-a", "P10-b"}
    events = []
    for key, review in reviews.items():
        assert review["decision"] == "approved"
        history = review["export_history"]
        events.extend(event["sequence"] for event in history)
        if key in flagged:
            assert history[-1]["decision"] == "flagged"
            assert review["resolution"].strip()
        else:
            assert history[-1]["decision"] == "approved"
    assert sorted(events) == list(range(1, 47))
