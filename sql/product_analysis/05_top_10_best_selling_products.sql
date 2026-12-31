-- Title: Top 10 Best-Selling Products by Quantity
-- Description: Joins products with valid_sales to rank the top 10 SKUs by total units sold.

SELECT
    p.stock_code,
    p.description,
    SUM(vs.quantity) AS units_sold,
    COUNT(DISTINCT vs.invoice) AS order_count,
    ROUND(SUM(vs.revenue), 2) AS total_revenue,
    ROUND(AVG(vs.price), 2) AS avg_unit_price
FROM products p
JOIN valid_sales vs
    ON p.stock_code = vs.stock_code
WHERE p.is_service_item = 0
GROUP BY p.stock_code, p.description
ORDER BY units_sold DESC
LIMIT 10;
