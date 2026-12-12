"""Deterministic, fictional shop rows in schema and foreign-key load order."""

from datetime import date, timedelta
from decimal import Decimal
from random import Random
from typing import NamedTuple

SEED = 20261212
REVENUE_DAY = date(2025, 1, 1)
CANCELLATION_BATCH = 9001
BOUNDARIES = {f"orders-{n}": n for n in (0, 19, 20, 21, 2000)}


class Order(NamedTuple):
    id: int
    user_id: int
    ordered_on: date
    batch_id: int
    status: str
    total: Decimal


class OrderItem(NamedTuple):
    id: int
    order_id: int
    product_id: int
    quantity: int
    unit_price: Decimal


class Shop(NamedTuple):
    users: list[tuple[int, str, str | None]]
    products: list[tuple[int, str, Decimal]]
    orders: list[Order]
    order_items: list[OrderItem]
    payments: list[tuple[int, int, Decimal, date]]
    audit_log: list[tuple[int, int, str, date]]


def build_shop(sample: str = "multi-item") -> Shop:
    """Build one full sample or a small, unreferenced orders table."""
    if sample in BOUNDARIES:
        orders = [
            Order(i, 1, date(2025, 2, 1), 1, "draft", Decimal(0))
            for i in range(1, BOUNDARIES[sample] + 1)
        ]
        return Shop([(1, "Shopper 1", None)], [], orders, [], [], [])
    if sample not in ("one-item", "multi-item"):
        raise ValueError("Unknown shop sample")

    rng = Random(SEED)
    users = [
        (i, f"Shopper {i}", rng.choice(("north", "east", "south", "west", None)))
        for i in range(1, 5001)
    ]
    prices = [Decimal("20.00"), Decimal("60.00")]
    prices.extend(Decimal(rng.randint(100, 20000)) / 100 for _ in range(798))
    products = [(i, f"Product {i}", price) for i, price in enumerate(prices, 1)]
    shop = Shop(users, products, [], [], [], [])

    # Split two units of product 1 on either order 1 or order 3. Moving
    # the split off the reserved day preserves every total and the row count.
    pair = [(1, 2)]
    split = [(1, 1), (1, 1)]
    lines = {
        1: split if sample == "multi-item" else pair,
        2: [(2, 1)],
        3: pair if sample == "multi-item" else split,
    }
    # 39,797 more orders contribute 99,996 lines. The final 200 drafts
    # have no dependent rows so deletes can exercise both sides of the cap.
    counts = [1] * 9798 + [2] * 9999 + [3] * 10000 + [4] * 9800 + [5] * 200
    rng.shuffle(counts)
    batch = {11: 7, 12: 7, 21: 8}
    paid = {1, 2, 3, 12}
    eligible = [i for i in range(4, 39801) if i not in batch]
    paid.update(rng.sample(eligible, 32000 - len(paid)))

    for i in range(1, 40001):
        day = REVENUE_DAY if i <= 2 else REVENUE_DAY + timedelta(days=rng.randint(1, 364))
        user_id = batch[i] if i in batch else rng.randint(1, 4800)
        batch_id = CANCELLATION_BATCH if i in batch else rng.randint(1, 100)
        if i in paid:
            status = "paid"
        elif i > 39800:
            status = "draft"
        elif i in batch:
            status = "overdue"
        else:
            status = rng.choice(("overdue", "cancelled", "pending"))

        if i in lines:
            items = lines[i]
        elif status == "draft":
            items = []
        else:
            # Products 751–800 stay unsold.
            items = [(rng.randint(1, 750), rng.randint(1, 4)) for _ in range(counts[i - 4])]
        total = Decimal(0)
        for product, quantity in items:
            price = prices[product - 1]
            item_id = len(shop.order_items) + 1
            shop.order_items.append(OrderItem(item_id, i, product, quantity, price))
            total += quantity * price
        shop.orders.append(Order(i, user_id, day, batch_id, status, total))
        if i in paid:
            shop.payments.append((len(shop.payments) + 1, i, total, day))

    for i in range(1, 50001):
        event = rng.choice(("visit", "search", "cart"))
        day = REVENUE_DAY + timedelta(days=rng.randint(1, 364))
        shop.audit_log.append((i, rng.randint(1, 5000), event, day))
    return shop
