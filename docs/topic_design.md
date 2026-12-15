# Topic Intake and Domain Design: Product Returns and Refund Analysis

**Author:** Abhinav Yadav (B.Tech 2nd Year — Data Analytics)  
**Project Name:** Product Returns and Refund Analysis (`Product-Returns-and-Refund-Analysis`)  
**Domain Assumption (Appendix A Fallback):** Appendix A was not supplied in the project prompt; therefore, **Product Returns and Refund Analysis** is mapped to the **E-Commerce & Retail Reverse Logistics** domain. All domain-specific techniques (return rate decomposition, Pareto root-cause analysis, refund leakage, turnaround SLA monitoring, and repeat-returner concentration) follow industry reverse-logistics analytics standards.

---

## 1. Organizational Context

**VeloCart Retail Pvt. Ltd.** is a fictional omni-channel Indian D2C and e-commerce marketplace operating across five geographic regions (**North, South, East, West, Central**) and three city tiers (**Tier 1, Tier 2, Tier 3**). VeloCart sells across five core categories (**Apparel & Footwear, Electronics, Home & Kitchen, Beauty & Personal Care, Sports & Fitness**) through its **Mobile App, Website, and Third-Party Marketplace** channels.

Over the past two years (`2024-01-01` to `2025-12-31`), rapid order growth—especially during festive sales and Cash-on-Delivery (COD) expansion—has been accompanied by rising product return rates, high reverse-logistics costs, and customer dissatisfaction over refund turnaround times. Leadership wants a unified analytics platform spanning Oracle SQL warehousing, Python statistical analysis, Power BI executive reporting, and an interactive Streamlit dashboard.

---

## 2. Primary Entity and Fact Grain

- **Primary Entity:** Ordered Line Item & Reverse-Logistics Return Event.
- **Main Fact Grain (`FACT_ORDER_RETURNS` / `order_items_returns.csv`):** One row represents **one ordered product line item** within a customer order (identifying the order, customer, product, fulfillment warehouse, delivery timing, whether the item was returned, return reason, and inspection outcome).
- **Secondary Fact Grain (`FACT_REFUND_TRANSACTIONS` / `refund_transactions.csv`):** One row represents **one refund settlement transaction** triggered for a returned line item (tracking refund initiation, completion, method, approved vs. requested amount, restocking fee, reverse shipping cost, and turnaround SLA days).

---

## 3. Outcomes Analyzed

1. **Primary Binary Outcome:** `is_returned` (`1` = Returned, `0` = Kept / Not Returned; `NULL` / excluded from return-rate denominators if the order itself was `Cancelled` or `In Transit` and never delivered).
2. **Return Lifecycle Status (`return_status`):** `Not Returned`, `Refund Approved`, `Partial Refund`, `Rejected`, `Pending Inspection`, `In Transit`.
3. **Refund Settlement Status (`refund_status`):** `Completed`, `Pending`, `Rejected` (for returned items only).
4. **Primary Financial Measures:**
   - `approved_refund_amount` (INR): Actual monetary refund issued to the customer.
   - `net_financial_loss` (INR): `approved_refund_amount + reverse_shipping_cost - restocking_fee`.
5. **Operational SLA Measures:**
   - `refund_turnaround_days`: Calendar days from `refund_initiated_date` to `refund_completed_date` (for `Completed` refunds; legitimately null for `Pending` or `Rejected`).
   - `delivery_delay_days`: `actual_delivery_date - promised_delivery_date` (negative means early delivery).

---

## 4. Interconnected Relational Tables (7 Tables)

| # | CSV File | Star Schema Role | Primary Key | Foreign Keys | Description |
|---|---|---|---|---|---|
| 1 | `customers.csv` | `DIM_CUSTOMER` | `customer_id` | — | Customer segment, region, city tier, age group, gender (fairness-only), signup date |
| 2 | `products.csv` | `DIM_PRODUCT` | `product_id` | — | SKU, product name, category, sub-category, brand, unit price/cost, rating, fragile flag |
| 3 | `warehouses.csv` | `DIM_WAREHOUSE` | `warehouse_id` | — | Fulfillment hub, region, courier partner, dispatch SLA hours, daily QC capacity |
| 4 | `return_reasons.csv` | `DIM_RETURN_REASON` | `return_reason_id` | — | Reason code, category, description, preventable flag, fault owner |
| 5 | `orders.csv` | `DIM_ORDER` (Header) | `order_id` | `customer_id`, `warehouse_id` | Order timestamp, delivery dates, channel, payment method, discount %, order status |
| 6 | `order_items_returns.csv` | `FACT_ORDER_RETURNS` | `order_item_id` | `order_id`, `customer_id`, `product_id`, `warehouse_id`, `return_reason_id` | Line-item sales, delivery delay, return flag, return status, QC condition |
| 7 | `refund_transactions.csv` | `FACT_REFUND_TRANSACTIONS` | `refund_id` | `order_item_id`, `customer_id`, `product_id`, `return_reason_id` | Refund dates, status, method, requested/approved amounts, fees, reverse shipping, turnaround |

