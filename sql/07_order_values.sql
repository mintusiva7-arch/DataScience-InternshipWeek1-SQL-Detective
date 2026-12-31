SELECT
    o.order_id,
    c.customer_name,
    ROUND(SUM(oi.quantity * b.price), 2) AS order_value
FROM orders o
JOIN customers c
    ON o.customer_id = c.customer_id
JOIN order_items oi
    ON o.order_id = oi.order_id
JOIN books b
    ON oi.book_id = b.book_id
GROUP BY
    o.order_id,
    c.customer_name
ORDER BY
    order_value DESC;