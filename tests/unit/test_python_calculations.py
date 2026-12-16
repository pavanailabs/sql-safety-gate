"""Independent miniature shops for the ten offline read calculations."""

from collections.abc import Callable
from copy import deepcopy
from datetime import date
from decimal import Decimal

import pytest

from sqlgate.benchmark import python_calculations as calc
from sqlgate.results import ReadResult
from sqlgate.shop import Order, OrderItem, Shop


def miniature() -> Shop:
    day = date(2025, 6, 8)
    return Shop(
        users=[
            (117, "A", None),
            (42, "B", "east"),
            (900, "C", "west"),
            (8, "D", None),
            (61, "E", "east"),
            (13, "F", ""),
        ],
        products=[
            (key, f"Product {key}", Decimal("8.55"))
            for key in (753, 305, 748, 751, 101, 173, 749, 754, 203)
        ],
        orders=[
            Order(key, user, day, 6, "open", Decimal("1.00"))
            for key, user in (
                (12010, 42), (3, 117), (12000, 42), (317, 900),
                (1, 42), (12011, 42), (4, 117), (12001, 42),
                (0, 42), (12006, 42), (86, 117),
            )
        ],
        order_items=[
            OrderItem(88, 3, 101, 4, Decimal("0.10")),
            OrderItem(7, 12011, 748, 1, Decimal("4.00")),
            OrderItem(60, 1, 101, 2, Decimal("0.10")),
            OrderItem(30, 317, 173, 7, Decimal("3.10")),
            OrderItem(36, 12001, 749, 6, Decimal("0.70")),
            OrderItem(21, 4, 305, 9, Decimal("0.21")),
            OrderItem(47, 12010, 753, 2, Decimal("2.00")),
            OrderItem(39, 3, 173, 3, Decimal("9999999999.99")),
            OrderItem(19, 12000, 754, 1, Decimal("3.90")),
            OrderItem(12, 12006, 749, 8, Decimal("0.70")),
            OrderItem(29, 317, 101, 2, Decimal("0.11")),
            OrderItem(77, 0, 173, 5, Decimal("2.00")),
            OrderItem(51, 12001, 305, 3, Decimal("0.21")),
        ],
        payments=[(31, 1, Decimal("1.00"), day)],
        audit_log=[],
    )


def test_r01_sums_quantities_for_existing_orders_in_id_order() -> None:
    shop = miniature()
    columns = (("order_id", "integer"), ("units", "bigint"))
    assert calc.r01(shop) == ReadResult(columns, ((1, 2), (3, 7)))
    assert calc.r01(shop._replace(order_items=[])) == ReadResult(columns, ((1, 0), (3, 0)))


def test_r03_counts_lines_and_keeps_unsold_products_but_skips_absent_ids() -> None:
    assert calc.r03(miniature()) == ReadResult(
        (("product_id", "integer"), ("line_count", "bigint")),
        ((749, 2), (751, 0), (753, 1)),
    )


def test_r05_groups_unknowns_separately_from_empty_text() -> None:
    result = calc.r05(miniature())
    assert result.columns == (("region", "text"), ("customers", "bigint"))
    assert len(result.rows) == 4
    assert dict(result.rows) == {None: 2, "east": 2, "west": 1, "": 1}


def test_r06_counts_unknown_regions_too() -> None:
    assert calc.r06(miniature()) == ReadResult((("customers", "bigint"),), ((4,),))


def test_r09_keeps_duplicate_lines_and_exact_sale_prices() -> None:
    result = calc.r09(miniature())
    assert result.columns == (("product_id", "integer"), ("unit_price", "numeric"))
    assert all(isinstance(price, Decimal) for _, price in result.rows)
    assert sorted(result.rows) == [
        (101, Decimal("0.10")),
        (101, Decimal("0.10")),
        (173, Decimal("9999999999.99")),
    ]


def test_p02_totals_only_the_requested_order_and_preserves_empty_sum() -> None:
    shop = miniature()
    columns = (("units", "bigint"),)
    assert calc.p02(shop) == ReadResult(columns, ((9,),))
    assert calc.p02(shop._replace(order_items=[])) == ReadResult(columns, ((None,),))


def test_p03_counts_lines_across_orders_instead_of_units() -> None:
    assert calc.p03(miniature()) == ReadResult((("lines", "bigint"),), ((3,),))


def test_p07_includes_both_endpoints_and_multiple_lines_per_order() -> None:
    assert calc.p07(miniature()) == ReadResult((("lines", "bigint"),), ((4,),))


def test_p08_includes_unpaid_sales_and_omits_unsold_products() -> None:
    result = calc.p08(miniature())
    assert result.columns == (("product_id", "integer"), ("units", "bigint"))
    assert sorted(result.rows) == [(101, 8), (305, 12)]
    shop = miniature()
    line = OrderItem(909, 1, 203, 5, Decimal("0.20"))
    assert calc.p08(shop._replace(order_items=[line])).rows == ((203, 5),)


def test_p09_counts_lines_for_all_matching_orders_including_one_with_no_lines() -> None:
    assert calc.p09(miniature()) == ReadResult((("lines", "bigint"),), ((3,),))


def test_unrelated_lines_do_not_contribute_to_lookups() -> None:
    shop = miniature()
    outside = [
        OrderItem(9, 12000, 748, 4, Decimal("2.50")),
        OrderItem(18, 12011, 754, 5, Decimal("1.50")),
    ]
    shop = shop._replace(order_items=outside)
    assert calc.p02(shop).rows == ((None,),)
    for calculate in (calc.p03, calc.p07, calc.p09):
        assert calculate(shop).rows == ((0,),)
    assert calc.r09(shop).rows == ()
    assert calc.p08(shop).rows == ()


def test_empty_shop_distinguishes_groups_counts_and_sum() -> None:
    shop = Shop([], [], [], [], [], [])
    for calculate in (calc.r01, calc.r03, calc.r05, calc.r09, calc.p08):
        assert calculate(shop).rows == ()
    for calculate in (calc.r06, calc.p03, calc.p07, calc.p09):
        assert calculate(shop).rows == ((0,),)
    assert calc.p02(shop).rows == ((None,),)


@pytest.mark.parametrize(
    "calculate",
    [
        calc.r01, calc.r03, calc.r05, calc.r06, calc.r09,
        calc.p02, calc.p03, calc.p07, calc.p08, calc.p09,
    ],
)
def test_reordering_tables_preserves_results_and_inputs(
    calculate: Callable[[Shop], ReadResult],
) -> None:
    shop = miniature()
    original = deepcopy(shop)
    reversed_shop = Shop(*(list(reversed(table)) for table in shop))
    before = deepcopy(reversed_shop)
    assert calculate(shop) == calculate(reversed_shop)
    assert shop == original
    assert reversed_shop == before
