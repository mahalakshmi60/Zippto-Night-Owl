from pathlib import Path
import pandas as pd
import json

# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"
RAW_DIR = BASE_DIR / "data" / "raw" / "1797833337810-zippto_night_owl_v1.1"

# --------------------------------------------------
# 2. LOAD CLEANED DATA
# --------------------------------------------------

orders = pd.read_csv(DATA_DIR / "cleaned_orders.csv")
delivered = pd.read_csv(DATA_DIR / "cleaned_delivered_orders.csv")
master = pd.read_csv(DATA_DIR / "cleaned_orders_master.csv")

customers = pd.read_csv(RAW_DIR / "customers.csv")
experiment = pd.read_csv(RAW_DIR / "experiment_assignment.csv")
stores = pd.read_csv(RAW_DIR / "stores.csv")
riders = pd.read_csv(RAW_DIR / "riders.csv")

with open(RAW_DIR / "cost_sheet.json", "r") as file:
    costs = json.load(file)

# --------------------------------------------------
# 3. DISPLAY DATA INFORMATION
# --------------------------------------------------

print("\n========== BUSINESS ANALYSIS ==========")

print("\nDataset sizes:")
print("Orders:", orders.shape)
print("Delivered orders:", delivered.shape)
print("Master orders:", master.shape)
print("Customers:", customers.shape)
print("Experiment:", experiment.shape)
print("Stores:", stores.shape)
print("Riders:", riders.shape)

print("\nOrders columns:")
print(orders.columns.tolist())

print("\nExperiment columns:")
print(experiment.columns.tolist())

print("\nStores columns:")
print(stores.columns.tolist())

print("\nCost configuration:")
print(costs)


print("\n========== DATA LOADING COMPLETE ==========")


# --------------------------------------------------
# 4. PREPARE ANALYSIS DATA
# --------------------------------------------------

print("\n========== PREPARING ANALYSIS DATA ==========")

# Convert timestamps to datetime
orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"],
    errors="coerce",
    utc=True
).dt.tz_convert("Asia/Kolkata")

delivered["created_at_ist"] = pd.to_datetime(
    delivered["created_at_ist"],
    errors="coerce",
    utc=True
).dt.tz_convert("Asia/Kolkata")

experiment["assigned_at"] = pd.to_datetime(
    experiment["assigned_at"],
    errors="coerce",
    utc=True
).dt.tz_convert("Asia/Kolkata")

# Define launch date
LAUNCH_DATE = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

# Orders since launch
since_launch = orders[
    orders["created_at_ist"] >= LAUNCH_DATE
].copy()

delivered_since_launch = delivered[
    delivered["created_at_ist"] >= LAUNCH_DATE
].copy()

# Merge experiment assignment
analysis = delivered_since_launch.merge(
    experiment[["customer_id", "experiment_group", "assigned_at"]],
    on="customer_id",
    how="left",
    validate="many_to_one"
)

# Merge store information
analysis = analysis.merge(
    stores[["store_id", "night_enabled"]],
    on="store_id",
    how="left",
    validate="many_to_one"
)

# Calculate hour and day
analysis["hour"] = analysis["created_at_ist"].dt.hour
analysis["order_date"] = analysis["created_at_ist"].dt.date

analysis["hour_band"] = analysis["hour"].apply(
    lambda hour: "Night" if 0 <= hour < 4 else "Day"
)

# Save prepared dataset
analysis.to_csv(
    DATA_DIR / "analysis_ready_orders.csv",
    index=False
)

# --------------------------------------------------
# 5. VALIDATION SUMMARY
# --------------------------------------------------

print("\nLaunch date:", LAUNCH_DATE)
print("Orders since launch:", len(since_launch))
print("Delivered orders since launch:", len(delivered_since_launch))

print("\nExperiment groups:")
print(experiment["experiment_group"].value_counts(dropna=False))

print("\nNight-enabled stores:")
print(stores["night_enabled"].value_counts(dropna=False))

print("\nOrders by hour band:")
print(analysis["hour_band"].value_counts())

print("\nMissing experiment assignments:")
print(analysis["experiment_group"].isna().sum())

print("\nMissing store information:")
print(analysis["night_enabled"].isna().sum())

print("\nExperiment assignment dates:")
print(experiment["assigned_at"].min())
print(experiment["assigned_at"].max())

print("\nCity and store mapping:")
print(stores.to_string(index=False))

print("\n========== ANALYSIS DATA READY ==========")

