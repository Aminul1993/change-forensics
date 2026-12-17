CREATE VIEW v_daily_revenue AS
SELECT DATE(created_at) AS day, SUM(total_amount) AS revenue
FROM orders
WHERE status = 'completed'
GROUP BY DATE(created_at);
