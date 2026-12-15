"""Observations and expected-answer checks, independent of database I/O."""

from collections import Counter
from dataclasses import dataclass

from sqlgate.inputs import Cell, ExpectedIDs, ExpectedRows

Rows = tuple[tuple[Cell, ...], ...]


@dataclass(frozen=True)
class IDComparison:
    expected_ids: tuple[int, ...]
    missing_ids: tuple[int, ...]
    unexpected_ids: tuple[int, ...]

    @property
    def blocked(self) -> bool:
        return bool(self.missing_ids or self.unexpected_ids)


def compare_ids(actual: tuple[int, ...], expected: ExpectedIDs) -> IDComparison:
    found = frozenset(actual)
    return IDComparison(
        tuple(sorted(expected.ids)),
        tuple(sorted(expected.ids - found)),
        tuple(sorted(found - expected.ids)),
    )


@dataclass(frozen=True)
class Source:
    alias: str
    distinct: int
    repeated: tuple[int, ...]


@dataclass(frozen=True)
class Fanout:
    rows: int
    sources: tuple[Source, ...]


@dataclass(frozen=True)
class Join:
    left_rows: int
    right_rows: int
    output: Fanout
    lost_left: int
    lost_right: int


@dataclass(frozen=True)
class ReadResult:
    columns: tuple[tuple[str, str], ...]
    rows: Rows
    joins: tuple[Join, ...] = ()
    filtered: Fanout | None = None

    @property
    def row_count(self) -> int:
        return len(self.rows)

    @property
    def null_counts(self) -> tuple[int, ...]:
        return tuple(sum(row[i] is None for row in self.rows) for i in range(len(self.columns)))

    @property
    def duplicates(self) -> int:
        return self.row_count - len(set(self.rows))


@dataclass(frozen=True)
class Comparison:
    supplied: bool
    column_mismatch: bool = False
    order_mismatch: bool = False
    missing: Rows = ()
    extra: Rows = ()

    @property
    def blocked(self) -> bool:
        return self.column_mismatch or self.order_mismatch or bool(self.missing or self.extra)

    @property
    def intent(self) -> str:
        if not self.supplied:
            return "intent not verified"
        return "expectation mismatch" if self.blocked else "expectation matched"


def compare(actual: ReadResult, expected: ExpectedRows | None) -> Comparison:
    """Preserve multiplicities. Report a pure permutation separately from changed rows."""
    if expected is None:
        return Comparison(supplied=False)
    # Python considers True, 1 and Decimal(1) equal. Compare within a typed schema.
    if tuple(t for _, t in actual.columns) != tuple(t for _, t in expected.columns):
        return Comparison(True, column_mismatch=True, missing=expected.rows, extra=actual.rows)
    wanted, found = Counter(expected.rows), Counter(actual.rows)
    missing = tuple((wanted - found).elements())
    extra = tuple((found - wanted).elements())
    return Comparison(
        supplied=True,
        column_mismatch=actual.columns != expected.columns,
        order_mismatch=expected.ordered and not (missing or extra) and expected.rows != actual.rows,
        missing=missing,
        extra=extra,
    )
