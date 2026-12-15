# Product Returns and Refund Analysis

**Author:** Abhinav Yadav | **Roll No.:** `2500320100038` (B.Tech 2nd Year — Data Analytics)  
**Organization Context:** VeloCart Retail Pvt. Ltd. *(Synthetic E-Commerce & Reverse-Logistics Dataset, `SEED = 42`)*  
**Academic Record:** [docs/project_record.md](docs/project_record.md)

---

## Overview

An end-to-end, industry-oriented data analytics project investigating e-commerce product returns, refund leakage, reverse-logistics quality control, and refund turnaround SLAs across **24 months (`2024-01-01` to `2025-12-31`)**. The pipeline spans reproducible synthetic data generation with controlled data-quality defects, automated Pandas cleaning and audit logging, Oracle SQL star-schema modeling and analytical queries, Python KPI and visualization generation, an executed Jupyter Notebook, Power BI dashboard specifications + DAX measures, and a multi-page interactive Streamlit application.

---

## Problem Statement

VeloCart Retail Pvt. Ltd. is experiencing escalating product return volumes and refund payouts across its multi-channel Indian e-commerce operations, eroding net profit margins and straining reverse-logistics fulfillment hubs. Without a unified, clean, and relationally structured analytics pipeline connecting order history, delivery performance, product catalog attributes, return reasons, and refund settlement records, operations and finance teams cannot isolate preventable return drivers or monitor refund turnaround SLAs accurately. This project builds an end-to-end data analytics platform—spanning controlled data generation, automated Pandas data cleaning, Oracle SQL star-schema modeling, Python statistical analysis, Power BI reporting, and an interactive Streamlit dashboard—to quantify return drivers, financial leakage, and operational bottlenecks across categories, channels, and regions.

---

## Objectives

1. **Reproducible Data Engineering & Cleaning Audit:** Generate a 7-table synthetic reverse-logistics dataset (~18,000 main fact rows) with 10 controlled defect categories and verify 100% logged detection and remediation in Pandas without silently dropping valid open/pending records.
2. **Oracle SQL Star-Schema Warehousing:** Model `FACT_ORDER_RETURNS` and `FACT_REFUND_TRANSACTIONS` with `DIM_DATE` (role-playing), `DIM_CUSTOMER`, `DIM_PRODUCT`, `DIM_WAREHOUSE`, `DIM_RETURN_REASON`, and `DIM_ORDER`, plus 12 analytical queries using CTEs, subqueries, and window functions (`RANK`, `ROW_NUMBER`, `LAG`).
3. **KPI & Driver Quantification:** Compute 10+ standardized KPIs (`reports/kpis.json`) and 7 publication-grade charts (`reports/charts/`) separating return-volume drivers from financial-loss drivers.
4. **Interactive Decision Support:** Deliver an executed Jupyter Notebook, a Power BI 3-page design + `.dax` library, and a live-filtered Streamlit web app (`app/streamlit_app.py`).

---

## Technologies Used

- **Python 3.15+:** `pandas`, `numpy`, `scipy`
- **Visualization:** `matplotlib`, `seaborn`, `plotly`
- **Interactive Web App:** `streamlit`
- **Notebooks:** `jupyter`, `nbconvert`, `nbformat`
- **Database & BI:** Oracle Database 19c/21c SQL (`sql/oracle_*.sql`), Microsoft Power BI Desktop (`powerbi/measures.dax`, `powerbi/powerbi_guide.md`)

---

## Dataset Description

All files in `data/raw/` and `data/clean/` are **100% synthetic** (`SEED = 42`). Three public datasets (`Online Retail II` UCI ID 502, `Brazilian E-Commerce by Olist` on Kaggle, and `Online Retail` UCI ID 352) were evaluated first and documented in `docs/SRS.md`; synthetic relational data was chosen to cover complete reverse-logistics fields (return reasons, QC grades, refund turnaround SLAs, reverse shipping costs) and controlled data-quality defect testing.

