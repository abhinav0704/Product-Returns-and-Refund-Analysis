# Problem Statement and Analytical Scope: Product Returns and Refund Analysis

**Author:** Abhinav Yadav (B.Tech 2nd Year — Data Analytics)  
**Organization Context:** VeloCart Retail Pvt. Ltd. (Synthetic E-Commerce & Reverse Logistics Dataset)

---

## 1. Problem Statement

VeloCart Retail Pvt. Ltd. is experiencing escalating product return volumes and refund payouts across its multi-channel Indian e-commerce operations, eroding net profit margins and straining reverse-logistics fulfillment hubs. Without a unified, clean, and relationally structured analytics pipeline connecting order history, delivery performance, product catalog attributes, return reasons, and refund settlement records, operations and finance teams cannot isolate preventable return drivers or monitor refund turnaround SLAs accurately. This project builds an end-to-end data analytics platform—spanning controlled data generation, automated Pandas data cleaning, Oracle SQL star-schema modeling, Python statistical analysis, Power BI reporting, and an interactive Streamlit dashboard—to quantify return drivers, financial leakage, and operational bottlenecks across categories, channels, and regions.

*(Exactly 3 sentences.)*

---

## 2. Four Measurable Project Objectives

1. **Build a Reproducible, Validated Data Pipeline:** Generate a 7-table synthetic reverse-logistics dataset (~18,000 ordered line items over 24 months: Jan 2024 – Dec 2025) with 10 controlled data-quality defect categories, and implement an automated Pandas cleaning pipeline that detects, logs, and resolves 100% of injected anomalies while preserving legitimately null pending/cancelled records.
2. **Design and Query an Oracle SQL Star Schema:** Implement a normalized relational and star-schema data warehouse (`FACT_ORDER_RETURNS`, `FACT_REFUND_TRANSACTIONS`, `DIM_DATE`, `DIM_CUSTOMER`, `DIM_PRODUCT`, `DIM_WAREHOUSE`, `DIM_RETURN_REASON`) with integrity constraints and at least 12 analytical queries using CTEs, window functions (`RANK`, `ROW_NUMBER`, `LAG`), and conditional aggregations.
3. **Quantify Return Drivers, Financial Leakage, and SLA Bottlenecks:** Compute 10+ standardized KPIs (including Return Rate %, Refund Rate % of Revenue, Net Return Financial Loss, Preventable Return Share %, and Median Refund Turnaround Days) and identify the top categories, payment methods, courier hubs, and return reasons accounting for at least 75%–80% of preventable return loss.
4. **Deliver Executive & Self-Service Decision Support:** Produce a fully executed Jupyter Notebook (`notebooks/Product_Returns_and_Refund_Analysis.ipynb`), a 3-page Power BI design specification with validated DAX measures, and a dynamic Streamlit web application (`app/streamlit_app.py`) where every KPI, chart, and insight updates live across date and dimensional slicers.

---

## 3. Five Key Business Questions

1. **Volume & Trend Over Time:** How have monthly delivered item volumes, returned item counts, and return rates evolved from January 2024 to December 2025, particularly during festive and end-of-season sale spikes? *(Covers volume + trend over time)*
2. **Rate & Segment Comparison:** How do return rates (%) and refund payout rates (% of revenue) compare across product categories, payment methods (`Cash on Delivery` vs. prepaid), sales channels, and customer segments? *(Covers rate + segment comparison)*
3. **Drivers & Relationships:** What is the quantified relationship between delivery delay days, discount depth, product rating, and return probability—and which return reasons (`is_preventable = 1`) dominate reverse-logistics losses? *(Covers driver / relationship)*
4. **Top & Bottom Performers:** Which fulfillment warehouses, courier partners, and product sub-categories exhibit the highest and lowest return rates, refund turnaround times, and net financial loss? *(Covers top/bottom performers)*
5. **Concentration & SLA Exceptions:** What share of total returns is concentrated among the top 20% of returning customers, and what proportion of refund transactions remain `Pending` or `Rejected` versus settled within target SLA? *(Covers concentration + operational exceptions)*

---

## 4. Project Scope and Limitations

