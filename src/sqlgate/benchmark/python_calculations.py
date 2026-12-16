"""Offline calculations for approved reads over a supplied synthetic shop."""

from collections import Counter

from sqlgate.results import ReadResult
from sqlgate.shop import Shop


def r01(shop: Shop) -> ReadResult:
    """Start each selected order at zero and add quantities from its lines."""
    units = {order.id: 0 for order in shop.orders if 1 <= order.id <= 3}
    for line in shop.order_items:
        if line.order_id in units:
            units[line.order_id] += line.quantity
    return ReadResult(
        (("order_id", "integer"), ("units", "bigint")),
        tuple(sorted(units.items())),
    )


def r03(shop: Shop) -> ReadResult:
    """Look up line frequencies for each existing product in the range."""
    products = sorted(pid for pid, _, _ in shop.products if 749 <= pid <= 753)
    counts = Counter(
        line.product_id for line in shop.order_items if 749 <= line.product_id <= 753
    )
    return ReadResult(
        (("product_id", "integer"), ("line_count", "bigint")),
        tuple((pid, counts[pid]) for pid in products),
    )


def r05(shop: Shop) -> ReadResult:
    """Count each user by region, keeping None as a distinct key."""
    counts = Counter(region for _, _, region in shop.users)
    regions = sorted(counts, key=lambda region: (region is None, region or ""))
    return ReadResult(
        (("region", "text"), ("customers", "bigint")),
        tuple((region, counts[region]) for region in regions),
    )


def r06(shop: Shop) -> ReadResult:
    """Exclude only the literal east region so unknown regions count."""
    customers = sum(1 for _, _, region in shop.users if region != "east")
    return ReadResult((("customers", "bigint"),), ((customers,),))


def r09(shop: Shop) -> ReadResult:
    """Project each qualifying line once, retaining its original Decimal price."""
    rows = sorted(
        (line.product_id, line.unit_price)
        for line in shop.order_items
        if 1 <= line.order_id <= 3
    )
    return ReadResult(
        (("product_id", "integer"), ("unit_price", "numeric")),
        tuple(rows),
    )


def p02(shop: Shop) -> ReadResult:
    """Accumulate order 317 quantities, leaving an empty sum as NULL."""
    units: int | None = None
    for line in shop.order_items:
        if line.order_id == 317:
            units = line.quantity if units is None else units + line.quantity
    return ReadResult((("units", "bigint"),), ((units,),))


def p03(shop: Shop) -> ReadResult:
    """Count one occurrence for every line of product 173."""
    lines = sum(1 for line in shop.order_items if line.product_id == 173)
    return ReadResult((("lines", "bigint"),), ((lines,),))


def p07(shop: Shop) -> ReadResult:
    """Count lines whose order IDs fall within the closed interval."""
    lines = sum(1 for line in shop.order_items if 12001 <= line.order_id <= 12010)
    return ReadResult((("lines", "bigint"),), ((lines,),))


def p08(shop: Shop) -> ReadResult:
    """Accumulate quantities only for requested products seen on a line."""
    units: Counter[int] = Counter()
    for line in shop.order_items:
        if line.product_id in (101, 203, 305):
            units[line.product_id] += line.quantity
    return ReadResult(
        (("product_id", "integer"), ("units", "bigint")),
        tuple(sorted(units.items())),
    )


def p09(shop: Shop) -> ReadResult:
    """Collect user 117's order IDs and count lines belonging to those orders."""
    orders = {order.id for order in shop.orders if order.user_id == 117}
    lines = sum(1 for line in shop.order_items if line.order_id in orders)
    return ReadResult((("lines", "bigint"),), ((lines,),))