| Table | Clean Rows | Grain / Description |
|---|---:|---|
| `data/clean/customers.csv` | 2,500 | Customer segment, region, city tier, age group, gender (fairness monitoring only), tenure |
| `data/clean/products.csv` | 180 | SKU, category, sub-category, brand, unit price/cost (INR), rating, fragility, return window |
| `data/clean/warehouses.csv` | 10 | Fulfillment hubs across 5 regions, assigned courier partner, dispatch SLA, daily QC capacity |
| `data/clean/return_reasons.csv` | 12 | Standardized reason codes, categories, preventable flag, fault owner |
| `data/clean/orders.csv` | 12,000 | Order header dates, sales channel, payment method, discount %, order status |
| `data/clean/order_items_returns.csv` | 18,122 | **Main Fact:** Ordered line items, delivery delay, `is_returned`, return status, QC condition |
| `data/clean/refund_transactions.csv` | 3,630 | **Secondary Fact:** Refund dates, method, status (`Completed`/`Pending`/`Rejected`), payout, fees, turnaround |

---

## Project Architecture

```text
Product-Returns-and-Refund-Analysis/
├── .streamlit/
│   └── config.toml
├── app/
│   └── streamlit_app.py
├── data/
│   ├── raw/                  # 7 raw CSVs with 10 controlled data-quality defects
│   └── clean/                # 7 validated, referentially clean CSVs
├── docs/
│   ├── topic_design.md
│   ├── problem_statement.md
│   ├── SRS.md
│   ├── generator_logic.md
│   ├── data_dictionary.md
│   ├── data_dictionary.csv
│   ├── er_diagram.mmd
│   ├── star_schema.md
│   ├── insights.md
│   ├── presentation_outline.md
│   └── project_record.md
├── notebooks/
│   └── Product_Returns_and_Refund_Analysis.ipynb
├── powerbi/
│   ├── dim_date.csv
│   ├── measures.dax
│   ├── powerbi_guide.md
│   └── velokart_theme.json
├── reports/
│   ├── charts/               # 7 Matplotlib/Seaborn PNG visualizations
│   ├── kpis.json
│   ├── injected_issues_manifest.csv
│   ├── data_quality_log.csv
│   └── data_quality_summary.csv
├── scripts/
│   ├── generate_data.py
│   ├── clean_data.py
│   └── analyze_data.py
├── sql/
│   ├── oracle_schema.sql
│   ├── oracle_load.sql
│   ├── oracle_views.sql
│   └── oracle_queries.sql
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Installation & Execution

```bash
# 1. Clone the repository
git clone https://github.com/abhinav0704/Product-Returns-and-Refund-Analysis.git
cd Product-Returns-and-Refund-Analysis

# 2. Create a virtual environment and install dependencies
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 3. Generate synthetic raw data + injected defects manifest
python scripts/generate_data.py

# 4. Run automated Pandas cleaning pipeline + audit logs
python scripts/clean_data.py

