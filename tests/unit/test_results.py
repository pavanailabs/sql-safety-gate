from datetime import date
from decimal import Decimal
from unittest.mock import Mock

import pytest

from sqlgate.inputs import ExpectedRows
from sqlgate.sandbox import Stack


COLUMNS = (("id", "integer"), ("region", "text"))


def test_shape_is_positional_and_counts_copies_after_the_first():
    from sqlgate.results import ReadResult

    row = (None, "north")
    result = ReadResult((("x", "text"), ("x", "text")),
                        (row, ("north", None), row, row, (None, None)))
    assert result.row_count == 5
    assert result.null_counts == (4, 2)
    assert result.duplicates == 2


def test_missing_and_extra_keep_multiplicity_and_null_positions():
    from sqlgate.results import ReadResult, compare

    a, b = (1, None), (1, "west")
    result = ReadResult(COLUMNS, (a, a, a, b))
    diff = compare(result, ExpectedRows(COLUMNS, (a, b, b, (None, "west")), False))
    assert diff.blocked
    assert diff.missing == (b, (None, "west"))
    assert diff.extra == (a, a)
    assert not diff.order_mismatch


def test_order_only_matters_if_requested():
    from sqlgate.results import ReadResult, compare

    rows = ((1, None), (2, "east"), (2, "east"))
    result = ReadResult(COLUMNS, rows[::-1])
    assert not compare(result, ExpectedRows(COLUMNS, rows, False)).blocked
    assert not compare(result, ExpectedRows(COLUMNS, rows[::-1], True)).blocked
    diff = compare(result, ExpectedRows(COLUMNS, rows, True))
    assert diff.order_mismatch and diff.blocked
    assert diff.missing == diff.extra == ()


@pytest.mark.parametrize("column", [("number", "integer"), ("id", "bigint"), ("id", "numeric")])
def test_schema_is_checked_even_when_empty(column):
    from sqlgate.results import ReadResult, compare

    diff = compare(ReadResult((column,), ()), ExpectedRows((("id", "integer"),), (), False))
    assert diff.column_mismatch and diff.blocked


def test_boolean_and_integer_do_not_cancel_in_the_diff():
    from sqlgate.results import ReadResult, compare

    diff = compare(ReadResult((("a", "boolean"),), ((True,),)),
                   ExpectedRows((("a", "integer"),), ((1,),), False))
    assert diff.blocked and diff.missing == ((1,),) and diff.extra == ((True,),)


def test_missing_expectation_is_independent_of_empty_and_nonempty_results():
    from sqlgate.results import ReadResult, compare

    empty = ExpectedRows(COLUMNS, (), False)
    for rows in ((), ((1, None),)):
        actual = ReadResult(COLUMNS, rows)
        diff = compare(actual, None)
        assert diff.intent == "intent not verified" and not diff.blocked
        assert diff.missing == diff.extra == ()
        assert compare(actual, empty).blocked == bool(rows)
        assert compare(actual, empty).intent != diff.intent


def test_exact_numeric_and_date_comparison():
    from sqlgate.results import ReadResult, compare

    columns = (("amount", "numeric"), ("day", "date"))
    day = date(2025, 1, 1)
    rows = ((Decimal("1.000000000000000001"), day),)
    result = ReadResult(columns, rows)
    assert not compare(result, ExpectedRows(columns, rows, False)).blocked
    assert compare(result, ExpectedRows(columns, ((Decimal(1), day),), False)).blocked


@pytest.mark.parametrize("query", [
    "DELETE FROM orders", "UPDATE orders SET status='paid'",
    "SELECT id FROM users; SELECT id FROM orders", "SELECT now() FROM orders",
])
def test_read_rejects_writes_and_invalid_sql_before_opening_copy(monkeypatch, query):
    stack = Stack("16", "orders-0")
    start = Mock(side_effect=AssertionError("opened copy"))
    monkeypatch.setattr(stack, "case", start)
    with pytest.raises(ValueError):
        stack.read(query)
    start.assert_not_called()


def test_incomplete_worker_output_is_never_an_empty_success(monkeypatch):
    from sqlgate.sandbox import Case, SandboxError

    stack = Stack("16", "orders-0")
    case = Case("case_" + "a" * 32, "sqlgate", [], True, False, (1, 0, 0, 0, 0, 0), ())
    monkeypatch.setattr(stack, "_clone", Mock(return_value=case))
    monkeypatch.setattr(stack, "_drop", Mock())
    monkeypatch.setattr(stack, "close", Mock())
    monkeypatch.setattr(stack, "_worker", Mock(return_value=""))
    with pytest.raises(SandboxError, match="read"):
        stack.read("SELECT id FROM orders")


@pytest.mark.parametrize("diagnostic", [
    "[1, 2, [1, []], [1, []]]",       # More surviving left rows than output rows
    "[1, 1, [1, []], [1, [5]]]",      # A repeated ID in a single row
    "[1, 1, [1, []], [1, []]]",       # A payment ID despite an empty input
    "[-1, 0, [0, []], [0, []]]",      # Negative output count
])
def test_inconsistent_join_counts_fail_closed(diagnostic):
    from sqlgate import _reads
    from sqlgate.sandbox import SandboxError

    request = _reads.prepare("SELECT o.id FROM orders o LEFT JOIN payments p ON o.id=p.order_id")
    output = 'columns\nid,integer\nrows\n{"id":1}\ncount 1\n' + diagnostic + '\ndone'
    with pytest.raises(SandboxError, match="read"):
        _reads.decode(output, request, (1, 0, 1, 0, 0, 0))
