# Data Dictionary: Product Returns and Refund Analysis

This data dictionary defines all **7 relational CSV tables** in `data/clean/` (and corresponding staging/star-schema columns in Oracle SQL).

- **Primary Keys (PK)** uniquely identify each row and must never be NULL or duplicated.
- **Foreign Keys (FK)** must match an existing primary key in the referenced parent table (`NULL` allowed only where explicitly documented, e.g., `return_reason_id` when `is_returned = 0`).
- **Legitimate Nulls:** Open/pending/non-returned records legitimately leave downstream lifecycle columns empty (`NULL`) and are never imputed with `0`.

---

## Table 1: `customers.csv` (`DIM_CUSTOMER`)

| Table Name | Column Name | Data Type | Description | Example Value | Validation Rule |
|---|---|---|---|---|---|
| `customers` | `customer_id` | `VARCHAR2(16)` | Unique synthetic customer identifier | `CUST-00001` | **PK**, NOT NULL, unique, pattern `^CUST-\d{5}$` |
| `customers` | `customer_segment` | `VARCHAR2(30)` | Behavioral loyalty/return tier | `Prime/VIP` | NOT NULL, IN (`Regular`, `Prime/VIP`, `New`, `Frequent Returner`) |
| `customers` | `region` | `VARCHAR2(20)` | Customer geographic region in India | `West` | NOT NULL, IN (`North`, `South`, `East`, `West`, `Central`) |
| `customers` | `city_tier` | `VARCHAR2(10)` | Urban market classification | `Tier 1` | NOT NULL, IN (`Tier 1`, `Tier 2`, `Tier 3`) |
| `customers` | `age_group` | `VARCHAR2(15)` | Synthetic customer age bracket (fairness-only) | `25-34` | NOT NULL, IN (`18-24`, `25-34`, `35-44`, `45-54`, `55+`) |
| `customers` | `gender` | `VARCHAR2(20)` | Synthetic gender label (aggregate fairness monitoring only) | `Female` | NOT NULL, IN (`Female`, `Male`, `Non-Binary`, `Prefer Not to Say`) |
| `customers` | `signup_date` | `DATE` | Account registration date | `2023-06-14` | NOT NULL, ISO `YYYY-MM-DD`, between `2021-01-01` and `2025-12-31` |
| `customers` | `account_tenure_months` | `NUMBER(5)` | Account age in months as of `2025-12-31` | `30` | NOT NULL, integer `>= 0` |

---

## Table 2: `products.csv` (`DIM_PRODUCT`)

| Table Name | Column Name | Data Type | Description | Example Value | Validation Rule |
|---|---|---|---|---|---|
| `products` | `product_id` | `VARCHAR2(16)` | Unique product identifier | `PROD-0001` | **PK**, NOT NULL, unique, pattern `^PROD-\d{4}$` |
| `products` | `sku_code` | `VARCHAR2(20)` | Stock keeping unit code | `SKU-APP-001` | NOT NULL, unique |
| `products` | `product_name` | `VARCHAR2(100)` | Synthetic catalog product title | `UrbanStride Cotton Slim Chinos` | NOT NULL, trimmed text |
| `products` | `category` | `VARCHAR2(40)` | Top-level product category | `Apparel & Footwear` | NOT NULL, IN (`Apparel & Footwear`, `Electronics`, `Home & Kitchen`, `Beauty & Personal Care`, `Sports & Fitness`) |
| `products` | `sub_category` | `VARCHAR2(40)` | Second-level category for drill-down | `Menswear` | NOT NULL, valid sub-category within `category` |
| `products` | `brand` | `VARCHAR2(40)` | Synthetic brand name | `UrbanStride` | NOT NULL, trimmed text |
| `products` | `unit_price` | `NUMBER(10,2)` | Catalog selling price per unit (INR) | `1899.00` | NOT NULL, `> 0` and `> unit_cost` |
| `products` | `unit_cost` | `NUMBER(10,2)` | Wholesale procurement cost per unit (INR) | `980.00` | NOT NULL, `> 0` and `< unit_price` |
| `products` | `avg_rating` | `NUMBER(3,2)` | Average customer product rating (1–5 scale) | `4.15` | NOT NULL, between `1.00` and `5.00` |
| `products` | `is_fragile` | `NUMBER(1)` | Fragile handling flag (`1` = Fragile, `0` = Standard) | `0` | NOT NULL, IN (`0`, `1`) |
| `products` | `return_window_days` | `NUMBER(3)` | Allowed return window in days post-delivery | `14` | NOT NULL, IN (`7`, `10`, `14`, `30`) |

