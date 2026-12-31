-- Title: Revenue Contribution by Country
-- Description: Uses window functions to calculate each country's percentage share and cumulative revenue share.

WITH country_totals AS (
    SELECT
        country,
        COUNT(DISTINCT invoice) AS total_orders,
        COUNT(DISTINCT customer_id) AS unique_customers,
        ROUND(SUM(revenue), 2) AS total_revenue
    FROM valid_sales
    GROUP BY country
)
SELECT
    country,
    total_orders,
    unique_customers,
    total_revenue,
    ROUND(100.0 * total_revenue / NULLIF(SUM(total_revenue) OVER (), 0), 2) AS revenue_share_pct,
    ROUND(
        100.0 * SUM(total_revenue) OVER (ORDER BY total_revenue DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
        / NULLIF(SUM(total_revenue) OVER (), 0),
        2
    ) AS cumulative_share_pct
FROM country_totals
ORDER BY total_revenue DESC;
