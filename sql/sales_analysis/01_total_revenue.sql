-- Title: Total Revenue Breakdown
-- Description: Calculates gross valid sales revenue, cancelled revenue impact, and net transaction revenue.

WITH revenue_summary AS (
    SELECT
        ROUND(SUM(CASE WHEN is_valid_sale = 1 THEN revenue ELSE 0 END), 2) AS valid_sales_revenue,
        ROUND(SUM(CASE WHEN is_cancelled = 1 THEN revenue ELSE 0 END), 2) AS cancelled_revenue,
        ROUND(SUM(CASE WHEN is_valid_sale = 0 AND is_cancelled = 0 THEN revenue ELSE 0 END), 2) AS adjustment_revenue,
        ROUND(SUM(revenue), 2) AS net_revenue
    FROM transactions
)
SELECT
    valid_sales_revenue,
    cancelled_revenue,
    adjustment_revenue,
    net_revenue,
    ROUND(100.0 * ABS(cancelled_revenue) / NULLIF(valid_sales_revenue, 0), 2) AS cancellation_impact_pct
FROM revenue_summary;
