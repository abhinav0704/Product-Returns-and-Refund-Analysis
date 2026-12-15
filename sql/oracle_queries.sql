-- =============================================================================
-- Oracle SQL Analytical Query Suite (12 Business Queries)
-- Project: Product Returns and Refund Analysis (VeloCart Retail Pvt. Ltd.)
-- Author: Abhinav Yadav
-- Demonstrates: SELECT, WHERE, ORDER BY, GROUP BY, HAVING, JOIN, LEFT JOIN,
--               CASE WHEN, SUM/AVG/MEDIAN/COUNT, Subqueries, CTEs, RANK,
--               ROW_NUMBER, and LAG().
-- =============================================================================

-- -----------------------------------------------------------------------------
-- Query 1: Volume & Return Rate by Product Category (Pattern 1)
-- Business Question: How do delivered item volume, return volume, and return
--                    rates compare across the 5 product categories?
-- Explanation: Filters to Delivered orders, joins DIM_PRODUCT, and computes
--              counts and return rate % with zero-division protection.
-- Expected Columns: category, delivered_items, returned_items, return_rate_pct,
--                   gross_sales_inr
-- -----------------------------------------------------------------------------
SELECT
    p.category,
    COUNT(f.order_item_id) AS delivered_items,
    SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END) AS returned_items,
    ROUND(
        SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(f.order_item_id), 0),
        2
    ) AS return_rate_pct,
    ROUND(SUM(f.net_sales_amount), 2) AS gross_sales_inr
FROM FACT_ORDER_RETURNS f
JOIN DIM_ORDER o ON f.order_id = o.order_id
JOIN DIM_PRODUCT p ON f.product_id = p.product_id
WHERE o.order_status = 'Delivered'
GROUP BY p.category
ORDER BY return_rate_pct DESC;


-- -----------------------------------------------------------------------------
-- Query 2: Average & Median Refund Payout and Turnaround by Customer Segment (Pattern 2)
-- Business Question: What are the average and median approved refund amounts
--                    and turnaround SLA days across customer segments?
-- Explanation: Uses Oracle MEDIAN() and AVG() on Completed refunds only so
--              Pending/Rejected records do not distort averages.
-- Expected Columns: customer_segment, completed_refunds, avg_refund_inr,
--                   median_refund_inr, avg_tat_days, median_tat_days
-- -----------------------------------------------------------------------------
SELECT
    c.customer_segment,
    COUNT(r.refund_id) AS completed_refunds,
    ROUND(AVG(r.approved_refund_amount), 2) AS avg_refund_inr,
    ROUND(MEDIAN(r.approved_refund_amount), 2) AS median_refund_inr,
    ROUND(AVG(r.refund_turnaround_days), 2) AS avg_tat_days,
    ROUND(MEDIAN(r.refund_turnaround_days), 2) AS median_tat_days
FROM FACT_REFUND_TRANSACTIONS r
JOIN DIM_CUSTOMER c ON r.customer_id = c.customer_id
WHERE r.refund_status = 'Completed'
GROUP BY c.customer_segment
ORDER BY avg_refund_inr DESC;


-- -----------------------------------------------------------------------------
-- Query 3: Return Rate by Payment Method & COD vs Prepaid Comparison (Pattern 3)
-- Business Question: How much higher is the return rate on Cash on Delivery
--                    orders compared to prepaid payment methods?
-- Explanation: Uses CASE WHEN to compute return rate % and refund leakage across
--              payment methods for Delivered line items.
-- Expected Columns: payment_method, delivered_items, returned_items,
--                   return_rate_pct, net_financial_loss_inr
-- -----------------------------------------------------------------------------
SELECT
    o.payment_method,
    COUNT(f.order_item_id) AS delivered_items,
    SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END) AS returned_items,
    ROUND(
        SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(f.order_item_id), 0),
        2
    ) AS return_rate_pct,
    ROUND(SUM(NVL(r.net_financial_loss, 0)), 2) AS net_financial_loss_inr
