"""
Automated Data Cleaning & Validation Pipeline (Pandas)
Project: Product Returns and Refund Analysis (VeloCart Retail Pvt. Ltd.)
Author: Abhinav Yadav

Reads raw CSVs from data/raw/, performs standardized audit checks and repairs
without silent deletion, preserves legitimately empty pending/cancelled records,
enforces referential integrity across all 7 tables, writes cleaned CSVs to
data/clean/, and outputs reports/data_quality_log.csv + reports/data_quality_summary.csv.
"""

from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
CLEAN_DIR = BASE_DIR / "data" / "clean"
REPORTS_DIR = BASE_DIR / "reports"


def parse_mixed_dates(series: pd.Series) -> tuple[pd.Series, int]:
    """
    Parse ISO (YYYY-MM-DD) and non-ISO date strings (DD/MM/YYYY, MM-DD-YYYY, DD-Mon-YYYY)
    to ISO YYYY-MM-DD strings while preserving genuine nulls.
    Returns (cleaned_series, non_iso_count_fixed).
    """
    non_null = series.dropna().astype(str).str.strip()
    iso_mask = non_null.str.match(r"^\d{4}-\d{2}-\d{2}$")
    non_iso_count = int((~iso_mask).sum())

    parsed = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    for idx, val in series.items():
        if pd.isna(val) or str(val).strip() == "":
            continue
        s = str(val).strip()
        dt = pd.NaT
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y", "%d-%b-%Y"):
            try:
                dt = pd.to_datetime(s, format=fmt)
                break
            except (ValueError, TypeError):
                continue
        if pd.isna(dt):
            dt = pd.to_datetime(s, errors="coerce")
        parsed.loc[idx] = dt

    return parsed, non_iso_count