*Note:* In the Oracle SQL star schema (`sql/oracle_schema.sql`), an explicit `DIM_DATE` table supports role-playing date joins (`order_date_key`, `delivery_date_key`, `return_request_date_key`, `refund_completed_date_key`).

---

## 5. Slicing Dimensions

- **Time:** Year (`2024`, `2025`), Quarter, Year-Month, Day of Week, Season Tag (`Festive Sale`, `End-of-Season Sale`, `Regular`).
- **Category Hierarchy:** `category` -> `sub_category` -> `brand`.
- **Geography & Channel:** `region` (`North`, `South`, `East`, `West`, `Central`), `city_tier` (`Tier 1`, `Tier 2`, `Tier 3`), `sales_channel` (`Mobile App`, `Website`, `Marketplace`), `payment_method` (`UPI`, `Credit Card`, `Debit Card`, `Cash on Delivery`, `Wallet`).
- **Customer & Return Segment:** `customer_segment` (`Regular`, `Prime/VIP`, `New`, `Frequent Returner`), `reason_category`, `fault_owner`, `refund_status`.
- **Operations & People/Partners:** `warehouse_name`, `courier_partner`, plus `age_group` and `gender` (strictly for aggregate fairness auditing).

---

## 6. Realistic Drivers, Noise, and Seasonality

The synthetic generator (`scripts/generate_data.py`) models return propensity via log-odds / logistic probability combining six drivers plus Gaussian noise:

1. **Product Category & Sizing Sensitivity:** `Apparel & Footwear` carries the highest baseline return rate (~26%) due to `Sizing & Fit`, followed by `Electronics` (~15%, defect/compatibility) and `Sports & Fitness` (~13%), while `Home & Kitchen` (~11%) and `Beauty & Personal Care` (~7%) are lower.
2. **Payment Method (COD Effect):** `Cash on Delivery` orders exhibit ~1.55x higher return odds than prepaid methods (`UPI`, `Credit Card`, `Debit Card`, `Wallet`) due to lower upfront commitment.
3. **Delivery Delay & Fragility/Courier Risk:** Every day of `delivery_delay_days > 0` increases return odds (higher buyer remorse and cancellation-on-delivery), and `is_fragile = 1` items routed through higher-damage couriers experience elevated `Logistics Damage` returns.
4. **Discount-Driven Impulse Buying:** Orders with `discount_pct >= 25%` show elevated return likelihood.
5. **Product Rating / Catalog Quality:** Products with `avg_rating < 3.5` have ~1.8x higher return rates driven by `Product Defect` and `Expectation Mismatch`.
6. **Customer Segment Behavior:** `Frequent Returner` accounts (~7% of customer base) generate disproportionately high return rates and `Policy Abuse Suspected` / `Rejected` refund flags; `New` buyers return slightly more often than `Regular` and `Prime/VIP` buyers.
- **Seasonality (24 Months: Jan 2024 – Dec 2025):** Order volume surges +35%–45% during **Oct–Nov Festive Sales** (with a lagged return wave in **Nov–Dec**) and +20% during **Jun–Jul End-of-Season Apparel Sales**.

---

## 7. Core KPIs (8–10 Metrics)

