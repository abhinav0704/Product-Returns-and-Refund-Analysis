-- =============================================================================
-- Oracle Analytical Views for BI & Reporting
-- Project: Product Returns and Refund Analysis
-- Author: Abhinav Yadav
-- =============================================================================

-- 1. Monthly Return & Refund Executive Summary View
CREATE OR REPLACE VIEW VW_MONTHLY_RETURN_SUMMARY AS
SELECT
    d.year_month,
    d.year_num,
    d.quarter_num,
    COUNT(f.order_item_id) AS delivered_items,
    SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END) AS returned_items,
    ROUND(
        SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(f.order_item_id), 0),
        2
    ) AS return_rate_pct,
    ROUND(SUM(f.net_sales_amount), 2) AS gross_sales_inr,
    ROUND(SUM(CASE WHEN r.refund_status = 'Completed' THEN r.approved_refund_amount ELSE 0 END), 2) AS completed_refund_inr,
    ROUND(
        SUM(CASE WHEN r.refund_status = 'Completed' THEN r.approved_refund_amount ELSE 0 END) * 100.0
        / NULLIF(SUM(f.net_sales_amount), 0),
        2
    ) AS refund_rate_of_revenue_pct,
    ROUND(SUM(NVL(r.net_financial_loss, 0)), 2) AS net_financial_loss_inr
FROM FACT_ORDER_RETURNS f
JOIN DIM_ORDER o ON f.order_id = o.order_id
JOIN DIM_DATE d ON f.order_date_key = d.date_key
LEFT JOIN FACT_REFUND_TRANSACTIONS r ON f.order_item_id = r.order_item_id
WHERE o.order_status = 'Delivered'
GROUP BY d.year_month, d.year_num, d.quarter_num;

-- 2. Category & Sub-Category Return Performance View
CREATE OR REPLACE VIEW VW_CATEGORY_RETURN_PERFORMANCE AS
SELECT
    p.category,
    p.sub_category,
    COUNT(f.order_item_id) AS delivered_items,
    SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END) AS returned_items,
    ROUND(
        SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(f.order_item_id), 0),
        2
    ) AS return_rate_pct,
    ROUND(AVG(p.avg_rating), 2) AS avg_catalog_rating,
    ROUND(SUM(f.net_sales_amount), 2) AS gross_sales_inr,
    ROUND(SUM(NVL(r.net_financial_loss, 0)), 2) AS net_financial_loss_inr
FROM FACT_ORDER_RETURNS f
JOIN DIM_ORDER o ON f.order_id = o.order_id
JOIN DIM_PRODUCT p ON f.product_id = p.product_id
LEFT JOIN FACT_REFUND_TRANSACTIONS r ON f.order_item_id = r.order_item_id
WHERE o.order_status = 'Delivered'
GROUP BY p.category, p.sub_category;

-- 3. Warehouse & Courier SLA View
CREATE OR REPLACE VIEW VW_WAREHOUSE_COURIER_SLA AS
SELECT
    w.warehouse_id,
    w.warehouse_name,
    w.region,
    w.courier_partner,
    COUNT(f.order_item_id) AS delivered_items,
    ROUND(AVG(f.delivery_delay_days), 2) AS avg_delivery_delay_days,
    SUM(CASE WHEN f.is_returned = 1 THEN 1 ELSE 0 END) AS returned_items,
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
GROUP BY w.warehouse_id, w.warehouse_name, w.region, w.courier_partner;

-- 4. Return Reason & Preventable Loss View
CREATE OR REPLACE VIEW VW_RETURN_REASON_LOSS AS
SELECT
    rr.return_reason_id,
    rr.reason_code,
    rr.reason_category,
    rr.fault_owner,
    rr.is_preventable,
    COUNT(r.refund_id) AS return_count,
    ROUND(SUM(CASE WHEN r.refund_status = 'Completed' THEN r.approved_refund_amount ELSE 0 END), 2) AS approved_refund_inr,
    ROUND(SUM(r.reverse_shipping_cost), 2) AS reverse_shipping_inr,
    ROUND(SUM(NVL(r.net_financial_loss, 0)), 2) AS net_financial_loss_inr
FROM FACT_REFUND_TRANSACTIONS r
JOIN DIM_RETURN_REASON rr ON r.return_reason_id = rr.return_reason_id
GROUP BY rr.return_reason_id, rr.reason_code, rr.reason_category, rr.fault_owner, rr.is_preventable;
