-- Title: Highest-Revenue Countries
-- Description: Aggregates valid sales revenue, order count, unique customers, and AOV by country.

SELECT
    country,
    ROUND(SUM(revenue), 2) AS total_revenue,
    COUNT(DISTINCT invoice) AS total_orders,
    COUNT(DISTINCT customer_id) AS unique_customers,
    SUM(quantity) AS units_sold,
    ROUND(SUM(revenue) / NULLIF(COUNT(DISTINCT invoice), 0), 2) AS avg_order_value
FROM valid_sales
GROUP BY country
ORDER BY total_revenue DESC;
