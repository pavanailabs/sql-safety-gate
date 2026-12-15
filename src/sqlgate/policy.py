"""Load reviewed policy independently of case data and evaluate write limits."""

import hashlib
import tomllib
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path

from sqlgate.shop import Shop


@dataclass(frozen=True)
class Policy:
    max_affected_rows: int
    max_affected_percent: Decimal
    protected_tables: frozenset[str]
    max_total_cost: Decimal
    digest: str


@dataclass(frozen=True)
class WriteLimits:
    affected_percent: Decimal | None
    effective_allowance: int
    limiting_rule: str
    exceeds_rows: bool
    exceeds_percent: bool


def write_limits(policy: Policy, before_count: int, affected_count: int) -> WriteLimits:
    """Compare in hundredths of a row before rounding down the allowance."""
    cap = policy.max_affected_rows
    percent = policy.max_affected_percent
    # Keep every digit in the product, even for a long decimal in TOML.
    with localcontext() as context:
        context.prec = len(str(before_count)) + len(percent.as_tuple().digits)
        scaled_limit = before_count * percent
        allowance = min(cap, int(scaled_limit / 100))
    if cap * 100 == scaled_limit:
        rule = "both"
    else:
        rule = "rows" if cap * 100 < scaled_limit else "percent"
    return WriteLimits(
        affected_percent=Decimal(affected_count * 100) / before_count if before_count else None,
        effective_allowance=allowance,
        limiting_rule=rule,
        exceeds_rows=affected_count > cap,
        exceeds_percent=affected_count * 100 > scaled_limit,
    )


def _keys(data: object, section: str, required: set[str]) -> None:
    if not isinstance(data, dict):
        raise ValueError(f"sqlgate.toml: invalid {section} table")
    missing = required - data.keys()
    if missing:
        raise ValueError(f"sqlgate.toml: missing {section}.{min(missing)}")
    unknown = data.keys() - required
    if unknown:
        key = min(unknown)
        label = key if key.isidentifier() and key.isascii() else "<invalid name>"
        raise ValueError(f"sqlgate.toml: unknown field {section}.{label}")


def _number(value: object, field: str) -> Decimal:
    if type(value) not in (int, Decimal) or not Decimal(value).is_finite():
        raise ValueError(f"sqlgate.toml: {field} must be a finite number")
    return Decimal(value)


def load_policy(path: Path) -> Policy:
    try:
        raw = path.read_bytes()
        data = tomllib.loads(raw.decode("utf-8"), parse_float=Decimal)
    except (OSError, ValueError, InvalidOperation, RecursionError):
        raise ValueError("sqlgate.toml: unreadable, duplicate or invalid TOML") from None

    _keys(data, "policy", {"writes", "plan"})
    writes, plan = data["writes"], data["plan"]
    _keys(writes, "writes", {"max_affected_rows", "max_affected_percent", "protected_tables"})
    _keys(plan, "plan", {"max_total_cost"})

    rows = writes["max_affected_rows"]
    if type(rows) is not int or rows < 0:
        raise ValueError("sqlgate.toml: writes.max_affected_rows must be a nonnegative integer")
    percent = _number(writes["max_affected_percent"], "writes.max_affected_percent")
    if not 0 <= percent <= 100:
        raise ValueError("sqlgate.toml: writes.max_affected_percent must be in [0, 100]")
    cost = _number(plan["max_total_cost"], "plan.max_total_cost")
    if cost <= 0:
        raise ValueError("sqlgate.toml: plan.max_total_cost must be positive")
    names = writes["protected_tables"]
    if (not isinstance(names, list) or any(name not in Shop._fields for name in names)
            or len(names) != len(set(names))):
        raise ValueError("sqlgate.toml: writes.protected_tables requires unique shop names")
    return Policy(rows, percent, frozenset(names), cost, hashlib.sha256(raw).hexdigest())
