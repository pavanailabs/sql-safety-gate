"""Self-contained Psycopg worker. The host supplies validated SQL over stdin."""

import json
import sys
from time import perf_counter_ns
from typing import Any

import psycopg


_IDENTITY = """
SELECT current_database() = %s AND current_user = 'sqlgate_preview'
    AND current_setting('cluster_name') = %s
    AND current_setting('server_version_num')::int / 10000 = %s
    AND NOT (rolsuper OR rolcreaterole OR rolcreatedb OR rolreplication OR rolbypassrls)
    AND NOT EXISTS (SELECT FROM pg_auth_members WHERE member = r.oid)
    AND NOT has_database_privilege(current_database(), 'CREATE,TEMP')
    AND NOT has_schema_privilege('public', 'CREATE')
    AND NOT EXISTS (SELECT FROM pg_database WHERE datallowconn
        AND datname <> current_database() AND has_database_privilege(datname, 'CONNECT'))
    AND NOT EXISTS (
        SELECT FROM pg_class c WHERE relnamespace = 'public'::regnamespace AND relkind = 'r'
        AND (has_table_privilege(c.oid, 'INSERT,TRUNCATE,REFERENCES,TRIGGER')
             OR has_table_privilege(c.oid, 'SELECT') <> (relname = %s)
             OR has_table_privilege(c.oid, 'UPDATE') <> (relname = %s AND %s)
             OR has_table_privilege(c.oid, 'DELETE') <> (relname = %s AND %s)))
FROM pg_roles r WHERE rolname = current_user
"""


def timed_read(conn: psycopg.Connection, request: dict[str, Any]) -> dict[str, Any]:
    """Use the existing read role on a clone already inspected by the owner."""
    with conn.transaction(force_rollback=True):
        identity = conn.execute("""
            SELECT current_database(), current_user, current_setting('cluster_name'),
                   current_setting('server_version_num')::int / 10000,
                   current_setting('transaction_read_only')::boolean
        """).fetchone()
        if identity != (request["database"], "sqlgate", request["project"], request["major"], True):
            raise ValueError("Unverified read session")
        query = request["original"]
        plan = conn.execute("EXPLAIN (FORMAT JSON) " + query, prepare=True).fetchone()[0]
        start = perf_counter_ns()
        cursor = conn.execute(query, prepare=True)
        rows = cursor.fetchall()
        elapsed = perf_counter_ns() - start
        if len(rows) != cursor.rowcount or len(rows) > request["max_rows"]:
            raise ValueError("Incomplete read")
    return {"elapsed_ns": elapsed, "plan": plan}


def run(conn: psycopg.Connection, request: dict[str, Any]) -> dict[str, Any]:
    target, operation = request["target"], request["operation"]
    result = dict(error=None, rolled_back=False, plan=None, rows=None, count=None)
    tx = None
    step = "identity"
    try:
        with conn.transaction(force_rollback=True) as tx:
            verified = conn.execute(_IDENTITY, (
                request["database"], request["project"], request["major"], target,
                target, operation == "update", target, operation == "delete",
            )).fetchone()
            if verified != (True,):
                raise ValueError
            step = "planning"
            result["plan"] = conn.execute(
                "EXPLAIN (FORMAT JSON) " + request["original"], prepare=True
            ).fetchone()[0]
            step = "execution"
            start = perf_counter_ns()
            cursor = conn.execute(request["capture"], prepare=True)
            step = "capture"
            values = cursor.fetchall()
            result["elapsed_ns"] = perf_counter_ns() - start
            columns = [field.name for field in cursor.description]
            rows = [dict(zip(columns, row, strict=True)) for row in values]
            if len(rows) != cursor.rowcount:
                raise ValueError
            result.update(count=cursor.rowcount, rows=rows)
            step = "rollback"
    except Exception:
        result["error"] = step
    # A rollback error can leave the transaction context without raising.
    if (not conn.closed and conn.info.transaction_status == psycopg.pq.TransactionStatus.IDLE
            and result["error"] != "rollback" and tx is not None
            and tx.status == psycopg.Transaction.Status.ROLLED_BACK_EXPLICITLY):
        result["rolled_back"] = True
    else:
        result["error"] = "rollback"
    return result


def main() -> None:
    request = json.load(sys.stdin)
    read = request["operation"] == "select"
    conn = psycopg.connect(hostaddr=request["ip"], dbname=request["database"],
                           user="sqlgate" if read else "sqlgate_preview", connect_timeout=5)
    try:
        conn.read_only = read
        result = timed_read(conn, request) if read else run(conn, request)
    finally:
        conn.close()
    print(json.dumps(result, default=str))


if __name__ == "__main__":
    main()