| # | KPI | Formula | Numerator | Denominator | Period |
|---|---|---|---|---|---|
| 1 | **Delivered Order Items** | `COUNT(order_item_id)` (`order_status = 'Delivered'`) | Delivered line items | — | Selected period |
| 2 | **Gross Sales Revenue (INR)** | `SUM(net_sales_amount)` (`order_status = 'Delivered'`) | Net sales of delivered items | — | Selected period |
| 3 | **Total Returned Items** | `COUNT(order_item_id)` (`is_returned = 1`) | Returned line items | — | Selected period |
| 4 | **Return Rate (%)** | `(Returned Items / NULLIF(Delivered Items, 0)) * 100` | Returned line items | Delivered line items | Monthly / Overall |
| 5 | **Total Refund Amount (INR)** | `SUM(approved_refund_amount)` (`refund_status = 'Completed'`) | Approved completed refunds | — | Selected period |
| 6 | **Refund Rate (% of Revenue)** | `(Total Refund Amount / NULLIF(Gross Sales Revenue, 0)) * 100` | Approved completed refunds | Gross sales revenue | Monthly / Overall |
| 7 | **Average & Median Refund (INR)** | `AVG` / `MEDIAN(approved_refund_amount)` (`refund_status = 'Completed'`) | Total completed refund INR | Completed refund count | Selected period |
| 8 | **Net Return Financial Loss (INR)** | `SUM(approved_refund_amount + reverse_shipping_cost - restocking_fee)` | Net refund + logistics - fees | — | Selected period |
| 9 | **Avg & Median Refund Turnaround (Days)** | `AVG` / `MEDIAN(refund_turnaround_days)` (`refund_status = 'Completed'`) | Sum of turnaround days | Completed refund count | Selected period |
| 10 | **Preventable Return Share (%)** | `(Preventable Returns / NULLIF(Total Returns, 0)) * 100` | Returns where `is_preventable = 1` | Total returned items | Selected period |

---

## 8. Topic-Specific Analytical Techniques

1. **Return Rate Decomposition:** Multi-dimensional breakdown across category, payment method, channel, warehouse, courier, and delivery-delay buckets.
2. **Pareto (80/20) Return Reason & Fault Owner Analysis:** Identifying the vital few return reasons and internal owners (`Vendor/Catalog`, `Logistics/Courier`, `Warehouse QC`) driving 80%+ of return volume and financial loss.
3. **Refund Leakage & Margin Impact:** Quantifying gross revenue lost to refunds plus unrecovered reverse shipping costs net of restocking fees.
4. **SLA & Exception Funnel:** Tracking `Completed`, `Pending`, and `Rejected` refunds, plus turnaround-day distributions by refund method.
5. **Repeat-Returner Concentration:** CTE/window-based customer concentration (top 20% returners' share of total returns) for aggregate policy calibration.
6. **Optional Stretch ML Baseline:** Interpretable Logistic Regression / Random Forest (`class_weight='balanced'`) reporting Precision, Recall, F1, PR-AUC, and feature importance on synthetic data (strictly labeled exploratory).

---

## 9. Data-Source Decision (Section 3)

After evaluating three public datasets (see `docs/SRS.md` and Section 3a documentation below):
1. **Online Retail II** (UCI Machine Learning Repository, ID 502, CC BY 4.0) — ~1,067,371 rows; lacks return reasons, QC status, refund turnaround dates, reverse shipping cost, and customer segments.
2. **Brazilian E-Commerce Public Dataset by Olist** (Kaggle `olistbr/brazilian-ecommerce`, CC BY-NC-SA 4.0) — ~99,441 orders / ~112,650 items across 9 tables; captures order cancellations and delivery dates, but has no dedicated product return reasons, refund settlement transactions, or inspection outcomes.
3. **Online Retail** (UCI Machine Learning Repository, ID 352, CC BY 4.0) — ~541,911 rows; cancellations denoted only by `'C'` invoice prefix without reverse-logistics metadata.

**Decision:** Use a **100% synthetic, seed-controlled (`SEED = 42`) 7-table relational dataset** generated by `scripts/generate_data.py`. This guarantees complete schema coverage for all 10 KPIs, realistic driver relationships, zero PII exposure, and exact reproducibility for injected data-quality audit verification.

---

## 10. Ethics and Privacy Notes

- All records, customer IDs, product SKUs, and financial transactions are **synthetic**. No real customer PII, phone numbers, email addresses, or payment card numbers exist in any file.
- Demographic fields (`gender`, `age_group`) are included **strictly for aggregate fairness monitoring** (verifying that refund rejection rates or turnaround SLAs do not systematically disadvantage any demographic group) and must **never** be used in automated scoring, return blocking, or individual customer decisions.
- Any predictive model outputs describe associations embedded in synthetic data and must not drive punitive actions against real individuals.