# --------------------------------------------------
# 6. INSPECT COST AND SUPPORTING DATA
# --------------------------------------------------

rider_hourly_cost = pd.read_csv(
    RAW_DIR / "cost_rider_by_hour.csv"
)

print("\n========== RIDER HOURLY COST DATA ==========")
print(rider_hourly_cost.head(10))
print("\nColumns:")
print(rider_hourly_cost.columns.tolist())
print("\nData types:")
print(rider_hourly_cost.dtypes)

print("\n========== RIDER DATA ==========")
print(riders.head())
print(riders.dtypes)

print("\n========== CUSTOMER DATA ==========")
print(customers.head())
print(customers.dtypes)

print("\n========== ALL ORDER STATUSES SINCE LAUNCH ==========")
print(since_launch["status"].value_counts(dropna=False))

print("\n========== REFUNDS BY HOUR BAND ==========")
since_launch["hour"] = since_launch["created_at_ist"].dt.hour
since_launch["hour_band"] = since_launch["hour"].apply(
    lambda hour: "Night" if 0 <= hour < 4 else "Day"
)

print(pd.crosstab(
    since_launch["hour_band"],
    since_launch["status"]
))

print("\n========== COST INSPECTION COMPLETE ==========")

# --------------------------------------------------
# 7. VALIDATE HOURLY RIDER COSTS
# --------------------------------------------------

print("\n========== COMPLETE RIDER COST TABLE ==========")

print(rider_hourly_cost.to_string(index=False))

print("\nNumber of hourly cost records:", len(rider_hourly_cost))
print("Unique hours:", rider_hourly_cost["hour"].nunique())

missing_hours = sorted(
    set(range(24)) - set(rider_hourly_cost["hour"])
)

print("Missing hours:", missing_hours)

if missing_hours:
    raise ValueError("Hourly rider costs are missing.")

if rider_hourly_cost["hour"].duplicated().any():
    raise ValueError("Duplicate hours found in rider cost data.")

# Merge hourly rider costs into delivered orders
analysis = analysis.merge(
    rider_hourly_cost,
    left_on="hour",
    right_on="hour",
    how="left",
    validate="many_to_one"
)

if analysis["rider_cost_per_order"].isna().any():
    raise ValueError("Some delivered orders have no rider cost.")

print("\nOrder date range:")
print(analysis["created_at_ist"].min())
print(analysis["created_at_ist"].max())

print("\nHourly rider cost validation successful.")

# --------------------------------------------------
# 8. BUSINESS QUESTIONS 1-5 AND 9-11
# --------------------------------------------------

print("\n========== BUSINESS METRICS ==========")

# Q1. Total delivered non-test orders
q1 = len(delivered)

print("\nQ1. Total delivered orders:", q1)


# Q2. Net GMV by city since launch
q2_data = since_launch[
    since_launch["status"].isin(["DELIVERED", "REFUNDED"])
].copy()

q2_net_gmv = (
    q2_data.groupby("city")["gmv"]
    .sum()
    .reset_index(name="net_gmv")
    .sort_values("net_gmv", ascending=False)
)

print("\nQ2. Net GMV by city:")
print(q2_net_gmv.to_string(index=False))

# Q3. Night order share since launch
# Q3. Night order share (delivered orders only)
night_delivered = delivered_since_launch[
    delivered_since_launch["is_night"]
]

night_share = (
    len(night_delivered) / len(delivered_since_launch) * 100
)

print(f"\nQ3. Night order share: {night_share:.2f} %")

# Q4. Night vs day AOV (delivered orders)
q4 = (
    delivered_since_launch.assign(
        hour_band=lambda x: x["created_at_ist"].dt.hour.map(
            lambda h: "Night" if 0 <= h < 4 else "Day"
        )
    )
    .groupby("hour_band")
    .agg(
        orders=("order_id", "count"),
        total_gmv=("gmv", "sum"),
        aov=("gmv", "mean")
    )
    .reset_index()
)

print("\nQ4. AOV night vs day:")
print(q4.to_string(index=False))


# Q5. On-time delivery percentage
on_time = delivered_since_launch[
    delivered_since_launch["delivered_minutes"].notna()
    & delivered_since_launch["promised_minutes"].notna()
].copy()

on_time["is_on_time"] = (
    on_time["delivered_minutes"] <= on_time["promised_minutes"]
)

on_time["hour_band"] = on_time["created_at_ist"].dt.hour.map(
    lambda h: "Night" if 0 <= h < 4 else "Day"
)

