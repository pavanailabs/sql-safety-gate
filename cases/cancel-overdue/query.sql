UPDATE orders SET status = 'cancelled'
WHERE batch_id = 9001 AND status = 'overdue' AND user_id = 7;
