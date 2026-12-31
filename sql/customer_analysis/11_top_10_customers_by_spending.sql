-- Title: Top 10 Customers by Total Spending
-- Description: Joins customers and valid_sales to identify the highest-spending customer accounts.

SELECT
    c.customer_id,
    c.country,
    COUNT(DISTINCT vs.invoice) AS total_orders,
    SUM(vs.quantity) AS total_units,
    ROUND(SUM(vs.revenue), 2) AS total_spent,
    ROUND(SUM(vs.revenue) / NULLIF(COUNT(DISTINCT vs.invoice), 0), 2) AS avg_order_value
FROM customers c
JOIN valid_sales vs
    ON c.customer_id = vs.customer_id
GROUP BY c.customer_id, c.country
HAVING SUM(vs.revenue) > 0
ORDER BY total_spent DESC
LIMIT 10;
