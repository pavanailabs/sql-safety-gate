from datetime import date

import pytest


def test_default_shop_is_repeatable() -> None:
    from sqlgate.shop import SEED, build_shop

    assert SEED == 20261212
    shop = build_shop()
    assert shop == build_shop("multi-item")
    assert [len(rows) for rows in shop] == [5000, 800, 40000, 100000, 32000, 50000]
    assert min(order.ordered_on for order in shop.orders) == date(2025, 1, 1)
    assert max(order.ordered_on for order in shop.orders) == date(2025, 12, 31)


def test_only_line_splits_change_between_samples() -> None:
    from sqlgate.shop import build_shop

    one = build_shop("one-item")
    multi = build_shop("multi-item")
    assert one._replace(order_items=multi.order_items) == multi
    assert one.order_items[4:] == multi.order_items[4:]
    assert [item.order_id for item in one.order_items[:4]] == [1, 2, 3, 3]
    assert [item.order_id for item in multi.order_items[:4]] == [1, 1, 2, 3]


@pytest.mark.parametrize("size", [0, 19, 20, 21, 2000])
def test_boundary_orders_are_unreferenced(size: int) -> None:
    from sqlgate.shop import build_shop

    shop = build_shop(f"orders-{size}")
    assert [order.id for order in shop.orders] == list(range(1, size + 1))
    assert not shop.order_items
    assert not shop.payments


def test_unknown_sample_does_not_fall_back_to_a_full_shop() -> None:
    from sqlgate.shop import build_shop

    with pytest.raises(ValueError, match="sample"):
        build_shop("orders-22")
