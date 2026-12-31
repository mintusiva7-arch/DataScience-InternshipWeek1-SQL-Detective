SELECT
    b.book_id,
    b.title,
    SUM(oi.quantity) AS units_sold
FROM books b
JOIN order_items oi
    ON b.book_id = oi.book_id
GROUP BY
    b.book_id,
    b.title
ORDER BY
    units_sold DESC,
    b.title ASC;