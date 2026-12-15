# Software Requirements Specification (SRS): Product Returns and Refund Analysis

**Author:** Abhinav Yadav (B.Tech 2nd Year — Data Analytics)  
**Version:** 1.0  
**Repository:** `Product-Returns-and-Refund-Analysis`

---

## 1. Introduction

### 1.1 Purpose
This Software Requirements Specification (SRS) defines the functional, non-functional, data, and acceptance requirements for the **Product Returns and Refund Analysis** analytics platform for **VeloCart Retail Pvt. Ltd.**

### 1.2 Scope
The platform encompasses synthetic relational data generation with controlled anomaly injection, automated Pandas data cleaning and audit logging, an Oracle SQL star-schema data warehouse and analytical query suite, Python statistical analysis and static charting, an end-to-end Jupyter Notebook, a Power BI dashboard specification (with DAX measures and data exports), and a multi-page interactive Streamlit web application.

### 1.3 Objectives
- Provide an auditable, deterministic data pipeline from raw dirty CSVs to clean analytical tables.
- Standardize KPI definitions across Python, Oracle SQL, Power BI, and Streamlit.
- Deliver actionable operational insights on preventable returns, courier/warehouse SLA performance, and refund leakage.

### 1.4 Intended Audience
- **B.Tech / Academic Evaluators & Instructors** assessing end-to-end data analytics engineering rigor.
- **Data Analysts & Analytics Engineers** maintaining ETL, SQL warehouse, and visualization code.
- **Reverse-Logistics & Operations Decision-Makers** reviewing category, courier, and refund SLA performance.

---

## 2. Overall Description

### 2.1 User Roles
| Role | Responsibilities & Platform Usage |
|---|---|
| **Data Analyst** | Runs `generate_data.py`, `clean_data.py`, `analyze_data.py`, SQL scripts, and Jupyter Notebook; validates data quality logs against injected manifests. |
| **Reverse Logistics / Operations Manager (Decision-Maker)** | Uses Power BI / Streamlit slicers to monitor return rates by category, payment method, warehouse, courier partner, and refund turnaround SLA. |
| **Academic / Technical Evaluator** | Reviews documentation (`docs/`), code modularity, Oracle SQL star-schema design, KPI mathematical correctness, notebook execution, and Streamlit interactivity. |

### 2.2 System Environment
- **Operating System:** Windows 10/11 (cross-platform relative paths using `pathlib.Path`).
- **Python Runtime:** Python 3.10+ (tested on Python 3.15.2).
- **Core Libraries:** `pandas`, `numpy`, `matplotlib`, `seaborn`, `plotly`, `streamlit`, `scipy`, `jupyter`, `nbconvert`, `scikit-learn` (optional stretch).
- **Database Target:** Oracle Database 19c / 21c compatible SQL (`sql/oracle_*.sql`).
- **BI Target:** Microsoft Power BI Desktop (supporting CSV + `.dax` blueprint provided).

### 2.3 Assumptions, Dependencies, and Constraints
- **Assumptions:** Appendix A was absent in the project brief; reverse-logistics analytics techniques were selected and documented in `docs/topic_design.md`.
- **Dependencies:** All scripts rely on relative paths executed from the project root and fixed random seed `42` for reproducibility.
- **Constraints:** No live Oracle DB or Power BI Desktop binary is installed in the execution sandbox; therefore, Oracle SQL scripts adhere strictly to Oracle syntax and Power BI artifacts are provided as clean CSVs, `.dax` measures, and build documentation.

---

## 3. Functional Requirements

