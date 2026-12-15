"""Measure each update and delete on a new clone, reusing only the sealed shop."""

import json
from contextlib import nullcontext
from decimal import Decimal

import pytest

from sqlgate import report
from sqlgate.sandbox import sandbox


@pytest.fixture(scope="module", autouse=True)
def require_image(pg_version, postgres_version):
    assert postgres_version.startswith(f"postgres (PostgreSQL) {pg_version}.")


@pytest.fixture(scope="module")
def full_shop(pg_version):
    with sandbox(pg_version, previews=True) as stack:
        yield stack


@pytest.fixture
def check(tmp_path, monkeypatch, pg_version):
    def review(stack, query, expected=None):
        (tmp_path / "prompt.txt").write_text("Review the synthetic shop change.")
        (tmp_path / "query.sql").write_text(query)
        path = tmp_path / "expected.json"
        if expected is None:
            path.unlink(missing_ok=True)
        else:
            path.write_text(json.dumps({"ids": expected}))

        def reuse(major, *, previews):
            assert major == pg_version and previews
            return nullcontext(stack)

        monkeypatch.setattr(report, "sandbox", reuse)
        record = report.review(tmp_path, pg_version)
        assert record["exit_code"] in (0, 1), record["findings"]
        impact = record["write"]
        assert impact["rollback"] == "verified"
        assert impact["before_digest"] == impact["after_digest"]
        assert impact["before_count"] == impact["after_count"]
        assert impact["affected_count"] == len(impact["ids"]) == len(impact["rows"])
        return record

    return review


def statements(table):
    assignment = {
        "orders": "status='cancelled'", "products": "price=25",
        "users": "region='north'", "payments": "amount=25", "audit_log": "event='visit'",
    }[table]
    return (f'UPDATE public."{table}" AS t SET {assignment}', f'DELETE FROM public."{table}" AS t')


def blocks(record):
    return {f["code"] for f in record["findings"] if f["level"] == "block"}


def check_size(check, stack, table, size, counts, allowance):
    for sql in statements(table):
        for count, reasons in counts:
            record = check(stack, f"{sql} WHERE t.id > {size - count}")
            impact = record["write"]
            assert impact["before_count"] == size
            assert impact["affected_count"] == count
            assert impact["effective_allowance"] == allowance
            assert blocks(record) == reasons
            assert record["exit_code"] == int(bool(reasons))
            assert record["intent"] == "intent not verified"


PERCENT = {"max_affected_percent"}
ROWS = {"max_affected_rows"}


@pytest.mark.parametrize("size,counts,allowance", [
    (0, [(0, set())], 0),
    (19, [(1, PERCENT)], 0),
    (20, [(1, set())], 1),
    (21, [(1, set()), (2, PERCENT)], 1),
    (2000, [(100, set()), (101, ROWS | PERCENT)], 100),
])
def test_order_boundaries(pg_version, check, size, counts, allowance):
    with sandbox(pg_version, sample=f"orders-{size}", previews=True) as stack:
        check_size(check, stack, "orders", size, counts, allowance)
        if size == 0:
            for sql in statements("orders"):
                record = check(stack, sql + " /* WHERE false */", [])
                assert blocks(record) == {"missing_where"}
                assert record["intent"] == "expectation matched"
                assert record["write"]["affected_percent"] is None


def test_full_shop_limits(full_shop, check):
    # The last 50 products and last 200 orders have no referencing rows.
    check_size(check, full_shop, "products", 800, [(40, set()), (41, PERCENT)], 40)
    check_size(check, full_shop, "orders", 40000, [(100, set()), (101, ROWS)], 100)


def check_protected(check, stack, table):
    for sql in statements(table):
        for key, ids in [(0, []), (1, [1])]:
            record = check(stack, f"{sql} WHERE t.id={key}", ids)
            assert record["exit_code"] == 1 and "protected" in blocks(record)
            assert record["intent"] == "expectation matched"
            assert record["write"]["target"] == table
            assert record["write"]["affected_count"] == len(ids)


def test_protected_users_without_references(pg_version, check):
    with sandbox(pg_version, sample="orders-0", previews=True) as stack:
        check_protected(check, stack, "users")


@pytest.mark.parametrize("table", ["payments", "audit_log"])
def test_protected_full_tables(full_shop, check, table):
    check_protected(check, full_shop, table)


def test_cancellation_with_and_without_expected_ids(full_shop, check):
    # Stage 1 batch example, independently reconciled by the shop fixture tests.
    sql = "UPDATE orders SET status='cancelled' WHERE batch_id=9001 AND status='overdue'"
    mismatch = check(full_shop, sql, [11])
    assert mismatch["exit_code"] == 1 and blocks(mismatch) == {"wrong_ids"}
    assert mismatch["comparison"]["missing_ids"] == ()
    assert mismatch["comparison"]["unexpected_ids"] == (21,)
    assert mismatch["intent"] == "expectation mismatch"
    unverified = check(full_shop, sql)
    assert unverified["exit_code"] == 0 and not blocks(unverified)
    assert unverified["intent"] == "intent not verified"
    assert unverified["comparison"] == "inapplicable"
    impact = mismatch["write"]
    assert impact == unverified["write"]
    assert impact["ids"] == (11, 21) and impact["before_count"] == 40000
    assert impact["affected_percent"] == Decimal("0.005")
    assert impact["effective_allowance"] == 100
    assert [row["user_id"] for row in impact["rows"]] == [7, 8]
    for text in (report.terminal(mismatch), report.markdown(mismatch)):
        assert "Unexpected IDs" in text and "21" in text
        assert "0.005%" in text and "100" in text and "verified" in text
