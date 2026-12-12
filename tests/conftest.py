import pytest

from sqlgate import PG_VERSIONS


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--pg-version",
        choices=PG_VERSIONS,
        help="PostgreSQL major version for integration tests",
    )
