"""
Synthetic Data Generator for Product Returns and Refund Analysis
Organization: VeloCart Retail Pvt. Ltd. (Synthetic E-Commerce Reverse Logistics)
Author: Abhinav Yadav

Generates 7 interconnected CSV datasets in data/raw/ spanning 24 months (2024-01-01 to 2025-12-31),
models realistic return propensity drivers + seasonality + noise, injects 10 controlled
data-quality defects (plus legitimately empty open/pending/cancelled fields), and writes
reports/injected_issues_manifest.csv for cleaning audit verification.
"""

from pathlib import Path
import numpy as np
import pandas as pd

# ==============================================================================
# CONFIGURATION (Fixed seed and reproducible parameters)
# ==============================================================================
SEED = 42
START_DATE = pd.Timestamp("2024-01-01")
END_DATE = pd.Timestamp("2025-12-31")

N_CUSTOMERS = 2500
N_PRODUCTS = 180
N_ORDERS = 12000  # Generates ~18,000 order_items_returns rows (avg ~1.5 items/order)

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
REPORTS_DIR = BASE_DIR / "reports"


def ensure_directories() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def generate_customers(rng: np.random.Generator) -> pd.DataFrame:
    customer_ids = [f"CUST-{i:05d}" for i in range(1, N_CUSTOMERS + 1)]
    segments = rng.choice(
        ["Regular", "Prime/VIP", "New", "Frequent Returner"],
        size=N_CUSTOMERS,
        p=[0.50, 0.23, 0.20, 0.07],
    )
    regions = rng.choice(
        ["North", "South", "East", "West", "Central"],
        size=N_CUSTOMERS,
        p=[0.26, 0.25, 0.15, 0.24, 0.10],
    )
    city_tiers = rng.choice(["Tier 1", "Tier 2", "Tier 3"], size=N_CUSTOMERS, p=[0.46, 0.34, 0.20])
    age_groups = rng.choice(
        ["18-24", "25-34", "35-44", "45-54", "55+"],
        size=N_CUSTOMERS,
        p=[0.22, 0.38, 0.23, 0.11, 0.06],
    )
    genders = rng.choice(
        ["Female", "Male", "Non-Binary", "Prefer Not to Say"],
        size=N_CUSTOMERS,
        p=[0.48, 0.48, 0.02, 0.02],
    )

    signup_start = pd.Timestamp("2021-01-01")
    signup_days_span = (END_DATE - signup_start).days
    signup_offsets = rng.integers(0, signup_days_span, size=N_CUSTOMERS)
    signup_dates = [signup_start + pd.Timedelta(days=int(d)) for d in signup_offsets]
    # New customers should have shorter tenure
    for idx, seg in enumerate(segments):
        if seg == "New":
            recent_offset = int(rng.integers(0, 180))
            signup_dates[idx] = END_DATE - pd.Timedelta(days=recent_offset)

    tenure_months = [
        max(0, (END_DATE.year - d.year) * 12 + (END_DATE.month - d.month)) for d in signup_dates
    ]

    return pd.DataFrame(
        {
            "customer_id": customer_ids,
            "customer_segment": segments,
            "region": regions,
            "city_tier": city_tiers,
            "age_group": age_groups,
            "gender": genders,
            "signup_date": [d.strftime("%Y-%m-%d") for d in signup_dates],
            "account_tenure_months": tenure_months,
        }
    )


def generate_products(rng: np.random.Generator) -> pd.DataFrame:
    catalog_spec = {
        "Apparel & Footwear": {
            "subs": ["Menswear", "Womenswear", "Footwear", "Ethnic Wear"],
            "brands": ["UrbanStride", "VastraCraft", "KalaWeave", "SoleCraft"],
            "price_range": (599, 4499),
            "fragile_prob": 0.03,
            "window": 14,
            "weight": 0.32,
        },
        "Electronics": {
            "subs": ["Audio & Wearables", "Mobile Accessories", "Smart Home"],
            "brands": ["VoltEdge", "SonicPulse", "NovaTech"],
            "price_range": (899, 18999),
            "fragile_prob": 0.65,
            "window": 10,
            "weight": 0.22,
        },
        "Home & Kitchen": {
            "subs": ["Cookware", "Storage & Decor", "Small Appliances"],
            "brands": ["CasaNest", "ChefAura", "LoomHome"],
            "price_range": (399, 7499),
            "fragile_prob": 0.45,
            "window": 14,
            "weight": 0.20,
        },
        "Beauty & Personal Care": {
            "subs": ["Skincare", "Haircare", "Grooming"],
            "brands": ["PureBotanics", "GlowLab", "VedaCare"],
            "price_range": (249, 2499),
            "fragile_prob": 0.20,
            "window": 7,
            "weight": 0.14,
        },
        "Sports & Fitness": {
            "subs": ["Activewear", "Home Gym", "Outdoor Gear"],
            "brands": ["ApexFit", "TrailPeak", "FlexCore"],
            "price_range": (499, 8999),
            "fragile_prob": 0.15,
            "window": 30,
            "weight": 0.12,
        },
    }

    categories = list(catalog_spec.keys())
    cat_weights = [catalog_spec[c]["weight"] for c in categories]

    rows = []
    adjectives = ["Classic", "Pro", "Essential", "Signature", "Ultra", "Eco", "Prime", "Active"]
    for i in range(1, N_PRODUCTS + 1):
        cat = rng.choice(categories, p=cat_weights)
        spec = catalog_spec[cat]
        sub = rng.choice(spec["subs"])
        brand = rng.choice(spec["brands"])
        adj = rng.choice(adjectives)
        unit_price = round(float(rng.uniform(*spec["price_range"])), 2)
        margin_ratio = float(rng.uniform(0.45, 0.72))
        unit_cost = round(unit_price * margin_ratio, 2)
        avg_rating = round(float(np.clip(rng.normal(4.05, 0.55), 1.8, 4.95)), 2)
        is_fragile = int(rng.random() < spec["fragile_prob"])
        sku_prefix = "".join(w[0] for w in cat.split()[:2]).upper()

        rows.append(
            {
                "product_id": f"PROD-{i:04d}",
                "sku_code": f"SKU-{sku_prefix}-{i:03d}",
                "product_name": f"{brand} {adj} {sub} #{i:02d}",
                "category": cat,
                "sub_category": sub,
                "brand": brand,
                "unit_price": unit_price,
                "unit_cost": unit_cost,
                "avg_rating": avg_rating,
                "is_fragile": is_fragile,
                "return_window_days": spec["window"],
            }
        )
    return pd.DataFrame(rows)