FROM FACT_ORDER_RETURNS f
JOIN DIM_ORDER o ON f.order_id = o.order_id
LEFT JOIN FACT_REFUND_TRANSACTIONS r ON f.order_item_id = r.order_item_id
WHERE o.order_status = 'Delivered'
GROUP BY o.payment_method
HAVING COUNT(f.order_item_id) >= 50
ORDER BY return_rate_pct DESC;


-- -----------------------------------------------------------------------------
-- Query 4: Monthly Trend of Orders, Returns, Return Rate & MoM Growth (Patterns 4 & 10)
-- Business Question: How do monthly return rates and completed refund payouts
--                    change month-over-month across 2024–2025?
-- Explanation: CTE aggregates monthly metrics via DIM_DATE, then LAG() computes
--              prior-month return rate and percentage change in refund payouts.
-- Expected Columns: year_month, delivered_items, returned_items, return_rate_pct,
--                   prev_month_return_rate_pct, mom_rate_diff_pp,
--                   completed_refund_inr, mom_refund_growth_pct
-- -----------------------------------------------------------------------------
WITH monthly_metrics AS (
    SELECT
        d.year_month,
        COUNT(f.order_item_id) AS delivered_items,
        SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END) AS returned_items,
        ROUND(
            SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END) * 100.0
            / NULLIF(COUNT(f.order_item_id), 0),
            2
        ) AS return_rate_pct,
        ROUND(SUM(CASE WHEN r.refund_status = 'Completed' THEN r.approved_refund_amount ELSE 0 END), 2) AS completed_refund_inr
    FROM FACT_ORDER_RETURNS f
    JOIN DIM_ORDER o ON f.order_id = o.order_id
    JOIN DIM_DATE d ON f.order_date_key = d.date_key
    LEFT JOIN FACT_REFUND_TRANSACTIONS r ON f.order_item_id = r.order_item_id
    WHERE o.order_status = 'Delivered'
    GROUP BY d.year_month
)
SELECT
    year_month,
    delivered_items,
    returned_items,
    return_rate_pct,
    LAG(return_rate_pct) OVER (ORDER BY year_month) AS prev_month_return_rate_pct,
    ROUND(return_rate_pct - LAG(return_rate_pct) OVER (ORDER BY year_month), 2) AS mom_rate_diff_pp,
    completed_refund_inr,
    ROUND(
        (completed_refund_inr - LAG(completed_refund_inr) OVER (ORDER BY year_month)) * 100.0
        / NULLIF(LAG(completed_refund_inr) OVER (ORDER BY year_month), 0),
        2
    ) AS mom_refund_growth_pct
FROM monthly_metrics
ORDER BY year_month;


-- -----------------------------------------------------------------------------
-- Query 5: Top 5 and Bottom 5 Sub-Categories by Return Rate & Per-Category Rank (Pattern 5)
-- Business Question: Which sub-categories rank highest and lowest in return rate
--                    overall and within each parent category?
-- Explanation: Uses RANK() overall and ROW_NUMBER() partitioned by category.
-- Expected Columns: category, sub_category, delivered_items, returned_items,
--                   return_rate_pct, overall_risk_rank, rank_within_category
-- -----------------------------------------------------------------------------
WITH subcat_stats AS (
    SELECT
        p.category,
        p.sub_category,
        COUNT(f.order_item_id) AS delivered_items,
        SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END) AS returned_items,
        ROUND(
            SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END) * 100.0
            / NULLIF(COUNT(f.order_item_id), 0),
            2
        ) AS return_rate_pct
    FROM FACT_ORDER_RETURNS f
    JOIN DIM_ORDER o ON f.order_id = o.order_id
    JOIN DIM_PRODUCT p ON f.product_id = p.product_id
    WHERE o.order_status = 'Delivered'
    GROUP BY p.category, p.sub_category
),
ranked AS (
    SELECT
        category,
        sub_category,
        delivered_items,
        returned_items,
        return_rate_pct,
        RANK() OVER (ORDER BY return_rate_pct DESC) AS overall_risk_rank,
        RANK() OVER (ORDER BY return_rate_pct ASC) AS overall_best_rank,
        ROW_NUMBER() OVER (PARTITION BY category ORDER BY return_rate_pct DESC) AS rank_within_category
    FROM subcat_stats
)
SELECT
    category,
    sub_category,
    delivered_items,
    returned_items,
    return_rate_pct,
    overall_risk_rank,
    rank_within_category
