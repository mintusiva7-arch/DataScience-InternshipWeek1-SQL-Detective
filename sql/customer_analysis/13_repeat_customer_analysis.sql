-- Title: Repeat vs. One-Time Customer Analysis
-- Description: Compares customer counts, order counts, and revenue share for repeat vs single-order buyers.

WITH customer_activity AS (
    SELECT
        customer_id,
        COUNT(DISTINCT invoice) AS order_count,
        SUM(revenue) AS total_spent
    FROM valid_sales
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id
),
segmented AS (
    SELECT
        CASE WHEN order_count > 1 THEN 'Repeat Customer' ELSE 'One-Time Customer' END AS customer_segment,
        COUNT(*) AS customer_count,
        SUM(order_count) AS total_orders,
        ROUND(SUM(total_spent), 2) AS segment_revenue
    FROM customer_activity
    GROUP BY customer_segment
)
SELECT
    customer_segment,
    customer_count,
    ROUND(100.0 * customer_count / NULLIF(SUM(customer_count) OVER (), 0), 2) AS customer_share_pct,
    total_orders,
    segment_revenue,
    ROUND(100.0 * segment_revenue / NULLIF(SUM(segment_revenue) OVER (), 0), 2) AS revenue_share_pct
FROM segmented
ORDER BY segment_revenue DESC;