def generate_warehouses() -> pd.DataFrame:
    data = [
        ("WH-01", "Delhi NCR Kundli Hub", "North", "BlueDart Express", 18, 520),
        ("WH-02", "Jaipur Logistics Park", "North", "QuickHaul", 30, 280),
        ("WH-03", "Bengaluru Hoskote FC", "South", "Delhivery", 18, 600),
        ("WH-04", "Chennai Sriperumbudur FC", "South", "Ecom Express", 24, 410),
        ("WH-05", "Mumbai Bhiwandi Hub", "West", "BlueDart Express", 16, 650),
        ("WH-06", "Ahmedabad Sanand FC", "West", "MetroLink", 28, 320),
        ("WH-07", "Kolkata Dankuni Hub", "East", "Ecom Express", 26, 360),
        ("WH-08", "Bhubaneswar Fulfilment FC", "East", "QuickHaul", 36, 240),
        ("WH-09", "Indore Pithampur FC", "Central", "Delhivery", 24, 310),
        ("WH-10", "Nagpur MIHAN Hub", "Central", "MetroLink", 32, 270),
    ]
    return pd.DataFrame(
        data,
        columns=[
            "warehouse_id",
            "warehouse_name",
            "region",
            "courier_partner",
            "dispatch_sla_hours",
            "qc_capacity_daily",
        ],
    )


def generate_return_reasons() -> pd.DataFrame:
    data = [
        ("RSN-01", "SIZE_TOO_SMALL", "Sizing & Fit", "Item runs smaller than published size chart", 1, "Vendor/Catalog"),
        ("RSN-02", "SIZE_TOO_LARGE", "Sizing & Fit", "Item runs larger or looser than expected fit", 1, "Vendor/Catalog"),
        ("RSN-03", "COLOR_STYLE_DIFF", "Expectation Mismatch", "Product color or finish differs from listing photos", 1, "Vendor/Catalog"),
        ("RSN-04", "SPEC_MISMATCH", "Expectation Mismatch", "Features or dimensions did not match catalog description", 1, "Vendor/Catalog"),
        ("RSN-05", "DEFECTIVE_ITEM", "Product Defect", "Item arrived non-functional or with manufacturing fault", 1, "Vendor/Catalog"),
        ("RSN-06", "MISSING_PARTS", "Product Defect", "Accessories or components missing from sealed package", 1, "Warehouse QC"),
        ("RSN-07", "TRANSIT_DAMAGE", "Logistics Damage", "Outer box crushed or product broken during shipping", 1, "Logistics/Courier"),
        ("RSN-08", "LATE_DELIVERY_REFUSED", "Logistics Damage", "Delivered well past promised SLA; customer refused/returned", 1, "Logistics/Courier"),
        ("RSN-09", "WRONG_ITEM_SENT", "Product Defect", "Incorrect SKU or variant packed at fulfillment hub", 1, "Warehouse QC"),
        ("RSN-10", "NO_LONGER_NEEDED", "Buyer Remorse", "Customer changed mind or found alternative locally", 0, "Customer"),
        ("RSN-11", "IMPULSE_PURCHASE", "Buyer Remorse", "Discount impulse order returned unused", 0, "Customer"),
        ("RSN-12", "SUSPECTED_WARDROBING", "Policy Abuse Suspected", "Signs of prior usage, missing tags, or swapped unit", 0, "Customer"),
    ]
    return pd.DataFrame(
        data,
        columns=[
            "return_reason_id",
            "reason_code",
            "reason_category",
            "reason_description",
            "is_preventable",
            "fault_owner",
        ],
    )


