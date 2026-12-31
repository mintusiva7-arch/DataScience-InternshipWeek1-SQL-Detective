SELECT
    b.book_id,
    b.title,
    b.category,
    b.price
FROM books b
LEFT JOIN order_items oi
    ON b.book_id = oi.book_id
WHERE oi.book_id IS NULL
ORDER BY b.book_id;