import pytest


def test_aliases_and_qualified_shop_names():
    from sqlgate.postgres import parse_statement

    query = '''SELECT "U".id, sum(o.total) AS paid FROM public."users" AS "U"
        LEFT JOIN orders o ON o.user_id = "U".id
        WHERE o.status = 'paid' GROUP BY "U".id HAVING count(*) > 0 ORDER BY paid DESC'''
    stmt = parse_statement(query)
    assert stmt.kind == "select"
    assert stmt.sources == (("U", "users"), ("o", "orders"))
    assert stmt.target is None and not stmt.missing_where
    assert stmt.sql == query


@pytest.mark.parametrize("query", [
    "SELECT * FROM products",
    "SELECT o.* FROM orders AS o WHERE o.id IN (1,2) AND NOT o.total < 100",
    "SELECT count(DISTINCT user_id), min(total), avg(total), max(total) FROM orders",
    "SELECT id FROM users WHERE region IS NULL OR region <> 'north' ORDER BY id",
    "SELECT sum(i.quantity * i.unit_price) FROM order_items i",
    "SELECT id FROM payments WHERE paid_on >= DATE '2025-01-01'",
    "SELECT o.id FROM orders o JOIN order_items i ON i.order_id=o.id "
    "JOIN products p ON p.id=i.product_id WHERE p.price > 0",
    "SELECT 'WHERE; --' FROM orders; /* ; */",
])
def test_supported_reads(query):
    from sqlgate.postgres import parse_statement

    assert parse_statement(query).kind == "select"


@pytest.mark.parametrize(("query", "kind", "table", "missing"), [
    ('UPDATE public."orders" o SET status=\'WHERE\' /* WHERE */', "update", "orders", True),
    ("UPDATE orders SET total=1.25, status='paid' WHERE id=1", "update", "orders", False),
    ('DELETE FROM "users" u -- WHERE id=1', "delete", "users", True),
    ('DELETE FROM payments AS "P" WHERE "P".id=1', "delete", "payments", False),
])
def test_resolved_write(query, kind, table, missing):
    from sqlgate.postgres import parse_statement

    stmt = parse_statement(query)
    assert (stmt.kind, stmt.target, stmt.missing_where) == (kind, table, missing)


@pytest.mark.parametrize("query", [
    "", "-- comment", "SELEC id FROM orders", "SELECT id FROM orders; COMMIT",
    "SELECT id FROM orders\x00; SELECT 1", "BEGIN", "ROLLBACK", "DROP TABLE orders",
    "INSERT INTO users VALUES (1)", "COPY orders TO STDOUT", "SET search_path TO public",
    "SELECT 1", 'SELECT * FROM "Orders"', "SELECT * FROM other.orders",
    "SELECT * FROM other.public.orders", "SELECT * FROM pg_catalog.pg_class",
    "SELECT orders.id FROM orders o", "SELECT typo FROM users", "SELECT id FROM orders o "
    "JOIN users u ON u.id=o.user_id", "SELECT bad.* FROM orders", "SELECT * FROM orders x(id)",
    "SELECT * FROM orders o, users u", "SELECT * FROM orders o JOIN users u ON o.id=u.id",
    "SELECT * FROM orders o JOIN users u ON o.user_id=u.id OR TRUE",
    "SELECT * FROM orders o RIGHT JOIN users u ON o.user_id=u.id",
    "SELECT * FROM users u JOIN orders u ON u.id=u.user_id",
    "SELECT * FROM orders o JOIN users u ON o.id=o.user_id",
    "SELECT * FROM orders o JOIN users u ON o.user_id=u.id JOIN payments p ON u.id=o.user_id",
    "SELECT * FROM orders FOR UPDATE", "SELECT * INTO backup FROM users",
    "SELECT * FROM orders UNION SELECT * FROM orders", "SELECT * FROM orders LIMIT 1",
    "SELECT * FROM orders WHERE id=(SELECT id FROM users)",
    "WITH x AS (DELETE FROM users RETURNING id) SELECT id FROM orders",
    "WITH RECURSIVE x AS (SELECT 1) SELECT id FROM orders",
    "SELECT * FROM generate_series(1,2)", "SELECT random() FROM orders",
    "SELECT current_date FROM orders", "SELECT id FROM orders ORDER BY random()",
    "SELECT count(*) FILTER (WHERE random()>0) FROM orders",
    "SELECT sum(total ORDER BY random()) FROM orders",
    "SELECT count(*) OVER () FROM orders", "SELECT public.sum(total) FROM orders",
    "SELECT sum(random()) FROM orders", "SELECT id FROM orders WHERE id OPERATOR(public.=) 1",
    "SELECT id FROM orders GROUP BY id HAVING random() > 0",
    "SELECT id FROM orders WHERE ordered_on = DATE 'today'",
    "SELECT id FROM orders WHERE ordered_on = 'today'",
    "SELECT id::text FROM orders", "SELECT * FROM orders WHERE id=$1",
    "UPDATE orders SET id=9", "UPDATE orders SET user_id=9",
    "UPDATE orders SET total=total+1", "UPDATE orders SET status=DEFAULT",
    "UPDATE orders SET unknown=1", "UPDATE orders SET status='a',status='b'",
    "UPDATE orders SET status='paid' FROM users", "DELETE FROM orders USING users",
    "DELETE FROM orders RETURNING *", "UPDATE orders SET status='paid' RETURNING id",
    "DELETE FROM orders WHERE EXISTS (SELECT 1 FROM users)",
    "DELETE FROM orders WHERE random()>0", "DELETE FROM orders WHERE bad.id=1",
])
def test_reject_entire_unsupported_tree(query):
    from sqlgate.postgres import parse_statement

    with pytest.raises(ValueError, match="query.sql"):
        parse_statement(query)
