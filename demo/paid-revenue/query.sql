SELECT sum(o.total) AS revenue
FROM orders AS o
JOIN order_items AS i ON i.order_id = o.id
WHERE o.ordered_on = DATE '2025-01-01' AND o.status = 'paid';
