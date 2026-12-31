-- Title: Customer Spending Ranking (Window Functions)
-- Description: Ranks customers using RANK(), DENSE_RANK(), NTILE(4) quartiles, and cumulative revenue share.

WITH customer_spend AS (
    SELECT
        c.customer_id,
        c.country,
        COUNT(DISTINCT vs.invoice) AS total_orders,
        ROUND(SUM(vs.revenue), 2) AS total_spent
    FROM customers c
    JOIN valid_sales vs
        ON c.customer_id = vs.customer_id
    GROUP BY c.customer_id, c.country
)
SELECT
    customer_id,
    country,
    total_orders,
    total_spent,
    RANK() OVER (ORDER BY total_spent DESC) AS spending_rank,
    DENSE_RANK() OVER (ORDER BY total_spent DESC) AS dense_spending_rank,
    NTILE(4) OVER (ORDER BY total_spent DESC) AS spend_quartile,
    ROUND(
        100.0 * SUM(total_spent) OVER (ORDER BY total_spent DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
        / NULLIF(SUM(total_spent) OVER (), 0),
        2
    ) AS cumulative_revenue_pct
FROM customer_spend
ORDER BY spending_rank
LIMIT 50;
