import hashlib
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest


POLICY = Path(__file__).resolve().parents[2] / "sqlgate.toml"
COLUMNS = [{"name": "id", "type": "integer"}]


@pytest.fixture
def folder(tmp_path):
    case = tmp_path / "sample"
    case.mkdir()
    (case / "prompt.txt").write_text("List shop orders.")
    (case / "query.sql").write_text("SELECT id FROM orders")
    return case


def test_reviewed_policy_and_digest():
    from sqlgate.policy import load_policy

    policy = load_policy(POLICY)
    assert policy.max_affected_rows == 100
    assert policy.max_affected_percent == 5
    assert policy.protected_tables == {"users", "audit_log", "payments"}
    assert policy.max_total_cost == 13649
    assert policy.digest == hashlib.sha256(POLICY.read_bytes()).hexdigest()


@pytest.mark.parametrize(("field", "value"), [
    ("max_affected_rows", "-1"), ("max_affected_rows", "true"),
    ("max_affected_rows", "1.0"), ("max_affected_percent", "-0.1"),
    ("max_affected_percent", "100.1"), ("max_affected_percent", "nan"),
    ("max_affected_percent", "false"), ("max_total_cost", "0"),
    ("max_total_cost", "-1"), ("max_total_cost", "inf"),
    ("max_total_cost", "nan"), ("max_total_cost", '"5"'),
    ("protected_tables", '["users", "users"]'),
    ("protected_tables", '["unknown"]'), ("protected_tables", '["users", 1]'),
    ("protected_tables", '"users"'),
])
def test_bad_policy_names_field(tmp_path, field, value):
    from sqlgate.policy import load_policy

    path = tmp_path / "policy.toml"
    path.write_text("\n".join(
        f"{field} = {value}" if line.startswith(field) else line
        for line in POLICY.read_text().splitlines()
    ))
    with pytest.raises(ValueError, match=field):
        load_policy(path)


@pytest.mark.parametrize("percent", ["0", "5.25", "100"])
def test_policy_boundaries(tmp_path, percent):
    from sqlgate.policy import load_policy

    path = tmp_path / "policy.toml"
    path.write_text(POLICY.read_text().replace("rows = 100", "rows = 0")
                    .replace("percent = 5", f"percent = {percent}")
                    .replace(f"max_total_cost = {load_policy(POLICY).max_total_cost}",
                             "max_total_cost = 0.01"))
    policy = load_policy(path)
    assert policy.max_affected_rows == 0
    assert policy.max_affected_percent == Decimal(percent)
    assert policy.max_total_cost == Decimal("0.01")


@pytest.mark.parametrize("edit", [
    lambda s: s.replace("max_affected_rows = 100", ""),
    lambda s: s.split("[plan]")[0],
    lambda s: s + "\nmax_total_cost = 3",
    lambda s: s + "\nhost = 'example.invalid'",
    lambda s: s + "\n[database]",
])
def test_policy_is_closed(tmp_path, edit):
    from sqlgate.policy import load_policy

    path = tmp_path / "policy.toml"
    path.write_text(edit(POLICY.read_text()))
    with pytest.raises(ValueError):
        load_policy(path)


def test_missing_vs_empty_results(folder):
    from sqlgate.inputs import load_review

    case = load_review(folder, POLICY)
    assert case.expected is None
    assert case.case_id == "sample"
    assert case.prompt == "List shop orders."
    (folder / "expected.json").write_text(json.dumps({"columns": COLUMNS, "rows": []}))
    assert load_review(folder, POLICY).expected.rows == ()


def test_typed_rows_keep_order_nulls_and_duplicates(folder):
    from sqlgate.inputs import load_review

    (folder / "query.sql").write_text("SELECT ordered_on, total, status FROM orders ORDER BY id")
    columns = [{"name": name, "type": kind} for name, kind in
               [("ordered_on", "date"), ("total", "numeric"), ("status", "text")]]
    row = ["2025-01-01", 40.25, None]
    (folder / "expected.json").write_text(json.dumps({
        "columns": columns, "ordered": True, "rows": [row, row],
    }))
    expected = load_review(folder, POLICY).expected
    assert expected.ordered is True
    assert expected.rows == ((date(2025, 1, 1), Decimal("40.25"), None),) * 2


