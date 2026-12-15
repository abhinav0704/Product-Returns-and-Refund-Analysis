# Synthetic Data Generator Logic (`scripts/generate_data.py`)

**Seed:** `SEED = 42` (`numpy.random.default_rng(42)`)  
**Date Range:** `2024-01-01` to `2025-12-31` (24 calendar months)

---

## 1. Entity Volumes

- `customers.csv`: **2,500** customers (`Regular` 50%, `Prime/VIP` 23%, `New` 20%, `Frequent Returner` 7%).
- `products.csv`: **180** SKUs across 5 categories (`Apparel & Footwear`, `Electronics`, `Home & Kitchen`, `Beauty & Personal Care`, `Sports & Fitness`).
- `warehouses.csv`: **10** fulfillment hubs across 5 regions partnered with 5 couriers (`BlueDart Express`, `Delhivery`, `Ecom Express`, `QuickHaul`, `MetroLink`).
- `return_reasons.csv`: **12** standardized return reason codes mapped to 6 categories and 4 fault owners (`Vendor/Catalog`, `Logistics/Courier`, `Warehouse QC`, `Customer`).
- `orders.csv`: **12,000** order headers (`Delivered` 92%, `Cancelled` 5%, `In Transit` 3%).
- `order_items_returns.csv`: **~18,000** ordered line items (1–3 items per order) + 45 injected duplicates.
- `refund_transactions.csv`: 1 transaction per returned line item + 20 injected duplicates.

---

## 2. Seasonality Model

Daily order probability weights incorporate:
1. **Oct 15 – Nov 20 Festive Sale:** `1.55x` order volume multiplier (and higher promotional discounts).
2. **Jun 15 – Jul 15 End-of-Season Sale:** `1.25x` order volume multiplier.
3. **Year-over-Year Growth:** `1.12x` baseline multiplier in `2025` vs `2024`.
4. **Weekend Effect:** `1.10x` multiplier on Saturdays and Sundays.
5. **Post-Sale Return Lag:** Elevated return propensity (`+0.20` log-odds) in `Jul`, `Nov`, and `Dec`.

---

## 3. Return Propensity Driver Formula

For delivered items, return probability follows a logistic function `sigmoid(logit)` where:

```text
logit = -2.35
      + category_shift        (+0.95 Apparel, +0.20 Electronics, +0.05 Sports, -0.10 Home, -0.60 Beauty)
      + payment_shift         (+0.48 Cash on Delivery, -0.12 UPI)
      + delay_effect          (+0.16 * min(delay_days, 8) when delay_days > 0)
      + fragile_courier_risk  (+0.42 when is_fragile=1 and courier in {QuickHaul, MetroLink})
      + discount_impulse      (+0.34 when discount_pct >= 25%, +0.12 when >= 15%)
      + rating_penalty        (+0.62 when avg_rating < 3.5, +0.20 when < 4.0)
      + segment_shift         (+1.15 Frequent Returner, +0.22 New, 0.0 Regular, -0.18 Prime/VIP)
      + seasonal_wave         (+0.20 in Jul, Nov, Dec)
      + Normal(0, 0.35)       (unobserved random noise)
```

---

## 4. Reason, Refund Status, and Turnaround Logic

- **Return Reasons:** Conditionally sampled based on product category (`Sizing & Fit` dominates Apparel), delivery delay / fragility (`Logistics Damage`), low ratings (`Product Defect` / `Expectation Mismatch`), deep discounts (`Buyer Remorse`), and `Frequent Returner` segment (`Policy Abuse Suspected`).
- **Refund Outcomes:**
  - `Completed` (~82–84%): Split between full `Refund Approved` and `Partial Refund` (8%–15% restocking fee). Turnaround SLA depends on payment rail (`UPI`/`Wallet` and `Store Credit` settle faster) and courier partner.
  - `Pending` (~9–10%, higher near late Dec 2025): `refund_completed_date`, `approved_refund_amount`, `refund_turnaround_days`, and `net_financial_loss` remain legitimately `NULL`.
  - `Rejected` (~7–8%, elevated for `Policy Abuse Suspected`): `approved_refund_amount = 0.00`, `refund_completed_date` and `refund_turnaround_days` remain `NULL`, while `net_financial_loss` captures unrecovered `reverse_shipping_cost`.

---

## 5. Controlled Data-Quality Defect Injection

`inject_data_quality_issues()` injects 10 distinct defect patterns (duplicates, missing non-key fields, inconsistent labels, invalid categories, mixed date formats, inverted dates/negative durations, impossible numbers, orphan FKs, mixed boolean flags, and preserved legitimately empty records) and logs exact injected counts to `reports/injected_issues_manifest.csv`.