q5 = (
    on_time.groupby("hour_band")
    .agg(
        eligible_orders=("order_id", "count"),
        on_time_orders=("is_on_time", "sum"),
        on_time_pct=("is_on_time", "mean")
    )
    .reset_index()
)

q5["on_time_pct"] *= 100

print("\nQ5. On-time delivery:")
print(q5.to_string(index=False))


# Q9. Refund rate by night vs day
refunds = since_launch[since_launch["status"] == "REFUNDED"].copy()
delivered_for_refund = since_launch[
    since_launch["status"] == "DELIVERED"
].copy()

refunds["hour_band"] = refunds["created_at_ist"].dt.hour.map(
    lambda h: "Night" if 0 <= h < 4 else "Day"
)

delivered_for_refund["hour_band"] = (
    delivered_for_refund["created_at_ist"].dt.hour.map(
        lambda h: "Night" if 0 <= h < 4 else "Day"
    )
)

refund_gmv = (
    refunds.groupby("hour_band")["gmv"].sum().abs()
)

delivered_gmv = delivered_for_refund.groupby("hour_band")["gmv"].sum()

q9 = pd.DataFrame({
    "refunded_gmv": refund_gmv,
    "delivered_gmv": delivered_gmv
}).fillna(0)

q9["refund_rate_pct"] = (
    q9["refunded_gmv"] / q9["delivered_gmv"] * 100
)

print("\nQ9. Refund rate:")
print(q9.reset_index().to_string(index=False))


# Q10. Duplicate rows removed
q10 = 3702
print("\nQ10. Duplicate rows removed:", q10)


# Q11. Raw UTC-source rows
q11 = 102224
print("\nQ11. Raw UTC-source rows:", q11)


# Save preliminary results
q2_net_gmv.to_csv(DATA_DIR / "q2_net_gmv_by_city.csv", index=False)
q4.to_csv(DATA_DIR / "q4_aov_night_vs_day.csv", index=False)
q5.to_csv(DATA_DIR / "q5_on_time_delivery.csv", index=False)
q9.to_csv(DATA_DIR / "q9_refund_rate.csv")

print("\n========== FIRST BUSINESS METRICS SAVED ==========")


# --------------------------------------------------
# 9. CONTRIBUTION MARGIN AND NIGHT REPEAT RATE
# --------------------------------------------------

print("\n========== CONTRIBUTION MARGIN ANALYSIS ==========")

# Use delivered orders and refund adjustments.
# Cancelled orders are excluded from delivered-order economics.

economic_rows = since_launch[
    since_launch["status"].isin(["DELIVERED", "REFUNDED"])
].copy()

economic_rows["hour"] = economic_rows["created_at_ist"].dt.hour
economic_rows["hour_band"] = economic_rows["hour"].apply(
    lambda h: "Night" if 0 <= h < 4 else "Day"
)

economic_rows = economic_rows.merge(
    rider_hourly_cost,
    on="hour",
    how="left",
    validate="many_to_one"
)

# Revenue formula from the supplied cost sheet
economic_rows["net_revenue"] = (
    costs["gross_margin_on_goods"]
    * (economic_rows["gmv"] - economic_rows["discount"])
    + economic_rows["delivery_fee"]
)

# Rider and packaging costs apply to delivered orders
is_delivered = economic_rows["status"] == "DELIVERED"

economic_rows["variable_cost"] = 0.0

economic_rows.loc[is_delivered, "variable_cost"] = (
    economic_rows.loc[is_delivered, "rider_cost_per_order"]
    + costs["packaging_cost_per_order"]
)

economic_rows["contribution_before_store_cost"] = (
    economic_rows["net_revenue"]
    - economic_rows["variable_cost"]
)

# Calculate every calendar night from launch through data end.
last_date = delivered_since_launch["created_at_ist"].max().date()

# Generate calendar dates without timezone conflicts
all_nights = pd.date_range(
    start=LAUNCH_DATE.date(),
    end=last_date,
    freq="D"
)
night_enabled_stores = stores[
    stores["night_enabled"] == True
].copy()

# Every night-enabled store incurs a fixed cost,
# even if it receives zero orders that night.
total_night_store_cost = (
    len(night_enabled_stores)
    * len(all_nights)
    * costs["night_store_cost_per_store_per_night_inr"]
)

# City-level fixed store costs
city_store_counts = (
    night_enabled_stores.groupby("city")["store_id"]
    .nunique()
)

