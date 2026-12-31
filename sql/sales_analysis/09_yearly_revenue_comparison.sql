-- Title: Yearly Revenue Comparison
-- Description: Compares annual revenue, order volume, active customers, and average order value across years.

WITH yearly_metrics AS (
    SELECT
        invoice_year,
        ROUND(SUM(revenue), 2) AS annual_revenue,
        COUNT(DISTINCT invoice) AS total_orders,
        COUNT(DISTINCT customer_id) AS unique_customers,
        SUM(quantity) AS units_sold
    FROM valid_sales
    GROUP BY invoice_year
)
SELECT
    invoice_year,
    annual_revenue,
    total_orders,
    unique_customers,
    units_sold,
    ROUND(annual_revenue / NULLIF(total_orders, 0), 2) AS avg_order_value,
    ROUND(
        100.0 * (annual_revenue - LAG(annual_revenue) OVER (ORDER BY invoice_year))
        / NULLIF(LAG(annual_revenue) OVER (ORDER BY invoice_year), 0),
        2
    ) AS yoy_revenue_growth_pct
FROM yearly_metrics
ORDER BY invoice_year;
