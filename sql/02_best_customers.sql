
-- Query 1: Best Customers by Total Spending

SELECT
    c.customer_id,
    c.customer_name,
    SUM(oi.quantity * b.price) AS total_spent
FROM customers c
JOIN orders o
    ON c.customer_id = o.customer_id
JOIN order_items oi
    ON o.order_id = oi.order_id
JOIN books b
    ON oi.book_id = b.book_id
GROUP BY
    c.customer_id,
    c.customer_name
ORDER BY
    total_spent DESC;
