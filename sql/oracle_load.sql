-- =============================================================================
-- Oracle Database Data Loading & DIM_DATE Population Script
-- Project: Product Returns and Refund Analysis
-- Author: Abhinav Yadav
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 1. Populate DIM_DATE (2024-01-01 to 2026-02-28 covering all return/refund dates)
-- -----------------------------------------------------------------------------
INSERT INTO DIM_DATE (
    date_key,
    full_date,
    year_num,
    quarter_num,
    month_num,
    month_name,
    year_month,
    day_of_week,
    is_weekend,
    season_tag
)
SELECT
    TO_NUMBER(TO_CHAR(d, 'YYYYMMDD')) AS date_key,
    d AS full_date,
    EXTRACT(YEAR FROM d) AS year_num,
    TO_NUMBER(TO_CHAR(d, 'Q')) AS quarter_num,
    EXTRACT(MONTH FROM d) AS month_num,
    RTRIM(TO_CHAR(d, 'Month', 'NLS_DATE_LANGUAGE=ENGLISH')) AS month_name,
    TO_CHAR(d, 'YYYY-MM') AS year_month,
    RTRIM(TO_CHAR(d, 'Day', 'NLS_DATE_LANGUAGE=ENGLISH')) AS day_of_week,
    CASE WHEN TO_CHAR(d, 'DY', 'NLS_DATE_LANGUAGE=ENGLISH') IN ('SAT', 'SUN') THEN 1 ELSE 0 END AS is_weekend,
    CASE
        WHEN (EXTRACT(MONTH FROM d) = 10 AND EXTRACT(DAY FROM d) >= 15)
          OR (EXTRACT(MONTH FROM d) = 11 AND EXTRACT(DAY FROM d) <= 20) THEN 'Festive Sale'
        WHEN (EXTRACT(MONTH FROM d) = 6  AND EXTRACT(DAY FROM d) >= 15)
          OR (EXTRACT(MONTH FROM d) = 7  AND EXTRACT(DAY FROM d) <= 15) THEN 'End-of-Season Sale'
        ELSE 'Regular'
    END AS season_tag
FROM (
    SELECT DATE '2024-01-01' + LEVEL - 1 AS d
    FROM DUAL
    CONNECT BY LEVEL <= (DATE '2026-02-28' - DATE '2024-01-01' + 1)
);

COMMIT;

-- -----------------------------------------------------------------------------
-- 2. Staging Table / SQL*Loader Loading Sequence for Clean CSVs (data/clean/)
-- -----------------------------------------------------------------------------
-- Load Dimensions first, then Facts, in this exact parent-before-child order:
--   Step A: DIM_CUSTOMER       <- data/clean/customers.csv
--   Step B: DIM_PRODUCT        <- data/clean/products.csv
--   Step C: DIM_WAREHOUSE      <- data/clean/warehouses.csv
--   Step D: DIM_RETURN_REASON  <- data/clean/return_reasons.csv
--   Step E: DIM_ORDER          <- data/clean/orders.csv
--   Step F: FACT_ORDER_RETURNS <- data/clean/order_items_returns.csv
--   Step G: FACT_REFUND_TRANSACTIONS <- data/clean/refund_transactions.csv
--
-- Example Oracle SQL*Loader command (run from repository root):
--   sqlldr userid=velochart/password@//localhost:1521/XEPDB1 control=load_fact_order_returns.ctl direct=true
--
-- Example SQL*Loader control block for FACT_ORDER_RETURNS (deriving date_key columns):
/*
OPTIONS (SKIP=1)
LOAD DATA
INFILE 'data/clean/order_items_returns.csv'
INTO TABLE FACT_ORDER_RETURNS
APPEND
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    order_item_id,
    order_id,
    customer_id,
    product_id,
    warehouse_id,
    return_reason_id,
    order_date               DATE "YYYY-MM-DD",
    delivery_date            DATE "YYYY-MM-DD",
    return_request_date      DATE "YYYY-MM-DD",
    quantity,
    gross_sales_amount,
    discount_amount,
    net_sales_amount,
    cogs_amount,
    delivery_delay_days,
    is_returned,
    return_status,
    days_to_return,
    item_condition_qc,
    order_date_key           "TO_NUMBER(TO_CHAR(:order_date, 'YYYYMMDD'))",
    delivery_date_key        "CASE WHEN :delivery_date IS NOT NULL THEN TO_NUMBER(TO_CHAR(:delivery_date, 'YYYYMMDD')) END",
    return_request_date_key  "CASE WHEN :return_request_date IS NOT NULL THEN TO_NUMBER(TO_CHAR(:return_request_date, 'YYYYMMDD')) END"
)
*/

-- -----------------------------------------------------------------------------
-- 3. Post-Load Referential Integrity & Row-Count Verification
-- -----------------------------------------------------------------------------
SELECT 'DIM_DATE' AS table_name, COUNT(*) AS row_count FROM DIM_DATE
UNION ALL
SELECT 'DIM_CUSTOMER', COUNT(*) FROM DIM_CUSTOMER
UNION ALL
SELECT 'DIM_PRODUCT', COUNT(*) FROM DIM_PRODUCT
UNION ALL
SELECT 'DIM_WAREHOUSE', COUNT(*) FROM DIM_WAREHOUSE
UNION ALL
SELECT 'DIM_RETURN_REASON', COUNT(*) FROM DIM_RETURN_REASON
UNION ALL
SELECT 'DIM_ORDER', COUNT(*) FROM DIM_ORDER
UNION ALL
SELECT 'FACT_ORDER_RETURNS', COUNT(*) FROM FACT_ORDER_RETURNS
UNION ALL
SELECT 'FACT_REFUND_TRANSACTIONS', COUNT(*) FROM FACT_REFUND_TRANSACTIONS;
