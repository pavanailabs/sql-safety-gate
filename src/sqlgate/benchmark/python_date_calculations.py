"""Independent calculations for two date-bounded reads."""

from collections import Counter
from datetime import date
from decimal import Context, Decimal

from sqlgate.results import ReadResult
from sqlgate.shop import Shop


def r07(shop: Shop) -> ReadResult:
    """Sum February receipts directly from payment amounts and payment dates."""
    start, end = date(2025, 2, 1), date(2025, 3, 1)
    # At most 2**32 distinct integer payment IDs, each worth up to 12 digits in cents.
    arithmetic = Context(prec=22)
    total: Decimal | None = None
    for _, _, amount, paid_on in shop.payments:
        if start <= paid_on < end:
            total = amount if total is None else arithmetic.add(total, amount)
    return ReadResult(columns=(("receipts", "numeric"),), rows=((total,),))


def r08(shop: Shop) -> ReadResult:
    """Count order rows by placement date and emit populated dates in order."""
    first, last = date(2025, 3, 31), date(2025, 4, 2)
    counts = Counter(
        order.ordered_on for order in shop.orders if first <= order.ordered_on <= last
    )
    return ReadResult(
        columns=(("day", "date"), ("orders", "bigint")),
        rows=tuple(sorted(counts.items())),
    )
