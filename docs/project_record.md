# Academic Project Record: Product Returns and Refund Analysis

| Field | Details |
|---|---|
| **Student Name** | Abhinav Yadav |
| **Roll Number** | `2500320100038` |
| **Program / Year** | B.Tech — 2nd Year (Data Analytics) |
| **Project Title** | Product Returns and Refund Analysis (`VeloCart Retail Pvt. Ltd.`) |
| **GitHub Repository** | https://github.com/abhinav0704/Product-Returns-and-Refund-Analysis |
| **Clone URL** | `https://github.com/abhinav0704/Product-Returns-and-Refund-Analysis.git` |
| **Submission Date** | 2026-12-15 |

---

## 1. Project Summary

An end-to-end, industry-oriented data analytics project examining e-commerce product returns, refund financial leakage, delivery SLA impact, and reverse-logistics bottlenecks across **24 months (`2024-01-01` to `2025-12-31`)**. All records are **100% synthetic** (`SEED = 42`) across **7 interconnected tables** (`18,122` cleaned ordered line items; `3,630` refund transactions).

---

## 2. Core Deliverables in Repository

| Component | Repository Path | Status |
|---|---|---|
| **Domain Design & Problem Statement** | `docs/topic_design.md`, `docs/problem_statement.md` | Completed |
| **SRS & Data Dictionary** | `docs/SRS.md`, `docs/data_dictionary.md`, `docs/data_dictionary.csv` | Completed |
| **Synthetic Data & Cleaning Pipeline** | `scripts/generate_data.py`, `scripts/clean_data.py` | Executed (`data/raw/`, `data/clean/`) |
| **Data Quality Audit Logs** | `reports/injected_issues_manifest.csv`, `reports/data_quality_log.csv`, `reports/data_quality_summary.csv` | Verified (10 defect categories resolved) |
| **Oracle SQL Star Schema & Queries** | `sql/oracle_schema.sql`, `sql/oracle_load.sql`, `sql/oracle_views.sql`, `sql/oracle_queries.sql` | 8-table star schema + 12 queries (Oracle 19c/21c syntax) |
| **Python KPIs & Static Charts** | `scripts/analyze_data.py`, `reports/kpis.json`, `reports/charts/*.png` | Executed (7 charts generated) |
| **Executed Jupyter Notebook** | `notebooks/Product_Returns_and_Refund_Analysis.ipynb` | Executed end-to-end (16 sections) |
| **Streamlit Interactive Dashboard** | `app/streamlit_app.py`, `.streamlit/config.toml` | Tested (`AppTest` + `HTTP 200` locally) |
| **Power BI Dashboard Package** | `powerbi/measures.dax`, `powerbi/dim_date.csv`, `powerbi/velokart_theme.json`, `powerbi/powerbi_guide.md` | Ready-to-build blueprint + DAX + theme JSON *(Power BI Desktop unavailable locally; no `.pbix` generated)* |
| **Insights & Presentation Outline** | `docs/insights.md`, `docs/presentation_outline.md` | Completed |

---

## 3. Power BI Dashboard Specification (3 Pages)

Because Microsoft Power BI Desktop is not installed in this build environment, all Power BI-ready clean CSV tables (`data/clean/*.csv` + `powerbi/dim_date.csv`), the custom theme (`powerbi/velokart_theme.json`), 21 validated DAX measures (`powerbi/measures.dax`), and the 3-page layout blueprint (`powerbi/powerbi_guide.md`) are committed in the repository:

1. **Page 1 — Executive Overview:** 4 KPI Cards (`Total Delivered Items`, `Outcome Rate (Return Rate %)`, `Total Completed Refund Amount (INR)`, `Net Return Financial Loss (INR)`), Monthly Volume vs. Return Rate trend chart (`Year > Quarter > Month` drill-down), Category Return Rate & Loss breakdown (`category > sub_category` drill-down), Preventable vs. Non-Preventable Donut chart, and Payment Method return rates.
2. **Page 2 — Performance and Drivers:** Customer Segment return rates, Delivery Delay SLA bucket vs. Category breakdown, Top/Bottom Sub-Category ranking, and Return Reason Pareto financial-loss chart.
3. **Page 3 — Segments and Details:** Warehouse & Courier SLA matrix (return rate + avg/median turnaround days), Region & Sales Channel breakdown, Refund Status funnel (`Completed`, `Pending`, `Rejected`), and line-item detail table.
4. **Global Synced Slicers:** Order Date, Product Category, Region, Payment Method, Sales Channel, and Customer Segment.

---

## 4. Computed KPI Snapshot (`reports/kpis.json`)

- **Delivered Order Items:** `16,584` (`18,122` total ordered items)
- **Returned Items:** `3,642` (**21.96%** overall return rate)
- **Gross Delivered Revenue:** `₹79,898,409.78`
- **Completed Refund Payouts:** `₹13,894,562.29` (**17.39%** of gross revenue)
- **Net Return Financial Loss:** `₹14,122,121.99` (includes `₹480,688.47` reverse shipping minus `₹205,030.16` restocking fees)
- **Average / Median Refund:** `₹4,789.58` / `₹3,042.88`
- **Average / Median Refund Turnaround:** `4.69` days / `5.0` days
- **Preventable Return Share:** `80.86%` (`2,945` of `3,642` returns)
- **Refund Approval Rate (Resolved):** `88.82%` (`2,901` Completed, `365` Rejected, `364` Pending)
