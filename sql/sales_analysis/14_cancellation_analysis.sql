-- Title: Cancellation Analysis by Month
-- Description: Measures monthly invoice cancellation rates, cancelled units, and reversed revenue.

WITH monthly_totals AS (
    SELECT
        invoice_month,
        COUNT(DISTINCT invoice) AS total_invoices,
        COUNT(DISTINCT CASE WHEN is_cancelled = 1 THEN invoice END) AS cancelled_invoices,
        SUM(CASE WHEN is_cancelled = 1 THEN ABS(quantity) ELSE 0 END) AS cancelled_units,
        ROUND(SUM(CASE WHEN is_cancelled = 1 THEN ABS(revenue) ELSE 0 END), 2) AS reversed_revenue
    FROM transactions
    GROUP BY invoice_month
)
SELECT
    invoice_month,
    total_invoices,
    cancelled_invoices,
    ROUND(100.0 * cancelled_invoices / NULLIF(total_invoices, 0), 2) AS cancellation_rate_pct,
    cancelled_units,
    reversed_revenue
FROM monthly_totals
ORDER BY invoice_month;
