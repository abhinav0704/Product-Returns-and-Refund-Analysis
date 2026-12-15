"""
Python KPI Analysis & Static Visualization Engine
Project: Product Returns and Refund Analysis (VeloCart Retail Pvt. Ltd.)
Author: Abhinav Yadav

Reads cleaned CSVs strictly from data/clean/, computes standardized KPIs with
zero-division guards, exports reports/kpis.json, and generates 7 publication-grade
charts in reports/charts/.
"""

import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns

BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data" / "clean"
REPORTS_DIR = BASE_DIR / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"

PALETTE = {
    "navy": "#1B365D",
    "teal": "#008080",
    "coral": "#E05A47",
    "amber": "#E69F00",
    "slate": "#5C6B73",
    "light_bg": "#F8FAFC",
}


def safe_div(num: float, den: float, scale: float = 1.0) -> float:
    if den is None or den == 0 or pd.isna(den):
        return 0.0
    return float((num / den) * scale)


def load_clean_data() -> dict[str, pd.DataFrame]:
    customers = pd.read_csv(CLEAN_DIR / "customers.csv")
    products = pd.read_csv(CLEAN_DIR / "products.csv")
    warehouses = pd.read_csv(CLEAN_DIR / "warehouses.csv")
    reasons = pd.read_csv(CLEAN_DIR / "return_reasons.csv")
    orders = pd.read_csv(CLEAN_DIR / "orders.csv")
    items = pd.read_csv(CLEAN_DIR / "order_items_returns.csv")
    refunds = pd.read_csv(CLEAN_DIR / "refund_transactions.csv")

    # Build enriched analytical dataframe at line-item grain
    enriched = (
        items.merge(orders[["order_id", "sales_channel", "payment_method", "discount_pct", "order_status"]], on="order_id", how="left")
        .merge(customers[["customer_id", "customer_segment", "region", "city_tier", "age_group", "gender", "account_tenure_months"]], on="customer_id", how="left")
        .merge(products[["product_id", "product_name", "category", "sub_category", "brand", "unit_price", "unit_cost", "avg_rating", "is_fragile", "return_window_days"]], on="product_id", how="left")
        .merge(warehouses[["warehouse_id", "warehouse_name", "courier_partner", "dispatch_sla_hours"]], on="warehouse_id", how="left")
        .merge(reasons[["return_reason_id", "reason_code", "reason_category", "is_preventable", "fault_owner"]], on="return_reason_id", how="left")
        .merge(
            refunds[
                [
                    "order_item_id",
                    "refund_id",
                    "refund_initiated_date",
                    "refund_completed_date",
                    "refund_method",
                    "refund_status",
                    "requested_refund_amount",
                    "approved_refund_amount",
                    "restocking_fee",
                    "reverse_shipping_cost",
                    "refund_turnaround_days",
                    "net_financial_loss",
                ]
            ],
            on="order_item_id",
            how="left",
        )
    )
    enriched["order_dt"] = pd.to_datetime(enriched["order_date"])
    enriched["year_month"] = enriched["order_dt"].dt.to_period("M").astype(str)
    return {
        "customers": customers,
        "products": products,
        "warehouses": warehouses,
        "reasons": reasons,
        "orders": orders,
        "items": items,
        "refunds": refunds,
        "enriched": enriched,
    }