def standardize_flag(series: pd.Series, allow_null: bool = False) -> tuple[pd.Series, int]:
    """
    Standardize mixed boolean flag encodings (Y/N/Yes/No/True/False/1/0)
    to integer 1/0 (using nullable Int64 when allow_null=True).
    """
    mapping = {
        "1": 1, "1.0": 1, "y": 1, "yes": 1, "true": 1, "t": 1,
        "0": 0, "0.0": 0, "n": 0, "no": 0, "false": 0, "f": 0,
    }
    changed = 0
    out = []
    for val in series:
        if pd.isna(val) or str(val).strip() == "":
            out.append(pd.NA if allow_null else 0)
            continue
        raw = str(val).strip()
        low = raw.lower()
        mapped = mapping.get(low, pd.NA)
        if raw not in ("0", "1", "0.0", "1.0") and pd.notna(mapped):
            changed += 1
        out.append(mapped)

    dtype = "Int64" if allow_null else "int64"
    return pd.Series(out, index=series.index, dtype=dtype), changed


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    log_rows = []
    summary_rows = []

    def add_log(table: str, issue: str, rule: str, rows_affected: int) -> None:
        log_rows.append(
            {
                "table_name": table,
                "issue": issue,
                "rule_applied": rule,
                "rows_affected": int(rows_affected),
            }
        )

    # ------------------------------------------------------------------
    # 1. Load Raw Tables
    # ------------------------------------------------------------------
    customers = pd.read_csv(RAW_DIR / "customers.csv")
    products = pd.read_csv(RAW_DIR / "products.csv")
    warehouses = pd.read_csv(RAW_DIR / "warehouses.csv")
    reasons = pd.read_csv(RAW_DIR / "return_reasons.csv")
    orders = pd.read_csv(RAW_DIR / "orders.csv")
    items = pd.read_csv(RAW_DIR / "order_items_returns.csv", dtype={"is_returned": object})
    refunds = pd.read_csv(RAW_DIR / "refund_transactions.csv")

    raw_counts = {
        "customers": len(customers),
        "products": len(products),
        "warehouses": len(warehouses),
        "return_reasons": len(reasons),
        "orders": len(orders),
        "order_items_returns": len(items),
        "refund_transactions": len(refunds),
    }

    # ------------------------------------------------------------------
    # 2. Clean CUSTOMERS
    # ------------------------------------------------------------------
    cust_missing_before = int(customers.isna().sum().sum())
    # Standardize city_tier whitespace/hyphens/case
    tier_raw = customers["city_tier"].copy()
    customers["city_tier"] = (
        customers["city_tier"]
        .astype(str)
        .str.strip()
        .str.replace("-", " ", regex=False)
        .str.title()
    )
    customers.loc[tier_raw.isna(), "city_tier"] = np.nan
    tier_fixed = int(((tier_raw.notna()) & (customers["city_tier"] != tier_raw)).sum())
    if tier_fixed:
        add_log("customers", "inconsistent_category_labels", "Standardized city_tier casing/hyphens (e.g. tier-1 -> Tier 1)", tier_fixed)

    # Missing city_tier -> 'Unknown' (kept separate from valid tiers)
    missing_tier = int(customers["city_tier"].isna().sum())
    if missing_tier:
        customers["city_tier"] = customers["city_tier"].fillna("Unknown")
        add_log("customers", "missing_non_key_fields", "Filled missing city_tier with 'Unknown'", missing_tier)

    # Invalid region -> 'Unknown'
    valid_regions = {"North", "South", "East", "West", "Central"}
    inv_reg_mask = ~customers["region"].isin(valid_regions)
    inv_reg_cnt = int(inv_reg_mask.sum())
    if inv_reg_cnt:
        customers.loc[inv_reg_mask, "region"] = "Unknown"
        add_log("customers", "invalid_categorical_values", "Replaced invalid region values (e.g. Mars) with 'Unknown'", inv_reg_cnt)

    signup_dt, _ = parse_mixed_dates(customers["signup_date"])
    customers["signup_date"] = signup_dt.dt.strftime("%Y-%m-%d")

    summary_rows.append({
        "table_name": "customers",
        "original_rows": raw_counts["customers"],
        "cleaned_rows": len(customers),
        "duplicates_removed": 0,
        "missing_values_detected": cust_missing_before,
        "invalid_values_corrected": tier_fixed + inv_reg_cnt,
        "records_excluded": 0,
        "exclusion_reason": "None",
    })

    # ------------------------------------------------------------------
    # 3. Clean PRODUCTS
    # ------------------------------------------------------------------
    prod_missing_before = int(products.isna().sum().sum())

    # Standardize category labels
    cat_raw = products["category"].astype(str)
    cat_cleaned = (
        cat_raw.str.strip()
        .str.replace(r"\s+", " ", regex=True)
        .str.replace(" and ", " & ", case=False, regex=False)
        .str.replace("Electronix", "Electronics", case=False, regex=False)
        .str.title()
        .str.replace("And", "&", regex=False)
    )
    # Exact canonical casing for Beauty & Personal Care / Home & Kitchen / Sports & Fitness / Apparel & Footwear
    canonical_cats = {
        "apparel & footwear": "Apparel & Footwear",
        "electronics": "Electronics",
        "home & kitchen": "Home & Kitchen",
        "beauty & personal care": "Beauty & Personal Care",
        "sports & fitness": "Sports & Fitness",
    }
    products["category"] = cat_cleaned.str.lower().map(canonical_cats).fillna(cat_cleaned)
    cat_fixed = int((products["category"] != cat_raw).sum())
    if cat_fixed:
        add_log("products", "inconsistent_category_labels", "Normalized category whitespace, '&' vs 'and', typos, and casing", cat_fixed)

    # Fix impossible unit_price <= 0 using unit_cost * 1.65 (documented markup fallback)
    bad_price_mask = products["unit_price"].isna() | (products["unit_price"] <= 0)
    bad_price_cnt = int(bad_price_mask.sum())
    if bad_price_cnt:
        products.loc[bad_price_mask, "unit_price"] = (products.loc[bad_price_mask, "unit_cost"] * 1.65).round(2)
        add_log("products", "impossible_numeric_values", "Replaced unit_price <= 0 with unit_cost * 1.65 fallback", bad_price_cnt)

    # Fix missing or out-of-range avg_rating (<1 or >5) using category median
    bad_rate_mask = products["avg_rating"].isna() | (products["avg_rating"] < 1.0) | (products["avg_rating"] > 5.0)
    missing_rate_cnt = int(products["avg_rating"].isna().sum())
    oor_rate_cnt = int((products["avg_rating"].notna() & ((products["avg_rating"] < 1.0) | (products["avg_rating"] > 5.0))).sum())
    if missing_rate_cnt:
        add_log("products", "missing_non_key_fields", "Imputed missing avg_rating with category median", missing_rate_cnt)
    if oor_rate_cnt:
        add_log("products", "impossible_numeric_values", "Imputed out-of-range avg_rating (>5 or <1) with category median", oor_rate_cnt)

    valid_ratings = products.loc[~bad_rate_mask]
    cat_med_rating = valid_ratings.groupby("category")["avg_rating"].median().round(2).to_dict()
    for idx in products.index[bad_rate_mask]:
        c = products.loc[idx, "category"]
        products.loc[idx, "avg_rating"] = cat_med_rating.get(c, 4.0)

    # Standardize is_fragile flags
    products["is_fragile"], fragile_fixed = standardize_flag(products["is_fragile"], allow_null=False)
    if fragile_fixed:
        add_log("products", "inconsistent_flag_encodings", "Standardized is_fragile Y/N/Yes/No/True/False to 1/0", fragile_fixed)

    summary_rows.append({
        "table_name": "products",
        "original_rows": raw_counts["products"],
        "cleaned_rows": len(products),
        "duplicates_removed": 0,
        "missing_values_detected": prod_missing_before,
        "invalid_values_corrected": cat_fixed + bad_price_cnt + oor_rate_cnt + fragile_fixed,
        "records_excluded": 0,
        "exclusion_reason": "None",
    })

    # ------------------------------------------------------------------
    # 4. Clean WAREHOUSES & RETURN_REASONS
    # ------------------------------------------------------------------
    reasons["is_preventable"], prev_fixed = standardize_flag(reasons["is_preventable"], allow_null=False)
    if prev_fixed:
        add_log("return_reasons", "inconsistent_flag_encodings", "Standardized is_preventable Y/N flags to 1/0", prev_fixed)

    summary_rows.append({
        "table_name": "warehouses",
        "original_rows": raw_counts["warehouses"],
        "cleaned_rows": len(warehouses),
        "duplicates_removed": 0,
        "missing_values_detected": int(warehouses.isna().sum().sum()),
        "invalid_values_corrected": 0,
        "records_excluded": 0,
        "exclusion_reason": "None",
    })
    summary_rows.append({
        "table_name": "return_reasons",
        "original_rows": raw_counts["return_reasons"],
        "cleaned_rows": len(reasons),
        "duplicates_removed": 0,
        "missing_values_detected": int(reasons.isna().sum().sum()),
        "invalid_values_corrected": prev_fixed,
        "records_excluded": 0,
        "exclusion_reason": "None",
    })

    # ------------------------------------------------------------------
    # 5. Clean ORDERS
    # ------------------------------------------------------------------
    ord_missing_before = int(orders["sales_channel"].isna().sum())
    legit_ord_null_delivery = int(orders["order_status"].isin(["Cancelled", "In Transit"]).sum())

    # Standardize payment_method
    pay_raw = orders["payment_method"].astype(str)
    pay_clean = pay_raw.str.strip().str.replace("_", " ", regex=False).str.lower()
    pay_map = {
        "cod": "Cash on Delivery",
        "cash on delivery": "Cash on Delivery",
        "upi": "UPI",
        "credit card": "Credit Card",
        "debit card": "Debit Card",
        "wallet": "Wallet",
        "cryptocurrency": "Unknown",
    }
    orders["payment_method"] = pay_clean.map(pay_map).fillna("Unknown")
    pay_label_fixed = int(((pay_raw != orders["payment_method"]) & (orders["payment_method"] != "Unknown")).sum())
    inv_pay_cnt = int((pay_clean == "cryptocurrency").sum())
    if pay_label_fixed:
        add_log("orders", "inconsistent_category_labels", "Normalized payment_method casing/underscores/abbreviations (cod -> Cash on Delivery)", pay_label_fixed)
    if inv_pay_cnt:
        add_log("orders", "invalid_categorical_values", "Replaced invalid payment_method ('Cryptocurrency') with 'Unknown'", inv_pay_cnt)

    # Missing & invalid sales_channel
    if ord_missing_before:
        orders["sales_channel"] = orders["sales_channel"].fillna("Unknown")
        add_log("orders", "missing_non_key_fields", "Filled missing sales_channel with 'Unknown'", ord_missing_before)
    valid_channels = {"Mobile App", "Website", "Marketplace", "Unknown"}
    inv_chan_mask = ~orders["sales_channel"].isin(valid_channels)
    inv_chan_cnt = int(inv_chan_mask.sum())
    if inv_chan_cnt:
        orders.loc[inv_chan_mask, "sales_channel"] = "Unknown"
        add_log("orders", "invalid_categorical_values", "Replaced invalid sales_channel ('Unknown_Channel') with 'Unknown'", inv_chan_cnt)

    # Parse mixed order_date, promised_delivery_date, actual_delivery_date
    odate_dt, ord_date_fmt_fixed = parse_mixed_dates(orders["order_date"])
    pdate_dt, _ = parse_mixed_dates(orders["promised_delivery_date"])
    adate_dt, _ = parse_mixed_dates(orders["actual_delivery_date"])
    if ord_date_fmt_fixed:
        add_log("orders", "incorrect_date_formats", "Converted mixed DD/MM/YYYY, MM-DD-YYYY, DD-Mon-YYYY order_date to ISO YYYY-MM-DD", ord_date_fmt_fixed)

    # Fix inverted delivery date (actual_delivery_date < order_date) -> set to promised_delivery_date
    inv_deliv_mask = adate_dt.notna() & (adate_dt < odate_dt)
    inv_deliv_cnt = int(inv_deliv_mask.sum())
    if inv_deliv_cnt:
        adate_dt.loc[inv_deliv_mask] = pdate_dt.loc[inv_deliv_mask]
        add_log("orders", "negative_durations_inverted_dates", "Corrected actual_delivery_date < order_date to promised_delivery_date", inv_deliv_cnt)

    orders["order_date"] = odate_dt.dt.strftime("%Y-%m-%d")
    orders["promised_delivery_date"] = pdate_dt.dt.strftime("%Y-%m-%d")
    orders["actual_delivery_date"] = adate_dt.dt.strftime("%Y-%m-%d")
    add_log("orders", "legitimately_empty_values_preserved", "Preserved NULL actual_delivery_date for Cancelled and In Transit orders", legit_ord_null_delivery)

    summary_rows.append({
        "table_name": "orders",
        "original_rows": raw_counts["orders"],
        "cleaned_rows": len(orders),
        "duplicates_removed": 0,
        "missing_values_detected": ord_missing_before,
        "invalid_values_corrected": pay_label_fixed + inv_pay_cnt + inv_chan_cnt + ord_date_fmt_fixed + inv_deliv_cnt,
        "records_excluded": 0,
        "exclusion_reason": "None",
    })

    # ------------------------------------------------------------------
    # 6. Clean ORDER_ITEMS_RETURNS (Main Fact Table)
    # ------------------------------------------------------------------
    # Deduplicate by order_item_id keeping first canonical record
    dup_items_cnt = int(items.duplicated(subset=["order_item_id"], keep="first").sum())
    if dup_items_cnt:
        items = items.drop_duplicates(subset=["order_item_id"], keep="first").reset_index(drop=True)
        add_log("order_items_returns", "duplicate_order_items", "Removed exact duplicate order_item_id rows (keep='first')", dup_items_cnt)

    # Enforce FK referential integrity against products, orders, customers, warehouses
    valid_prod_ids = set(products["product_id"])
    valid_ord_ids = set(orders["order_id"])
    valid_cust_ids = set(customers["customer_id"])
    valid_wh_ids = set(warehouses["warehouse_id"])
    orphan_item_mask = (
        ~items["product_id"].isin(valid_prod_ids)
        | ~items["order_id"].isin(valid_ord_ids)
        | ~items["customer_id"].isin(valid_cust_ids)
        | ~items["warehouse_id"].isin(valid_wh_ids)
    )
    orphan_items_cnt = int(orphan_item_mask.sum())
    excluded_item_ids = set(items.loc[orphan_item_mask, "order_item_id"])
    if orphan_items_cnt:
        items = items.loc[~orphan_item_mask].reset_index(drop=True)
        add_log("order_items_returns", "orphan_foreign_keys", "Excluded rows with unresolved orphan foreign keys (e.g., PROD-9999) to preserve referential integrity", orphan_items_cnt)

    # Standardize is_returned flag while keeping NaN for non-delivered orders
    items["is_returned"], ret_flag_fixed = standardize_flag(items["is_returned"], allow_null=True)
    if ret_flag_fixed:
        add_log("order_items_returns", "inconsistent_flag_encodings", "Standardized is_returned Y/N/Yes/No/True/False flags to 1/0 (preserving NULL for non-delivered)", ret_flag_fixed)

    # Parse mixed order_date, delivery_date, return_request_date
    item_odate_dt, item_date_fmt_fixed = parse_mixed_dates(items["order_date"])
    item_ddate_dt, _ = parse_mixed_dates(items["delivery_date"])
    item_rdate_dt, _ = parse_mixed_dates(items["return_request_date"])
    if item_date_fmt_fixed:
        add_log("order_items_returns", "incorrect_date_formats", "Normalized mixed order_date formats to ISO YYYY-MM-DD", item_date_fmt_fixed)

    # Fix inverted return_request_date < delivery_date (negative days_to_return)
    inv_ret_date_mask = item_rdate_dt.notna() & item_ddate_dt.notna() & (item_rdate_dt < item_ddate_dt)
    inv_ret_date_cnt = int(inv_ret_date_mask.sum())
    if inv_ret_date_cnt:
        # Cross-check refund_initiated_date from refunds where available
        ref_init_map = refunds.drop_duplicates("order_item_id").set_index("order_item_id")["refund_initiated_date"].to_dict()
        for idx in items.index[inv_ret_date_mask]:
            oid = items.loc[idx, "order_item_id"]
            cand_raw = ref_init_map.get(oid)
            cand_dt = pd.to_datetime(cand_raw, format="mixed", errors="coerce") if pd.notna(cand_raw) else pd.NaT
            if pd.notna(cand_dt) and cand_dt >= item_ddate_dt.loc[idx]:
                item_rdate_dt.loc[idx] = cand_dt
            else:
                item_rdate_dt.loc[idx] = item_ddate_dt.loc[idx] + pd.Timedelta(days=3)
            items.loc[idx, "days_to_return"] = int((item_rdate_dt.loc[idx] - item_ddate_dt.loc[idx]).days)
        add_log("order_items_returns", "negative_durations_inverted_dates", "Corrected return_request_date < delivery_date using refund_initiated_date / +3d fallback and recomputed days_to_return", inv_ret_date_cnt)

    items["order_date"] = item_odate_dt.dt.strftime("%Y-%m-%d")
    items["delivery_date"] = item_ddate_dt.dt.strftime("%Y-%m-%d")
    items["return_request_date"] = item_rdate_dt.dt.strftime("%Y-%m-%d")

    # Fix impossible numeric quantity (<=0 or >20) and negative net_sales_amount
    prod_price_map = products.set_index("product_id")["unit_price"].to_dict()
    prod_cost_map = products.set_index("product_id")["unit_cost"].to_dict()
    bad_qty_mask = items["quantity"].isna() | (items["quantity"] <= 0) | (items["quantity"] > 20)
    bad_qty_cnt = int(bad_qty_mask.sum())
    if bad_qty_cnt:
        for idx in items.index[bad_qty_mask]:
            uprice = prod_price_map[items.loc[idx, "product_id"]]
            recomputed_qty = max(1, int(round(float(items.loc[idx, "gross_sales_amount"]) / uprice)))
            items.loc[idx, "quantity"] = recomputed_qty
        add_log("order_items_returns", "impossible_numeric_values", "Recovered invalid quantity (<=0 or 999) from gross_sales_amount / unit_price", bad_qty_cnt)

    bad_net_mask = items["net_sales_amount"].isna() | (items["net_sales_amount"] <= 0)
    bad_net_cnt = int(bad_net_mask.sum())
    if bad_net_cnt:
        items.loc[bad_net_mask, "net_sales_amount"] = (
            items.loc[bad_net_mask, "gross_sales_amount"] - items.loc[bad_net_mask, "discount_amount"]
        ).round(2)
        add_log("order_items_returns", "impossible_numeric_values", "Recomputed negative net_sales_amount as gross_sales_amount - discount_amount", bad_net_cnt)

    summary_rows.append({
        "table_name": "order_items_returns",
        "original_rows": raw_counts["order_items_returns"],
        "cleaned_rows": len(items),
        "duplicates_removed": dup_items_cnt,
        "missing_values_detected": 0,
        "invalid_values_corrected": ret_flag_fixed + item_date_fmt_fixed + inv_ret_date_cnt + bad_qty_cnt + bad_net_cnt,
        "records_excluded": orphan_items_cnt,
        "exclusion_reason": "Orphan FK (e.g., PROD-9999)",
    })

    # ------------------------------------------------------------------
    # 7. Clean REFUND_TRANSACTIONS (Secondary Fact Table)
    # ------------------------------------------------------------------
    ref_missing_method = int(refunds["refund_method"].isna().sum())

    dup_ref_cnt = int(refunds.duplicated(subset=["refund_id"], keep="first").sum())
    if dup_ref_cnt:
        refunds = refunds.drop_duplicates(subset=["refund_id"], keep="first").reset_index(drop=True)
        add_log("refund_transactions", "duplicate_refund_transactions", "Removed exact duplicate refund_id rows (keep='first')", dup_ref_cnt)

    # Enforce FK referential integrity against cleaned items
    valid_item_ids = set(items["order_item_id"])
    orphan_ref_mask = ~refunds["order_item_id"].isin(valid_item_ids)
    orphan_ref_cnt = int(orphan_ref_mask.sum())
    if orphan_ref_cnt:
        refunds = refunds.loc[~orphan_ref_mask].reset_index(drop=True)
        add_log("refund_transactions", "orphan_foreign_keys", "Excluded refund rows referencing missing/excluded order_item_id (e.g., ITEM-999999)", orphan_ref_cnt)

    if ref_missing_method:
        refunds["refund_method"] = refunds["refund_method"].fillna("Unknown")
        add_log("refund_transactions", "missing_non_key_fields", "Filled missing refund_method with 'Unknown'", ref_missing_method)

    ref_init_dt, ref_date_fmt_fixed = parse_mixed_dates(refunds["refund_initiated_date"])
    ref_comp_dt, _ = parse_mixed_dates(refunds["refund_completed_date"])
    if ref_date_fmt_fixed:
        add_log("refund_transactions", "incorrect_date_formats", "Normalized mixed refund_initiated_date formats to ISO YYYY-MM-DD", ref_date_fmt_fixed)

    # Fix inverted refund_completed_date < refund_initiated_date
    inv_ref_dt_mask = ref_comp_dt.notna() & (ref_comp_dt < ref_init_dt)
    inv_ref_dt_cnt = int(inv_ref_dt_mask.sum())
    valid_tat = refunds.loc[(refunds["refund_status"] == "Completed") & (refunds["refund_turnaround_days"] >= 0), "refund_turnaround_days"]
    median_tat = int(round(valid_tat.median())) if len(valid_tat) else 4
    if inv_ref_dt_cnt:
        ref_comp_dt.loc[inv_ref_dt_mask] = ref_init_dt.loc[inv_ref_dt_mask] + pd.Timedelta(days=median_tat)
        refunds.loc[inv_ref_dt_mask, "refund_turnaround_days"] = median_tat
        add_log("refund_transactions", "negative_durations_inverted_dates", f"Corrected refund_completed_date < refund_initiated_date using +{median_tat}d median turnaround", inv_ref_dt_cnt)

    refunds["refund_initiated_date"] = ref_init_dt.dt.strftime("%Y-%m-%d")
    refunds["refund_completed_date"] = ref_comp_dt.dt.strftime("%Y-%m-%d")

    # Fix impossible approved_refund_amount (<0 or > requested_refund_amount) for Completed refunds
    bad_app_mask = (refunds["refund_status"] == "Completed") & (
        refunds["approved_refund_amount"].isna()
        | (refunds["approved_refund_amount"] < 0)
        | (refunds["approved_refund_amount"] > refunds["requested_refund_amount"] + 0.01)
    )
    bad_app_cnt = int(bad_app_mask.sum())
    if bad_app_cnt:
        refunds.loc[bad_app_mask, "approved_refund_amount"] = (
            refunds.loc[bad_app_mask, "requested_refund_amount"] - refunds.loc[bad_app_mask, "restocking_fee"]
        ).round(2)
        refunds.loc[bad_app_mask, "net_financial_loss"] = (
            refunds.loc[bad_app_mask, "approved_refund_amount"]
            + refunds.loc[bad_app_mask, "reverse_shipping_cost"]
            - refunds.loc[bad_app_mask, "restocking_fee"]
        ).round(2)
        add_log("refund_transactions", "impossible_numeric_values", "Recomputed invalid approved_refund_amount (<0 or >requested) as requested_refund_amount - restocking_fee", bad_app_cnt)

    legit_pending_refs = int((refunds["refund_status"] == "Pending").sum())
    add_log("refund_transactions", "legitimately_empty_values_preserved", "Preserved NULL completion/approved/turnaround/loss fields for Pending refunds", legit_pending_refs)

    summary_rows.append({
        "table_name": "refund_transactions",
        "original_rows": raw_counts["refund_transactions"],
        "cleaned_rows": len(refunds),
        "duplicates_removed": dup_ref_cnt,
        "missing_values_detected": ref_missing_method,
        "invalid_values_corrected": ref_date_fmt_fixed + inv_ref_dt_cnt + bad_app_cnt,
        "records_excluded": orphan_ref_cnt,
        "exclusion_reason": "Orphan FK (ITEM-999999 or cascaded from excluded item)",
    })

    # ------------------------------------------------------------------
    # 8. Write Cleaned Tables & Data Quality Logs
    # ------------------------------------------------------------------
    cleaned_tables = {
        "customers": customers,
        "products": products,
        "warehouses": warehouses,
        "return_reasons": reasons,
        "orders": orders,
        "order_items_returns": items,
        "refund_transactions": refunds,
    }
    for name, df in cleaned_tables.items():
        out_path = CLEAN_DIR / f"{name}.csv"
        df.to_csv(out_path, index=False)
        print(f"Cleaned {out_path.relative_to(BASE_DIR)} -> {len(df):,} rows")

    log_df = pd.DataFrame(log_rows)
    log_df.to_csv(REPORTS_DIR / "data_quality_log.csv", index=False)

    summary_df = pd.DataFrame(summary_rows)
    summary_df.to_csv(REPORTS_DIR / "data_quality_summary.csv", index=False)
    print("\nData Quality Summary:")
    print(summary_df.to_string(index=False))


if __name__ == "__main__":
    main()