FROM ranked
WHERE overall_risk_rank <= 5 OR overall_best_rank <= 5
ORDER BY return_rate_pct DESC;


-- -----------------------------------------------------------------------------
-- Query 6: Regional & Sales Channel Distribution of Returns (Pattern 6)
-- Business Question: How are order volume, return rate, and net return loss
--                    distributed across geographic regions and sales channels?
-- Explanation: Cross-tabulates DIM_CUSTOMER.region and DIM_ORDER.sales_channel.
-- Expected Columns: region, sales_channel, delivered_items, returned_items,
--                   return_rate_pct, net_financial_loss_inr
-- -----------------------------------------------------------------------------
SELECT
    c.region,
    o.sales_channel,
    COUNT(f.order_item_id) AS delivered_items,
    SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END) AS returned_items,
    ROUND(
        SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(f.order_item_id), 0),
        2
    ) AS return_rate_pct,
    ROUND(SUM(NVL(r.net_financial_loss, 0)), 2) AS net_financial_loss_inr
FROM FACT_ORDER_RETURNS f
JOIN DIM_ORDER o ON f.order_id = o.order_id
JOIN DIM_CUSTOMER c ON f.customer_id = c.customer_id
LEFT JOIN FACT_REFUND_TRANSACTIONS r ON f.order_item_id = r.order_item_id
WHERE o.order_status = 'Delivered'
  AND c.region <> 'Unknown'
GROUP BY c.region, o.sales_channel
ORDER BY c.region, return_rate_pct DESC;


-- -----------------------------------------------------------------------------
-- Query 7: Refund Status & Exception Funnel Analysis (Pattern 7)
-- Business Question: What is the breakdown of refund transactions across
--                    Completed, Pending, and Rejected states by refund method?
-- Explanation: Tracks exception counts, requested vs approved payout amounts,
--              and unrecovered reverse shipping cost on Rejected claims.
-- Expected Columns: refund_status, refund_method, tx_count, share_pct,
--                   total_requested_inr, total_approved_inr, total_rev_shipping_inr
-- -----------------------------------------------------------------------------
SELECT
    r.refund_status,
    r.refund_method,
    COUNT(r.refund_id) AS tx_count,
    ROUND(COUNT(r.refund_id) * 100.0 / NULLIF(SUM(COUNT(r.refund_id)) OVER (), 0), 2) AS share_pct,
    ROUND(SUM(r.requested_refund_amount), 2) AS total_requested_inr,
    ROUND(SUM(NVL(r.approved_refund_amount, 0)), 2) AS total_approved_inr,
    ROUND(SUM(r.reverse_shipping_cost), 2) AS total_rev_shipping_inr
FROM FACT_REFUND_TRANSACTIONS r
GROUP BY r.refund_status, r.refund_method
ORDER BY r.refund_status, tx_count DESC;


-- -----------------------------------------------------------------------------
-- Query 8: Delivery Delay Impact & Courier Partner Risk Analysis (Pattern 8)
-- Business Question: How do return rates and refund turnaround SLAs degrade
--                    when deliveries miss promised dates by courier partner?
-- Explanation: Buckets delivery_delay_days with CASE WHEN and evaluates each
--              courier partner's return rate and average refund turnaround.
-- Expected Columns: courier_partner, delivery_sla_bucket, delivered_items,
--                   return_rate_pct, avg_refund_tat_days
-- -----------------------------------------------------------------------------
SELECT
    w.courier_partner,
    CASE
        WHEN f.delivery_delay_days <= 0 THEN 'On-Time / Early'
        WHEN f.delivery_delay_days BETWEEN 1 AND 2 THEN '1-2 Days Late'
        ELSE '3+ Days Late'
    END AS delivery_sla_bucket,
    COUNT(f.order_item_id) AS delivered_items,
    ROUND(
        SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(f.order_item_id), 0),
        2
    ) AS return_rate_pct,
    ROUND(AVG(CASE WHEN r.refund_status = 'Completed' THEN r.refund_turnaround_days END), 2) AS avg_refund_tat_days
