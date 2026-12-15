# Power BI Dashboard Blueprint & Build Guide

**Note on Environment Availability:** Power BI Desktop (`PBIDesktop.exe`) is not installed in the current execution environment; therefore, no `.pbix` file is fabricated or claimed. Instead, this directory provides all Power BI-ready clean CSV exports (`data/clean/*.csv` + `powerbi/dim_date.csv`), the complete DAX measure library (`powerbi/measures.dax`), star-schema relationship wiring, and a 3-page layout specification so you can assemble and save `Product_Returns_and_Refund_Analysis.pbix` in under 20 minutes.

---

## 1. Data Sources & Star Schema Model

Import these 8 tables into Power BI Desktop via **Get Data -> Text/CSV**:
1. `data/clean/customers.csv` -> rename to `DIM_CUSTOMER`
2. `data/clean/products.csv` -> rename to `DIM_PRODUCT`
3. `data/clean/warehouses.csv` -> rename to `DIM_WAREHOUSE`
4. `data/clean/return_reasons.csv` -> rename to `DIM_RETURN_REASON`
5. `data/clean/orders.csv` -> rename to `DIM_ORDER`
6. `data/clean/order_items_returns.csv` -> rename to `FACT_ORDER_RETURNS`
7. `data/clean/refund_transactions.csv` -> rename to `FACT_REFUND_TRANSACTIONS`
8. `powerbi/dim_date.csv` -> rename to `DIM_DATE` (**Mark as Date Table** using `full_date`)

### Model Relationships (Single-Direction `1` -> `*` where possible)
- `DIM_DATE[full_date]` (1) -> (*) `FACT_ORDER_RETURNS[order_date]` *(Active)*
- `DIM_DATE[full_date]` (1) -> (*) `FACT_REFUND_TRANSACTIONS[refund_initiated_date]` *(Inactive, or activate with `USERELATIONSHIP` when slicing solely by refund date)*
- `DIM_CUSTOMER[customer_id]` (1) -> (*) `FACT_ORDER_RETURNS[customer_id]`
- `DIM_PRODUCT[product_id]` (1) -> (*) `FACT_ORDER_RETURNS[product_id]`
- `DIM_WAREHOUSE[warehouse_id]` (1) -> (*) `FACT_ORDER_RETURNS[warehouse_id]`
- `DIM_ORDER[order_id]` (1) -> (*) `FACT_ORDER_RETURNS[order_id]`
- `DIM_RETURN_REASON[return_reason_id]` (1) -> (*) `FACT_ORDER_RETURNS[return_reason_id]`
- `FACT_ORDER_RETURNS[order_item_id]` (1) <-> (0..1) `FACT_REFUND_TRANSACTIONS[order_item_id]` *(Filter direction: `FACT_ORDER_RETURNS` -> `FACT_REFUND_TRANSACTIONS`)*

### Drill-Down Hierarchies
1. **Calendar Hierarchy (`DIM_DATE`):** `year_num` -> `quarter_num` -> `month_name` -> `full_date`
2. **Product Hierarchy (`DIM_PRODUCT`):** `category` -> `sub_category` -> `product_name`

---

## 2. Theme & Global Slicers (Consistent Across All 3 Pages)

- **Color Palette:** Import `powerbi/velokart_theme.json` via **View -> Themes -> Browse for themes** (Primary Navy `#1B365D`, Teal `#008080`, Alert Coral `#E05A47`, Amber `#E69F00`, Background `#F8FAFC`).
- **Global Synced Slicers (Left/Top Filter Bar):**
  1. `DIM_DATE[full_date]` (Between / Relative Date slicer)
  2. `DIM_PRODUCT[category]` (Dropdown / Multi-select)
  3. `DIM_CUSTOMER[region]` (Dropdown)
  4. `DIM_ORDER[payment_method]` (Dropdown)
  5. `DIM_ORDER[sales_channel]` (Dropdown)
  6. `DIM_CUSTOMER[customer_segment]` (Dropdown)

---

