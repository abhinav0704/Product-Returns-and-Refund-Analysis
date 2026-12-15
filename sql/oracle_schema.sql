-- =============================================================================
-- Oracle Database 19c/21c Star Schema DDL
-- Project: Product Returns and Refund Analysis (VeloCart Retail Pvt. Ltd.)
-- Author: Abhinav Yadav
-- =============================================================================

-- Drop existing tables in reverse dependency order (uncomment if re-creating)
/*
DROP TABLE FACT_REFUND_TRANSACTIONS CASCADE CONSTRAINTS;
DROP TABLE FACT_ORDER_RETURNS CASCADE CONSTRAINTS;
DROP TABLE DIM_ORDER CASCADE CONSTRAINTS;
DROP TABLE DIM_RETURN_REASON CASCADE CONSTRAINTS;
DROP TABLE DIM_WAREHOUSE CASCADE CONSTRAINTS;
DROP TABLE DIM_PRODUCT CASCADE CONSTRAINTS;
DROP TABLE DIM_CUSTOMER CASCADE CONSTRAINTS;
DROP TABLE DIM_DATE CASCADE CONSTRAINTS;
*/

-- -----------------------------------------------------------------------------
-- 1. DIM_DATE (Role-playing calendar dimension: 2024-01-01 to 2026-01-31)
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_DATE (
    date_key      NUMBER(8)     NOT NULL,
    full_date     DATE          NOT NULL,
    year_num      NUMBER(4)     NOT NULL,
    quarter_num   NUMBER(1)     NOT NULL,
    month_num     NUMBER(2)     NOT NULL,
    month_name    VARCHAR2(15)  NOT NULL,
    year_month    VARCHAR2(7)   NOT NULL,
    day_of_week   VARCHAR2(12)  NOT NULL,
    is_weekend    NUMBER(1)     NOT NULL,
    season_tag    VARCHAR2(25)  NOT NULL,
    CONSTRAINT pk_dim_date PRIMARY KEY (date_key),
    CONSTRAINT uq_dim_date_full UNIQUE (full_date),
    CONSTRAINT ck_dim_date_qtr CHECK (quarter_num BETWEEN 1 AND 4),
    CONSTRAINT ck_dim_date_mon CHECK (month_num BETWEEN 1 AND 12),
    CONSTRAINT ck_dim_date_wknd CHECK (is_weekend IN (0, 1))
);

-- -----------------------------------------------------------------------------
-- 2. DIM_CUSTOMER
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_CUSTOMER (
    customer_id           VARCHAR2(16)  NOT NULL,
    customer_segment      VARCHAR2(30)  NOT NULL,
    region                VARCHAR2(20)  NOT NULL,
    city_tier             VARCHAR2(10)  NOT NULL,
    age_group             VARCHAR2(15)  NOT NULL,
    gender                VARCHAR2(20)  NOT NULL,
    signup_date           DATE          NOT NULL,
    account_tenure_months NUMBER(5)     NOT NULL,
    CONSTRAINT pk_dim_customer PRIMARY KEY (customer_id),
    CONSTRAINT ck_cust_segment CHECK (customer_segment IN ('Regular', 'Prime/VIP', 'New', 'Frequent Returner')),
    CONSTRAINT ck_cust_region  CHECK (region IN ('North', 'South', 'East', 'West', 'Central', 'Unknown')),
    CONSTRAINT ck_cust_tier    CHECK (city_tier IN ('Tier 1', 'Tier 2', 'Tier 3', 'Unknown')),
    CONSTRAINT ck_cust_tenure  CHECK (account_tenure_months >= 0)
);