---

## Table 3: `warehouses.csv` (`DIM_WAREHOUSE`)

| Table Name | Column Name | Data Type | Description | Example Value | Validation Rule |
|---|---|---|---|---|---|
| `warehouses` | `warehouse_id` | `VARCHAR2(12)` | Fulfillment hub identifier | `WH-01` | **PK**, NOT NULL, unique |
| `warehouses` | `warehouse_name` | `VARCHAR2(60)` | Fulfillment center name | `Mumbai Bhiwandi Hub` | NOT NULL |
| `warehouses` | `region` | `VARCHAR2(20)` | Primary operating region | `West` | NOT NULL, IN (`North`, `South`, `East`, `West`, `Central`) |
| `warehouses` | `courier_partner` | `VARCHAR2(40)` | Assigned primary logistics carrier | `BlueDart Express` | NOT NULL, IN (`BlueDart Express`, `Delhivery`, `Ecom Express`, `QuickHaul`, `MetroLink`) |
| `warehouses` | `dispatch_sla_hours` | `NUMBER(4)` | Target dispatch SLA in hours | `24` | NOT NULL, integer `> 0` |
| `warehouses` | `qc_capacity_daily` | `NUMBER(6)` | Daily reverse-logistics quality inspection capacity | `450` | NOT NULL, integer `> 0` |

---

## Table 4: `return_reasons.csv` (`DIM_RETURN_REASON`)

| Table Name | Column Name | Data Type | Description | Example Value | Validation Rule |
|---|---|---|---|---|---|
| `return_reasons` | `return_reason_id` | `VARCHAR2(12)` | Return reason identifier | `RSN-01` | **PK**, NOT NULL, unique |
| `return_reasons` | `reason_code` | `VARCHAR2(20)` | Short operational reason code | `SIZE_TOO_SMALL` | NOT NULL, uppercase alphanumeric/underscore |
| `return_reasons` | `reason_category` | `VARCHAR2(40)` | Standardized reason group | `Sizing & Fit` | NOT NULL, IN (`Sizing & Fit`, `Product Defect`, `Logistics Damage`, `Expectation Mismatch`, `Buyer Remorse`, `Policy Abuse Suspected`) |
| `return_reasons` | `reason_description` | `VARCHAR2(150)` | Human-readable reason description | `Item runs smaller than published size chart` | NOT NULL |
| `is_preventable` *(in `return_reasons`)* | `is_preventable` | `NUMBER(1)` | Whether operational/catalog fixes can prevent it | `1` | NOT NULL, IN (`0`, `1`) |
| `return_reasons` | `fault_owner` | `VARCHAR2(30)` | Primary internal/external owner | `Vendor/Catalog` | NOT NULL, IN (`Vendor/Catalog`, `Logistics/Courier`, `Warehouse QC`, `Customer`) |

---

## Table 5: `orders.csv` (`DIM_ORDER` Header)

