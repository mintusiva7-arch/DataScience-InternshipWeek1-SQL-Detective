-- Title: Customer Purchase Frequency Distribution
-- Description: Buckets identified customers by order count to profile buying frequency.

WITH customer_orders AS (
    SELECT
        c.customer_id,
        COUNT(DISTINCT vs.invoice) AS order_count,
        ROUND(SUM(vs.revenue), 2) AS total_spent
    FROM customers c
    JOIN valid_sales vs
        ON c.customer_id = vs.customer_id
    GROUP BY c.customer_id
)
SELECT
    CASE
        WHEN order_count = 1 THEN '1 order'
        WHEN order_count BETWEEN 2 AND 3 THEN '2-3 orders'
        WHEN order_count BETWEEN 4 AND 6 THEN '4-6 orders'
        WHEN order_count BETWEEN 7 AND 10 THEN '7-10 orders'
        ELSE '11+ orders'
    END AS frequency_tier,
    COUNT(*) AS customer_count,
    ROUND(SUM(total_spent), 2) AS tier_revenue,
    ROUND(AVG(total_spent), 2) AS avg_customer_spend
FROM customer_orders
GROUP BY frequency_tier
ORDER BY MIN(order_count);