def compute_kpis(data: dict[str, pd.DataFrame]) -> dict:
    df = data["enriched"]
    delivered = df[df["order_status"] == "Delivered"].copy()
    returned = delivered[delivered["is_returned"] == 1].copy()
    refunds = data["refunds"].copy()
    comp_refunds = refunds[refunds["refund_status"] == "Completed"]
    pending_refunds = refunds[refunds["refund_status"] == "Pending"]
    rejected_refunds = refunds[refunds["refund_status"] == "Rejected"]

    total_items = int(len(df))
    delivered_count = int(len(delivered))
    returned_count = int(len(returned))
    return_rate_pct = round(safe_div(returned_count, delivered_count, 100.0), 2)

    gross_sales_inr = round(float(delivered["net_sales_amount"].sum()), 2)
    total_refund_inr = round(float(comp_refunds["approved_refund_amount"].sum()), 2)
    refund_rate_of_rev_pct = round(safe_div(total_refund_inr, gross_sales_inr, 100.0), 2)

    avg_refund_inr = round(float(comp_refunds["approved_refund_amount"].mean()), 2)
    median_refund_inr = round(float(comp_refunds["approved_refund_amount"].median()), 2)
    net_loss_inr = round(float(refunds["net_financial_loss"].dropna().sum()), 2)
    total_rev_shipping_inr = round(float(refunds["reverse_shipping_cost"].sum()), 2)
    total_restocking_inr = round(float(refunds["restocking_fee"].sum()), 2)

    avg_tat_days = round(float(comp_refunds["refund_turnaround_days"].mean()), 2)
    median_tat_days = round(float(comp_refunds["refund_turnaround_days"].median()), 2)

    preventable_count = int((returned["is_preventable"] == 1).sum())
    preventable_share_pct = round(safe_div(preventable_count, returned_count, 100.0), 2)

    resolved_count = len(comp_refunds) + len(rejected_refunds)
    approval_rate_pct = round(safe_div(len(comp_refunds), resolved_count, 100.0), 2)

    # Category summary
    cat_summary = (
        delivered.groupby("category")
        .agg(
            delivered_items=("order_item_id", "count"),
            returned_items=("is_returned", "sum"),
            gross_sales_inr=("net_sales_amount", "sum"),
            net_loss_inr=("net_financial_loss", "sum"),
        )
        .reset_index()
    )
    cat_summary["return_rate_pct"] = (cat_summary["returned_items"] / cat_summary["delivered_items"] * 100).round(2)
    cat_summary["return_share_pct"] = (cat_summary["returned_items"] / returned_count * 100).round(2)
    cat_summary = cat_summary.sort_values("returned_items", ascending=False)
    top_cat = cat_summary.iloc[0]

    # Monthly trend & MoM change
    monthly = (
        delivered.groupby("year_month")
        .agg(
            delivered_items=("order_item_id", "count"),
            returned_items=("is_returned", "sum"),
            gross_sales_inr=("net_sales_amount", "sum"),
            completed_refund_inr=("approved_refund_amount", lambda s: s[delivered.loc[s.index, "refund_status"] == "Completed"].sum()),
        )
        .reset_index()
        .sort_values("year_month")
    )
    monthly["return_rate_pct"] = (monthly["returned_items"] / monthly["delivered_items"] * 100).round(2)
    monthly["mom_return_rate_diff_pp"] = monthly["return_rate_pct"].diff().round(2)
    monthly["mom_refund_pct_change"] = (monthly["completed_refund_inr"].pct_change() * 100).round(2)

    latest_row = monthly.iloc[-1]
    prev_row = monthly.iloc[-2]
    peak_ret_month = monthly.sort_values("return_rate_pct", ascending=False).iloc[0]

    # Repeat-returner concentration (top 20% returning customers)
    cust_ret = returned.groupby("customer_id").size().sort_values(ascending=False)
    top_20_n = max(1, int(np.ceil(len(cust_ret) * 0.20)))
    top_20_share_pct = round(safe_div(float(cust_ret.iloc[:top_20_n].sum()), float(cust_ret.sum()), 100.0), 2)

    # Payment method comparison (COD vs UPI)
    pay_rates = (
        delivered.groupby("payment_method")
        .agg(delivered=("order_item_id", "count"), returned=("is_returned", "sum"))
        .assign(return_rate_pct=lambda x: (x["returned"] / x["delivered"] * 100).round(2))
        .to_dict("index")
    )

    # Delivery delay bucket comparison
    delivered["delay_bucket"] = np.where(
        delivered["delivery_delay_days"] <= 0,
        "On-Time / Early",
        np.where(delivered["delivery_delay_days"] <= 2, "1-2 Days Late", "3+ Days Late"),
    )
    delay_rates = (
        delivered.groupby("delay_bucket")
        .agg(delivered=("order_item_id", "count"), returned=("is_returned", "sum"))
        .assign(return_rate_pct=lambda x: (x["returned"] / x["delivered"] * 100).round(2))
        .to_dict("index")
    )

    # Aggregate fairness monitoring check (gender rejection rate)
    fairness_gender = (
        returned[returned["refund_status"].isin(["Completed", "Rejected"])]
        .groupby("gender")
        .agg(
            resolved=("refund_id", "count"),
            rejected=("refund_status", lambda s: int((s == "Rejected").sum())),
        )
        .assign(rejection_rate_pct=lambda x: (x["rejected"] / x["resolved"] * 100).round(2))
        .to_dict("index")
    )

    kpis = {
        "metadata": {
            "dataset": "VeloCart Retail Synthetic Reverse-Logistics Dataset (SEED=42)",
            "period": "2024-01-01 to 2025-12-31",
            "currency": "INR",
        },
        "core_kpis": {
            "total_ordered_line_items": total_items,
            "delivered_order_items": delivered_count,
            "total_returned_items": returned_count,
            "overall_return_rate_pct": return_rate_pct,
            "gross_sales_revenue_inr": gross_sales_inr,
            "total_completed_refund_amount_inr": total_refund_inr,
            "refund_rate_of_revenue_pct": refund_rate_of_rev_pct,
            "avg_refund_amount_inr": avg_refund_inr,
            "median_refund_amount_inr": median_refund_inr,
            "net_return_financial_loss_inr": net_loss_inr,
            "total_reverse_shipping_cost_inr": total_rev_shipping_inr,
            "total_restocking_fee_recovered_inr": total_restocking_inr,
            "avg_refund_turnaround_days": avg_tat_days,
            "median_refund_turnaround_days": median_tat_days,
            "preventable_return_count": preventable_count,
            "preventable_return_share_pct": preventable_share_pct,
            "refund_approval_rate_pct": approval_rate_pct,
            "completed_refund_count": int(len(comp_refunds)),
            "pending_refund_count": int(len(pending_refunds)),
            "rejected_refund_count": int(len(rejected_refunds)),
        },
        "category_highlights": {
            "top_category_by_return_volume": str(top_cat["category"]),
            "top_category_return_share_pct": float(top_cat["return_share_pct"]),
            "top_category_return_rate_pct": float(top_cat["return_rate_pct"]),
            "breakdown": cat_summary.to_dict("records"),
        },
        "trend_and_mom": {
            "latest_month": str(latest_row["year_month"]),
            "previous_month": str(prev_row["year_month"]),
            "latest_month_return_rate_pct": float(latest_row["return_rate_pct"]),
            "latest_mom_return_rate_diff_pp": float(latest_row["mom_return_rate_diff_pp"]),
            "latest_mom_refund_pct_change": float(latest_row["mom_refund_pct_change"]),
            "peak_return_rate_month": str(peak_ret_month["year_month"]),
            "peak_return_rate_pct": float(peak_ret_month["return_rate_pct"]),
        },
        "concentration_and_drivers": {
            "top_20_pct_returning_customers_share_pct": top_20_share_pct,
            "payment_method_rates": pay_rates,
            "delivery_delay_rates": delay_rates,
        },
        "fairness_monitoring_aggregate": {
            "note": "Aggregated purely for fairness monitoring; never used for individual scoring or decisions.",
            "refund_rejection_by_gender": fairness_gender,
        },
    }
    return kpis, monthly