-- -----------------------------------------------------------------------------
-- 3. DIM_PRODUCT
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_PRODUCT (
    product_id          VARCHAR2(16)   NOT NULL,
    sku_code            VARCHAR2(20)   NOT NULL,
    product_name        VARCHAR2(100)  NOT NULL,
    category            VARCHAR2(40)   NOT NULL,
    sub_category        VARCHAR2(40)   NOT NULL,
    brand               VARCHAR2(40)   NOT NULL,
    unit_price          NUMBER(10,2)   NOT NULL,
    unit_cost           NUMBER(10,2)   NOT NULL,
    avg_rating          NUMBER(3,2)    NOT NULL,
    is_fragile          NUMBER(1)      NOT NULL,
    return_window_days  NUMBER(3)      NOT NULL,
    CONSTRAINT pk_dim_product PRIMARY KEY (product_id),
    CONSTRAINT uq_prod_sku UNIQUE (sku_code),
    CONSTRAINT ck_prod_price CHECK (unit_price > 0),
    CONSTRAINT ck_prod_cost CHECK (unit_cost > 0),
    CONSTRAINT ck_prod_rating CHECK (avg_rating BETWEEN 1.00 AND 5.00),
    CONSTRAINT ck_prod_fragile CHECK (is_fragile IN (0, 1)),
    CONSTRAINT ck_prod_window CHECK (return_window_days > 0)
);

-- -----------------------------------------------------------------------------
-- 4. DIM_WAREHOUSE
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_WAREHOUSE (
    warehouse_id        VARCHAR2(12)  NOT NULL,
    warehouse_name      VARCHAR2(60)  NOT NULL,
    region              VARCHAR2(20)  NOT NULL,
    courier_partner     VARCHAR2(40)  NOT NULL,
    dispatch_sla_hours  NUMBER(4)     NOT NULL,
    qc_capacity_daily   NUMBER(6)     NOT NULL,
    CONSTRAINT pk_dim_warehouse PRIMARY KEY (warehouse_id),
    CONSTRAINT ck_wh_region CHECK (region IN ('North', 'South', 'East', 'West', 'Central')),
    CONSTRAINT ck_wh_sla CHECK (dispatch_sla_hours > 0),
    CONSTRAINT ck_wh_qc CHECK (qc_capacity_daily > 0)
);

-- -----------------------------------------------------------------------------
-- 5. DIM_RETURN_REASON
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_RETURN_REASON (
    return_reason_id    VARCHAR2(12)   NOT NULL,
    reason_code         VARCHAR2(25)   NOT NULL,
    reason_category     VARCHAR2(40)   NOT NULL,
    reason_description  VARCHAR2(150)  NOT NULL,
    is_preventable      NUMBER(1)      NOT NULL,
    fault_owner         VARCHAR2(30)   NOT NULL,
    CONSTRAINT pk_dim_return_reason PRIMARY KEY (return_reason_id),
    CONSTRAINT uq_reason_code UNIQUE (reason_code),
    CONSTRAINT ck_reason_prev CHECK (is_preventable IN (0, 1)),
    CONSTRAINT ck_reason_owner CHECK (fault_owner IN ('Vendor/Catalog', 'Logistics/Courier', 'Warehouse QC', 'Customer'))
);

-- -----------------------------------------------------------------------------
-- 6. DIM_ORDER (Order Header Dimension)
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_ORDER (
    order_id                VARCHAR2(20)  NOT NULL,
    customer_id             VARCHAR2(16)  NOT NULL,
    warehouse_id            VARCHAR2(12)  NOT NULL,
    order_date              DATE          NOT NULL,
    promised_delivery_date  DATE          NOT NULL,
    actual_delivery_date    DATE          NULL,
    sales_channel           VARCHAR2(20)  NOT NULL,
    payment_method          VARCHAR2(25)  NOT NULL,
    discount_pct            NUMBER(5,2)   NOT NULL,
    order_status            VARCHAR2(20)  NOT NULL,
    CONSTRAINT pk_dim_order PRIMARY KEY (order_id),
    CONSTRAINT fk_ord_cust FOREIGN KEY (customer_id) REFERENCES DIM_CUSTOMER (customer_id),
    CONSTRAINT fk_ord_wh FOREIGN KEY (warehouse_id) REFERENCES DIM_WAREHOUSE (warehouse_id),
    CONSTRAINT ck_ord_chan CHECK (sales_channel IN ('Mobile App', 'Website', 'Marketplace', 'Unknown')),
    CONSTRAINT ck_ord_pay CHECK (payment_method IN ('UPI', 'Credit Card', 'Debit Card', 'Cash on Delivery', 'Wallet', 'Unknown')),
    CONSTRAINT ck_ord_disc CHECK (discount_pct BETWEEN 0 AND 60),
    CONSTRAINT ck_ord_stat CHECK (order_status IN ('Delivered', 'In Transit', 'Cancelled')),
    CONSTRAINT ck_ord_deliv_dt CHECK (actual_delivery_date IS NULL OR actual_delivery_date >= order_date)
);