| Table Name | Column Name | Data Type | Description | Example Value | Validation Rule |
|---|---|---|---|---|---|
| `orders` | `order_id` | `VARCHAR2(20)` | Unique customer order identifier | `ORD-000001` | **PK**, NOT NULL, unique |
| `orders` | `customer_id` | `VARCHAR2(16)` | Ordering customer reference | `CUST-00412` | **FK** -> `customers.customer_id`, NOT NULL |
| `orders` | `warehouse_id` | `VARCHAR2(12)` | Fulfilling warehouse reference | `WH-03` | **FK** -> `warehouses.warehouse_id`, NOT NULL |
| `orders` | `order_date` | `DATE` | Date order was placed | `2024-10-22` | NOT NULL, ISO `YYYY-MM-DD`, `2024-01-01` to `2025-12-31` |
| `orders` | `promised_delivery_date` | `DATE` | Estimated delivery date shown at checkout | `2024-10-26` | NOT NULL, `>= order_date` |
| `orders` | `actual_delivery_date` | `DATE` | Actual delivery completion date | `2024-10-27` | **Nullable** (`NULL` when `order_status` IN (`Cancelled`, `In Transit`)); `>= order_date` when present |
| `orders` | `sales_channel` | `VARCHAR2(20)` | Order placement platform | `Mobile App` | NOT NULL, IN (`Mobile App`, `Website`, `Marketplace`) |
| `orders` | `payment_method` | `VARCHAR2(25)` | Checkout payment mode | `Cash on Delivery` | NOT NULL, IN (`UPI`, `Credit Card`, `Debit Card`, `Cash on Delivery`, `Wallet`) |
| `orders` | `discount_pct` | `NUMBER(5,2)` | Promotional discount percentage applied | `20.00` | NOT NULL, between `0.00` and `60.00` |
| `orders` | `order_status` | `VARCHAR2(20)` | Fulfillment lifecycle status | `Delivered` | NOT NULL, IN (`Delivered`, `In Transit`, `Cancelled`) |

---

## Table 6: `order_items_returns.csv` (`FACT_ORDER_RETURNS` — Main Fact Table)

| Table Name | Column Name | Data Type | Description | Example Value | Validation Rule |
|---|---|---|---|---|---|
| `order_items_returns` | `order_item_id` | `VARCHAR2(22)` | Unique ordered line item identifier | `ITEM-000001` | **PK**, NOT NULL, unique |
| `order_items_returns` | `order_id` | `VARCHAR2(20)` | Parent order header | `ORD-000001` | **FK** -> `orders.order_id`, NOT NULL |
| `order_items_returns` | `customer_id` | `VARCHAR2(16)` | Ordering customer | `CUST-00412` | **FK** -> `customers.customer_id`, NOT NULL |
| `order_items_returns` | `product_id` | `VARCHAR2(16)` | Ordered product | `PROD-0024` | **FK** -> `products.product_id`, NOT NULL |
| `order_items_returns` | `warehouse_id` | `VARCHAR2(12)` | Fulfilling warehouse | `WH-03` | **FK** -> `warehouses.warehouse_id`, NOT NULL |
| `order_items_returns` | `return_reason_id` | `VARCHAR2(12)` | Return reason (if item returned) | `RSN-01` | **FK** -> `return_reasons.return_reason_id`, **Nullable** (`NULL` when `is_returned != 1`) |
| `order_items_returns` | `order_date` | `DATE` | Order date (role-playing date key) | `2024-10-22` | NOT NULL, ISO `YYYY-MM-DD` |
| `order_items_returns` | `delivery_date` | `DATE` | Delivery date (role-playing date key) | `2024-10-27` | **Nullable** (`NULL` if order `Cancelled` or `In Transit`); `>= order_date` |
| `order_items_returns` | `return_request_date` | `DATE` | Date customer initiated return | `2024-11-01` | **Nullable** (`NULL` if not returned); `>= delivery_date` |
| `order_items_returns` | `quantity` | `NUMBER(4)` | Units ordered in line item | `1` | NOT NULL, integer between `1` and `10` |
| `order_items_returns` | `gross_sales_amount` | `NUMBER(12,2)` | `unit_price * quantity` before discount (INR) | `1899.00` | NOT NULL, `> 0` |
| `order_items_returns` | `discount_amount` | `NUMBER(12,2)` | Discount value applied (INR) | `379.80` | NOT NULL, `>= 0` and `< gross_sales_amount` |
| `order_items_returns` | `net_sales_amount` | `NUMBER(12,2)` | Net paid line revenue `gross - discount` (INR) | `1519.20` | NOT NULL, `> 0` |
| `order_items_returns` | `cogs_amount` | `NUMBER(12,2)` | Cost of goods sold `unit_cost * quantity` (INR) | `980.00` | NOT NULL, `> 0` |
| `order_items_returns` | `delivery_delay_days` | `NUMBER(5)` | `actual_delivery_date - promised_delivery_date` | `1` | **Nullable** (`NULL` if not delivered); integer between `-5` and `25` |
| `order_items_returns` | `is_returned` | `NUMBER(1)` | Binary return indicator (`1` = Returned, `0` = Kept) | `1` | **Nullable** (`NULL` if order not delivered); IN (`0`, `1`) |
| `order_items_returns` | `return_status` | `VARCHAR2(30)` | Current return lifecycle state | `Refund Approved` | NOT NULL, IN (`Not Returned`, `Refund Approved`, `Partial Refund`, `Rejected`, `Pending Inspection`, `In Transit`, `Order Cancelled`, `Order In Transit`) |
| `order_items_returns` | `days_to_return` | `NUMBER(4)` | Days from `delivery_date` to `return_request_date` | `5` | **Nullable** (`NULL` if not returned); integer `>= 0` |
| `order_items_returns` | `item_condition_qc` | `VARCHAR2(30)` | Reverse-logistics QC inspection grade | `Resellable` | **Nullable** (`NULL` if not returned); IN (`Resellable`, `Refurbishable`, `Damaged/Scrap`, `Tampered/Mismatch`, `Pending QC`) |