def generate_charts(data: dict[str, pd.DataFrame], monthly: pd.DataFrame) -> None:
    sns.set_theme(style="whitegrid", context="notebook", font_scale=1.05)
    df = data["enriched"]
    delivered = df[df["order_status"] == "Delivered"].copy()
    returned = delivered[delivered["is_returned"] == 1].copy()
    refunds = data["refunds"]

    # 1. Trend Over Time (Monthly Delivered Items + Return Rate %)
    fig, ax1 = plt.subplots(figsize=(12, 5.5))
    x = np.arange(len(monthly))
    bars = ax1.bar(x, monthly["delivered_items"], color="#CBD5E1", width=0.65, label="Delivered Items")
    ax1.set_ylabel("Delivered Order Items", color=PALETTE["slate"], fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(monthly["year_month"], rotation=45, ha="right", fontsize=9)
    ax1.set_title("Monthly Order Volume & Return Rate Trend (Jan 2024 – Dec 2025)", fontsize=13, fontweight="bold", pad=12)

    ax2 = ax1.twinx()
    ax2.plot(x, monthly["return_rate_pct"], color=PALETTE["coral"], marker="o", linewidth=2.4, label="Return Rate (%)")
    ax2.set_ylabel("Return Rate (%)", color=PALETTE["coral"], fontweight="bold")
    ax2.set_ylim(0, max(monthly["return_rate_pct"]) * 1.28)
    ax2.grid(False)

    # Combined legend
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=True)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "01_monthly_return_trend.png", dpi=180)
    plt.close()

    # 2. Distribution by Main Category
    cat_df = (
        delivered.groupby("category")
        .agg(
            delivered=("order_item_id", "count"),
            returned=("is_returned", "sum"),
        )
        .reset_index()
    )
    cat_df["return_rate_pct"] = cat_df["returned"] / cat_df["delivered"] * 100
    cat_df = cat_df.sort_values("return_rate_pct", ascending=True)

    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(13, 5.2), sharey=True)
    y_pos = np.arange(len(cat_df))
    ax_l.barh(y_pos - 0.18, cat_df["delivered"], height=0.35, color=PALETTE["navy"], label="Delivered Items")
    ax_l.barh(y_pos + 0.18, cat_df["returned"], height=0.35, color=PALETTE["coral"], label="Returned Items")
    ax_l.set_yticks(y_pos)
    ax_l.set_yticklabels(cat_df["category"], fontweight="bold")
    ax_l.set_xlabel("Order Line Items Count")
    ax_l.set_title("Delivered vs. Returned Volume by Category", fontweight="bold")
    ax_l.legend()

    bars_r = ax_r.barh(y_pos, cat_df["return_rate_pct"], color=PALETTE["teal"], height=0.55)
    ax_r.set_xlabel("Return Rate (%)")
    ax_r.set_title("Return Rate (%) by Category", fontweight="bold")
    ax_r.set_xlim(0, cat_df["return_rate_pct"].max() * 1.22)
    for bar, val in zip(bars_r, cat_df["return_rate_pct"]):
        ax_r.text(val + 0.4, bar.get_y() + bar.get_height() / 2, f"{val:.1f}%", va="center", fontweight="bold")

    fig.suptitle("Product Category Return Volume & Rate Breakdown", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "02_category_distribution.png", dpi=180, bbox_inches="tight")
    plt.close()

    # 3. Primary Return Rate by Payment Method & Customer Segment
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2))
    pay_df = (
        delivered[delivered["payment_method"] != "Unknown"]
        .groupby("payment_method")["is_returned"]
        .mean()
        .mul(100)
        .sort_values(ascending=False)
        .reset_index()
    )
    sns.barplot(data=pay_df, x="payment_method", y="is_returned", ax=ax1, hue="payment_method", palette="Reds_r", legend=False)
    ax1.set_title("Return Rate (%) by Payment Method", fontweight="bold")
    ax1.set_xlabel("Payment Method")
    ax1.set_ylabel("Return Rate (%)")
    ax1.tick_params(axis="x", rotation=20)
    for p in ax1.patches:
        ax1.annotate(f"{p.get_height():.1f}%", (p.get_x() + p.get_width() / 2, p.get_height()), ha="center", va="bottom", fontsize=9, fontweight="bold")

    seg_df = (
        delivered.groupby("customer_segment")["is_returned"]
        .mean()
        .mul(100)
        .sort_values(ascending=False)
        .reset_index()
    )
    sns.barplot(data=seg_df, x="customer_segment", y="is_returned", ax=ax2, hue="customer_segment", palette="Blues_r", legend=False)
    ax2.set_title("Return Rate (%) by Customer Segment", fontweight="bold")
    ax2.set_xlabel("Customer Segment")
    ax2.set_ylabel("Return Rate (%)")
    for p in ax2.patches:
        ax2.annotate(f"{p.get_height():.1f}%", (p.get_x() + p.get_width() / 2, p.get_height()), ha="center", va="bottom", fontsize=9, fontweight="bold")

    fig.suptitle("Key Behavioral & Checkout Return Drivers", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "03_segment_payment_return_rates.png", dpi=180, bbox_inches="tight")
    plt.close()

    # 4. Distribution of Key Numeric Measure Split by Outcome
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2))
    plot_items = delivered.copy()
    plot_items["Outcome"] = np.where(plot_items["is_returned"] == 1, "Returned", "Kept (Not Returned)")
    sns.boxplot(data=plot_items, x="Outcome", y="net_sales_amount", hue="Outcome", palette={"Returned": PALETTE["coral"], "Kept (Not Returned)": PALETTE["navy"]}, ax=ax1, showfliers=False, legend=False)
    ax1.set_title("Net Sales Value (INR) by Return Outcome (Outliers Hidden)", fontweight="bold")
    ax1.set_xlabel("Order Item Outcome")
    ax1.set_ylabel("Net Sales Amount (INR)")
    ax1.yaxis.set_major_formatter(mticker.StrMethodFormatter("₹{x:,.0f}"))

    comp_refs = refunds[refunds["refund_status"] == "Completed"]
    sns.histplot(comp_refs["approved_refund_amount"], bins=30, kde=True, color=PALETTE["teal"], ax=ax2)
    med_val = comp_refs["approved_refund_amount"].median()
    mean_val = comp_refs["approved_refund_amount"].mean()
    ax2.axvline(med_val, color=PALETTE["coral"], linestyle="--", linewidth=2, label=f"Median: ₹{med_val:,.0f}")
    ax2.axvline(mean_val, color=PALETTE["amber"], linestyle="-", linewidth=2, label=f"Mean: ₹{mean_val:,.0f}")
    ax2.set_title("Distribution of Completed Refund Amounts (INR)", fontweight="bold")
    ax2.set_xlabel("Approved Refund Amount (INR)")
    ax2.set_ylabel("Completed Refunds Count")
    ax2.xaxis.set_major_formatter(mticker.StrMethodFormatter("₹{x:,.0f}"))
    ax2.legend()

    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "04_refund_amount_distribution.png", dpi=180)
    plt.close()

    # 5. Top and Bottom N Ranking (Sub-Categories & Warehouses)
    sub_df = (
        delivered.groupby("sub_category")["is_returned"]
        .mean()
        .mul(100)
        .sort_values(ascending=False)
        .reset_index()
    )
    top5_sub = sub_df.head(5).assign(Group="Top 5 Highest Return")
    bot5_sub = sub_df.tail(5).assign(Group="Bottom 5 Lowest Return")
    sub_rank = pd.concat([top5_sub, bot5_sub]).sort_values("is_returned", ascending=True)

    wh_df = (
        delivered.groupby(["warehouse_name", "courier_partner"])["is_returned"]
        .mean()
        .mul(100)
        .sort_values(ascending=True)
        .reset_index()
    )
    wh_df["label"] = wh_df["warehouse_name"] + " (" + wh_df["courier_partner"] + ")"

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.8))
    colors_sub = [PALETTE["coral"] if g.startswith("Top") else PALETTE["teal"] for g in sub_rank["Group"]]
    ax1.barh(sub_rank["sub_category"], sub_rank["is_returned"], color=colors_sub)
    ax1.set_title("Top 5 Highest vs. Bottom 5 Lowest Sub-Categories", fontweight="bold")
    ax1.set_xlabel("Return Rate (%)")
    for idx, val in enumerate(sub_rank["is_returned"]):
        ax1.text(val + 0.3, idx, f"{val:.1f}%", va="center", fontsize=9, fontweight="bold")

    ax2.barh(wh_df["label"], wh_df["is_returned"], color=PALETTE["navy"])
    mean_ret = delivered["is_returned"].mean() * 100
    ax2.axvline(mean_ret, color=PALETTE["coral"], linestyle="--", linewidth=1.8, label=f"Company Avg ({mean_ret:.1f}%)")
    ax2.set_title("Fulfillment Hubs & Couriers by Return Rate (%)", fontweight="bold")
    ax2.set_xlabel("Return Rate (%)")
    ax2.legend()
    for idx, val in enumerate(wh_df["is_returned"]):
        ax2.text(val + 0.25, idx, f"{val:.1f}%", va="center", fontsize=8.5)

    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "05_top_bottom_subcategories_warehouses.png", dpi=180)
    plt.close()

    # 6. Two-Dimension Relationship Heatmap (Category x Delivery Delay Bucket)
    delivered["delay_bucket"] = pd.Categorical(
        np.where(
            delivered["delivery_delay_days"] <= 0,
            "On-Time / Early",
            np.where(delivered["delivery_delay_days"] <= 2, "1-2 Days Late", "3+ Days Late"),
        ),
        categories=["On-Time / Early", "1-2 Days Late", "3+ Days Late"],
        ordered=True,
    )
    heat = delivered.pivot_table(index="category", columns="delay_bucket", values="is_returned", aggfunc="mean", observed=False) * 100

    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    sns.heatmap(heat, annot=True, fmt=".1f", cmap="YlOrRd", linewidths=0.6, cbar_kws={"label": "Return Rate (%)"}, ax=ax)
    ax.set_title("Return Rate (%) Heatmap: Product Category vs. Delivery SLA Delay", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Delivery SLA Bucket")
    ax.set_ylabel("Product Category")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "06_category_delay_heatmap.png", dpi=180)
    plt.close()

    # 7. Topic-Specific Pareto Chart: Return Reason Net Financial Loss & Cumulative %
    pareto = (
        returned.groupby(["reason_category", "is_preventable"])
        .agg(
            return_count=("order_item_id", "count"),
            net_loss_inr=("net_financial_loss", "sum"),
        )
        .reset_index()
        .sort_values("net_loss_inr", ascending=False)
    )
    pareto["cum_pct"] = pareto["net_loss_inr"].cumsum() / pareto["net_loss_inr"].sum() * 100
    pareto["Label"] = np.where(pareto["is_preventable"] == 1, "Preventable", "Non-Preventable")

    fig, ax1 = plt.subplots(figsize=(11.5, 5.5))
    colors_p = [PALETTE["coral"] if lbl == "Preventable" else PALETTE["slate"] for lbl in pareto["Label"]]
    bars_p = ax1.bar(pareto["reason_category"], pareto["net_loss_inr"], color=colors_p, width=0.58)
    ax1.set_ylabel("Net Financial Loss (INR)", fontweight="bold")
    ax1.set_xlabel("Return Reason Category")
    ax1.tick_params(axis="x", rotation=18)
    ax1.yaxis.set_major_formatter(mticker.StrMethodFormatter("₹{x:,.0f}"))
    ax1.set_title("Pareto Analysis: Net Return Loss by Reason Category (Preventable vs. Non-Preventable)", fontsize=13, fontweight="bold", pad=12)

    ax2 = ax1.twinx()
    ax2.plot(pareto["reason_category"], pareto["cum_pct"], color=PALETTE["navy"], marker="D", linewidth=2.2, label="Cumulative Loss %")
    ax2.axhline(80, color=PALETTE["amber"], linestyle="--", linewidth=1.5, label="80% Pareto Threshold")
    ax2.set_ylabel("Cumulative Loss Share (%)", color=PALETTE["navy"], fontweight="bold")
    ax2.set_ylim(0, 110)
    ax2.grid(False)

    for idx, pct in enumerate(pareto["cum_pct"]):
        ax2.annotate(f"{pct:.1f}%", (idx, pct + 3.0), ha="center", fontsize=8.5, fontweight="bold", color=PALETTE["navy"])

    ax2.legend(loc="center right")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "07_pareto_return_reasons_loss.png", dpi=180)
    plt.close()


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    data = load_clean_data()
    kpis, monthly = compute_kpis(data)

    kpi_path = REPORTS_DIR / "kpis.json"
    with open(kpi_path, "w", encoding="utf-8") as f:
        json.dump(kpis, f, indent=2)
    print(f"Saved {kpi_path.relative_to(BASE_DIR)}")

    generate_charts(data, monthly)
    charts = sorted(p.name for p in CHARTS_DIR.glob("*.png"))
    print(f"Generated {len(charts)} charts in reports/charts/: {charts}")
    print("\nCore KPI Snapshot:")
    for k, v in kpis["core_kpis"].items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
