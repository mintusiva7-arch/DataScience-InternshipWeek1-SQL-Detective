SELECT
    b.category,
    SUM(oi.quantity * b.price) AS total_revenue
FROM books b
JOIN order_items oi
    ON b.book_id = oi.book_id
GROUP BY
    b.category
ORDER BY
    total_revenue DESC;