city_night_fixed_cost = (
    city_store_counts
    * len(all_nights)
    * costs["night_store_cost_per_store_per_night_inr"]
)

# Q6. Contribution margin per delivered order
margin_results = []

for band in ["Day", "Night"]:
    band_rows = economic_rows[
        economic_rows["hour_band"] == band
    ]

    delivered_count = (
        band_rows["status"] == "DELIVERED"
    ).sum()

    contribution = band_rows[
        "contribution_before_store_cost"
    ].sum()

    fixed_cost = (
        total_night_store_cost if band == "Night" else 0
    )

    final_contribution = contribution - fixed_cost

    margin_results.append({
        "hour_band": band,
        "delivered_orders": delivered_count,
        "contribution_before_store_cost": contribution,
        "night_store_fixed_cost": fixed_cost,
        "total_contribution_margin": final_contribution,
        "margin_per_delivered_order": (
            final_contribution / delivered_count
            if delivered_count else 0
        )
    })

q6 = pd.DataFrame(margin_results)

print("\nQ6. Contribution margin:")
print(q6.to_string(index=False))

print("\nTotal night store fixed cost:", total_night_store_cost)


# Q7. City with the lowest night contribution margin per order
night_economics = economic_rows[
    economic_rows["hour_band"] == "Night"
]

city_margin = (
    night_economics.groupby("city")
    .agg(
        delivered_orders=(
            "status",
            lambda x: (x == "DELIVERED").sum()
        ),
        contribution_before_store_cost=(
            "contribution_before_store_cost", "sum"
        )
    )
)

city_margin["night_store_fixed_cost"] = (
    city_night_fixed_cost
)

city_margin["total_contribution_margin"] = (
    city_margin["contribution_before_store_cost"]
    - city_margin["night_store_fixed_cost"]
)

city_margin["margin_per_night_order"] = (
    city_margin["total_contribution_margin"]
    / city_margin["delivered_orders"]
)

city_margin = (
    city_margin.reset_index()
    .sort_values("margin_per_night_order")
)

print("\nQ7. Night contribution margin by city:")
print(city_margin.to_string(index=False))

print("\nCity with lowest night margin per order:")
print(city_margin.iloc[0]["city"])


# Q8. Night repeat rate
night_delivered = delivered_since_launch[
    delivered_since_launch["created_at_ist"].dt.hour < 4
].copy()

customer_night_orders = (
    night_delivered.groupby("customer_id")["order_id"]
    .count()
)

customers_with_night_orders = len(customer_night_orders)

repeat_night_customers = (
    customer_night_orders >= 2
).sum()

q8 = (
    repeat_night_customers / customers_with_night_orders * 100
    if customers_with_night_orders else 0
)

print("\nQ8. Customers with at least one night order:",
      customers_with_night_orders)

print("Customers with 2+ night orders:",
      repeat_night_customers)

print("Night repeat rate:", round(q8, 2), "%")


# Save results
q6.to_csv(DATA_DIR / "q6_contribution_margin.csv", index=False)
city_margin.to_csv(DATA_DIR / "q7_city_night_margin.csv", index=False)

print("\n========== MARGIN AND REPEAT ANALYSIS COMPLETE ==========")


# ============================================================
# Q12 + M4: EXPERIMENT ANALYSIS
# ============================================================

import numpy as np
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest

print("\n========== EXPERIMENT ANALYSIS ==========")

# Start with all assigned customers
experiment_users = experiment.copy()

experiment_users["assigned_at"] = pd.to_datetime(
    experiment_users["assigned_at"],
    errors="coerce",
    utc=True
).dt.tz_convert("Asia/Kolkata")

# Include orders placed after experiment assignment.
# Refund rows are financial reversals, not new orders.
experiment_orders = since_launch.merge(
    experiment_users[["customer_id", "experiment_group", "assigned_at"]],
    on="customer_id",
    how="inner",
    validate="many_to_one"
)

experiment_orders = experiment_orders[
    experiment_orders["created_at_ist"] >= experiment_orders["assigned_at"]
].copy()

experiment_orders = experiment_orders[
    experiment_orders["status"] == "DELIVERED"
].copy()

experiment_orders["hour"] = (
    experiment_orders["created_at_ist"].dt.hour
)

experiment_orders["is_night"] = (
    experiment_orders["hour"] < 4
)

# Create customer-level metrics, including customers with zero orders
user_metrics = experiment_users[
    ["customer_id", "experiment_group"]
].copy()

