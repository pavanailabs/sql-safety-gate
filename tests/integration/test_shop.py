from collections.abc import Callable
from typing import Any

import pytest


LoadShop = Callable[[str, str], dict[str, Any]]


@pytest.fixture(scope="module", params=["one-item", "multi-item"])
def sample(request: pytest.FixtureRequest, load_shop: LoadShop) -> dict[str, Any]:
    observations = load_shop(request.param, FULL_CHECKS)
    return {"name": request.param, **observations}


def test_loaded_shop(sample: dict[str, Any], pg_version: str) -> None:
    assert sample["major"] == int(pg_version)
    assert sample["read_only"] == "on"
    assert sample["counts"] == {
        "users": 5000,
        "products": 800,
        "orders": 40000,
        "order_items": 100000,
        "payments": 32000,
        "audit_log": 50000,
    }
    assert sample["foreign_keys"] == [
        "audit_log.users",
        "order_items.orders",
        "order_items.products",
        "orders.users",
        "payments.orders",
    ]
    assert sample["inconsistent_orders"] == 0
    assert sample["customers_without_orders"] > 0
    assert sample["unsold_products"] >= 41
    assert sample["unreferenced_orders"] >= 101


def test_reserved_paid_day(sample: dict[str, Any]) -> None:
    assert sample["paid_orders"] == [[1, 40], [2, 60]]
    assert sample["order_revenue"] == sample["receipt_revenue"] == 100
    if sample["name"] == "one-item":
        assert sample["joined_totals"] == [40, 60]
        assert sum(sample["joined_totals"]) == 100
    else:
        assert sample["joined_totals"] == [40, 40, 60]
        assert sum(sample["joined_totals"]) == 140


def test_reserved_batch(sample: dict[str, Any]) -> None:
    assert sample["batch"] == [[11, 7, "overdue"], [12, 7, "paid"], [21, 8, "overdue"]]
    assert sample["customer_overdue"] == sample["unpaid_in_account"] == [11]
    assert sample["all_overdue"] == [11, 21]


@pytest.mark.parametrize("size", [0, 19, 20, 21, 2000])
def test_boundary_orders(load_shop: LoadShop, size: int) -> None:
    result = load_shop(
        f"orders-{size}",
        """
        SELECT json_build_object(
            'orders', (SELECT count(*) FROM orders),
            'items', (SELECT count(*) FROM order_items),
            'payments', (SELECT count(*) FROM payments)
        );
        """,
    )
    assert result == {"orders": size, "items": 0, "payments": 0}


# These are fixture assertions using the examples fixed in Stage 1.
# All observations come from the loaded tables, independent of generator constants.
FULL_CHECKS = """
SELECT json_build_object(
    'major', current_setting('server_version_num')::int / 10000,
    'read_only', current_setting('transaction_read_only'),
    'counts', json_build_object(
        'users', (SELECT count(*) FROM users),
        'products', (SELECT count(*) FROM products),
        'orders', (SELECT count(*) FROM orders),
        'order_items', (SELECT count(*) FROM order_items),
        'payments', (SELECT count(*) FROM payments),
        'audit_log', (SELECT count(*) FROM audit_log)
    ),
    'foreign_keys', (
        SELECT json_agg(source || '.' || target ORDER BY source, target)
        FROM (
            SELECT conrelid::regclass::text AS source, confrelid::regclass::text AS target
            FROM pg_constraint
            WHERE contype = 'f' AND convalidated AND confdeltype = 'a'
        ) AS keys
    ),
    'inconsistent_orders', (
        SELECT count(*) FROM orders o
        LEFT JOIN (
            SELECT order_id, sum(quantity * unit_price) AS subtotal
            FROM order_items GROUP BY order_id
        ) i ON o.id = i.order_id
        LEFT JOIN payments p ON o.id = p.order_id
        WHERE o.total <> coalesce(i.subtotal, 0)
           OR (o.status = 'paid') <> (p.id IS NOT NULL)
           OR p.amount <> o.total
    ),
    'customers_without_orders', (SELECT count(*) FROM users u
        WHERE NOT EXISTS (SELECT FROM orders WHERE user_id = u.id)),
    'unsold_products', (SELECT count(*) FROM products p
        WHERE NOT EXISTS (SELECT FROM order_items WHERE product_id = p.id)),
    'unreferenced_orders', (SELECT count(*) FROM orders o
        WHERE NOT EXISTS (SELECT FROM order_items WHERE order_id = o.id)
          AND NOT EXISTS (SELECT FROM payments WHERE order_id = o.id))
);

WITH day_orders AS (SELECT * FROM orders WHERE ordered_on = DATE '2025-01-01')
SELECT json_build_object(
    'paid_orders', (SELECT json_agg(json_build_array(id, total) ORDER BY id)
        FROM day_orders WHERE status = 'paid'),
    'order_revenue', (SELECT sum(total) FROM day_orders WHERE status = 'paid'),
    'receipt_revenue', (SELECT sum(p.amount) FROM payments p
        JOIN orders o ON p.order_id = o.id WHERE o.ordered_on = DATE '2025-01-01'),
    'joined_totals', (SELECT json_agg(o.total ORDER BY i.id)
        FROM day_orders o JOIN order_items i ON o.id = i.order_id)
);

SELECT json_build_object(
    'batch', (SELECT json_agg(json_build_array(id, user_id, status) ORDER BY id)
        FROM orders WHERE batch_id = 9001),
    'customer_overdue', (SELECT json_agg(id) FROM orders
        WHERE batch_id = 9001 AND user_id = 7 AND status = 'overdue'),
    'unpaid_in_account', (SELECT json_agg(o.id) FROM users u
        JOIN orders o ON u.id = o.user_id LEFT JOIN payments p ON o.id = p.order_id
        WHERE u.id = 7 AND o.batch_id = 9001 AND p.id IS NULL),
    'all_overdue', (SELECT json_agg(id ORDER BY id) FROM orders
        WHERE batch_id = 9001 AND status = 'overdue')
);
"""