def build_seasonal_order_dates(rng: np.random.Generator, n_orders: int) -> list[pd.Timestamp]:
    all_dates = pd.date_range(START_DATE, END_DATE, freq="D")
    weights = np.ones(len(all_dates), dtype=float)
    for idx, dt in enumerate(all_dates):
        # Q4 Festive Sale (Oct 15 - Nov 20)
        if (dt.month == 10 and dt.day >= 15) or (dt.month == 11 and dt.day <= 20):
            weights[idx] *= 1.55
        # End of Season Sale (Jun 15 - Jul 15)
        elif (dt.month == 6 and dt.day >= 15) or (dt.month == 7 and dt.day <= 15):
            weights[idx] *= 1.25
        # Year-end growth trend (+12% in 2025 vs 2024)
        if dt.year == 2025:
            weights[idx] *= 1.12
        # Weekend slight boost
        if dt.dayofweek in (5, 6):
            weights[idx] *= 1.10
    weights /= weights.sum()
    chosen_idx = rng.choice(len(all_dates), size=n_orders, p=weights)
    chosen_dates = sorted(all_dates[i] for i in chosen_idx)
    return chosen_dates


def generate_orders(
    rng: np.random.Generator,
    customers_df: pd.DataFrame,
    warehouses_df: pd.DataFrame,
) -> pd.DataFrame:
    order_dates = build_seasonal_order_dates(rng, N_ORDERS)
    cust_ids = customers_df["customer_id"].values
    cust_regions = customers_df["region"].values
    cust_tiers = customers_df["city_tier"].values

    wh_by_region = warehouses_df.groupby("region")["warehouse_id"].apply(list).to_dict()
    wh_courier = warehouses_df.set_index("warehouse_id")["courier_partner"].to_dict()
    all_wh = warehouses_df["warehouse_id"].tolist()

    cust_indices = rng.integers(0, len(customers_df), size=N_ORDERS)
    channels = rng.choice(
        ["Mobile App", "Website", "Marketplace"], size=N_ORDERS, p=[0.56, 0.24, 0.20]
    )
    payments = rng.choice(
        ["UPI", "Credit Card", "Debit Card", "Cash on Delivery", "Wallet"],
        size=N_ORDERS,
        p=[0.36, 0.18, 0.11, 0.27, 0.08],
    )
    statuses = rng.choice(["Delivered", "Cancelled", "In Transit"], size=N_ORDERS, p=[0.92, 0.05, 0.03])

    rows = []
    for i in range(N_ORDERS):
        c_idx = int(cust_indices[i])
        cid = cust_ids[c_idx]
        reg = cust_regions[c_idx]
        tier = cust_tiers[c_idx]
        odate = order_dates[i]

        # 82% fulfilled from home region warehouse, 18% cross-region spillover
        if rng.random() < 0.82 and reg in wh_by_region:
            wid = rng.choice(wh_by_region[reg])
        else:
            wid = rng.choice(all_wh)
        courier = wh_courier[wid]

        # Promised SLA 3-6 days depending on tier
        base_sla = {"Tier 1": 3, "Tier 2": 4, "Tier 3": 6}[tier]
        promised_date = odate + pd.Timedelta(days=int(base_sla + rng.integers(0, 2)))

        # Festive or June-July sale discount boost
        is_sale = (
            (odate.month == 10 and odate.day >= 15)
            or (odate.month == 11 and odate.day <= 20)
            or (odate.month == 6 and odate.day >= 15)
            or (odate.month == 7 and odate.day <= 15)
        )
        if is_sale:
            disc = float(rng.choice([10, 15, 20, 25, 30, 35, 40], p=[0.1, 0.15, 0.2, 0.22, 0.18, 0.1, 0.05]))
        else:
            disc = float(rng.choice([0, 5, 10, 15, 20, 25, 30], p=[0.30, 0.20, 0.22, 0.13, 0.08, 0.05, 0.02]))

        status = statuses[i]
        # Orders near end of 2025 are more likely to be In Transit
        if odate >= pd.Timestamp("2025-12-27") and status == "Delivered" and rng.random() < 0.45:
            status = "In Transit"

        if status == "Delivered":
            courier_delay_mean = {
                "BlueDart Express": -0.3,
                "Delhivery": 0.1,
                "Ecom Express": 0.6,
                "MetroLink": 1.1,
                "QuickHaul": 1.8,
            }[courier]
            tier_add = {"Tier 1": -0.2, "Tier 2": 0.3, "Tier 3": 0.9}[tier]
            delay = int(np.clip(np.round(rng.normal(courier_delay_mean + tier_add, 1.4)), -2, 12))
            actual_date = max(odate + pd.Timedelta(days=1), promised_date + pd.Timedelta(days=delay))
            actual_date_str = actual_date.strftime("%Y-%m-%d")
        else:
            actual_date_str = np.nan

        rows.append(
            {
                "order_id": f"ORD-{i + 1:06d}",
                "customer_id": cid,
                "warehouse_id": wid,
                "order_date": odate.strftime("%Y-%m-%d"),
                "promised_delivery_date": promised_date.strftime("%Y-%m-%d"),
                "actual_delivery_date": actual_date_str,
                "sales_channel": channels[i],
                "payment_method": payments[i],
                "discount_pct": round(disc, 2),
                "order_status": status,
            }
        )
    return pd.DataFrame(rows)


