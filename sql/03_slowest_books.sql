
-- Query 2: Find the Slowest-Selling Books

SELECT
    b.book_id,
    b.title,
    b.category,
    COALESCE(SUM(oi.quantity), 0) AS units_sold
FROM books b
LEFT JOIN order_items oi
    ON b.book_id = oi.book_id
GROUP BY
    b.book_id,
    b.title,
    b.category
ORDER BY
    units_sold ASC,
    b.title ASC;
