-- Title: Products with Negative or Zero Net Sales
-- Description: Uses LEFT JOIN and HAVING to find catalog items with zero valid sales or negative net volume.

SELECT
    p.stock_code,
    p.description,
    COALESCE(SUM(CASE WHEN t.is_valid_sale = 1 THEN t.quantity ELSE 0 END), 0) AS valid_units_sold,
    SUM(t.quantity) AS net_quantity,
    ROUND(SUM(t.revenue), 2) AS net_revenue,
    COUNT(DISTINCT CASE WHEN t.is_cancelled = 1 THEN t.invoice END) AS cancellation_count
FROM products p
LEFT JOIN transactions t
    ON p.stock_code = t.stock_code
GROUP BY p.stock_code, p.description
HAVING valid_units_sold = 0 OR net_quantity <= 0
ORDER BY net_quantity ASC, net_revenue ASC
LIMIT 50;
