-- Title: Average Order Value (AOV) Analysis
-- Description: Aggregates line items per invoice in a CTE to report overall, minimum, and top order values.

WITH order_totals AS (
    SELECT
        invoice,
        COALESCE(customer_id, 'Guest') AS customer_id,
        country,
        COUNT(*) AS line_items,
        SUM(quantity) AS total_units,
        ROUND(SUM(revenue), 2) AS order_value
    FROM valid_sales
    GROUP BY invoice, customer_id, country
)
SELECT
    COUNT(*) AS total_valid_orders,
    ROUND(SUM(order_value), 2) AS total_revenue,
    ROUND(AVG(order_value), 2) AS average_order_value,
    ROUND(MIN(order_value), 2) AS min_order_value,
    ROUND(MAX(order_value), 2) AS max_order_value,
    ROUND(AVG(line_items), 2) AS avg_items_per_order,
    ROUND(AVG(total_units), 2) AS avg_units_per_order
FROM order_totals;
