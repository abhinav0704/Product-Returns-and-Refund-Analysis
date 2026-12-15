"""
Interactive Streamlit Dashboard: Product Returns and Refund Analysis
Organization: VeloCart Retail Pvt. Ltd. (100% Synthetic Dataset, SEED=42)
Author: Abhinav Yadav
"""

from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

st.set_page_config(
    page_title="Product Returns & Refund Analysis | VeloCart",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data" / "clean"


def safe_div(num: float, den: float, scale: float = 1.0) -> float:
    if den is None or den == 0 or pd.isna(den):
        return 0.0
    return float((num / den) * scale)


@st.cache_data
def load_analytical_data() -> pd.DataFrame:
    customers = pd.read_csv(CLEAN_DIR / "customers.csv")
    products = pd.read_csv(CLEAN_DIR / "products.csv")
    warehouses = pd.read_csv(CLEAN_DIR / "warehouses.csv")
    reasons = pd.read_csv(CLEAN_DIR / "return_reasons.csv")
    orders = pd.read_csv(CLEAN_DIR / "orders.csv")
    items = pd.read_csv(CLEAN_DIR / "order_items_returns.csv")
    refunds = pd.read_csv(CLEAN_DIR / "refund_transactions.csv")

    df = (
        items.merge(
            orders[["order_id", "sales_channel", "payment_method", "discount_pct", "order_status"]],
            on="order_id",
            how="left",
        )
        .merge(
            customers[["customer_id", "customer_segment", "region", "city_tier", "age_group", "gender", "account_tenure_months"]],
            on="customer_id",
            how="left",
        )
        .merge(
            products[["product_id", "product_name", "category", "sub_category", "brand", "unit_price", "avg_rating", "is_fragile"]],
            on="product_id",
            how="left",
        )
        .merge(
            warehouses[["warehouse_id", "warehouse_name", "courier_partner", "dispatch_sla_hours"]],
            on="warehouse_id",
            how="left",
        )
        .merge(
            reasons[["return_reason_id", "reason_code", "reason_category", "is_preventable", "fault_owner"]],
            on="return_reason_id",
            how="left",
        )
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
    df["order_dt"] = pd.to_datetime(df["order_date"])
    df["year_month"] = df["order_dt"].dt.to_period("M").astype(str)
    df["delay_bucket"] = np.where(
        df["delivery_delay_days"].isna(),
        "Not Delivered",
        np.where(
            df["delivery_delay_days"] <= 0,
            "On-Time / Early",
            np.where(df["delivery_delay_days"] <= 2, "1-2 Days Late", "3+ Days Late"),
        ),
    )
    return df


def compute_filtered_metrics(fdf: pd.DataFrame) -> dict:
    delivered = fdf[fdf["order_status"] == "Delivered"]
    returned = delivered[delivered["is_returned"] == 1]
    comp_ref = returned[returned["refund_status"] == "Completed"]
    resolved_ref = returned[returned["refund_status"].isin(["Completed", "Rejected"])]

    del_cnt = int(len(delivered))
    ret_cnt = int(len(returned))
    ret_rate = safe_div(ret_cnt, del_cnt, 100.0)
    gross_sales = float(delivered["net_sales_amount"].sum())
    comp_refund_amt = float(comp_ref["approved_refund_amount"].sum())
    refund_rev_pct = safe_div(comp_refund_amt, gross_sales, 100.0)
    net_loss = float(returned["net_financial_loss"].dropna().sum())
    avg_refund = float(comp_ref["approved_refund_amount"].mean()) if len(comp_ref) else 0.0
    med_refund = float(comp_ref["approved_refund_amount"].median()) if len(comp_ref) else 0.0
    avg_tat = float(comp_ref["refund_turnaround_days"].mean()) if len(comp_ref) else 0.0
    med_tat = float(comp_ref["refund_turnaround_days"].median()) if len(comp_ref) else 0.0
    prev_cnt = int((returned["is_preventable"] == 1).sum())
    prev_share = safe_div(prev_cnt, ret_cnt, 100.0)
    approval_rate = safe_div(len(comp_ref), len(resolved_ref), 100.0)

    return {
        "delivered": delivered,
        "returned": returned,
        "comp_ref": comp_ref,
        "del_cnt": del_cnt,
        "ret_cnt": ret_cnt,
        "ret_rate": ret_rate,
        "gross_sales": gross_sales,
        "comp_refund_amt": comp_refund_amt,
        "refund_rev_pct": refund_rev_pct,
        "net_loss": net_loss,
        "avg_refund": avg_refund,
        "med_refund": med_refund,
        "avg_tat": avg_tat,
        "med_tat": med_tat,
        "prev_cnt": prev_cnt,
        "prev_share": prev_share,
        "approval_rate": approval_rate,
    }


def main() -> None:
    df = load_analytical_data()

    st.title("📦 Product Returns and Refund Analysis")
    st.caption(
        "Data Source: **VeloCart Retail Pvt. Ltd.** cleaned warehouse tables (`data/clean/*.csv`) — "
        "**100% synthetic dataset** (`SEED = 42`, Jan 2024 – Dec 2025) built for academic analytics."
    )

    # Sidebar Navigation & Filters
    st.sidebar.header("Navigation")
    page = st.sidebar.radio(
        "Select Section",
        ["Overview", "Drivers & Pareto", "SLA & Refunds", "Insights", "Data Explorer"],
    )

    st.sidebar.markdown("---")
    st.sidebar.header("Global Filters")

    min_dt = df["order_dt"].min().date()
    max_dt = df["order_dt"].max().date()
    date_range = st.sidebar.date_input(
        "Order Date Range",
        value=(min_dt, max_dt),
        min_value=min_dt,
        max_value=max_dt,
    )
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_dt, end_dt = date_range
    else:
        start_dt, end_dt = min_dt, max_dt

    cats = sorted(df["category"].dropna().unique())
    sel_cats = st.sidebar.multiselect("Product Category", cats, default=cats)

    regs = sorted(df["region"].dropna().unique())
    sel_regs = st.sidebar.multiselect("Region", regs, default=regs)

    pays = sorted(df["payment_method"].dropna().unique())
    sel_pays = st.sidebar.multiselect("Payment Method", pays, default=pays)

    chans = sorted(df["sales_channel"].dropna().unique())
    sel_chans = st.sidebar.multiselect("Sales Channel", chans, default=chans)

    segs = sorted(df["customer_segment"].dropna().unique())
    sel_segs = st.sidebar.multiselect("Customer Segment", segs, default=segs)

    mask = (
        (df["order_dt"].dt.date >= start_dt)
        & (df["order_dt"].dt.date <= end_dt)
        & (df["category"].isin(sel_cats))
        & (df["region"].isin(sel_regs))
        & (df["payment_method"].isin(sel_pays))
        & (df["sales_channel"].isin(sel_chans))
        & (df["customer_segment"].isin(sel_segs))
    )
    fdf = df.loc[mask].copy()

    if fdf.empty:
        st.warning("No records match the current filter selection. Please broaden one or more sidebar filters.")
        return

    m = compute_filtered_metrics(fdf)
    delivered = m["delivered"]
    returned = m["returned"]

    if delivered.empty:
        st.warning("No delivered orders match the selected filters (only Cancelled or In-Transit orders present).")
        return

    # Top 4 KPI Cards (always visible & updated by filters)
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Delivered Order Items", f"{m['del_cnt']:,}", f"{m['ret_cnt']:,} returned")
    k2.metric("Return Rate (%)", f"{m['ret_rate']:.2f}%", f"{m['prev_share']:.1f}% preventable")
    k3.metric("Completed Refunds (INR)", f"₹{m['comp_refund_amt']:,.0f}", f"{m['refund_rev_pct']:.2f}% of revenue")
    k4.metric("Net Financial Loss (INR)", f"₹{m['net_loss']:,.0f}", f"Med TAT: {m['med_tat']:.1f} days")

    st.markdown("---")

    # ------------------------------------------------------------------
    # PAGE 1: OVERVIEW
    # ------------------------------------------------------------------
    if page == "Overview":
        monthly = (
            delivered.groupby("year_month")
            .agg(
                delivered_items=("order_item_id", "count"),
                returned_items=("is_returned", "sum"),
                gross_sales=("net_sales_amount", "sum"),
            )
            .reset_index()
            .sort_values("year_month")
        )
        monthly["return_rate_pct"] = (monthly["returned_items"] / monthly["delivered_items"] * 100).round(2)

        fig_trend = make_subplots(specs=[[{"secondary_y": True}]])
        fig_trend.add_trace(
            go.Bar(x=monthly["year_month"], y=monthly["delivered_items"], name="Delivered Items", marker_color="#CBD5E1"),
            secondary_y=False,
        )
        fig_trend.add_trace(
            go.Scatter(
                x=monthly["year_month"],
                y=monthly["return_rate_pct"],
                name="Return Rate (%)",
                mode="lines+markers",
                line=dict(color="#E05A47", width=3),
            ),
            secondary_y=True,
        )
        fig_trend.update_layout(title="Monthly Delivered Order Volume vs. Return Rate (%)", hovermode="x unified", height=400)
        fig_trend.update_yaxes(title_text="Delivered Items", secondary_y=False)
        fig_trend.update_yaxes(title_text="Return Rate (%)", secondary_y=True)
        st.plotly_chart(fig_trend, width="stretch")

        c1, c2 = st.columns(2)
        with c1:
            cat_df = (
                delivered.groupby("category")
                .agg(delivered=("order_item_id", "count"), returned=("is_returned", "sum"), net_loss=("net_financial_loss", "sum"))
                .reset_index()
            )
            cat_df["return_rate_pct"] = (cat_df["returned"] / cat_df["delivered"] * 100).round(2)
            cat_df = cat_df.sort_values("return_rate_pct", ascending=True)
            fig_cat = px.bar(
                cat_df,
                x="return_rate_pct",
                y="category",
                orientation="h",
                color="net_loss",
                color_continuous_scale="Tealgrn",
                text="return_rate_pct",
                title="Return Rate (%) & Net Loss by Category",
                labels={"return_rate_pct": "Return Rate (%)", "category": "Category", "net_loss": "Net Loss (INR)"},
            )
            fig_cat.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
            st.plotly_chart(fig_cat, width="stretch")

        with c2:
            pay_df = (
                delivered.groupby("payment_method")
                .agg(delivered=("order_item_id", "count"), returned=("is_returned", "sum"))
                .reset_index()
            )
            pay_df["return_rate_pct"] = (pay_df["returned"] / pay_df["delivered"] * 100).round(2)
            pay_df = pay_df.sort_values("return_rate_pct", ascending=False)
            fig_pay = px.bar(
                pay_df,
                x="payment_method",
                y="return_rate_pct",
                color="return_rate_pct",
                color_continuous_scale="Reds",
                text="return_rate_pct",
                title="Return Rate (%) by Payment Method",
                labels={"payment_method": "Payment Method", "return_rate_pct": "Return Rate (%)"},
            )
            fig_pay.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
            st.plotly_chart(fig_pay, width="stretch")

    # ------------------------------------------------------------------
    # PAGE 2: DRIVERS & PARETO
    # ------------------------------------------------------------------
    elif page == "Drivers & Pareto":
        if returned.empty:
            st.info("No returned items exist in the currently filtered slice.")
            return

        c1, c2 = st.columns(2)
        with c1:
            heat = (
                delivered.pivot_table(
                    index="category",
                    columns="delay_bucket",
                    values="is_returned",
                    aggfunc="mean",
                )
                * 100
            ).round(2)
            cols_order = [c for c in ["On-Time / Early", "1-2 Days Late", "3+ Days Late"] if c in heat.columns]
            heat = heat[cols_order]
            fig_heat = px.imshow(
                heat,
                text_auto=".1f",
                color_continuous_scale="YlOrRd",
                title="Return Rate (%) Heatmap: Category vs. Delivery SLA",
                labels=dict(x="Delivery SLA Bucket", y="Category", color="Return Rate (%)"),
            )
            st.plotly_chart(fig_heat, width="stretch")

        with c2:
            pareto = (
                returned.groupby(["reason_category", "is_preventable"])
                .agg(return_count=("order_item_id", "count"), net_loss=("net_financial_loss", "sum"))
                .reset_index()
                .sort_values("net_loss", ascending=False)
            )
            total_loss = pareto["net_loss"].sum()
            pareto["cum_pct"] = (pareto["net_loss"].cumsum() / total_loss * 100).round(2) if total_loss > 0 else 0.0
            fig_par = make_subplots(specs=[[{"secondary_y": True}]])
            fig_par.add_trace(
                go.Bar(x=pareto["reason_category"], y=pareto["net_loss"], name="Net Loss (INR)", marker_color="#1B365D"),
                secondary_y=False,
            )
            fig_par.add_trace(
                go.Scatter(
                    x=pareto["reason_category"],
                    y=pareto["cum_pct"],
                    name="Cumulative %",
                    mode="lines+markers",
                    line=dict(color="#E69F00", width=3),
                ),
                secondary_y=True,
            )
            fig_par.update_layout(title="Pareto: Net Financial Loss by Return Reason", height=420)
            fig_par.update_yaxes(title_text="Net Loss (INR)", secondary_y=False)
            fig_par.update_yaxes(title_text="Cumulative %", range=[0, 110], secondary_y=True)
            st.plotly_chart(fig_par, width="stretch")

        sub_df = (
            delivered.groupby("sub_category")
            .agg(delivered=("order_item_id", "count"), returned=("is_returned", "sum"))
            .reset_index()
        )
        sub_df["return_rate_pct"] = (sub_df["returned"] / sub_df["delivered"] * 100).round(2)
        sub_df = sub_df.sort_values("return_rate_pct", ascending=False)
        fig_sub = px.bar(
            sub_df,
            x="sub_category",
            y="return_rate_pct",
            color="return_rate_pct",
            color_continuous_scale="RdYlBu_r",
            text="return_rate_pct",
            title="Sub-Category Return Rate Ranking (%)",
            labels={"sub_category": "Sub-Category", "return_rate_pct": "Return Rate (%)"},
        )
        fig_sub.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        st.plotly_chart(fig_sub, width="stretch")

    # ------------------------------------------------------------------
    # PAGE 3: SLA & REFUNDS
    # ------------------------------------------------------------------
    elif page == "SLA & Refunds":
        if returned.empty:
            st.info("No refund transactions exist in the currently filtered slice.")
            return

        c1, c2 = st.columns(2)
        with c1:
            stat_df = (
                returned.groupby(["refund_status", "refund_method"])
                .size()
                .reset_index(name="count")
            )
            fig_stat = px.bar(
                stat_df,
                x="refund_status",
                y="count",
                color="refund_method",
                barmode="stack",
                title="Refund Transactions by Status & Method",
                labels={"refund_status": "Refund Status", "count": "Transactions", "refund_method": "Method"},
            )
            st.plotly_chart(fig_stat, width="stretch")

        with c2:
            wh_df = (
                delivered.groupby(["warehouse_name", "courier_partner"])
                .agg(
                    delivered=("order_item_id", "count"),
                    returned=("is_returned", "sum"),
                    avg_tat=("refund_turnaround_days", "mean"),
                )
                .reset_index()
            )
            wh_df["return_rate_pct"] = (wh_df["returned"] / wh_df["delivered"] * 100).round(2)
            wh_df["hub_label"] = wh_df["warehouse_name"] + " (" + wh_df["courier_partner"] + ")"
            wh_df = wh_df.sort_values("return_rate_pct", ascending=True)
            fig_wh = px.bar(
                wh_df,
                x="return_rate_pct",
                y="hub_label",
                orientation="h",
                color="avg_tat",
                color_continuous_scale="Blues",
                title="Warehouse & Courier Return Rate (%) and Avg Refund TAT",
                labels={"return_rate_pct": "Return Rate (%)", "hub_label": "Hub (Courier)", "avg_tat": "Avg TAT (Days)"},
            )
            st.plotly_chart(fig_wh, width="stretch")

        comp_refs = m["comp_ref"]
        if not comp_refs.empty:
            fig_hist = px.histogram(
                comp_refs,
                x="approved_refund_amount",
                nbins=30,
                color="refund_method",
                title="Distribution of Completed Refund Payouts (INR)",
                labels={"approved_refund_amount": "Approved Refund Amount (INR)"},
            )
            st.plotly_chart(fig_hist, width="stretch")

    # ------------------------------------------------------------------
    # PAGE 4: DYNAMIC INSIGHTS (100% computed from filtered data)
    # ------------------------------------------------------------------
    elif page == "Insights":
        st.subheader("Live Computed Insights (Updates Dynamically with Filters)")

        if returned.empty:
            st.info("No returned items in the filtered view to generate return insights.")
            return

        top_cat_row = (
            delivered.groupby("category")
            .agg(deliv=("order_item_id", "count"), ret=("is_returned", "sum"), loss=("net_financial_loss", "sum"))
            .assign(rate=lambda x: x["ret"] / x["deliv"] * 100)
            .sort_values("ret", ascending=False)
        )
        top_vol_cat = top_cat_row.index[0]
        top_vol_rate = top_cat_row.iloc[0]["rate"]
        top_vol_share = safe_div(top_cat_row.iloc[0]["ret"], m["ret_cnt"], 100.0)

        top_loss_row = top_cat_row.sort_values("loss", ascending=False)
        top_loss_cat = top_loss_row.index[0]
        top_loss_val = top_loss_row.iloc[0]["loss"]

        top_reason_row = (
            returned.groupby("reason_category")["net_financial_loss"].sum().sort_values(ascending=False)
        )
        top_reason = top_reason_row.index[0]
        top_reason_loss = top_reason_row.iloc[0]

        cod_row = delivered[delivered["payment_method"] == "Cash on Delivery"]
        upi_row = delivered[delivered["payment_method"] == "UPI"]
        cod_rate = safe_div(float(cod_row["is_returned"].sum()), float(len(cod_row)), 100.0)
        upi_rate = safe_div(float(upi_row["is_returned"].sum()), float(len(upi_row)), 100.0)

        cust_ret_counts = returned.groupby("customer_id").size().sort_values(ascending=False)
        top_20_n = max(1, int(np.ceil(len(cust_ret_counts) * 0.20)))
        top_20_share = safe_div(float(cust_ret_counts.iloc[:top_20_n].sum()), float(cust_ret_counts.sum()), 100.0)

        st.markdown(
            f"""
1. **Return Volume & Financial Exposure:** Across **{m['del_cnt']:,}** delivered items in the current filter slice, **{m['ret_cnt']:,}** items were returned (**{m['ret_rate']:.2f}%** return rate), generating **₹{m['comp_refund_amt']:,.2f}** in completed refunds (**{m['refund_rev_pct']:.2f}%** of delivered revenue) and **₹{m['net_loss']:,.2f}** in total net financial loss.
2. **Volume Leader vs. Value-Loss Leader:** **{top_vol_cat}** drives the highest return volume (**{top_vol_share:.1f}%** share of returns, **{top_vol_rate:.2f}%** return rate), while **{top_loss_cat}** accounts for the largest financial loss (**₹{top_loss_val:,.2f}**).
3. **Preventable Root Causes:** **{m['prev_share']:.1f}%** (**{m['prev_cnt']:,}** items) of returns in this selection are preventable, led by **{top_reason}** (**₹{top_reason_loss:,.2f}** in net loss).
4. **Payment Method Comparison:** Within the filtered data, `Cash on Delivery` shows a **{cod_rate:.2f}%** return rate versus **{upi_rate:.2f}%** for `UPI` (where present in selection).
5. **Turnaround & Concentration:** Completed refunds settle in a median of **{m['med_tat']:.1f} days** (mean **{m['avg_tat']:.2f} days**), with a **{m['approval_rate']:.1f}%** approval rate among resolved claims. The top 20% of returning customers in this slice represent **{top_20_share:.1f}%** of returned items.
            """
        )

    # ------------------------------------------------------------------
    # PAGE 5: DATA EXPLORER
    # ------------------------------------------------------------------
    elif page == "Data Explorer":
        st.subheader("Filtered Return & Order Line-Item Records")
        display_cols = [
            "order_item_id", "order_id", "order_date", "category", "sub_category",
            "region", "sales_channel", "payment_method", "customer_segment",
            "order_status", "is_returned", "return_status", "reason_category",
            "refund_status", "net_sales_amount", "approved_refund_amount",
            "net_financial_loss", "refund_turnaround_days",
        ]
        st.write(f"Showing top 500 of **{len(fdf):,}** filtered rows:")
        st.dataframe(fdf[display_cols].head(500), width="stretch")

        csv_bytes = fdf[display_cols].to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download Filtered CSV",
            data=csv_bytes,
            file_name="velokart_filtered_returns.csv",
            mime="text/csv",
        )


if __name__ == "__main__":
    main()