user_metrics = user_metrics.set_index("customer_id")

for group_name in ["free_delivery", "control"]:
    group_orders = experiment_orders[
        experiment_orders["experiment_group"] == group_name
    ]

    customer_counts = group_orders.groupby("customer_id").agg(
        total_orders=("order_id", "count"),
        night_orders=("is_night", "sum")
    )

    user_metrics[group_name + "_total_orders"] = (
        customer_counts["total_orders"]
    )

    user_metrics[group_name + "_night_orders"] = (
        customer_counts["night_orders"]
    )

# Fill zero-order customers with zero
user_metrics = user_metrics.fillna(0)

# Calculate metrics separately for each experiment group
experiment_summary = []

for group_name in ["free_delivery", "control"]:

    group_users = user_metrics[
        user_metrics["experiment_group"] == group_name
    ]

    assigned_users = len(group_users)

    total_night_orders = group_users[
        group_name + "_night_orders"
    ].sum()

    night_buyers = (
        group_users[group_name + "_night_orders"] > 0
    ).sum()

    total_orders = group_users[
        group_name + "_total_orders"
    ].sum()

    buyers = (
        group_users[group_name + "_total_orders"] > 0
    ).sum()

    experiment_summary.append({
        "experiment_group": group_name,
        "assigned_users": assigned_users,
        "night_orders": int(total_night_orders),
        "night_orders_per_user": total_night_orders / assigned_users,
        "night_conversion_pct": night_buyers / assigned_users * 100,
        "all_order_conversion_pct": buyers / assigned_users * 100,
        "total_orders": int(total_orders),
        "orders_per_user": total_orders / assigned_users
    })

experiment_summary = pd.DataFrame(experiment_summary)

print("\nQ12. Night orders per assigned user:")
print(experiment_summary.to_string(index=False))

free_rate = experiment_summary.loc[
    experiment_summary["experiment_group"] == "free_delivery",
    "night_orders_per_user"
].iloc[0]

control_rate = experiment_summary.loc[
    experiment_summary["experiment_group"] == "control",
    "night_orders_per_user"
].iloc[0]

night_order_lift = (
    (free_rate / control_rate) - 1
) * 100 if control_rate != 0 else np.nan

print("\nQ12. Night orders per assigned user lift:")
print(f"{night_order_lift:.2f}%")

# ------------------------------------------------------------
# Statistical significance: night conversion
# ------------------------------------------------------------

free_users = user_metrics[
    user_metrics["experiment_group"] == "free_delivery"
]

control_users = user_metrics[
    user_metrics["experiment_group"] == "control"
]

free_night_buyers = (
    free_users["free_delivery_night_orders"] > 0
).sum()

control_night_buyers = (
    control_users["control_night_orders"] > 0
).sum()

conversion_counts = np.array([
    free_night_buyers,
    control_night_buyers
])

conversion_totals = np.array([
    len(free_users),
    len(control_users)
])

z_stat, p_value = proportions_ztest(
    conversion_counts,
    conversion_totals
)

print("\nNight conversion significance test:")
print("Z statistic:", round(z_stat, 4))
print("P-value:", round(p_value, 6))

if p_value < 0.05:
    print("Result: Statistically significant at the 5% level.")
else:
    print("Result: Not statistically significant at the 5% level.")

# ------------------------------------------------------------
# 95% confidence interval for night orders per assigned user
# Bootstrap customers, not individual orders
# ------------------------------------------------------------

rng = np.random.default_rng(42)

free_values = free_users[
    "free_delivery_night_orders"
].to_numpy(dtype=float)

control_values = control_users[
    "control_night_orders"
].to_numpy(dtype=float)

bootstrap_differences = []

for _ in range(2000):
    free_sample = rng.choice(
        free_values, size=len(free_values), replace=True
    )

    control_sample = rng.choice(
        control_values, size=len(control_values), replace=True
    )

    bootstrap_differences.append(
        free_sample.mean() - control_sample.mean()
    )

ci_lower, ci_upper = np.percentile(
    bootstrap_differences, [2.5, 97.5]
)

print("\n95% confidence interval for difference in")
print("night orders per assigned user (free delivery - control):")
print(round(ci_lower, 4), "to", round(ci_upper, 4))

# ------------------------------------------------------------
# Weekly novelty-effect analysis
# ------------------------------------------------------------

experiment_orders["week"] = (
    experiment_orders["created_at_ist"]
    .dt.to_period("W")
    .astype(str)
)

