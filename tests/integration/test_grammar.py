import subprocess



def test_server_accepts_supported_grammar(pg_version, postgres_version):
    from sqlgate.postgres import parse_statement
    from sqlgate.sandbox import sandbox

    assert postgres_version.startswith(f"postgres (PostgreSQL) {pg_version}.")
    # Only fixed test statements. PREPARE performs server analysis without EXECUTE.
    examples = [
        'SELECT "U".id, sum(o.total) AS paid FROM public.users AS "U" '
        'LEFT JOIN orders o ON o.user_id="U".id WHERE o.status=\'paid\' '
        'GROUP BY "U".id HAVING count(*)>0 ORDER BY paid DESC',
        "SELECT sum(i.quantity * i.unit_price) FROM orders o "
        "JOIN order_items i ON o.id=i.order_id WHERE o.ordered_on=DATE '2025-01-01'",
        "SELECT count(DISTINCT id) FROM users WHERE region IS NULL OR id IN (1,2)",
        "UPDATE orders AS o SET status='cancelled' WHERE o.id=11",
        'DELETE FROM public."users" AS u WHERE u.id=7',
    ]
    with sandbox(pg_version, sample="orders-19") as stack:
        for query in examples:
            statement = parse_statement(query)
            with stack.case() as case:
                result = subprocess.run(
                    ["docker", "exec", "-i", stack._worker_id, "psql", "-XwqAt",
                     "-h", stack._ip, "-U", "sqlgate", "-d", case.database,
                     "-v", "ON_ERROR_STOP=1"],
                    input="BEGIN READ ONLY;\nPREPARE probe AS " + statement.sql
                          + ";\nDEALLOCATE probe;\nROLLBACK;\n",
                    text=True, capture_output=True, timeout=30,
                )
                assert result.returncode == 0, result.stderr
