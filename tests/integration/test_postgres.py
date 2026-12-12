import pytest


def test_postgres_binary_matches_request(
    pytestconfig: pytest.Config, postgres_version: str
) -> None:
    major = pytestconfig.getoption("--pg-version")
    assert postgres_version.startswith(f"postgres (PostgreSQL) {major}.")