FROM FACT_ORDER_RETURNS f
JOIN DIM_ORDER o ON f.order_id = o.order_id
JOIN DIM_WAREHOUSE w ON f.warehouse_id = w.warehouse_id
LEFT JOIN FACT_REFUND_TRANSACTIONS r ON f.order_item_id = r.order_item_id
WHERE o.order_status = 'Delivered'
GROUP BY
    w.courier_partner,
    CASE
        WHEN f.delivery_delay_days <= 0 THEN 'On-Time / Early'
        WHEN f.delivery_delay_days BETWEEN 1 AND 2 THEN '1-2 Days Late'
        ELSE '3+ Days Late'
    END
ORDER BY w.courier_partner, return_rate_pct DESC;


-- -----------------------------------------------------------------------------
-- Query 9: Repeat-Returner Concentration (Top 20% Share Using CTE) (Pattern 9)
-- Business Question: What percentage of total product returns is generated by
--                    the top 20% of returning customers?
-- Explanation: Aggregates returns per returning customer, uses NTILE(5) to
--              isolate the top 20% quintile, and summarizes their return share.
-- Expected Columns: quintile_group, returning_customers, returns_in_group,
--                   share_of_total_returns_pct, net_loss_in_group_inr
-- -----------------------------------------------------------------------------
WITH customer_returns AS (
    SELECT
        f.customer_id,
        COUNT(f.order_item_id) AS return_count,
        SUM(NVL(r.net_financial_loss, 0)) AS customer_net_loss
    FROM FACT_ORDER_RETURNS f
    LEFT JOIN FACT_REFUND_TRANSACTIONS r ON f.order_item_id = r.order_item_id
    WHERE f.is_returned = 1
    GROUP BY f.customer_id
),
ranked_returners AS (
    SELECT
        customer_id,
        return_count,
        customer_net_loss,
        NTILE(5) OVER (ORDER BY return_count DESC, customer_net_loss DESC) AS return_quintile
    FROM customer_returns
)
SELECT
    CASE WHEN return_quintile = 1 THEN 'Top 20% Returning Customers' ELSE 'Remaining 80% Returning Customers' END AS quintile_group,
    COUNT(customer_id) AS returning_customers,
    SUM(return_count) AS returns_in_group,
    ROUND(SUM(return_count) * 100.0 / NULLIF(SUM(SUM(return_count)) OVER (), 0), 2) AS share_of_total_returns_pct,
    ROUND(SUM(customer_net_loss), 2) AS net_loss_in_group_inr
FROM ranked_returners
GROUP BY CASE WHEN return_quintile = 1 THEN 'Top 20% Returning Customers' ELSE 'Remaining 80% Returning Customers' END
ORDER BY returns_in_group DESC;


-- -----------------------------------------------------------------------------
-- Query 10: Above-Average Return-Rate Warehouses Using Subquery (Pattern 11)
-- Business Question: Which fulfillment warehouses have a return rate higher than
--                    the overall company-wide average return rate?
-- Explanation: Compares each warehouse's return rate in HAVING against a scalar
--              subquery calculating the global delivered return rate.
-- Expected Columns: warehouse_id, warehouse_name, region, courier_partner,
--                   delivered_items, return_rate_pct
-- -----------------------------------------------------------------------------
SELECT
    w.warehouse_id,
    w.warehouse_name,
    w.region,
    w.courier_partner,
    COUNT(f.order_item_id) AS delivered_items,
    ROUND(
        SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(f.order_item_id), 0),
        2
    ) AS return_rate_pct
FROM FACT_ORDER_RETURNS f
JOIN DIM_ORDER o ON f.order_id = o.order_id
JOIN DIM_WAREHOUSE w ON f.warehouse_id = w.warehouse_id
WHERE o.order_status = 'Delivered'
GROUP BY w.warehouse_id, w.warehouse_name, w.region, w.courier_partner
HAVING (
    SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END) * 100.0
    / NULLIF(COUNT(f.order_item_id), 0)
) > (
    SELECT
        SUM(CASE WHEN f2.is_returned = 1 THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(f2.order_item_id), 0)
    FROM FACT_ORDER_RETURNS f2
    JOIN DIM_ORDER o2 ON f2.order_id = o2.order_id
    WHERE o2.order_status = 'Delivered'
)
ORDER BY return_rate_pct DESC;


