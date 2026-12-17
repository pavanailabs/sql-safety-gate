from contextlib import nullcontext
from decimal import Decimal
from pathlib import Path


def test_observed_root_cost_boundary_and_selective_scan(pg_version, postgres_version,
                                                        tmp_path, monkeypatch):
    from sqlgate import report
    from sqlgate.policy import load_policy
    from sqlgate.sandbox import sandbox

    assert postgres_version.startswith(f"postgres (PostgreSQL) {pg_version}.")
    policy = Path("sqlgate.toml").read_text()
    configured = load_policy(Path("sqlgate.toml")).max_total_cost
    folder = Path("cases/batch-count").resolve()
    monkeypatch.chdir(tmp_path)

    def check(limit):
        Path("sqlgate.toml").write_text(policy.replace(f"max_total_cost = {configured}",
                                                      f"max_total_cost = {limit}"))
        return report.review(folder, pg_version)

    # Reuse the sealed shop only. Every report still gets its own fresh clone.
    with sandbox(pg_version) as stack:
        monkeypatch.setattr(report, "sandbox", lambda major: nullcontext(stack))
        initial = check(configured)
        assert initial["limits"]["max_total_cost"] == configured == 13649
        assert initial["verdict"] == "warn", initial["findings"]
        plan = initial["plan"]
        root = plan["original"][0]["Plan"]
        assert root["Node Type"] == "Aggregate"  # No row wrapper or diagnostic LIMIT
        assert "Actual Rows" not in root
        cost = root["Total Cost"]
        assert cost == plan["root_cost"] and cost > 0
        assert any(n["operation"] == "Seq Scan" and n["relation"] == "orders"
                   and n["table_rows"] == 40000 for n in plan["nodes"])
        assert sum(n["total_cost"] for n in plan["nodes"]) > cost
        for delta, verdict, exit_code in [("0.01", "warn", 0), ("0", "warn", 0),
                                           ("-0.01", "block", 1)]:
            limit = cost + Decimal(delta)
            record = check(limit)
            assert record["plan"]["root_cost"] == cost
            assert (record["verdict"], record["exit_code"]) == (verdict, exit_code)
            assert record["intent"] == "intent not verified"
            assert record["result"]["row_count"] == 1
            assert record["result"]["filtered"]["rows"] == 3
            codes = [f["code"] for f in record["findings"]]
            assert "selective_full_scan" in codes
            assert ("plan_cost" in codes) == (verdict == "block")
            for text in (report.terminal(record), report.markdown(record)):
                assert all(s in text for s in (str(cost), str(limit), "Seq Scan", "orders"))
