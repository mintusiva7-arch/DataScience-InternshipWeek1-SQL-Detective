-- Title: Total Unique Customers & Guest Share
-- Description: Summarizes distinct identified customers vs anonymous guest transaction volume.

WITH customer_split AS (
    SELECT
        COUNT(DISTINCT customer_id) AS unique_identified_customers,
        COUNT(DISTINCT CASE WHEN customer_id IS NOT NULL THEN invoice END) AS identified_orders,
        COUNT(DISTINCT CASE WHEN customer_id IS NULL THEN invoice END) AS guest_orders,
        ROUND(SUM(CASE WHEN customer_id IS NOT NULL THEN revenue ELSE 0 END), 2) AS identified_revenue,
        ROUND(SUM(CASE WHEN customer_id IS NULL THEN revenue ELSE 0 END), 2) AS guest_revenue
    FROM valid_sales
)
SELECT
    unique_identified_customers,
    identified_orders,
    guest_orders,
    identified_revenue,
    guest_revenue,
    ROUND(100.0 * identified_revenue / NULLIF(identified_revenue + guest_revenue, 0), 2) AS identified_revenue_pct
FROM customer_split;