-- -----------------------------------------------------------------------------
-- 7. FACT_ORDER_RETURNS (Main Fact Table — Grain: 1 Ordered Line Item)
-- -----------------------------------------------------------------------------
CREATE TABLE FACT_ORDER_RETURNS (
    order_item_id            VARCHAR2(22)  NOT NULL,
    order_id                 VARCHAR2(20)  NOT NULL,
    customer_id              VARCHAR2(16)  NOT NULL,
    product_id               VARCHAR2(16)  NOT NULL,
    warehouse_id             VARCHAR2(12)  NOT NULL,
    return_reason_id         VARCHAR2(12)  NULL,
    order_date_key           NUMBER(8)     NOT NULL,
    delivery_date_key        NUMBER(8)     NULL,
    return_request_date_key  NUMBER(8)     NULL,
    order_date               DATE          NOT NULL,
    delivery_date            DATE          NULL,
    return_request_date      DATE          NULL,
    quantity                 NUMBER(4)     NOT NULL,
    gross_sales_amount       NUMBER(12,2)  NOT NULL,
    discount_amount          NUMBER(12,2)  NOT NULL,
    net_sales_amount         NUMBER(12,2)  NOT NULL,
    cogs_amount              NUMBER(12,2)  NOT NULL,
    delivery_delay_days      NUMBER(5)     NULL,
    is_returned              NUMBER(1)     NULL,
    return_status            VARCHAR2(30)  NOT NULL,
    days_to_return           NUMBER(4)     NULL,
    item_condition_qc        VARCHAR2(30)  NULL,
    CONSTRAINT pk_fact_order_returns PRIMARY KEY (order_item_id),
    CONSTRAINT fk_for_order FOREIGN KEY (order_id) REFERENCES DIM_ORDER (order_id),
    CONSTRAINT fk_for_cust FOREIGN KEY (customer_id) REFERENCES DIM_CUSTOMER (customer_id),
    CONSTRAINT fk_for_prod FOREIGN KEY (product_id) REFERENCES DIM_PRODUCT (product_id),
    CONSTRAINT fk_for_wh FOREIGN KEY (warehouse_id) REFERENCES DIM_WAREHOUSE (warehouse_id),
    CONSTRAINT fk_for_reason FOREIGN KEY (return_reason_id) REFERENCES DIM_RETURN_REASON (return_reason_id),
    CONSTRAINT fk_for_ord_dt FOREIGN KEY (order_date_key) REFERENCES DIM_DATE (date_key),
    CONSTRAINT fk_for_del_dt FOREIGN KEY (delivery_date_key) REFERENCES DIM_DATE (date_key),
    CONSTRAINT fk_for_ret_dt FOREIGN KEY (return_request_date_key) REFERENCES DIM_DATE (date_key),
    CONSTRAINT ck_for_qty CHECK (quantity > 0),
    CONSTRAINT ck_for_gross CHECK (gross_sales_amount > 0),
    CONSTRAINT ck_for_disc CHECK (discount_amount >= 0),
    CONSTRAINT ck_for_net CHECK (net_sales_amount > 0),
    CONSTRAINT ck_for_ret_flag CHECK (is_returned IS NULL OR is_returned IN (0, 1)),
    CONSTRAINT ck_for_days_ret CHECK (days_to_return IS NULL OR days_to_return >= 0)
);