---

## Table 7: `refund_transactions.csv` (`FACT_REFUND_TRANSACTIONS` — Secondary Fact Table)

| Table Name | Column Name | Data Type | Description | Example Value | Validation Rule |
|---|---|---|---|---|---|
| `refund_transactions` | `refund_id` | `VARCHAR2(22)` | Unique refund settlement identifier | `REF-000001` | **PK**, NOT NULL, unique |
| `refund_transactions` | `order_item_id` | `VARCHAR2(22)` | Returned order line item reference | `ITEM-000001` | **FK** -> `order_items_returns.order_item_id`, NOT NULL, unique (1:1 per returned item) |
| `refund_transactions` | `customer_id` | `VARCHAR2(16)` | Refund recipient customer | `CUST-00412` | **FK** -> `customers.customer_id`, NOT NULL |
| `refund_transactions` | `product_id` | `VARCHAR2(16)` | Returned product | `PROD-0024` | **FK** -> `products.product_id`, NOT NULL |
| `refund_transactions` | `return_reason_id` | `VARCHAR2(12)` | Return reason reference | `RSN-01` | **FK** -> `return_reasons.return_reason_id`, NOT NULL |
| `refund_transactions` | `refund_initiated_date` | `DATE` | Date refund workflow began | `2024-11-01` | NOT NULL, ISO `YYYY-MM-DD` |
| `refund_transactions` | `refund_completed_date` | `DATE` | Date refund payout settled | `2024-11-05` | **Nullable** (`NULL` when `refund_status` IN (`Pending`, `Rejected`)); `>= refund_initiated_date` |
| `refund_transactions` | `refund_method` | `VARCHAR2(30)` | Settlement rail | `Original Payment` | NOT NULL, IN (`Original Payment`, `Store Credit`, `Bank Transfer/UPI`) |
| `refund_transactions` | `refund_status` | `VARCHAR2(20)` | Settlement outcome | `Completed` | NOT NULL, IN (`Completed`, `Pending`, `Rejected`) |
| `refund_transactions` | `requested_refund_amount` | `NUMBER(12,2)` | Amount claimed by customer (typically `net_sales_amount`) | `1519.20` | NOT NULL, `> 0` |
| `refund_transactions` | `approved_refund_amount` | `NUMBER(12,2)` | Actual payout approved (INR) | `1519.20` | **Nullable** (`NULL` if `Pending`; `0.00` if `Rejected`; `> 0` and `<= requested_refund_amount` if `Completed`) |
| `refund_transactions` | `restocking_fee` | `NUMBER(10,2)` | Fee deducted for partial/open-box returns (INR) | `0.00` | NOT NULL, `>= 0` |
| `refund_transactions` | `reverse_shipping_cost` | `NUMBER(10,2)` | Courier pickup cost incurred by VeloCart (INR) | `95.00` | NOT NULL, `> 0` |
| `refund_transactions` | `refund_turnaround_days` | `NUMBER(4)` | Calendar days from initiation to completion | `4` | **Nullable** (`NULL` when `Pending` or `Rejected`); integer `>= 0` |
| `refund_transactions` | `net_financial_loss` | `NUMBER(12,2)` | `approved_refund_amount + reverse_shipping_cost - restocking_fee` (or `reverse_shipping_cost` if `Rejected`) | `1614.20` | **Nullable** (`NULL` when `Pending`) |