# 5. Compute KPIs (reports/kpis.json) and generate 7 charts (reports/charts/)
python scripts/analyze_data.py
```

---

## Oracle SQL Execution

1. Connect to an Oracle Database 19c/21c schema (for example Oracle XE / PDB).
2. Run DDL to create `DIM_DATE`, `DIM_CUSTOMER`, `DIM_PRODUCT`, `DIM_WAREHOUSE`, `DIM_RETURN_REASON`, `DIM_ORDER`, `FACT_ORDER_RETURNS`, `FACT_REFUND_TRANSACTIONS`, and indexes:
   - `@sql/oracle_schema.sql`
3. Populate `DIM_DATE` and load `data/clean/*.csv` via SQL*Loader in parent-before-child order as documented in `sql/oracle_load.sql`.
4. Create analytical views and execute the 12 analytical queries:
   - `@sql/oracle_views.sql`
   - `@sql/oracle_queries.sql`

---

## Jupyter Notebook

Execute or open the end-to-end notebook covering all 16 analytical sections (including an optional in-memory SQLite verification of core SQL queries):

```bash
jupyter nbconvert --to notebook --execute --inplace notebooks/Product_Returns_and_Refund_Analysis.ipynb
jupyter notebook notebooks/Product_Returns_and_Refund_Analysis.ipynb
```

---

## Streamlit Dashboard (Local Run & Community Cloud Deployment)

### Run Locally
```bash
streamlit run app/streamlit_app.py
```

### Deploy to Streamlit Community Cloud
1. Ensure `data/clean/*.csv`, `app/streamlit_app.py`, `.streamlit/config.toml`, and `requirements.txt` are committed and pushed to your GitHub repository (`main` branch). *(Note: `data/clean/*.csv` files total under ~4 MB, so they deploy directly with the repository without needing external object storage.)*
2. Sign in to [share.streamlit.io](https://share.streamlit.io/) with GitHub and click **New app**.
3. Select repository `abhinav0704/Product-Returns-and-Refund-Analysis`, branch `main`, and main file path `app/streamlit_app.py`.
4. Click **Deploy**. *(Note: This repository is prepared for deployment; it is not currently deployed to a live cloud URL.)*

---

## Power BI Dashboard Instructions

Power BI Desktop is not installed in the current build environment, so no `.pbix` binary is included or claimed. All supporting artifacts are ready in `powerbi/`:
- **Clean Data Tables:** `data/clean/*.csv` + `powerbi/dim_date.csv`
- **Custom Theme JSON:** `powerbi/velokart_theme.json`
- **DAX Measure Library:** `powerbi/measures.dax`
- **Step-by-Step Build & 3-Page Blueprint:** `powerbi/powerbi_guide.md`

---

## Visualizations & Screenshots

All 7 static analytical charts generated from `data/clean/` are saved under `reports/charts/`:

- `reports/charts/01_monthly_return_trend.png` — Monthly Order Volume & Return Rate (%) Trend
- `reports/charts/02_category_distribution.png` — Category Return Volume & Rate Breakdown
- `reports/charts/03_segment_payment_return_rates.png` — Payment Method & Customer Segment Return Rates
- `reports/charts/04_refund_amount_distribution.png` — Sales Value vs. Refund Payout Distribution
- `reports/charts/05_top_bottom_subcategories_warehouses.png` — Top/Bottom Sub-Categories & Warehouse/Courier Performance
- `reports/charts/06_category_delay_heatmap.png` — Return Rate Heatmap: Category vs. Delivery SLA Delay
- `reports/charts/07_pareto_return_reasons_loss.png` — Pareto Analysis of Net Loss by Return Reason

*(When you build `powerbi/Product_Returns_and_Refund_Analysis.pbix` and deploy Streamlit, add screenshots to `reports/screenshots/` and embed them here.)*

---

## Key Findings (From Computed `reports/kpis.json`)

- **Overall Scale:** **16,584** delivered order items (`18,122` total ordered) resulted in **3,642** returned items (**21.96%** return rate), **₹13,894,562.29** in completed refunds (**17.39%** of **₹79,898,409.78** gross delivered sales), and **₹14,122,121.99** in net financial loss.
- **Volume vs. Value Divergence:** **Apparel & Footwear** leads return volume (**42.78%** share, **32.59%** return rate), while **Electronics** drives the largest financial loss (**₹6,933,270.33**, ~49.1% of net loss).
- **Preventable Majority:** **80.86%** (**2,945** items) of returns are preventable, with `Product Defect`, `Logistics Damage`, `Expectation Mismatch`, and `Sizing & Fit` accounting for **85.20%** of net loss.
- **Checkout & SLA Drivers:** `Cash on Delivery` shows a **28.82%** return rate vs. **18.54%** for `UPI`; deliveries **3+ Days Late** show **29.51%** vs. **18.92%** for **On-Time / Early**.
- **Turnaround & Concentration:** Completed refunds settle in a **5.0-day** median (**4.69-day** mean) with **88.82%** approval among resolved claims, and the top **20%** of returning customers represent **38.39%** of returns.

---

## Limitations & Future Improvements

### Limitations
- Synthetic dataset (`SEED = 42`); patterns reflect engineered domain drivers rather than live enterprise ERP logs.
- Late December 2025 orders exhibit higher `Pending` refund counts (`364` open) due to the `2025-12-31` observation cutoff.
- Oracle SQL scripts and Power BI Desktop blueprints were authored to specification without a local Oracle server or Power BI Desktop binary installed.

### Future Improvements
- Add NLP topic modeling on free-text customer return comments to detect emerging product defects earlier.
- Integrate a scheduled ETL workflow (Airflow / Prefect) running `clean_data.py` checks automatically on daily order batches.
- Build an A/B testing framework to measure whether instant `Store Credit` bonuses and size-fit widgets reduce net return loss in production.