-- -----------------------------------------------------------------------------
-- 8. FACT_REFUND_TRANSACTIONS (Secondary Fact Table — Grain: 1 Refund Event)
-- -----------------------------------------------------------------------------
CREATE TABLE FACT_REFUND_TRANSACTIONS (
    refund_id                   VARCHAR2(22)  NOT NULL,
    order_item_id               VARCHAR2(22)  NOT NULL,
    customer_id                 VARCHAR2(16)  NOT NULL,
    product_id                  VARCHAR2(16)  NOT NULL,
    return_reason_id            VARCHAR2(12)  NOT NULL,
    refund_initiated_date_key   NUMBER(8)     NOT NULL,
    refund_completed_date_key   NUMBER(8)     NULL,
    refund_initiated_date       DATE          NOT NULL,
    refund_completed_date       DATE          NULL,
    refund_method               VARCHAR2(30)  NOT NULL,
    refund_status               VARCHAR2(20)  NOT NULL,
    requested_refund_amount     NUMBER(12,2)  NOT NULL,
    approved_refund_amount      NUMBER(12,2)  NULL,
    restocking_fee              NUMBER(10,2)  NOT NULL,
    reverse_shipping_cost       NUMBER(10,2)  NOT NULL,
    refund_turnaround_days      NUMBER(4)     NULL,
    net_financial_loss          NUMBER(12,2)  NULL,
    CONSTRAINT pk_fact_refund_tx PRIMARY KEY (refund_id),
    CONSTRAINT uq_frt_order_item UNIQUE (order_item_id),
    CONSTRAINT fk_frt_item FOREIGN KEY (order_item_id) REFERENCES FACT_ORDER_RETURNS (order_item_id),
    CONSTRAINT fk_frt_cust FOREIGN KEY (customer_id) REFERENCES DIM_CUSTOMER (customer_id),
    CONSTRAINT fk_frt_prod FOREIGN KEY (product_id) REFERENCES DIM_PRODUCT (product_id),
    CONSTRAINT fk_frt_reason FOREIGN KEY (return_reason_id) REFERENCES DIM_RETURN_REASON (return_reason_id),
    CONSTRAINT fk_frt_init_dt FOREIGN KEY (refund_initiated_date_key) REFERENCES DIM_DATE (date_key),
    CONSTRAINT fk_frt_comp_dt FOREIGN KEY (refund_completed_date_key) REFERENCES DIM_DATE (date_key),
    CONSTRAINT ck_frt_status CHECK (refund_status IN ('Completed', 'Pending', 'Rejected')),
    CONSTRAINT ck_frt_req_amt CHECK (requested_refund_amount > 0),
    CONSTRAINT ck_frt_app_amt CHECK (approved_refund_amount IS NULL OR (approved_refund_amount >= 0 AND approved_refund_amount <= requested_refund_amount + 0.01)),
    CONSTRAINT ck_frt_restock CHECK (restocking_fee >= 0),
    CONSTRAINT ck_frt_rev_ship CHECK (reverse_shipping_cost > 0),
    CONSTRAINT ck_frt_tat CHECK (refund_turnaround_days IS NULL OR refund_turnaround_days >= 0)
);

-- -----------------------------------------------------------------------------
-- Performance Indexes for Star-Schema Joins & Slicing
-- -----------------------------------------------------------------------------
CREATE INDEX idx_for_ord_dt_key   ON FACT_ORDER_RETURNS (order_date_key);
CREATE INDEX idx_for_prod_id      ON FACT_ORDER_RETURNS (product_id);
CREATE INDEX idx_for_cust_id      ON FACT_ORDER_RETURNS (customer_id);
CREATE INDEX idx_for_wh_id        ON FACT_ORDER_RETURNS (warehouse_id);
CREATE INDEX idx_for_reason_id    ON FACT_ORDER_RETURNS (return_reason_id);
CREATE INDEX idx_for_is_ret       ON FACT_ORDER_RETURNS (is_returned);

CREATE INDEX idx_frt_init_dt_key  ON FACT_REFUND_TRANSACTIONS (refund_initiated_date_key);
CREATE INDEX idx_frt_status       ON FACT_REFUND_TRANSACTIONS (refund_status);
CREATE INDEX idx_frt_reason_id    ON FACT_REFUND_TRANSACTIONS (return_reason_id);
CREATE INDEX idx_ord_pay_chan     ON DIM_ORDER (payment_method, sales_channel);
