-- Title: Monthly Revenue Trends & MoM Growth
-- Description: Tracks monthly valid sales revenue, order counts, and month-over-month growth using LAG().

WITH monthly_sales AS (
    SELECT
        invoice_month,
        ROUND(SUM(revenue), 2) AS monthly_revenue,
        COUNT(DISTINCT invoice) AS total_orders,
        SUM(quantity) AS units_sold
    FROM valid_sales
    GROUP BY invoice_month
)
SELECT
    invoice_month,
    monthly_revenue,
    total_orders,
    units_sold,
    ROUND(LAG(monthly_revenue) OVER (ORDER BY invoice_month), 2) AS prev_month_revenue,
    ROUND(
        100.0 * (monthly_revenue - LAG(monthly_revenue) OVER (ORDER BY invoice_month))
        / NULLIF(LAG(monthly_revenue) OVER (ORDER BY invoice_month), 0),
        2
    ) AS mom_growth_pct
FROM monthly_sales
ORDER BY invoice_month;