| ID | Description | Priority |
|---|---|---|
| **FR1** | **Data Ingestion & Generation:** Generate 7 interconnected CSV datasets in `data/raw/` (~18,000 main fact rows across 24 months) with a configurable seed and inject >= 8 controlled data-quality defect types logged to `reports/injected_issues_manifest.csv`. | High |
| **FR2** | **Automated Data Cleaning:** `scripts/clean_data.py` must read all `data/raw/*.csv` files, detect duplicates, standardize text/flags/categories, parse mixed dates, flag negative durations/impossible numbers, enforce referential integrity, preserve legitimately null pending/cancelled fields, and write clean CSVs to `data/clean/` plus `reports/data_quality_log.csv`. | High |
| **FR3** | **Database Storage (Star Schema):** `sql/oracle_schema.sql` and `sql/oracle_load.sql` must define Oracle-compatible `DIM_*` and `FACT_*` tables with primary keys, foreign keys, `CHECK` constraints, and indexes. | High |
| **FR4** | **SQL Analytical Querying:** `sql/oracle_queries.sql` and `sql/oracle_views.sql` must implement >= 10 analytical queries using `JOIN`, `LEFT JOIN`, `CASE WHEN`, `GROUP BY`, `HAVING`, CTEs, subqueries, `RANK()`, `ROW_NUMBER()`, and `LAG()`. | High |
| **FR5** | **KPI Calculation Engine:** `scripts/analyze_data.py` must compute >= 10 standardized KPIs from `data/clean/` with zero-division guards and export them to `reports/kpis.json`. | High |
| **FR6** | **Static Visualizations:** `scripts/analyze_data.py` must generate >= 6 clean Matplotlib/Seaborn charts in `reports/charts/` covering trend, category distribution, segment return rates, refund distribution by outcome, top/bottom rankings, and two-dimensional heatmaps/Pareto analysis. | High |
| **FR7** | **Jupyter Exploratory & Statistical Notebook:** `notebooks/Product_Returns_and_Refund_Analysis.ipynb` must run end-to-end without errors across all 16 required sections with Markdown explanations preceding every code cell. | High |
| **FR8** | **Interactive Streamlit Dashboard:** `app/streamlit_app.py` must provide multi-section navigation, sidebar filters (date range + 5 dimensions), 4 KPI cards, >= 4 Plotly charts, dynamic insights computed from filtered data, filtered CSV download, and graceful empty-filter handling. | High |
| **FR9** | **Power BI Reporting Package:** Provide clean CSV exports, a `.dax` measure library (`powerbi/measures.dax`), star-schema relationship guide, and 3-page layout instructions (`powerbi/powerbi_guide.md`). | Medium |
| **FR10** | **Insights & Documentation Generation:** Produce `docs/insights.md`, `README.md`, `docs/data_dictionary.md/.csv`, and `docs/star_schema.md` backed strictly by computed outputs. | High |

---

## 4. Non-Functional Requirements

| ID | Requirement | Measurement Method | Expected Standard |
|---|---|---|---|
| **NFR1** | **Performance** | Measure wall-clock runtime of `generate_data.py`, `clean_data.py`, and `analyze_data.py` | Each script finishes in `< 30 seconds`; full pipeline `< 90 seconds`. |
| **NFR2** | **Reliability & Fault Tolerance** | Test empty filter selections in Streamlit and null/zero denominators in KPI functions | Zero unhandled exceptions; safe `NULLIF` / zero-division guards everywhere. |
| **NFR3** | **Data Accuracy & Auditability** | Cross-check `reports/data_quality_log.csv` against `reports/injected_issues_manifest.csv` | 100% of injected anomalies detected and logged; zero silent row drops. |
| **NFR4** | **Maintainability** | Code review of `scripts/`, `sql/`, `app/` | Modular functions, consistent column names across Python/SQL/BI, inline comments on non-obvious logic. |
| **NFR5** | **Usability** | Inspect Streamlit UI, theme (`.streamlit/config.toml`), and chart readability | Clear labels, currency units (INR), uncluttered legends, responsive filters. |
| **NFR6** | **Reproducibility** | Re-run generator and cleaning twice with `SEED = 42` | Bit-identical row counts, KPI outputs (`kpis.json`), and charts. |
| **NFR7** | **Data Privacy & Ethics** | Inspect all columns and ML/insight statements | 100% synthetic data; zero real PII; demographic attributes used strictly for aggregate fairness checks. |

