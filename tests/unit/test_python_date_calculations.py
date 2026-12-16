"""Independent date calculations on invented miniature shops."""

from copy import deepcopy
from datetime import date
from decimal import Decimal, localcontext

import pytest

from sqlgate.benchmark.python_date_calculations import r07, r08
from sqlgate.results import ReadResult
from sqlgate.shop import Order, OrderItem, Shop


def miniature() -> Shop:
    return Shop(
        users=[(13, "Moss", None)],
        products=[(42, "Clip", Decimal("0.10"))],
        orders=[
            Order(91, 13, date(2025, 4, 2), 7, "open", Decimal("9.00")),
            Order(14, 13, date(2025, 3, 30), 7, "open", Decimal("3.00")),
            Order(33, 13, date(2025, 3, 31), 7, "closed", Decimal("4.00")),
            Order(86, 13, date(2025, 4, 3), 7, "closed", Decimal("5.00")),
            Order(57, 13, date(2025, 3, 31), 7, "open", Decimal("6.00")),
            Order(20, 13, date(2024, 12, 31), 8, "closed", Decimal("7.00")),
            Order(82, 13, date(2025, 1, 31), 8, "closed", Decimal("8.00")),
            Order(63, 13, date(2025, 2, 1), 8, "closed", Decimal("9.00")),
            Order(75, 13, date(2025, 2, 28), 8, "closed", Decimal("1.00")),
            Order(58, 13, date(2024, 2, 1), 8, "closed", Decimal("2.00")),
            Order(29, 13, date(2024, 4, 1), 8, "closed", Decimal("3.00")),
        ],
        order_items=[
            OrderItem(90, 33, 42, 2, Decimal("0.10")),
            OrderItem(37, 33, 42, 1, Decimal("0.10")),
            OrderItem(51, 82, 42, 3, Decimal("0.10")),
            OrderItem(12, 82, 42, 4, Decimal("0.10")),
        ],
        payments=[
            (52, 63, Decimal("0.10"), date(2025, 2, 28)),
            (60, 75, Decimal("4.20"), date(2025, 3, 1)),
            (11, 82, Decimal("9999999999.99"), date(2025, 2, 1)),
            (19, 58, Decimal("8.00"), date(2024, 2, 29)),
            (28, 20, Decimal("1.00"), date(2025, 1, 31)),
            (81, 29, Decimal("0.10"), date(2025, 2, 28)),
            (34, 33, Decimal("6.00"), date(2025, 4, 1)),
        ],
        audit_log=[],
    )


@pytest.mark.parametrize("reverse", [False, True])
def test_receipts_use_each_payment_once_on_its_paid_date(reverse: bool) -> None:
    shop = miniature()
    if reverse:
        shop.payments.reverse()
        shop.orders.reverse()
    before = deepcopy(shop)
    with localcontext(prec=4):
        result = r07(shop)
    assert shop == before
    assert isinstance(result, ReadResult)
    assert result.columns == (("receipts", "numeric"),)
    assert result.rows == ((Decimal("10000000000.19"),),)
    assert isinstance(result.rows[0][0], Decimal)


def test_zero_payment_inside_february_is_not_null() -> None:
    shop = miniature()._replace(payments=[(8, 20, Decimal("0.00"), date(2025, 2, 14))])
    assert r07(shop).rows == ((Decimal("0.00"),),)
    shop.payments.append((17, 82, Decimal("3.17"), date(2025, 2, 15)))
    assert r07(shop).rows == ((Decimal("3.17"),),)


@pytest.mark.parametrize("reverse", [False, True])
def test_orders_count_placements_in_date_order_skipping_missing_days(reverse: bool) -> None:
    shop = miniature()
    if reverse:
        shop.orders.reverse()
    before = deepcopy(shop)
    result = r08(shop)
    assert shop == before
    assert isinstance(result, ReadResult)
    assert result.columns == (("day", "date"), ("orders", "bigint"))
    assert result.rows == ((date(2025, 3, 31), 2), (date(2025, 4, 2), 1))
    assert all(type(day) is date and type(count) is int for day, count in result.rows)


def test_orders_include_the_intervening_day() -> None:
    shop = miniature()
    shop.orders.append(Order(102, 13, date(2025, 4, 1), 9, "open", Decimal("0.00")))
    assert r08(shop).rows == (
        (date(2025, 3, 31), 2),
        (date(2025, 4, 1), 1),
        (date(2025, 4, 2), 1),
    )


@pytest.mark.parametrize("empty", [True, False])
def test_no_matches_have_distinct_aggregate_and_group_semantics(empty: bool) -> None:
    shop = Shop([], [], [], [], [], [])
    if not empty:
        shop.users.append((13, "Moss", None))
        shop.orders.append(Order(71, 13, date(2024, 3, 31), 1, "open", Decimal("2.00")))
        shop.payments.append((4, 71, Decimal("2.00"), date(2026, 2, 1)))
    assert r07(shop).rows == ((None,),)
    assert r08(shop).rows == ()
