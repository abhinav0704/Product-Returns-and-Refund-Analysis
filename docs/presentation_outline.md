# Final Academic Presentation Outline (12-Slide Deck)

**Title:** Product Returns and Refund Analysis for Multi-Channel E-Commerce (`VeloCart Retail Pvt. Ltd.`)  
**Presenter:** Abhinav Yadav — B.Tech 2nd Year (Data Analytics)

---

### Slide 1: Title & Project Identity
- Project Title: **Product Returns and Refund Analysis**
- Presenter: Abhinav Yadav | B.Tech 2nd Year, Data Analytics
- Tech Stack: Python (Pandas, NumPy, Matplotlib, Seaborn, Plotly), Oracle SQL, Jupyter, Power BI (DAX), Streamlit

### Slide 2: Business Context & Problem Statement
- VeloCart Retail Pvt. Ltd. (5 Indian regions, 5 product categories, 3 channels, 24 months: Jan 2024 – Dec 2025).
- Problem: Escalating product returns and refund payouts erode margins while fragmented raw logs prevent root-cause isolation and SLA monitoring.

### Slide 3: Project Objectives & Success Criteria
- Reproducible 7-table relational pipeline (`SEED = 42`) with controlled data-quality defect audit.
- Oracle SQL star schema (`FACT_ORDER_RETURNS`, `FACT_REFUND_TRANSACTIONS`, `DIM_DATE` + 5 dimensions).
- 10+ standardized KPIs, 7 charts, executed notebook, Power BI blueprint, and interactive Streamlit app.

### Slide 4: Data Architecture & Star Schema
- Show `docs/er_diagram.mmd` visual diagram.
- Highlight dual fact grain: Ordered Line Items (`18,122` clean rows) + Refund Transactions (`3,630` clean rows).
- Explain role-playing `DIM_DATE` (`order_date`, `delivery_date`, `return_request_date`, `refund_completed_date`).

### Slide 5: Data Quality Audit & Cleaning Pipeline (`clean_data.py`)
- 10 controlled defect categories injected & logged (`reports/injected_issues_manifest.csv` vs `reports/data_quality_log.csv`):
  - Removed `45` duplicate items & `20` duplicate refunds.
  - Excluded `15` orphan items (`PROD-9999`) & `14` orphan/cascaded refunds.
  - Normalized `114` category/payment/tier labels, `94` mixed flags, `154` non-ISO dates, `56` inverted dates, and `63` impossible numeric values.
  - Preserved `1,019` non-delivered orders and `364` `Pending` refunds with legitimate `NULL`s.

### Slide 6: Executive KPI Snapshot (`reports/kpis.json`)
- Delivered Items: **16,584** | Returned Items: **3,642** | **Return Rate: 21.96%**
- Gross Sales: **₹79,898,409.78** | Completed Refunds: **₹13,894,562.29** (**17.39% of revenue**)
- Net Financial Loss: **₹14,122,121.99** | Median Refund: **₹3,042.88** (Mean: **₹4,789.58**)
- Median Turnaround: **5.0 days** | **Preventable Share: 80.86%**

### Slide 7: Trend & Seasonality Analysis
- Embed `reports/charts/01_monthly_return_trend.png`.
- Highlight July End-of-Season peak (**26.89%** in `2025-07`) and Oct–Nov Festive Sale order surge + Dec pending censoring (`364` pending refunds).

### Slide 8: Volume vs. Financial Value Divergence
- Embed `reports/charts/02_category_distribution.png` & `04_refund_amount_distribution.png`.
- **Apparel & Footwear** drives **42.78%** of return *volume* (**32.59%** rate; `Menswear` **34.87%**).
- **Electronics** drives **49.10%** of net *financial loss* (**₹6,933,270.33**).

### Slide 9: Checkout, Delivery SLA & Courier Drivers
- Embed `reports/charts/03_segment_payment_return_rates.png` & `06_category_delay_heatmap.png`.
- `Cash on Delivery` (**28.82%**) vs. `UPI` (**18.54%**).
- `3+ Days Late` (**29.51%**) vs. `On-Time / Early` (**18.92%**).
- Hub/Courier gap: `QuickHaul` hubs (**25.4%–26.6%**, ~5.6–5.9d TAT) vs. `BlueDart Express` Delhi (**18.62%**, 3.75d TAT).

### Slide 10: Pareto Root-Cause & Concentration Analysis
- Embed `reports/charts/07_pareto_return_reasons_loss.png`.
- Top 4 preventable reasons (`Product Defect`, `Logistics Damage`, `Expectation Mismatch`, `Sizing & Fit`) explain **85.20%** of net loss.
- Top **20%** of returning customers represent **38.39%** of returns; aggregate gender fairness check confirms consistent rejection rates (~10–11% across major groups).

### Slide 11: Interactive BI & Web Deliverables
- Showcase **Streamlit Web App** (`app/streamlit_app.py`: 5 pages, 6 sidebar filters, live KPIs, dynamic insights, CSV export).
- Showcase **Power BI 3-Page Blueprint** & DAX library (`powerbi/measures.dax`, `powerbi/powerbi_guide.md`).

### Slide 12: Recommendations, Limitations & Conclusion
- 5 prioritized actions: Apparel fit guides, Electronics pre-dispatch QC & fragile packaging, UPI/prepaid nudges, carrier SLA reallocation, instant Store Credit + peak QC staffing.
- State synthetic data limitations clearly and conclude with next steps (NLP review mining + A/B testing).
