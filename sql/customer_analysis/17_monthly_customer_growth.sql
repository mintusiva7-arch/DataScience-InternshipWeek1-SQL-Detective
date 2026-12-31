-- Title: Monthly Customer Acquisition & Growth
-- Description: Tracks new vs returning identified customers per month and MoM active customer growth.

WITH customer_first_month AS (
    SELECT
        customer_id,
        MIN(invoice_month) AS cohort_month
    FROM valid_sales
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id
),
monthly_customers AS (
    SELECT
        vs.invoice_month,
        COUNT(DISTINCT vs.customer_id) AS active_customers,
        COUNT(DISTINCT CASE WHEN vs.invoice_month = cfm.cohort_month THEN vs.customer_id END) AS new_customers,
        COUNT(DISTINCT CASE WHEN vs.invoice_month > cfm.cohort_month THEN vs.customer_id END) AS returning_customers
    FROM valid_sales vs
    JOIN customer_first_month cfm
        ON vs.customer_id = cfm.customer_id
    GROUP BY vs.invoice_month
)
SELECT
    invoice_month,
    active_customers,
    new_customers,
    returning_customers,
    ROUND(
        100.0 * (active_customers - LAG(active_customers) OVER (ORDER BY invoice_month))
        / NULLIF(LAG(active_customers) OVER (ORDER BY invoice_month), 0),
        2
    ) AS mom_active_growth_pct
FROM monthly_customers
ORDER BY invoice_month;
