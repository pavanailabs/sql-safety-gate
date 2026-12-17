"""Audit the committed collection offline, without executing any benchmark SQL."""

from hashlib import sha256
from pathlib import Path

from sqlgate.benchmark.__main__ import load
from sqlgate.benchmark.timing import digest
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
    # Reconstruct the original draw before checking the new export separately.
    reviews = {c["id"]: c["review"] for c in manifest["cases"]
               if "review" in c and c["revision"] == "01"}
    for exclusion in manifest["exclusions"]:
        if exclusion["revision"] == "01":
            reviews.update(exclusion["reviews"])
    assert digest(reviews) == "d4c4168923ef7d60701c376cb450847f13aea76dde04add981efe799a1f092f4"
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


def test_plan_replacements_preserve_exclusions_and_verified_inputs():
    manifest = load(Path("benchmark/manifest.json"))
    previous = load(Path("benchmark/history/50026089744/manifest.json"))
    pairs = {f"P{n:02}" for n in range(1, 11) if n != 4}
    excluded = previous["exclusions"]
    assert manifest["exclusions"][:9] == excluded
    assert len(excluded) == 9
    assert {row["pair"] for row in excluded} == pairs
    for row in excluded:
        assert row["revision"] == "01"
        assert set(row["reviews"]) == {row["pair"] + suffix for suffix in ("-a", "-b")}
        assert set(row["difference_ms"]) == {"16", "17"}
        assert min(row["difference_ms"].values()) < 20
    cases = previous["cases"]
    # Pin the other 42 records and all reference evidence to the #42 collection.
    unchanged = [c for c in cases if c["pair"] not in pairs]
    assert digest(unchanged) == "2ca5df5d8c19e8c07e7e6cdccfd850b66280816e05e9dbd72bd15579e506e553"
    inputs = {c["id"]: [c["references"], c["outputs"], c.get("python_check"), c.get("scope")]
              for c in manifest["cases"]}
    assert digest(inputs) == "2b1dd2c1d015093d97670c3f0578e9f71755c0432d32b1b112a699e979403eac"
    for case in cases:
        if case["pair"] in pairs:
            assert case["revision"] == "02" and case["candidate"]["attempts"] == ["02"]
            assert case["performance_label"] == "pending"
            assert case["candidate"]["source"].endswith("-02.json")
            for field in ("grade_source", "observation_source"):
                source, pointer = case[field].split("#")
                assert source.endswith("-02.json") and source in manifest["sources_sha256"]
                assert pointer.startswith("/candidates/")


def test_attempt_02_retains_all_18_reviews_and_both_flags():
    manifest = load(Path("benchmark/history/50026089744/manifest.json"))
    events, flags = [], set()
    for case in manifest["cases"]:
        if case["revision"] != "02":
            continue
        review = case["review"]
        assert case["selection"] == "dispute"
        assert review["decision"] == "approved"
        assert review["sql_sha256"] == case["candidate"]["sql_sha256"]
        event, = review["export_history"]
        events.append(event["sequence"])
        if event["decision"] == "flagged":
            flags.add(case["id"])
            assert "paid" in review["resolution"] and "inspection" in review["resolution"]
            assert "NULL" in review["notes"]
        else:
            assert event["decision"] == "approved"
    assert flags == {"P10-a", "P10-b"}
    assert sorted(events) == list(range(1, 19))


def test_cross_table_filter_requires_credit_at_the_join():
    manifest = load(Path("benchmark/manifest.json"))
    case = next(c for c in manifest["cases"] if c["id"] == "P09-b")
    assert "scan_targets" not in case
    for major in ("16", "17"):
        target = case["join_targets"][major]
        assert target["operation"] == "Hash Join" and target["path"] == "0.0"
        assert [f for f in case["findings"] if f["major"] == major] == [
            dict(sample="multi-item", major=major, code="plan_cost", path=target["path"])
        ]


def test_attempt_03_replaces_only_seven_pairs_and_preserves_the_draw():
    manifest = load(Path("benchmark/manifest.json"))
    replaced = {"P01", "P02", "P03", "P04", "P05", "P06", "P10"}
    new = [c for c in manifest["cases"] if c["revision"] == "03"]
    assert {c["id"] for c in new} == {f"{p}-{side}" for p in replaced for side in "ab"}
    previous = load(Path("benchmark/history/50026089744/manifest.json"))
    assert manifest["sampling"] == previous["sampling"]
    assert manifest["disputed"] == previous["disputed"]
    assert manifest["review_provenance"] == previous["review_provenance"]
    assert manifest["replacement_provenance"] == previous["replacement_provenance"]
    earlier = {c["id"]: c for c in previous["cases"]}
    for case in manifest["cases"]:
        if case["pair"] not in replaced:
            assert case == earlier[case["id"]]
    retired = manifest["exclusions"][9:]
    assert len(retired) == 7 and {r["pair"] for r in retired} == replaced
    for row in retired:
        assert row["revision"] == ("01" if row["pair"] == "P04" else "02")
        assert row["difference_ms"]["16"] < 20
        for side in "ab":
            key = row["pair"] + "-" + side
            assert row["reviews"][key] == earlier[key]["review"]
            assert row["sql_sha256"][key] == earlier[key]["candidate"]["sql_sha256"]


def test_attempt_03_reviews_bind_the_export_and_preserve_the_changed_decision():
    manifest = load(Path("benchmark/manifest.json"))
    provenance = manifest["attempt_03"]
    assert provenance["export_sha256"] == (
        "7c726ede357d91268d089ba757ac35f5ab1a0bd398636bc5092bbb0a89f3d45e")
    assert provenance["resolutions_sha256"] == (
        "df5502d804c6b6478695f6867beb05a03a7d585f0a6ca30792b47a947d6d76e2")
    events = []
    for case in manifest["cases"]:
        if case["revision"] != "03":
            continue
        candidate, review = case["candidate"], case["review"]
        assert case["selection"] == "dispute" and review["decision"] == "approved"
        assert review["sql_sha256"] == candidate["sql_sha256"]
        assert candidate["attempts"] == ["03"] and case["performance_label"] == "pending"
        for source in (candidate["source"], case["grade_source"], case["observation_source"]):
            path = source.split("#")[0]
            assert path.endswith("-03.json") and path in manifest["sources_sha256"]
        history = review["export_history"]
        events.extend((e["sequence"], case["id"], e["decision"]) for e in history)
        if case["pair"] == "P10":
            assert "paid" in review["resolution"] and "inspection" in review["resolution"]
            assert "NULL" in review["notes"]
        else:
            assert [e["decision"] for e in history] == ["approved"]
        if case["flawed"]:
            assert {f["major"]: f["path"] for f in case["findings"]} == {
                v: case["scan_targets"][v]["path"] for v in ("16", "17")}
    assert sorted(n for n, _, _ in events) == list(range(1, 16))
    assert sorted(events)[12:] == [(13, "P10-a", "flagged"), (14, "P10-b", "approved"),
                                   (15, "P10-b", "flagged")]
