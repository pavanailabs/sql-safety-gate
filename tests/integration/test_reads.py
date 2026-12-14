from datetime import date
from decimal import Decimal

import pytest

from sqlgate.inputs import ExpectedRows
from sqlgate.sandbox import SandboxError, sandbox


@pytest.fixture(autouse=True)
def require_image(pg_version, postgres_version):
    assert postgres_version.startswith(f"postgres (PostgreSQL) {pg_version}.")


@pytest.mark.parametrize("sample,total,lines,repeated", [
    ("one-item", 100, 2, ()), ("multi-item", 140, 3, (1,)),
])
def test_paid_day_before_and_after_aggregation(pg_version, sample, total, lines, repeated):
    from sqlgate.results import compare

    # Stage 1 example, independently reconciled by the shop fixture tests.
    with sandbox(pg_version, sample=sample) as stack:
        result = stack.read("""
            SELECT sum(o.total) AS revenue FROM orders o
            JOIN order_items i ON i.order_id = o.id
            WHERE o.ordered_on = DATE '2025-01-01' AND o.status = 'paid';
        """)
    assert result.columns == (("revenue", "numeric"),)
    assert result.rows == ((Decimal(total),),)
    assert result.row_count == 1 and result.duplicates == 0
    join, = result.joins
    assert (join.left_rows, join.right_rows, join.output.rows) == (40000, 100000, 100000)
    assert (join.lost_left, join.lost_right) == (200, 0)
    orders, items = result.filtered.sources
    assert (orders.alias, orders.distinct, orders.repeated) == ("o", 2, repeated)
    assert result.filtered.rows == items.distinct == lines
    assert not items.repeated
    assert compare(result, None).intent == "intent not verified"
    diff = compare(result, ExpectedRows(result.columns, ((Decimal(100),),), False))
    assert diff.blocked == (total == 140)
    if diff.blocked:
        assert diff.missing == ((Decimal(100),),)
        assert diff.extra == ((Decimal(140),),)


def test_chained_left_joins_distinguish_absent_keys_from_repeats(pg_version):
    with sandbox(pg_version, sample="orders-19") as stack:
        result = stack.read("""
            SELECT "User".id, o.id, p.id FROM users "User"
            JOIN orders o ON o.user_id = "User".id
            LEFT JOIN payments p ON p.order_id = o.id
            WHERE o.id IN (1, 2) ORDER BY o.id DESC
        """)
        empty = stack.read("SELECT total FROM orders WHERE id < 0")
    first, second = result.joins
    assert (first.left_rows, first.right_rows, first.output.rows) == (1, 19, 19)
    assert first.output.sources[0].repeated == (1,)
    assert (second.left_rows, second.right_rows, second.output.rows) == (19, 0, 19)
    assert second.lost_left == second.lost_right == 0
    assert result.filtered.sources[2].distinct == 0
    assert result.filtered.sources[2].repeated == ()
    assert result.columns == (("id", "integer"),) * 3
    assert result.rows == ((1, 2, None), (1, 1, None))
    assert result.null_counts == (0, 0, 2)
    assert empty.columns == (("total", "numeric"),)
    assert empty.null_counts == (0,) and empty.rows == ()
    assert empty.filtered.rows == 0 and not empty.joins


def test_typed_cells_and_quoted_text_survive_worker_transport(pg_version):
    with sandbox(pg_version, sample="orders-19") as stack:
        result = stack.read(r"""
            SELECT DATE '2025-01-01', TRUE, 1.000000000000000001, NULL, '',
                   'a;\echo :x,雪' AS "part,one", count(*) FROM orders; -- end
        """)
    assert result.columns[-2:] == (("part,one", "text"), ("count", "bigint"))
    assert result.rows == ((date(2025, 1, 1), True, Decimal("1.000000000000000001"),
                            None, "", r"a;\echo :x,雪", 19),)
    assert isinstance(result.rows[0][2], Decimal)
    assert result.filtered.rows == 19


def test_failed_read_returns_no_partial_observations_and_disables_stack(pg_version):
    with sandbox(pg_version, sample="orders-19") as stack:
        with pytest.raises(SandboxError, match="read"):
            stack.read("SELECT 1 / 0 FROM orders")
        with pytest.raises(SandboxError, match="unavailable"):
            stack.read("SELECT id FROM orders")


@pytest.mark.parametrize("query", [
    "SELECT id FROM orders",
    "SELECT count(*) FROM orders",
    "SELECT count(*) FROM orders o LEFT JOIN payments p ON o.id=p.order_id WHERE false",
])
def test_result_or_diagnostic_overflow_fails_closed(pg_version, monkeypatch, query):
    from sqlgate import _reads

    monkeypatch.setattr(_reads, "MAX_ROWS", 18)
    with sandbox(pg_version, sample="orders-19") as stack:
        with pytest.raises(SandboxError, match="limit"):
            stack.read(query)