def test_write_targets_and_policy_findings(folder):
    from sqlgate.inputs import load_review

    (folder / "query.sql").write_text('DELETE FROM public."users" AS u /* WHERE */')
    case = load_review(folder, POLICY)
    assert case.expected is None
    assert case.protected_write and case.statement.missing_where
    (folder / "expected.json").write_text('{"ids":[]}')
    assert load_review(folder, POLICY).expected.ids == frozenset()


@pytest.mark.parametrize("payload", [
    "null", "[]", "{}", '{"ids":[]}', '{"rows":[],"rows":[]}',
    '{"rows":[],"columns":[]}', '{"host":"example.invalid"}',
    '{"columns":[{"name":"id","type":"integer"}],"rows":[[true]]}',
    '{"columns":[{"name":"id","type":"integer"}],"rows":[[1,2]]}',
    '{"columns":[{"name":"id","type":"integer"}],"rows":[],"ordered":1}',
    '{"columns":[{"name":"id","type":"other"}],"rows":[]}',
    '{"columns":[{"name":"d","type":"date"}],"rows":[["today"]]}',
    '{"columns":[{"name":"n","type":"numeric"}],"rows":[[NaN]]}',
])
def test_malformed_read_expectations(folder, payload):
    from sqlgate.inputs import load_review

    (folder / "expected.json").write_text(payload)
    with pytest.raises(ValueError, match="expected.json"):
        load_review(folder, POLICY)


@pytest.mark.parametrize("payload", [
    {"ids": [1, 1]}, {"ids": [True]}, {"ids": ["1"]}, {"ids": None},
    {"ids": [], "host": "example.invalid"}, {"columns": COLUMNS, "rows": []},
])
def test_bad_write_expectations(folder, payload):
    from sqlgate.inputs import load_review

    (folder / "query.sql").write_text("DELETE FROM orders WHERE id=11")
    (folder / "expected.json").write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="expected.json"):
        load_review(folder, POLICY)


@pytest.mark.parametrize("name", ["prompt.txt", "query.sql"])
def test_missing_empty_or_symlinked_input(folder, name):
    from sqlgate.inputs import load_review

    path = folder / name
    path.unlink()
    with pytest.raises(ValueError, match=name):
        load_review(folder, POLICY)
    path.write_text("  \n")
    with pytest.raises(ValueError, match=name):
        load_review(folder, POLICY)
    path.unlink()
    path.symlink_to(POLICY)
    with pytest.raises(ValueError, match=name):
        load_review(folder, POLICY)


@pytest.mark.parametrize("name", ["sqlgate.toml", "connection.json", "other.sql"])
def test_case_cannot_choose_policy_or_target(folder, name):
    from sqlgate.inputs import load_review

    (folder / name).write_text("host = 'example.invalid'")
    with pytest.raises(ValueError):
        load_review(folder, POLICY)


def test_review_uses_supplied_policy_even_with_a_different_working_copy(folder, monkeypatch):
    from sqlgate.inputs import load_review

    proposed = folder.parent / "sqlgate.toml"
    proposed.write_text(POLICY.read_text().replace("rows = 100", "rows = 500"))
    monkeypatch.chdir(folder.parent)
    assert load_review(folder, POLICY).policy.max_affected_rows == 100
    assert load_review(folder, proposed).policy.max_affected_rows == 500


def test_unknown_policy_field_named_without_value(tmp_path):
    from sqlgate.policy import load_policy

    policy = tmp_path / "sqlgate.toml"
    policy.write_text(POLICY.read_text() + '\nhost = "example.invalid"')
    with pytest.raises(ValueError, match="plan.host") as error:
        load_policy(policy)
    assert "example.invalid" not in str(error.value)


@pytest.mark.parametrize("name", ["a\x00b", "\ud800"])
def test_reject_invalid_postgres_column_text(folder, name):
    from sqlgate.inputs import load_review

    (folder / "expected.json").write_text(json.dumps({
        "columns": [{"name": name, "type": "integer"}], "rows": [],
    }))
    with pytest.raises(ValueError, match="columns"):
        load_review(folder, POLICY)
