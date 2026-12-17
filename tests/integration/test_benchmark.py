"""Exercise the measurement machinery using existing practice statements only."""

import pytest

from sqlgate.sandbox import SandboxError, sandbox


def test_timed_read_and_preview_use_new_verified_copies(pg_version, postgres_version, monkeypatch):
    assert postgres_version.startswith(f"postgres (PostgreSQL) {pg_version}.")
    with sandbox(pg_version, sample="orders-19", previews=True, timing=True) as stack:
        with stack.case() as case:
            assert stack._worker(case.database, "BEGIN READ ONLY; SHOW autovacuum; ROLLBACK;") == "off"
        clones = []
        drop = stack._drop

        def record(name):
            drop(name)
            clones.append(name)

        monkeypatch.setattr(stack, "_drop", record)
        with pytest.raises(ValueError):
            stack.measure("SELECT 1; DELETE FROM orders")
        for query in ("SELECT id FROM orders", "DELETE FROM orders WHERE id=1",
                      "UPDATE orders SET status='cancelled' WHERE id=1"):
            duration, cost = stack.measure(query)
            assert type(duration) is int and duration > 0 and float(cost) > 0
        assert len(set(clones)) == len(clones) == 3
        with stack.case() as case:
            assert case.counts[2] == 19
        with pytest.raises(SandboxError):
            stack.measure("UPDATE orders SET total=-1 WHERE id=1")


def test_normal_reviews_keep_background_maintenance(pg_version, postgres_version):
    with sandbox(pg_version, sample="orders-19", previews=True) as stack:
        with stack.case() as case:
            assert stack._worker(case.database, "BEGIN READ ONLY; SHOW autovacuum; ROLLBACK;") == "on"
