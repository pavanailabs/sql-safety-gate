UPDATE orders SET status = 'cancelled'
WHERE batch_id = 9001 AND status = 'overdue';
