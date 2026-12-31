-- Title: Top 10 Products by Revenue
-- Description: Ranks the highest-revenue merchandise SKUs and computes their share of total revenue.

WITH product_revenue AS (
    SELECT
        p.stock_code,
        p.description,
        SUM(vs.quantity) AS units_sold,
        COUNT(DISTINCT vs.invoice) AS order_count,
        ROUND(SUM(vs.revenue), 2) AS total_revenue
    FROM products p
    JOIN valid_sales vs
        ON p.stock_code = vs.stock_code
    WHERE p.is_service_item = 0
    GROUP BY p.stock_code, p.description
)
SELECT
    stock_code,
    description,
    units_sold,
    order_count,
    total_revenue,
    ROUND(100.0 * total_revenue / NULLIF(SUM(total_revenue) OVER (), 0), 2) AS revenue_share_pct
FROM product_revenue
ORDER BY total_revenue DESC
LIMIT 10;
