"""Keep the rehearsed synthetic changes runnable with the reviewed CLI."""

from pathlib import Path

import pytest

from sqlgate.inputs import load_review

CASES = ("product-price", "paid-revenue", "batch-size", "cancel-overdue")


@pytest.mark.parametrize("name", CASES)
def test_demo_cases_are_supported_on_the_synthetic_shop(name):
    review = load_review(Path("cases") / name, Path("sqlgate.toml"))
    assert review.prompt.strip()
    assert review.statement.kind == ("update" if name == "cancel-overdue" else "select")
    if name == "cancel-overdue":
        assert review.statement.target == "orders"
        assert not review.statement.missing_where
