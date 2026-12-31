-- Title: Total Products Sold Summary
-- Description: Reports total units sold, distinct active SKUs, and catalog coverage across valid sales.

SELECT
    COUNT(DISTINCT p.stock_code) AS total_catalog_skus,
    COUNT(DISTINCT vs.stock_code) AS active_sold_skus,
    COALESCE(SUM(vs.quantity), 0) AS total_units_sold,
    ROUND(COALESCE(AVG(vs.price), 0), 2) AS avg_selling_unit_price
FROM products p
LEFT JOIN valid_sales vs
    ON p.stock_code = vs.stock_code;