## 3. Three-Page Dashboard Layout

### Page 1: Executive Overview
- **Top Row (4 KPI Cards):**
  1. `Total Delivered Items`
  2. `Outcome Rate (Return Rate %)` (formatted `0.00%`)
  3. `Total Completed Refund Amount (INR)` (formatted `₹#,##0`)
  4. `Net Return Financial Loss (INR)` (formatted `₹#,##0`)
- **Middle Left (Trend Chart):** Line & Clustered Column Chart — Axis: `DIM_DATE` Calendar Hierarchy (Year > Quarter > Month), Columns: `Total Delivered Items`, Line: `Outcome Rate (Return Rate %)`.
- **Bottom Row (3 Breakdown Charts):**
  1. Clustered Bar Chart: `Outcome Rate (Return Rate %)` and `Net Return Financial Loss (INR)` by `DIM_PRODUCT[category]` (with drill-down to `sub_category`).
  2. Donut Chart: `Outcome Count (Returned Items)` by `DIM_RETURN_REASON[is_preventable]` (`Preventable` vs `Non-Preventable`).
  3. Clustered Column Chart: `Outcome Rate (Return Rate %)` by `DIM_ORDER[payment_method]`.

### Page 2: Performance and Drivers
- **Top Left:** Clustered Bar Chart — `Outcome Rate (Return Rate %)` by `DIM_CUSTOMER[customer_segment]`.
- **Top Right:** Clustered Column Chart — `Outcome Rate (Return Rate %)` by Delivery Delay Bucket (create calculated column `Delay Bucket`: `On-Time / Early`, `1-2 Days Late`, `3+ Days Late`) vs `DIM_PRODUCT[category]`.
- **Bottom Left:** Ranking Chart (Top 10 / Bottom 10) — `DIM_PRODUCT[sub_category]` sorted by `Outcome Rate (Return Rate %)` and `Average Refund Amount (INR)`.
- **Bottom Right:** Pareto Combo Chart — Bars: `Net Return Financial Loss (INR)` by `DIM_RETURN_REASON[reason_category]`, Line: `Refund Rate (% of Revenue)` / `Preventable Return Share %`.

### Page 3: Segments and Details
- **Top Left:** Matrix / Heatmap — Rows: `DIM_WAREHOUSE[warehouse_name]` & `courier_partner`, Values: `Total Delivered Items`, `Outcome Rate (Return Rate %)`, `Average Refund Turnaround (Days)`, `Median Refund Turnaround (Days)`.
- **Top Right:** Clustered Bar Chart — `Net Return Financial Loss (INR)` and `Outcome Rate (Return Rate %)` by `DIM_CUSTOMER[region]` and `DIM_ORDER[sales_channel]`.
- **Middle Right:** Stacked Bar / Funnel — `FACT_REFUND_TRANSACTIONS` count by `refund_status` (`Completed`, `Pending`, `Rejected`) and `refund_method`.
- **Bottom Full Width:** Detail Table — `order_item_id`, `order_date`, `category`, `sub_category`, `payment_method`, `region`, `return_status`, `refund_status`, `approved_refund_amount`, `net_financial_loss`, `refund_turnaround_days`.

---

## 4. Step-by-Step Build & Export Checklist

1. Launch Power BI Desktop and load the 8 CSVs listed in Section 1.
2. Verify numeric types (`unit_price`, `net_sales_amount`, `approved_refund_amount`, `net_financial_loss` as Decimal; `is_returned`, `is_preventable` as Whole Number) and date types (`YYYY-MM-DD`).
3. Create the relationships and hierarchies in **Model View**.
4. Create a dedicated `_Measures` table (**Enter Data** -> empty table) and paste each measure from `powerbi/measures.dax`.
5. Build Pages 1–3 using synced slicers and apply consistent `#1B365D` / `#E05A47` conditional formatting.
6. Save as `powerbi/Product_Returns_and_Refund_Analysis.pbix` and capture screenshots into `reports/screenshots/` for your README and presentation.