---

## 5. Data Requirements & Public Dataset Evaluation (Section 3a)

### 5.1 Public Dataset Search (Verified Sources)
Before choosing synthetic generation, three public datasets were evaluated:

| # | Dataset Name | Source & Direct Link | License | Record Count | Key Columns | Suitability Assessment |
|---|---|---|---|---|---|---|
| 1 | **Online Retail II** | UCI Machine Learning Repository (ID 502) — `https://archive.ics.uci.edu/dataset/502/online+retail+ii` | **CC BY 4.0** (verified on UCI) | ~1,067,371 rows (verified on UCI summary) | `InvoiceNo`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `UnitPrice`, `CustomerID`, `Country` | **Low-Medium:** Cancellations are marked with `'C'` prefix in `InvoiceNo`, but it lacks return reasons, delivery dates, QC inspection outcomes, refund turnaround days, and reverse shipping cost. |
| 2 | **Brazilian E-Commerce Public Dataset by Olist** | Kaggle (`olistbr/brazilian-ecommerce`) — `https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce` | **CC BY-NC-SA 4.0** (verified on Kaggle) | ~99,441 orders / ~112,650 order items across 9 CSVs (verified) | `order_id`, `customer_id`, `order_status`, `order_purchase_timestamp`, `order_delivered_customer_date`, `product_category_name`, `price`, `freight_value`, `review_score` | **Medium:** Excellent multi-table relational schema and delivery delay fields, but tracks order cancellations (`canceled`) rather than post-delivery product returns, return reasons, or refund turnaround SLAs. |
| 3 | **Online Retail (v1)** | UCI Machine Learning Repository (ID 352) — `https://archive.ics.uci.edu/dataset/352/online+retail` | **CC BY 4.0** (verified on UCI) | ~541,911 rows (verified on UCI summary) | `InvoiceNo`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `UnitPrice`, `CustomerID`, `Country` | **Low:** Single flat transaction log; insufficient reverse-logistics dimensions and no controlled data-quality benchmark. |

*Network note:* In the sandboxed environment, external dataset downloads were not executed because synthetic data was selected as the primary source per Section 3b. All metadata above was verified from source documentation via web search.

### 5.2 Selected Datasets (7 Relational Tables)
1. `customers.csv` (`~2,500` rows)
2. `products.csv` (`~180` rows)
3. `warehouses.csv` (`10` rows)
4. `return_reasons.csv` (`12` rows)
5. `orders.csv` (`~12,000` rows)
6. `order_items_returns.csv` (`~18,000` rows — Main Fact)
7. `refund_transactions.csv` (`~2,500–3,500` rows — Refund Fact, 1 row per returned item)

Full column-level specifications are documented in `docs/data_dictionary.md` and `docs/data_dictionary.csv`.

---

## 6. Acceptance Criteria

1. All 7 raw CSVs exist in `data/raw/` and all 7 cleaned CSVs exist in `data/clean/` with zero schema drift.
2. `reports/data_quality_log.csv` accounts for all 10 injected defect categories recorded in `reports/injected_issues_manifest.csv`.
3. `sql/oracle_schema.sql`, `sql/oracle_load.sql`, `sql/oracle_views.sql`, and `sql/oracle_queries.sql` define a valid Oracle star schema with >= 10 analytical queries.
4. `scripts/analyze_data.py` runs cleanly, saving `reports/kpis.json` (>= 10 KPIs) and >= 6 PNG charts in `reports/charts/`.
5. `notebooks/Product_Returns_and_Refund_Analysis.ipynb` executes cleanly from cell 1 to the final cell (`nbconvert --execute`) with zero errors.
6. `app/streamlit_app.py` launches and passes programmatic filter/empty-state/rendering validation.
7. Every numeric claim in `docs/insights.md` and `README.md` matches the computed outputs in `reports/kpis.json` and `reports/data_quality_log.csv`.