### Scope
- **Time Horizon:** 24 full calendar months (`2024-01-01` to `2025-12-31`).
- **Entities Covered:** Customers, product catalog (5 categories, 15 sub-categories), fulfillment warehouses & courier partners, order headers, ordered line items, return reasons, and refund settlement transactions.
- **Technical Deliverables:** Data generator, data-quality manifest & cleaning log, data dictionary, Oracle SQL DDL/DML/Views/Queries, Python KPI engine & 7+ publication-grade charts, end-to-end Jupyter Notebook, Power BI data model + DAX + build guide, and Streamlit multi-page interactive app.

### Limitations
- **Synthetic Data Boundary:** All records are synthetically generated using a deterministic simulation (`SEED = 42`); patterns reflect engineered domain relationships rather than empirical measurements from a real retailer.
- **No Live ERP/Payment Gateway Integration:** Refund settlements and warehouse QC inspections are simulated at daily granularity rather than real-time webhook streams.
- **Oracle SQL Offline Verification:** Because an Oracle Database server is not running in the local environment, Oracle DDL/DML/SQL scripts are written strictly to Oracle Database 19c/21c syntax standards and verified logically alongside an optional SQLite compatibility check (clearly separated), rather than executed against a live Oracle instance.
- **Power BI Desktop Availability:** Power BI Desktop (`PBIDesktop.exe`) is not installed in the current environment; therefore, clean Power BI-ready CSVs, full `.dax` measure scripts, star-schema instructions, and a 3-page layout blueprint are delivered instead of a binary `.pbix` file.

---

## 5. Measurable KPIs (Counts and Rates Separated, Zero-Division Guarded)

| # | KPI Name | Type | Formula (with Zero-Division Guard) | Numerator | Denominator | Period |
|---|---|---|---|---|---|---|
| 1 | **Delivered Order Items** | Count | `COUNT(order_item_id)` where `order_status = 'Delivered'` | Delivered line items | N/A | Selected period |
| 2 | **Total Returned Items** | Count | `COUNT(order_item_id)` where `is_returned = 1` | Returned line items | N/A | Selected period |
| 3 | **Return Rate (%)** | Rate | `(Returned Items / NULLIF(Delivered Items, 0)) * 100` | Returned line items | Delivered line items | Monthly / Overall |
| 4 | **Gross Sales Revenue (INR)** | Sum | `SUM(net_sales_amount)` where `order_status = 'Delivered'` | Net sales of delivered items | N/A | Selected period |
| 5 | **Total Refund Amount (INR)** | Sum | `SUM(approved_refund_amount)` where `refund_status = 'Completed'` | Completed approved refunds | N/A | Selected period |
| 6 | **Refund Rate (% of Revenue)** | Rate | `(Total Refund Amount / NULLIF(Gross Sales Revenue, 0)) * 100` | Completed approved refunds (INR) | Gross sales revenue (INR) | Monthly / Overall |
| 7 | **Avg & Median Refund Amount (INR)** | Central Tendency | `SUM(approved_refund_amount) / NULLIF(COUNT(Completed Refunds), 0)` and `MEDIAN(...)` | Completed refund INR | Completed refund count | Selected period |
| 8 | **Net Return Financial Loss (INR)** | Sum | `SUM(net_financial_loss)` across non-pending return transactions (`approved_refund_amount + reverse_shipping_cost - restocking_fee`) | Net monetary loss | N/A | Selected period |
| 9 | **Avg & Median Refund Turnaround (Days)** | Central Tendency | `AVG` and `MEDIAN(refund_turnaround_days)` where `refund_status = 'Completed'` | Sum of turnaround days | Completed refund count | Selected period |
| 10 | **Preventable Return Share (%)** | Rate | `(Preventable Returned Items / NULLIF(Total Returned Items, 0)) * 100` | Returns where `is_preventable = 1` | Total returned items | Selected period |
| 11 | **Refund Approval Rate (%)** | Rate | `(Completed Refunds / NULLIF(Completed + Rejected Refunds, 0)) * 100` | Completed refund requests | Resolved refund requests | Selected period |
| 12 | **MoM Return Rate Change (pp)** | Delta | `Return Rate(t) - Return Rate(t-1)` (and `%` change in Refund INR via `LAG()`) | Current vs. prior month | Prior month baseline | Monthly |
