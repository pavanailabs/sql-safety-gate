from contextlib import contextmanager
from unittest.mock import Mock

import psycopg
import pytest

from sqlgate.sandbox import SandboxError, Stack


@pytest.mark.parametrize("query", [
    "SELECT id FROM orders", "DELETE FROM users RETURNING id",
    "UPDATE orders SET id=2", "DELETE FROM orders; COMMIT",
    "DELETE FROM other", "BEGIN",
])
def test_invalid_preview_stops_before_clone(monkeypatch, query):
    stack = Stack("16", "orders-0", previews=True)
    clone = Mock(side_effect=AssertionError("opened copy"))
    monkeypatch.setattr(stack, "case", clone)
    with pytest.raises(ValueError):
        stack.preview(query)
    clone.assert_not_called()


def test_read_only_stack_rejects_writes_before_clone(monkeypatch):
    stack = Stack("17", "orders-19")
    monkeypatch.setattr(stack, "case", Mock(side_effect=AssertionError("opened copy")))
    with pytest.raises(SandboxError):
        stack.preview("DELETE FROM orders")


@pytest.mark.parametrize("problem", [
    None, "identity", "plan", "execute", "fetch", "count", "rollback", "lost", "cancel",
])
def test_forced_rollback_without_commit_even_on_failure(problem):
    from sqlgate._preview_worker import run

    calls = []
    conn = Mock(closed=False)
    conn.info.transaction_status = psycopg.pq.TransactionStatus.IDLE

    @contextmanager
    def transaction(*, force_rollback):
        assert force_rollback is True
        calls.append("begin")
        tx = Mock()
        try:
            yield tx
        finally:
            calls.append("rollback")
            tx.status = psycopg.Transaction.Status.ROLLED_BACK_EXPLICITLY
            if problem == "rollback":
                raise RuntimeError("private diagnostic")
            if problem == "lost":
                conn.closed = True

    conn.transaction = transaction
    identity = Mock()
    identity.fetchone.return_value = (problem != "identity",)
    plan = Mock()
    plan.fetchone.return_value = ([{"Plan": {}}],)
    capture = Mock(rowcount=2 if problem == "count" else 1)
    capture.description = [Mock(), Mock()]
    capture.description[0].name, capture.description[1].name = "id", "status"
    capture.fetchall.return_value = [(1, "draft")]
    if problem == "fetch":
        capture.fetchall.side_effect = RuntimeError()
    if problem == "cancel":
        capture.fetchall.side_effect = KeyboardInterrupt()
    conn.execute.side_effect = [
        identity, RuntimeError() if problem == "plan" else plan,
        RuntimeError() if problem == "execute" else capture,
    ]
    request = dict(database="case_" + "a" * 32, project="sqlgate_fixture", major=16,
                   target="orders", operation="delete", original="DELETE FROM orders",
                   capture="DELETE FROM orders RETURNING *")
    if problem == "cancel":
        with pytest.raises(KeyboardInterrupt):
            run(conn, request)
    else:
        outcome = run(conn, request)
        assert bool(outcome["error"]) == bool(problem)
        assert outcome["rolled_back"] == (problem not in ("rollback", "lost"))
        assert "private diagnostic" not in str(outcome)
    assert calls == ["begin", "rollback"]
    conn.commit.assert_not_called()
    if problem == "identity":
        assert conn.execute.call_count == 1
    elif problem != "plan":
        assert conn.execute.call_args_list[1].args[0] == "EXPLAIN (FORMAT JSON) DELETE FROM orders"
        assert conn.execute.call_args_list[2].args[0] == request["capture"]
        assert conn.execute.call_count == 3


@pytest.mark.parametrize("failure", ["lost", "digest", "count", "unconfirmed", "cleanup", "timeout"])
def test_bad_verification_or_cleanup_discards_stack(failure, monkeypatch):
    from dataclasses import replace
    from sqlgate.sandbox import Case

    stack = Stack("17", "orders-19", previews=True)
    original = Case("case_" + "a" * 32, "sqlgate", [], True, False, (1, 0, 19, 0, 0, 0),
                    ("a", "b", "c", "d", "e", "f"))
    verified = original
    if failure == "digest":
        verified = replace(original, digests=("a", "b", "changed", "d", "e", "f"))
    if failure == "count":
        verified = replace(original, counts=(1, 0, 18, 0, 0, 0))
    monkeypatch.setattr(stack, "_clone", Mock(return_value=original))
    monkeypatch.setattr(stack, "_grant_preview", Mock())
    verify = Mock(return_value=verified)
    monkeypatch.setattr(stack, "_observe", verify)
    worker = Mock(return_value={
        "rolled_back": failure != "unconfirmed", "error": None,
        "plan": [{"Plan": {"Node Type": "ModifyTable", "Total Cost": 1, "Plan Rows": 0}}],
        "count": 1, "rows": [{"id": 1}],
    })
    if failure in ("lost", "timeout"):
        worker.side_effect = SandboxError(failure)
    monkeypatch.setattr(stack, "_run_preview", worker)
    drop = Mock(side_effect=SandboxError("drop failed") if failure == "cleanup" else None)
    monkeypatch.setattr(stack, "_drop", drop)
    monkeypatch.setattr(stack, "close", Mock())
    captured = []
    with pytest.raises(SandboxError):
        stack.preview("DELETE FROM orders WHERE id=1", on_impact=captured.append)
    impact, = captured
    assert impact.before_count == 19 and impact.after_count == verified.counts[2]
    assert impact.rollback == ("verified" if failure == "cleanup" else "unconfirmed")
    if failure in ("lost", "timeout"):
        assert impact.affected_count is None
    verify.assert_called_once_with(original.database)
    drop.assert_called_once()
    stack.close.assert_called()
    with pytest.raises(SandboxError, match="unavailable"):
        stack.preview("DELETE FROM orders")