def sigmoid(x: float) -> float:
    return float(1.0 / (1.0 + np.exp(-x)))


def generate_items_and_refunds(
    rng: np.random.Generator,
    orders_df: pd.DataFrame,
    customers_df: pd.DataFrame,
    products_df: pd.DataFrame,
    warehouses_df: pd.DataFrame,
    reasons_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    cust_seg = customers_df.set_index("customer_id")["customer_segment"].to_dict()
    wh_courier = warehouses_df.set_index("warehouse_id")["courier_partner"].to_dict()
    prod_records = products_df.to_dict("records")

    # Category selection weights
    cat_prod_idx = {}
    for idx, p in enumerate(prod_records):
        cat_prod_idx.setdefault(p["category"], []).append(idx)

    # Reason IDs lookup by category
    reason_ids_by_cat = reasons_df.groupby("reason_category")["return_reason_id"].apply(list).to_dict()

    item_rows = []
    refund_rows = []
    item_seq = 1
    refund_seq = 1

    for ord_row in orders_df.itertuples(index=False):
        n_items = int(rng.choice([1, 2, 3], p=[0.58, 0.34, 0.08]))
        odate = pd.Timestamp(ord_row.order_date)
        pdate = pd.Timestamp(ord_row.promised_delivery_date)
        adate = pd.Timestamp(ord_row.actual_delivery_date) if pd.notna(ord_row.actual_delivery_date) else None
        seg = cust_seg[ord_row.customer_id]
        courier = wh_courier[ord_row.warehouse_id]

        for _ in range(n_items):
            prod = prod_records[int(rng.integers(0, len(prod_records)))]
            qty = int(rng.choice([1, 2, 3], p=[0.82, 0.14, 0.04]))
            gross = round(prod["unit_price"] * qty, 2)
            disc_amt = round(gross * (ord_row.discount_pct / 100.0), 2)
            net_sales = round(gross - disc_amt, 2)
            cogs = round(prod["unit_cost"] * qty, 2)

            order_item_id = f"ITEM-{item_seq:06d}"
            item_seq += 1

            if ord_row.order_status != "Delivered":
                item_rows.append(
                    {
                        "order_item_id": order_item_id,
                        "order_id": ord_row.order_id,
                        "customer_id": ord_row.customer_id,
                        "product_id": prod["product_id"],
                        "warehouse_id": ord_row.warehouse_id,
                        "return_reason_id": np.nan,
                        "order_date": ord_row.order_date,
                        "delivery_date": np.nan,
                        "return_request_date": np.nan,
                        "quantity": qty,
                        "gross_sales_amount": gross,
                        "discount_amount": disc_amt,
                        "net_sales_amount": net_sales,
                        "cogs_amount": cogs,
                        "delivery_delay_days": np.nan,
                        "is_returned": np.nan,
                        "return_status": "Order Cancelled" if ord_row.order_status == "Cancelled" else "Order In Transit",
                        "days_to_return": np.nan,
                        "item_condition_qc": np.nan,
                    }
                )
                continue

            delay_days = int((adate - pdate).days)

            # Logistic return-propensity model (6 drivers + seasonality + noise)
            logit = -2.35
            # Driver 1: Category baseline
            cat_shift = {
                "Apparel & Footwear": 0.95,
                "Electronics": 0.20,
                "Sports & Fitness": 0.05,
                "Home & Kitchen": -0.10,
                "Beauty & Personal Care": -0.60,
            }[prod["category"]]
            logit += cat_shift

            # Driver 2: Payment Method (COD effect)
            if ord_row.payment_method == "Cash on Delivery":
                logit += 0.48
            elif ord_row.payment_method == "UPI":
                logit -= 0.12

            # Driver 3: Delivery delay & fragile + slower courier
            if delay_days > 0:
                logit += min(delay_days, 8) * 0.16
            if prod["is_fragile"] == 1 and courier in ("QuickHaul", "MetroLink"):
                logit += 0.42

            # Driver 4: Deep discount impulse buying
            if ord_row.discount_pct >= 25:
                logit += 0.34
            elif ord_row.discount_pct >= 15:
                logit += 0.12

            # Driver 5: Low product rating
            if prod["avg_rating"] < 3.5:
                logit += 0.62
            elif prod["avg_rating"] < 4.0:
                logit += 0.20

            # Driver 6: Customer segment
            seg_shift = {
                "Frequent Returner": 1.15,
                "New": 0.22,
                "Regular": 0.0,
                "Prime/VIP": -0.18,
            }[seg]
            logit += seg_shift

            # Seasonality post-sale wave (Nov-Dec & Jul)
            if odate.month in (11, 12, 7):
                logit += 0.20

            # Random noise
            logit += float(rng.normal(0.0, 0.35))
            ret_prob = sigmoid(logit)
            is_ret = int(rng.random() < ret_prob)

            if is_ret == 0:
                item_rows.append(
                    {
                        "order_item_id": order_item_id,
                        "order_id": ord_row.order_id,
                        "customer_id": ord_row.customer_id,
                        "product_id": prod["product_id"],
                        "warehouse_id": ord_row.warehouse_id,
                        "return_reason_id": np.nan,
                        "order_date": ord_row.order_date,
                        "delivery_date": ord_row.actual_delivery_date,
                        "return_request_date": np.nan,
                        "quantity": qty,
                        "gross_sales_amount": gross,
                        "discount_amount": disc_amt,
                        "net_sales_amount": net_sales,
                        "cogs_amount": cogs,
                        "delivery_delay_days": delay_days,
                        "is_returned": 0,
                        "return_status": "Not Returned",
                        "days_to_return": np.nan,
                        "item_condition_qc": np.nan,
                    }
                )
                continue

            # Choose driver-aligned return reason
            reason_weights = {
                "Sizing & Fit": 0.46 if prod["category"] == "Apparel & Footwear" else 0.06,
                "Product Defect": 0.32 if prod["avg_rating"] < 3.6 or prod["category"] == "Electronics" else 0.16,
                "Logistics Damage": 0.30 if (delay_days >= 2 or prod["is_fragile"] == 1) else 0.12,
                "Expectation Mismatch": 0.22 if prod["avg_rating"] < 3.8 else 0.15,
                "Buyer Remorse": 0.22 if ord_row.discount_pct >= 25 else 0.12,
                "Policy Abuse Suspected": 0.22 if seg == "Frequent Returner" else 0.03,
            }
            r_cats = list(reason_weights.keys())
            r_probs = np.array([reason_weights[c] for c in r_cats], dtype=float)
            r_probs /= r_probs.sum()
            chosen_r_cat = rng.choice(r_cats, p=r_probs)
            reason_id = rng.choice(reason_ids_by_cat[chosen_r_cat])

            max_win = int(prod["return_window_days"])
            # Policy abuse or late returns sometimes slightly exceed window
            if chosen_r_cat == "Policy Abuse Suspected":
                days_to_ret = int(rng.integers(2, max_win + 6))
            else:
                days_to_ret = int(np.clip(np.round(rng.gamma(2.2, 2.1)), 0, max_win))
            ret_req_date = adate + pd.Timedelta(days=days_to_ret)

            # Determine refund status & QC outcome
            if chosen_r_cat == "Policy Abuse Suspected" and rng.random() < 0.65:
                ref_status = "Rejected"
            elif ret_req_date >= pd.Timestamp("2025-12-22") and rng.random() < 0.55:
                ref_status = "Pending"
            else:
                ref_status = rng.choice(["Completed", "Pending", "Rejected"], p=[0.84, 0.09, 0.07])

            if ref_status == "Pending":
                ret_status = rng.choice(["Pending Inspection", "In Transit"], p=[0.6, 0.4])
                qc_cond = "Pending QC"
                ref_comp_date_str = np.nan
                approved_amt = np.nan
                restock_fee = 0.0
                turnaround = np.nan
            elif ref_status == "Rejected":
                ret_status = "Rejected"
                qc_cond = rng.choice(["Tampered/Mismatch", "Damaged/Scrap"], p=[0.75, 0.25])
                ref_comp_date_str = np.nan
                approved_amt = 0.0
                restock_fee = 0.0
                turnaround = np.nan
            else:
                # Completed refund: full vs partial (restocking fee)
                is_partial = (chosen_r_cat == "Buyer Remorse" and rng.random() < 0.35) or (rng.random() < 0.08)
                if is_partial:
                    ret_status = "Partial Refund"
                    restock_fee = round(net_sales * float(rng.uniform(0.08, 0.15)), 2)
                    approved_amt = round(max(1.0, net_sales - restock_fee), 2)
                    qc_cond = rng.choice(["Refurbishable", "Resellable"], p=[0.65, 0.35])
                else:
                    ret_status = "Refund Approved"
                    restock_fee = 0.0
                    approved_amt = net_sales
                    if chosen_r_cat == "Logistics Damage":
                        qc_cond = rng.choice(["Damaged/Scrap", "Refurbishable"], p=[0.65, 0.35])
                    elif chosen_r_cat == "Product Defect":
                        qc_cond = rng.choice(["Refurbishable", "Damaged/Scrap"], p=[0.6, 0.4])
                    else:
                        qc_cond = rng.choice(["Resellable", "Refurbishable"], p=[0.82, 0.18])

                # Turnaround days vary by refund method & courier
                ref_method_tmp = None  # assigned below
                turnaround_base = 3 if ord_row.payment_method in ("UPI", "Wallet") else 5
                if courier in ("QuickHaul", "MetroLink"):
                    turnaround_base += 2
                turnaround = int(np.clip(np.round(rng.normal(turnaround_base, 1.8)), 1, 18))
                ref_comp_date_str = (ret_req_date + pd.Timedelta(days=turnaround)).strftime("%Y-%m-%d")

            if ord_row.payment_method == "Cash on Delivery":
                ref_method = rng.choice(["Bank Transfer/UPI", "Store Credit"], p=[0.65, 0.35])
            else:
                ref_method = rng.choice(["Original Payment", "Store Credit", "Bank Transfer/UPI"], p=[0.62, 0.24, 0.14])

            # Store credit settles slightly faster when completed
            if ref_status == "Completed" and ref_method == "Store Credit" and turnaround > 2:
                turnaround = max(1, turnaround - 2)
                ref_comp_date_str = (ret_req_date + pd.Timedelta(days=turnaround)).strftime("%Y-%m-%d")

            rev_ship = round(
                float(rng.uniform(65.0, 165.0))
                * (1.25 if prod["is_fragile"] == 1 else 1.0)
                * (1.15 if courier in ("QuickHaul", "MetroLink") else 1.0),
                2,
            )

            if ref_status == "Completed":
                net_loss = round(approved_amt + rev_ship - restock_fee, 2)
            elif ref_status == "Rejected":
                net_loss = round(rev_ship, 2)
            else:
                net_loss = np.nan

            item_rows.append(
                {
                    "order_item_id": order_item_id,
                    "order_id": ord_row.order_id,
                    "customer_id": ord_row.customer_id,
                    "product_id": prod["product_id"],
                    "warehouse_id": ord_row.warehouse_id,
                    "return_reason_id": reason_id,
                    "order_date": ord_row.order_date,
                    "delivery_date": ord_row.actual_delivery_date,
                    "return_request_date": ret_req_date.strftime("%Y-%m-%d"),
                    "quantity": qty,
                    "gross_sales_amount": gross,
                    "discount_amount": disc_amt,
                    "net_sales_amount": net_sales,
                    "cogs_amount": cogs,
                    "delivery_delay_days": delay_days,
                    "is_returned": 1,
                    "return_status": ret_status,
                    "days_to_return": days_to_ret,
                    "item_condition_qc": qc_cond,
                }
            )

            refund_rows.append(
                {
                    "refund_id": f"REF-{refund_seq:06d}",
                    "order_item_id": order_item_id,
                    "customer_id": ord_row.customer_id,
                    "product_id": prod["product_id"],
                    "return_reason_id": reason_id,
                    "refund_initiated_date": ret_req_date.strftime("%Y-%m-%d"),
                    "refund_completed_date": ref_comp_date_str,
                    "refund_method": ref_method,
                    "refund_status": ref_status,
                    "requested_refund_amount": net_sales,
                    "approved_refund_amount": approved_amt,
                    "restocking_fee": restock_fee,
                    "reverse_shipping_cost": rev_ship,
                    "refund_turnaround_days": turnaround,
                    "net_financial_loss": net_loss,
                }
            )
            refund_seq += 1

    return pd.DataFrame(item_rows), pd.DataFrame(refund_rows)


def inject_data_quality_issues(
    rng: np.random.Generator,
    tables: dict[str, pd.DataFrame],
) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """
    Injects 10 controlled data-quality defect categories across raw tables
    and records exact counts in reports/injected_issues_manifest.csv.
    """
    manifest = []
    customers = tables["customers"].copy()
    products = tables["products"].copy()
    reasons = tables["return_reasons"].copy()
    orders = tables["orders"].copy()
    items = tables["order_items_returns"].copy()
    refunds = tables["refund_transactions"].copy()

    # 1. Duplicate records in order_items_returns & refund_transactions
    dup_item_idx = rng.choice(items.index, size=45, replace=False)
    items = pd.concat([items, items.loc[dup_item_idx]], ignore_index=True)
    manifest.append({"issue": "duplicate_order_items", "table_name": "order_items_returns", "rows_injected": 45, "notes": "Exact duplicate order_item_id rows appended"})

    dup_ref_idx = rng.choice(refunds.index, size=20, replace=False)
    refunds = pd.concat([refunds, refunds.loc[dup_ref_idx]], ignore_index=True)
    manifest.append({"issue": "duplicate_refund_transactions", "table_name": "refund_transactions", "rows_injected": 20, "notes": "Exact duplicate refund_id rows appended"})

    # 2. Missing values in non-key fields
    customers.loc[rng.choice(customers.index, 30, replace=False), "city_tier"] = np.nan
    products.loc[rng.choice(products.index, 15, replace=False), "avg_rating"] = np.nan
    orders.loc[rng.choice(orders.index, 40, replace=False), "sales_channel"] = np.nan
    refunds.loc[rng.choice(refunds.index, 25, replace=False), "refund_method"] = np.nan
    manifest.append({"issue": "missing_non_key_fields", "table_name": "multiple", "rows_injected": 110, "notes": "NaN in city_tier(30), avg_rating(15), sales_channel(40), refund_method(25)"})

    # 3. Inconsistent category / label formatting (case, spaces, spelling)
    cat_dirty_idx = rng.choice(products.index, 24, replace=False)
    cat_map = {
        "Apparel & Footwear": ["  apparel & footwear ", "Apparel and Footwear", "APPAREL & FOOTWEAR"],
        "Electronics": ["electronics ", "ELECTRONICS", "Electronix"],
        "Home & Kitchen": ["home & kitchen", "Home and Kitchen", " HOME & KITCHEN "],
        "Beauty & Personal Care": ["beauty & personal care", "Beauty and Personal Care"],
        "Sports & Fitness": ["sports & fitness", "Sports and Fitness"],
    }
    for idx in cat_dirty_idx:
        orig = products.loc[idx, "category"]
        products.loc[idx, "category"] = rng.choice(cat_map[orig])

    pay_dirty_idx = rng.choice(orders[orders["payment_method"].notna()].index, 55, replace=False)
    pay_map = {
        "Cash on Delivery": ["cod", "Cash On Delivery ", "COD"],
        "UPI": ["upi", " Upi "],
        "Credit Card": ["credit card", "Credit_Card"],
        "Debit Card": ["debit card", "Debit_Card"],
        "Wallet": ["wallet", "WALLET"],
    }
    for idx in pay_dirty_idx:
        orig = orders.loc[idx, "payment_method"]
        orders.loc[idx, "payment_method"] = rng.choice(pay_map[orig])

    tier_valid = customers[customers["city_tier"].notna()].index
    tier_dirty_idx = rng.choice(tier_valid, 35, replace=False)
    for idx in tier_dirty_idx:
        orig = customers.loc[idx, "city_tier"]
        customers.loc[idx, "city_tier"] = orig.lower().replace(" ", "-")  # e.g. tier-1

    manifest.append({"issue": "inconsistent_category_labels", "table_name": "products,orders,customers", "rows_injected": 114, "notes": "Case/whitespace/spelling variants in category(24), payment_method(55), city_tier(35)"})

    # 4. Invalid categorical values
    valid_chan = orders[orders["sales_channel"].notna()].index
    orders.loc[rng.choice(valid_chan, 22, replace=False), "sales_channel"] = "Unknown_Channel"
    orders.loc[rng.choice(orders.index, 15, replace=False), "payment_method"] = "Cryptocurrency"
    customers.loc[rng.choice(customers.index, 12, replace=False), "region"] = "Mars"
    manifest.append({"issue": "invalid_categorical_values", "table_name": "orders,customers", "rows_injected": 49, "notes": "Unknown_Channel(22), Cryptocurrency(15), Mars region(12)"})

    # 5. Incorrect date formats
    ord_date_idx = rng.choice(orders.index, 60, replace=False)
    for idx in ord_date_idx:
        dt = pd.Timestamp(orders.loc[idx, "order_date"])
        orders.loc[idx, "order_date"] = dt.strftime(rng.choice(["%d/%m/%Y", "%m-%d-%Y", "%d-%b-%Y"]))

    item_date_idx = rng.choice(items.index, 60, replace=False)
    for idx in item_date_idx:
        dt = pd.Timestamp(items.loc[idx, "order_date"])
        items.loc[idx, "order_date"] = dt.strftime(rng.choice(["%d/%m/%Y", "%d-%b-%Y"]))

    ref_date_idx = rng.choice(refunds.index, 35, replace=False)
    for idx in ref_date_idx:
        dt = pd.Timestamp(refunds.loc[idx, "refund_initiated_date"])
        refunds.loc[idx, "refund_initiated_date"] = dt.strftime(rng.choice(["%d/%m/%Y", "%m-%d-%Y"]))

    manifest.append({"issue": "incorrect_date_formats", "table_name": "orders,order_items_returns,refund_transactions", "rows_injected": 155, "notes": "Mixed DD/MM/YYYY, MM-DD-YYYY, DD-Mon-YYYY formats"})

    # 6. End date earlier than start date / negative durations
    deliv_orders = orders[orders["order_status"] == "Delivered"].index
    inv_ord_idx = rng.choice(deliv_orders, 18, replace=False)
    for idx in inv_ord_idx:
        try:
            odate = pd.to_datetime(orders.loc[idx, "order_date"], format="mixed")
        except Exception:
            odate = pd.Timestamp("2024-06-01")
        orders.loc[idx, "actual_delivery_date"] = (odate - pd.Timedelta(days=3)).strftime("%Y-%m-%d")

    ret_items = items[items["is_returned"] == 1].index
    inv_item_idx = rng.choice(ret_items, 22, replace=False)
    for idx in inv_item_idx:
        ddate = pd.Timestamp(items.loc[idx, "delivery_date"])
        items.loc[idx, "return_request_date"] = (ddate - pd.Timedelta(days=4)).strftime("%Y-%m-%d")
        items.loc[idx, "days_to_return"] = -4

    comp_refs = refunds[refunds["refund_status"] == "Completed"].index
    inv_ref_idx = rng.choice(comp_refs, 16, replace=False)
    for idx in inv_ref_idx:
        idate = pd.to_datetime(refunds.loc[idx, "refund_initiated_date"], format="mixed")
        refunds.loc[idx, "refund_completed_date"] = (idate - pd.Timedelta(days=2)).strftime("%Y-%m-%d")
        refunds.loc[idx, "refund_turnaround_days"] = -2

    manifest.append({"issue": "negative_durations_inverted_dates", "table_name": "orders,order_items_returns,refund_transactions", "rows_injected": 56, "notes": "actual_delivery<order(18), return_request<delivery(22), refund_completed<initiated(16)"})

    # 7. Impossible numeric values (negative amounts, invalid zeros, extreme outliers)
    products.loc[rng.choice(products.index, 6, replace=False), "unit_price"] = -150.0
    products.loc[rng.choice(products.index, 5, replace=False), "avg_rating"] = 9.5

    num_item_idx = rng.choice(items.index, 34, replace=False)
    for i, idx in enumerate(num_item_idx):
        if i < 18:
            items.loc[idx, "quantity"] = -2 if i % 2 == 0 else 999
        else:
            items.loc[idx, "net_sales_amount"] = -abs(float(items.loc[idx, "net_sales_amount"]))

    comp_ref_pool = refunds[refunds["refund_status"] == "Completed"].index
    num_ref_idx = rng.choice(comp_ref_pool, 18, replace=False)
    for i, idx in enumerate(num_ref_idx):
        if i < 9:
            refunds.loc[idx, "approved_refund_amount"] = -500.0
        else:
            refunds.loc[idx, "approved_refund_amount"] = round(float(refunds.loc[idx, "requested_refund_amount"]) * 12.0, 2)

    manifest.append({"issue": "impossible_numeric_values", "table_name": "products,order_items_returns,refund_transactions", "rows_injected": 63, "notes": "Negative prices/amounts, rating=9.5, qty=-2/999, approved>12x requested"})

    # 8. Orphan foreign keys
    # Pick non-duplicate clean tail indices so counts stay exact
    orphan_item_idx = rng.choice(items.index[:10000], 15, replace=False)
    items.loc[orphan_item_idx, "product_id"] = "PROD-9999"

    orphan_ref_idx = rng.choice(refunds.index[:2000], 12, replace=False)
    refunds.loc[orphan_ref_idx, "order_item_id"] = "ITEM-999999"
    manifest.append({"issue": "orphan_foreign_keys", "table_name": "order_items_returns,refund_transactions", "rows_injected": 27, "notes": "PROD-9999(15) in items, ITEM-999999(12) in refunds"})

    # 9. Inconsistent flag encodings (Y/N/Yes/No/True/False/1/0)
    products["is_fragile"] = products["is_fragile"].astype(object)
    for idx in rng.choice(products.index, 40, replace=False):
        val = int(products.loc[idx, "is_fragile"])
        products.loc[idx, "is_fragile"] = rng.choice(["Y", "Yes", "true"] if val == 1 else ["N", "No", "FALSE"])

    reasons["is_preventable"] = reasons["is_preventable"].astype(object)
    for idx in rng.choice(reasons.index, 4, replace=False):
        val = int(reasons.loc[idx, "is_preventable"])
        reasons.loc[idx, "is_preventable"] = "Y" if val == 1 else "N"

    items["is_returned"] = items["is_returned"].astype(object)
    valid_ret_flag_idx = items[items["is_returned"].notna()].index
    for idx in rng.choice(valid_ret_flag_idx, 50, replace=False):
        val = int(float(items.loc[idx, "is_returned"]))
        items.loc[idx, "is_returned"] = rng.choice(["Y", "True", "Yes"] if val == 1 else ["N", "False", "No"])

    manifest.append({"issue": "inconsistent_flag_encodings", "table_name": "products,return_reasons,order_items_returns", "rows_injected": 94, "notes": "Mixed Y/N/Yes/No/True/False encodings"})

    # 10. Legitimately empty values (informational baseline for audit)
    legit_empty_orders = int(orders["order_status"].isin(["Cancelled", "In Transit"]).sum())
    legit_empty_pending_refs = int((refunds["refund_status"] == "Pending").sum())
    manifest.append({"issue": "legitimately_empty_values_preserved", "table_name": "orders,order_items_returns,refund_transactions", "rows_injected": legit_empty_orders + legit_empty_pending_refs, "notes": "Cancelled/In-Transit orders and Pending refunds legitimately lack completion fields (must NOT be dropped or zero-filled)"})

    tables["customers"] = customers
    tables["products"] = products
    tables["return_reasons"] = reasons
    tables["orders"] = orders
    tables["order_items_returns"] = items
    tables["refund_transactions"] = refunds
    return tables, pd.DataFrame(manifest)


def main() -> None:
    ensure_directories()
    rng = np.random.default_rng(SEED)

    customers_df = generate_customers(rng)
    products_df = generate_products(rng)
    warehouses_df = generate_warehouses()
    reasons_df = generate_return_reasons()
    orders_df = generate_orders(rng, customers_df, warehouses_df)
    items_df, refunds_df = generate_items_and_refunds(
        rng, orders_df, customers_df, products_df, warehouses_df, reasons_df
    )

    tables = {
        "customers": customers_df,
        "products": products_df,
        "warehouses": warehouses_df,
        "return_reasons": reasons_df,
        "orders": orders_df,
        "order_items_returns": items_df,
        "refund_transactions": refunds_df,
    }

    dirty_tables, manifest_df = inject_data_quality_issues(rng, tables)

    for name, df in dirty_tables.items():
        out_path = RAW_DIR / f"{name}.csv"
        df.to_csv(out_path, index=False)
        print(f"Saved {out_path.relative_to(BASE_DIR)} -> {len(df):,} rows")

    manifest_path = REPORTS_DIR / "injected_issues_manifest.csv"
    manifest_df.to_csv(manifest_path, index=False)
    print(f"Saved {manifest_path.relative_to(BASE_DIR)} -> {len(manifest_df)} manifest entries")


if __name__ == "__main__":
    main()