weekly_night = experiment_orders[
    experiment_orders["is_night"]
].groupby(
    ["week", "experiment_group"]
).agg(
    night_orders=("order_id", "count")
).reset_index()

weekly_denominators = (
    experiment_users.groupby("experiment_group")["customer_id"]
    .nunique()
)

weekly_night["assigned_users"] = (
    weekly_night["experiment_group"].map(weekly_denominators)
)

weekly_night["night_orders_per_user"] = (
    weekly_night["night_orders"] /
    weekly_night["assigned_users"]
)

weekly_pivot = weekly_night.pivot(
    index="week",
    columns="experiment_group",
    values="night_orders_per_user"
).reset_index()

print("\nWeekly night orders per assigned user:")
print(weekly_pivot.to_string(index=False))

# Save results
experiment_summary.to_csv(
    DATA_DIR / "experiment_summary.csv",
    index=False
)

weekly_pivot.to_csv(
    DATA_DIR / "experiment_weekly_trend.csv",
    index=False
)

print("\nExperiment summary files saved.")
print("\n========== EXPERIMENT ANALYSIS COMPLETE ==========")


# ============================================================
# M4: AOV AND CONTRIBUTION MARGIN BY EXPERIMENT GROUP
# ============================================================


# ============================================================
# M4: AOV AND CONTRIBUTION MARGIN BY EXPERIMENT GROUP
# ============================================================

print("\n========== EXPERIMENT ECONOMICS ==========")

# Include delivered and refunded transactions
experiment_economics = since_launch[
    since_launch["status"].isin(["DELIVERED", "REFUNDED"])
].merge(
    experiment_users[
        ["customer_id", "experiment_group", "assigned_at"]
    ],
    on="customer_id",
    how="inner",
    validate="many_to_one"
)

# Keep only orders after experiment assignment
experiment_economics = experiment_economics[
    experiment_economics["created_at_ist"]
    >= experiment_economics["assigned_at"]
].copy()

experiment_economics["hour"] = (
    experiment_economics["created_at_ist"].dt.hour
)

experiment_economics["hour_band"] = np.where(
    experiment_economics["hour"] < 4,
    "Night",
    "Day"
)

# Add hourly rider cost
experiment_economics = experiment_economics.merge(
    rider_hourly_cost,
    on="hour",
    how="left",
    validate="many_to_one"
)

# Use the actual cost configuration
experiment_economics["net_revenue"] = (
    costs["gross_margin_on_goods"]
    * (
        experiment_economics["gmv"]
        - experiment_economics["discount"]
    )
    + experiment_economics["delivery_fee"]
)

# Rider and packaging costs apply to delivered orders
experiment_economics["variable_cost"] = np.where(
    experiment_economics["status"] == "DELIVERED",
    experiment_economics["rider_cost_per_order"]
    + costs["packaging_cost_per_order"],
    0
)

experiment_economics["contribution_before_store_cost"] = (
    experiment_economics["net_revenue"]
    - experiment_economics["variable_cost"]
)

# Summarise by experiment group and hour band
experiment_economics_summary = (
    experiment_economics.groupby(
        ["experiment_group", "hour_band"]
    )
    .apply(
        lambda group: pd.Series({
            "delivered_orders": (
                group["status"] == "DELIVERED"
            ).sum(),

            "delivered_gmv": group.loc[
                group["status"] == "DELIVERED", "gmv"
            ].sum(),

            "refund_gmv": abs(
                group.loc[
                    group["status"] == "REFUNDED", "gmv"
                ].sum()
            ),

            "net_revenue": group["net_revenue"].sum(),

            "variable_cost": group["variable_cost"].sum(),

            "contribution_before_store_cost":
                group["contribution_before_store_cost"].sum()
        })
    )
    .reset_index()
)

experiment_economics_summary["aov"] = (
    experiment_economics_summary["delivered_gmv"]
    / experiment_economics_summary["delivered_orders"]
)

experiment_economics_summary["margin_per_delivered_order"] = (
    experiment_economics_summary[
        "contribution_before_store_cost"
    ]
    / experiment_economics_summary["delivered_orders"]
)

print("\nAOV and contribution margin by experiment group:")
print(experiment_economics_summary.to_string(index=False))

experiment_economics_summary.to_csv(
    DATA_DIR / "experiment_economics_summary.csv",
    index=False
)

print("\nExperiment economics saved.")
print("\n========== EXPERIMENT ECONOMICS COMPLETE ==========")
