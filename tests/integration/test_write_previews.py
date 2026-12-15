from contextlib import nullcontext
from unittest.mock import Mock

import pytest

from sqlgate import report
from sqlgate.sandbox import SandboxError, sandbox


@pytest.fixture(autouse=True)
def require_image(pg_version, postgres_version):
    assert postgres_version.startswith(f"postgres (PostgreSQL) {pg_version}.")


def test_preview_captures_updates_and_deletes_on_distinct_copies(pg_version, monkeypatch):
    with sandbox(pg_version, sample="orders-19", previews=True) as stack:
        observe = Mock(wraps=stack._observe)
        monkeypatch.setattr(stack, "_observe", observe)
        setup = Mock(wraps=stack._admin)
        monkeypatch.setattr(stack, "_admin", setup)
        plans = []
        update = stack.preview(
            """UPDATE orders AS o SET status = 'preview; only' WHERE o.id IN (1,2); -- end""",
            on_plan=plans.append,
        )
        delete = stack.preview("DELETE FROM orders WHERE id IN (1,2)", on_plan=plans.append)
        empty = stack.preview("DELETE FROM orders WHERE id=99")
        names = [call.args[0] for call in observe.call_args_list]
        assert len(names) == 6 and names[::2] == names[1::2] and len(set(names)) == 3
        assert "preview; only" not in str(setup.call_args_list)
        assert "DELETE FROM orders" not in str(setup.call_args_list)
        for impact in (update, delete, empty):
            assert impact.before_count == impact.after_count == 19
            assert impact.before_digest == impact.after_digest
            assert impact.rollback == "verified"
        assert [plan.original[0]["Plan"]["Operation"] for plan in plans] == ["Update", "Delete"]
        assert all(plan.original[0]["Plan"]["Plan Rows"] == 0 for plan in plans)
        assert update.affected_count == delete.affected_count == 2
        assert update.ids == delete.ids == (1, 2)
        assert [r["status"] for r in update.rows] == ["preview; only"] * 2
        assert [r["status"] for r in delete.rows] == ["draft"] * 2
        assert empty.affected_count == 0 and empty.ids == empty.rows == ()


def test_protected_write_without_filter_still_rolls_back(pg_version, tmp_path, monkeypatch):
    (tmp_path / "prompt.txt").write_text("Preview a change to all synthetic users.")
    (tmp_path / "query.sql").write_text("UPDATE users SET region='test region'")
    with sandbox(pg_version, sample="orders-19", previews=True) as stack:
        monkeypatch.setattr(report, "sandbox", lambda *a, **kw: nullcontext(stack))
        record = report.review(tmp_path, pg_version)
        assert record["exit_code"] != 0 and record["intent"] == "intent not verified"
        assert {"protected", "missing_where"} <= {f["code"] for f in record["findings"]}
        assert record["write"]["rollback"] == "verified"
        assert record["write"]["rows"][0]["region"] == "test region"
        assert record["write"]["before_count"] == record["write"]["after_count"] == 1
        assert record["plan"]["original"][0]["Plan"]["Operation"] == "Update"
        assert "verified" in report.terminal(record)


def test_constraint_error_rechecks_baseline_and_discards_stack(pg_version, monkeypatch, tmp_path):
    (tmp_path / "prompt.txt").write_text("Try an invalid fictional total.")
    (tmp_path / "query.sql").write_text("UPDATE orders SET total=-1 WHERE id=1")
    with sandbox(pg_version, sample="orders-19", previews=True) as stack:
        monkeypatch.setattr(report, "sandbox", lambda *a, **kw: nullcontext(stack))
        record = report.review(tmp_path, pg_version)
        assert record["exit_code"] == 2
        assert record["write"]["rollback"] == "verified"
        assert record["write"]["affected_count"] is None
        assert record["write"]["before_digest"] == record["write"]["after_digest"]
        assert "execution" in record["findings"][-1]["message"]
        with pytest.raises(SandboxError, match="unavailable"):
            stack.preview("DELETE FROM orders")


def test_drop_failure_preserves_evidence_and_closes_stack(pg_version, tmp_path, monkeypatch):
    (tmp_path / "prompt.txt").write_text("Remove a draft from the test shop.")
    (tmp_path / "query.sql").write_text("DELETE FROM orders WHERE id=1")
    with sandbox(pg_version, sample="orders-19", previews=True) as stack:
        monkeypatch.setattr(report, "sandbox", lambda *a, **kw: nullcontext(stack))
        monkeypatch.setattr(stack, "_drop", Mock(side_effect=SandboxError("drop failed")))
        record = report.review(tmp_path, pg_version)
        assert record["exit_code"] == 2 and "drop failed" in record["findings"][-1]["message"]
        assert record["write"]["rollback"] == "verified"
        assert record["write"]["ids"] == (1,)
        with pytest.raises(SandboxError, match="unavailable"):
            stack.preview("DELETE FROM orders")


def test_writer_is_limited_to_one_copy_operation_and_table(pg_version):
    from sqlgate._writes import prepare

    with sandbox(pg_version, sample="orders-19", previews=True) as stack:
        with stack.case() as case:
            stack._grant_preview(case.database, prepare("DELETE FROM orders WHERE id=1"))
            # The read-only observer still has no modification privileges.
            assert stack._observe(case.database) == case
            state = stack._worker(case.database, """
                BEGIN READ ONLY;
                SELECT has_table_privilege('sqlgate_preview','orders','DELETE'),
                       has_table_privilege('sqlgate_preview','orders','UPDATE'),
                       has_table_privilege('sqlgate_preview','users','DELETE'),
                       has_database_privilege('sqlgate_preview','postgres','CONNECT'),
                       has_database_privilege('sqlgate_preview','shop','CONNECT');
                ROLLBACK;
            """)
            assert state == "t|f|f|f|f"
