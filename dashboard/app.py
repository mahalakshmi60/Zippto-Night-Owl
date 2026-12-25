
from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px

# -----------------------------
# PAGE CONFIGURATION
# -----------------------------
st.set_page_config(
    page_title="Zippto Night Owl Analytics",
    page_icon="🌙",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"

st.title("🌙 Zippto Night Owl")
st.subheader("Late-Night Delivery: Profitability & Customer Behaviour")
st.caption("Business analysis | Launch period: 28 September – 22 November 2026")

# -----------------------------
# LOAD DATA
# -----------------------------
@st.cache_data
def load_data():
    orders = pd.read_csv(
        DATA_DIR / "analysis_ready_orders.csv",
        parse_dates=["created_at_ist"]
    )

    experiment = pd.read_csv(DATA_DIR / "experiment_summary.csv")
    margin = pd.read_csv(DATA_DIR / "q6_contribution_margin.csv")
    city_margin = pd.read_csv(DATA_DIR / "q7_city_night_margin.csv")
    aov = pd.read_csv(DATA_DIR / "q4_aov_night_vs_day.csv")
    on_time = pd.read_csv(DATA_DIR / "q5_on_time_delivery.csv")
    weekly = pd.read_csv(DATA_DIR / "experiment_weekly_trend.csv")
    economics = pd.read_csv(DATA_DIR / "experiment_economics_summary.csv")

    return orders, experiment, margin, city_margin, aov, on_time, weekly, economics


(
    orders,
    experiment,
    margin,
    city_margin,
    aov,
    on_time,
    weekly,
    economics
) = load_data()

# -----------------------------
# FILTERS
# -----------------------------
st.sidebar.header("Dashboard Filters")

if "city" in orders.columns:
    cities = sorted(orders["city"].dropna().unique())
    selected_cities = st.sidebar.multiselect(
        "Select city",
        cities,
        default=cities
    )
    orders = orders[orders["city"].isin(selected_cities)]

if "hour_band" in orders.columns:
    bands = sorted(orders["hour_band"].dropna().unique())
    selected_bands = st.sidebar.multiselect(
        "Select hour band",
        bands,
        default=bands
    )
    orders = orders[orders["hour_band"].isin(selected_bands)]

if "experiment_group" in orders.columns:
    groups = sorted(orders["experiment_group"].dropna().unique())
    selected_groups = st.sidebar.multiselect(
        "Experiment group",
        groups,
        default=groups
    )
    orders = orders[orders["experiment_group"].isin(selected_groups)]

if "created_at_ist" in orders.columns and not orders.empty:
    min_date = orders["created_at_ist"].min().date()
    max_date = orders["created_at_ist"].max().date()

    selected_dates = st.sidebar.date_input(
        "Select date range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )

    if isinstance(selected_dates, tuple) and len(selected_dates) == 2:
        start_date, end_date = selected_dates
        orders = orders[
            orders["created_at_ist"].dt.date.between(start_date, end_date)
        ]

# -----------------------------
# KPI METRICS
# -----------------------------
delivered = orders[orders["status"] == "DELIVERED"].copy()

total_orders = len(delivered)
total_gmv = delivered["gmv"].sum() if total_orders else 0
aov_value = total_gmv / total_orders if total_orders else 0

# Customer repeat rate
repeat_rate = 0
if total_orders:
    customer_orders = delivered.groupby("customer_id").size()
    repeat_rate = (customer_orders >= 2).mean() * 100

# On-time delivery
on_time_rate = 0
if total_orders:
    on_time_rate = (
        delivered["delivered_minutes"] <= delivered["promised_minutes"]
    ).mean() * 100

# Contribution before fixed night-store costs
rider_costs = {
    **{hour: 58 for hour in range(0, 4)},
    **{hour: 42 for hour in [4, 5, 22, 23]},
    **{hour: 34 for hour in range(6, 22)}
}

margin_per_order = 0

if total_orders:
    delivered["hour"] = pd.to_numeric(delivered["hour"], errors="coerce")
    delivered["rider_cost"] = delivered["hour"].map(rider_costs)

    net_revenue = (
        0.22 * (delivered["gmv"] - delivered["discount"])
        + delivered["delivery_fee"]
    )

    variable_cost = delivered["rider_cost"] + 7

    margin_per_order = (
        net_revenue.sum() - variable_cost.sum()
    ) / total_orders

# Display KPIs
st.header("Business Performance")

c1, c2, c3 = st.columns(3)
c1.metric("Delivered Orders", f"{total_orders:,}")
c2.metric("GMV", f"₹{total_gmv:,.0f}")
c3.metric("Average Order Value", f"₹{aov_value:,.2f}")

c4, c5, c6 = st.columns(3)
c4.metric("Customer Repeat Rate", f"{repeat_rate:.2f}%")
c5.metric("On-Time Delivery", f"{on_time_rate:.2f}%")
c6.metric("Contribution per Order", f"₹{margin_per_order:,.2f}")

# -----------------------------
# CONTRIBUTION MARGIN
# -----------------------------
st.header("Contribution Margin: Day vs Night")

margin_data = delivered.copy()

margin_data["net_revenue"] = (
    0.22 * (margin_data["gmv"] - margin_data["discount"])
    + margin_data["delivery_fee"]
)

margin_data["rider_cost"] = margin_data["hour"].map(rider_costs)

margin_data["variable_cost"] = margin_data["rider_cost"] + 7

margin_data["contribution_before_store_cost"] = (
    margin_data["net_revenue"] - margin_data["variable_cost"]
)

margin_by_band = (
    margin_data.groupby("hour_band")
    .agg(
        delivered_orders=("order_id", "count"),
        contribution_before_store_cost=(
            "contribution_before_store_cost", "sum"
        )
    )
    .reset_index()
)

margin_by_band["margin_per_order"] = (
    margin_by_band["contribution_before_store_cost"]
    / margin_by_band["delivered_orders"]
)

fig_margin = px.bar(
    margin_by_band,
    x="hour_band",
    y="margin_per_order",
    color="hour_band",
    title="Contribution Before Fixed Store Costs per Order"
)

st.plotly_chart(fig_margin, use_container_width=True)
st.dataframe(margin_by_band, width="stretch", hide_index=True)

# -----------------------------
# CITY PERFORMANCE
# -----------------------------
st.header("Night Contribution Margin by City")

night_data = delivered[
    delivered["hour_band"] == "Night"
].copy()

night_data["rider_cost"] = night_data["hour"].map(rider_costs)

night_data["net_revenue"] = (
    0.22 * (night_data["gmv"] - night_data["discount"])
    + night_data["delivery_fee"]
)

night_data["variable_cost"] = night_data["rider_cost"] + 7

night_data["contribution"] = (
    night_data["net_revenue"] - night_data["variable_cost"]
)

city_margin_dynamic = (
    night_data.groupby("city")
    .agg(
        delivered_orders=("order_id", "count"),
        contribution=("contribution", "sum")
    )
    .reset_index()
)

city_margin_dynamic["margin_per_night_order"] = (
    city_margin_dynamic["contribution"]
    / city_margin_dynamic["delivered_orders"]
)

fig_city = px.bar(
    city_margin_dynamic,
    x="city",
    y="margin_per_night_order",
    color="city",
    title="Night Contribution Before Fixed Store Costs per Order"
)

st.plotly_chart(fig_city, use_container_width=True)

st.dataframe(
    city_margin_dynamic,
    width="stretch",
    hide_index=True
)

# -----------------------------
# AOV AND ON-TIME PERFORMANCE
# -----------------------------
st.header("Order Quality and Delivery Performance")

aov_dynamic = (
    delivered.groupby("hour_band")
    .agg(
        total_orders=("order_id", "count"),
        total_gmv=("gmv", "sum")
    )
    .reset_index()
)

aov_dynamic["aov"] = (
    aov_dynamic["total_gmv"] / aov_dynamic["total_orders"]
)

left, right = st.columns(2)

with left:
    st.subheader("Average Order Value")

    fig_aov = px.bar(
        aov_dynamic,
        x="hour_band",
        y="aov",
        color="hour_band",
        title="AOV by Day and Night"
    )

    st.plotly_chart(fig_aov, use_container_width=True)

with right:
    st.subheader("On-Time Delivery")

    delivered["is_on_time"] = (
        delivered["delivered_minutes"]
        <= delivered["promised_minutes"]
    )

    ontime_dynamic = (
        delivered.groupby("hour_band")
        .agg(on_time_pct=("is_on_time", "mean"))
        .reset_index()
    )

    ontime_dynamic["on_time_pct"] *= 100

    fig_ontime = px.bar(
        ontime_dynamic,
        x="hour_band",
        y="on_time_pct",
        color="hour_band",
        title="On-Time Delivery Percentage"
    )

    st.plotly_chart(fig_ontime, use_container_width=True)

# -----------------------------
# EXPERIMENT ANALYSIS
# -----------------------------
st.header("Free Delivery Experiment")

st.caption(
    "Overall experiment results across all assigned customers. "
    "These results are not changed by the dashboard's order filters."
)

st.subheader("Customer Behaviour")

st.dataframe(
    experiment,
    width="stretch",
    hide_index=True
)

fig_experiment = px.bar(
    experiment,
    x="experiment_group",
    y="night_orders_per_user",
    color="experiment_group",
    title="Night Orders per Assigned User"
)

st.plotly_chart(fig_experiment, use_container_width=True)

# Weekly experiment trend
st.subheader("Weekly Night Orders per Assigned User")

fig_weekly = px.line(
    weekly,
    x="week",
    y=["control", "free_delivery"],
    markers=True,
    title="Weekly Experiment Trend"
)

st.plotly_chart(fig_weekly, use_container_width=True)

# Experiment unit economics
st.subheader("Experiment Unit Economics")

fig_economics = px.bar(
    economics,
    x="experiment_group",
    y="margin_per_delivered_order",
    color="hour_band",
    barmode="group",
    title="Contribution per Delivered Order"
)

st.plotly_chart(fig_economics, use_container_width=True)

st.dataframe(
    economics,
    width="stretch",
    hide_index=True
)

# Corrected statistical interpretation
st.subheader("Experiment Findings")

st.write(
    "**Night orders per assigned user increased by 14.79% "
    "in the free-delivery group compared with control.**"
)

st.write(
    "**Night conversion:** 21.45% for free delivery versus "
    "21.13% for control. The difference was not statistically "
    "significant (p-value = 0.4227)."
)

st.write(
    "**95% confidence interval:** 0.0649 to 0.1245 additional "
    "night orders per assigned user."
)

st.write(
    "**Night contribution per delivered order:** ₹33.63 "
    "for free delivery versus ₹57.81 for control, "
    "before fixed night-store costs."
)

st.caption(
    "Experiment results are calculated at the assigned-customer level. "
    "Contribution figures exclude fixed night-store costs."
)

# -----------------------------
# ORDER-LEVEL DRILL DOWN
# -----------------------------
st.header("Order-Level Data Explorer")

st.caption("Filtered order records for detailed inspection.")

st.dataframe(
    orders,
    width="stretch",
    hide_index=True
)

st.success("Dashboard loaded successfully.")