-- -----------------------------------------------------------------------------
-- Query 11: Pareto (80/20) Return Reason & Preventable Loss Analysis (Patterns 1 & 9)
-- Business Question: Which return reasons and fault owners contribute the
--                    largest cumulative share of net financial loss?
-- Explanation: Uses cumulative SUM() OVER() to compute Pareto cumulative %
--              across return reason categories and fault ownership.
-- Expected Columns: reason_category, fault_owner, is_preventable, return_count,
--                   net_financial_loss_inr, cumulative_loss_pct
-- -----------------------------------------------------------------------------
WITH reason_loss AS (
    SELECT
        rr.reason_category,
        rr.fault_owner,
        rr.is_preventable,
        COUNT(r.refund_id) AS return_count,
        ROUND(SUM(NVL(r.net_financial_loss, 0)), 2) AS net_financial_loss_inr
    FROM FACT_REFUND_TRANSACTIONS r
    JOIN DIM_RETURN_REASON rr ON r.return_reason_id = rr.return_reason_id
    GROUP BY rr.reason_category, rr.fault_owner, rr.is_preventable
)
SELECT
    reason_category,
    fault_owner,
    is_preventable,
    return_count,
    net_financial_loss_inr,
    ROUND(
        SUM(net_financial_loss_inr) OVER (ORDER BY net_financial_loss_inr DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
        * 100.0 / NULLIF(SUM(net_financial_loss_inr) OVER (), 0),
        2
    ) AS cumulative_loss_pct
FROM reason_loss
ORDER BY net_financial_loss_inr DESC;


-- -----------------------------------------------------------------------------
-- Query 12: Customer Tenure Cohort Lifecycle Return Analysis (Pattern 12)
-- Business Question: How do return rates and refund rejection rates evolve
--                    across customer tenure cohorts and QC inspection outcomes?
-- Explanation: Groups customers into tenure lifecycle cohorts and examines
--              return propensity and QC grade distribution.
-- Expected Columns: tenure_cohort, delivered_items, return_rate_pct,
--                   resellable_pct, rejection_rate_pct
-- -----------------------------------------------------------------------------
SELECT
    CASE
        WHEN c.account_tenure_months < 6 THEN '0-5 Months (New)'
        WHEN c.account_tenure_months BETWEEN 6 AND 18 THEN '6-18 Months (Growing)'
        WHEN c.account_tenure_months BETWEEN 19 AND 36 THEN '19-36 Months (Established)'
        ELSE '37+ Months (Veteran)'
    END AS tenure_cohort,
    COUNT(f.order_item_id) AS delivered_items,
    ROUND(
        SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(f.order_item_id), 0),
        2
    ) AS return_rate_pct,
    ROUND(
        SUM(CASE WHEN f.is_returned = 1 AND f.item_condition_qc = 'Resellable' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END), 0),
        2
    ) AS resellable_pct,
    ROUND(
        SUM(CASE WHEN r.refund_status = 'Rejected' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(r.refund_id), 0),
        2
    ) AS rejection_rate_pct
FROM FACT_ORDER_RETURNS f
JOIN DIM_ORDER o ON f.order_id = o.order_id
JOIN DIM_CUSTOMER c ON f.customer_id = c.customer_id
LEFT JOIN FACT_REFUND_TRANSACTIONS r ON f.order_item_id = r.order_item_id
WHERE o.order_status = 'Delivered'
GROUP BY
    CASE
        WHEN c.account_tenure_months < 6 THEN '0-5 Months (New)'
        WHEN c.account_tenure_months BETWEEN 6 AND 18 THEN '6-18 Months (Growing)'
        WHEN c.account_tenure_months BETWEEN 19 AND 36 THEN '19-36 Months (Established)'
        ELSE '37+ Months (Veteran)'
    END
ORDER BY return_rate_pct DESC;
