SELECT
    strftime('%Y-%m', o.order_date) AS sales_month,
    SUM(oi.quantity * b.price) AS total_revenue,
    COUNT(DISTINCT o.order_id) AS total_orders
FROM orders o
JOIN order_items oi
    ON o.order_id = oi.order_id
JOIN books b
    ON oi.book_id = b.book_id
GROUP BY
    strftime('%Y-%m', o.order_date)
ORDER BY
    sales_month;