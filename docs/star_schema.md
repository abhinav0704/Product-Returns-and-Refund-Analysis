# Star Schema & Relational Database Design (`docs/star_schema.md`)

**Database Target:** Oracle Database 19c / 21c (`sql/oracle_schema.sql`)  
**Visual ER Diagram:** See `docs/er_diagram.mmd` (Mermaid format, renderable in GitHub, VS Code, or Mermaid Live Editor).

---

## 1. Star Schema Architecture Overview

The warehouse uses a **constellation (multi-fact star) schema** centered on two complementary fact tables at distinct analytical grains, surrounded by five conformed dimension tables plus `DIM_ORDER`:

| Table | Role | Grain |
|---|---|---|
| `FACT_ORDER_RETURNS` | **Primary Fact Table** | **1 row per ordered line item** (`order_item_id`) |
| `FACT_REFUND_TRANSACTIONS` | **Secondary Fact Table** | **1 row per refund transaction** (`refund_id`, 1:1 with returned line items) |
| `DIM_DATE` | **Conformed Role-Playing Dimension** | 1 row per calendar day (`2024-01-01` to `2026-01-31`) |
| `DIM_CUSTOMER` | **Dimension** | 1 row per unique customer (`customer_id`) |
| `DIM_PRODUCT` | **Dimension** | 1 row per unique product SKU (`product_id`) |
| `DIM_WAREHOUSE` | **Dimension** | 1 row per fulfillment hub & courier partner (`warehouse_id`) |
| `DIM_RETURN_REASON` | **Dimension** | 1 row per standardized return reason code (`return_reason_id`) |
| `DIM_ORDER` | **Order Header Dimension** | 1 row per order (`order_id`), holding channel, payment method, and discount % |

---

## 2. Role-Playing `DIM_DATE` Relationships

`DIM_DATE` (`date_key` in `YYYYMMDD` integer format) serves multiple business roles via separate foreign keys:
- On `FACT_ORDER_RETURNS`:
  - `order_date_key` -> Order placement calendar date
  - `delivery_date_key` -> Actual delivery calendar date (`NULL` if Cancelled/In Transit)
  - `return_request_date_key` -> Return initiation calendar date (`NULL` if Not Returned)
- On `FACT_REFUND_TRANSACTIONS`:
  - `refund_initiated_date_key` -> Refund workflow initiation date
  - `refund_completed_date_key` -> Refund payout completion date (`NULL` if Pending or Rejected)

---

## 3. Fact-to-Dimension Relationships & Cardinality

- `DIM_CUSTOMER (1) --> (N) FACT_ORDER_RETURNS` (`customer_id`)
- `DIM_PRODUCT (1) --> (N) FACT_ORDER_RETURNS` (`product_id`)
- `DIM_WAREHOUSE (1) --> (N) FACT_ORDER_RETURNS` (`warehouse_id`)
- `DIM_ORDER (1) --> (N) FACT_ORDER_RETURNS` (`order_id`)
- `DIM_RETURN_REASON (0..1) --> (N) FACT_ORDER_RETURNS` (`return_reason_id` nullable when `is_returned = 0`)
- `FACT_ORDER_RETURNS (1) --> (0..1) FACT_REFUND_TRANSACTIONS` (`order_item_id`)
- `DIM_RETURN_REASON (1) --> (N) FACT_REFUND_TRANSACTIONS` (`return_reason_id`)

---

## 4. Draw.io Diagram Recreation Instructions

If you want to export an interactive `.drawio` or PNG diagram for academic submission:
1. Open [app.diagrams.net](https://app.diagrams.net/).
2. Click **Arrange -> Insert -> Advanced -> Mermaid...** (or paste `docs/er_diagram.mmd` directly into Mermaid Live Editor and export SVG/PNG).
3. Alternatively, arrange `FACT_ORDER_RETURNS` and `FACT_REFUND_TRANSACTIONS` in the center with `DIM_DATE` at top, `DIM_PRODUCT` and `DIM_RETURN_REASON` on the right, and `DIM_CUSTOMER`, `DIM_ORDER`, and `DIM_WAREHOUSE` on the left, using crow's-foot notation (`1` to `0..*`).
4. Export as `docs/er_diagram.png` at 2x resolution for inclusion in slides and README.
