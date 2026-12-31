-- Title: Total Transactions & Order Volume
-- Description: Summarizes total line items, distinct valid orders, cancelled invoices, and non-merchandise rows.

SELECT
    COUNT(*) AS total_line_items,
    COUNT(DISTINCT invoice) AS total_distinct_invoices,
    SUM(CASE WHEN is_valid_sale = 1 THEN 1 ELSE 0 END) AS valid_line_items,
    COUNT(DISTINCT CASE WHEN is_valid_sale = 1 THEN invoice END) AS valid_orders,
    COUNT(DISTINCT CASE WHEN is_cancelled = 1 THEN invoice END) AS cancelled_invoices,
    SUM(CASE WHEN is_service_item = 1 THEN 1 ELSE 0 END) AS service_or_fee_items
FROM transactions;
