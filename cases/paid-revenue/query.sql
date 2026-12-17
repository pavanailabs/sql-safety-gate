SELECT sum(total) AS revenue
FROM orders
WHERE ordered_on = DATE '2025-01-01' AND status = 'paid';
