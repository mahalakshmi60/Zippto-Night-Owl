
from pathlib import Path
import pandas as pd
import json

# --------------------------------------------------
# 1. FILE PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "raw" / "1797833337810-zippto_night_owl_v1.1"
OUTPUT_DIR = BASE_DIR / "data" / "processed"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

print("\n========== ZIPPTO DATA CLEANING ==========\n")

# --------------------------------------------------
# 2. LOAD RAW DATA
# --------------------------------------------------

orders = pd.read_csv(DATA_DIR / "orders.csv")

print("Raw rows:", len(orders))

# Record raw UTC rows before cleaning
utc_rows = (orders["source_system"] == "legacy_pos").sum()
print("Raw legacy_pos rows (UTC source):", utc_rows)

# --------------------------------------------------
# 3. NORMALISE CITY NAMES
# --------------------------------------------------

city_mapping = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

orders["city"] = (
    orders["city"]
    .astype(str)
    .str.strip()
    .str.lower()
    .map(city_mapping)
)

if orders["city"].isna().any():
    raise ValueError("Unknown city values found. Check the raw city names.")

# --------------------------------------------------
# 4. STANDARDISE TIMESTAMPS TO IST
# --------------------------------------------------


# --------------------------------------------------
# 4. STANDARDISE TIMESTAMPS TO IST
# --------------------------------------------------

app_mask = orders["source_system"] == "app"
legacy_mask = orders["source_system"] == "legacy_pos"

# Create a timezone-aware IST timestamp column
orders["created_at_ist"] = pd.Series(
    pd.NaT,
    index=orders.index,
    dtype="datetime64[ns, Asia/Kolkata]"
)

# App timestamps are local IST timestamps
app_dates = pd.to_datetime(
    orders.loc[app_mask, "created_at"],
    format="mixed",
    errors="coerce"
)

app_dates = app_dates.dt.tz_localize(
    "Asia/Kolkata",
    ambiguous="NaT",
    nonexistent="NaT"
)

# Legacy POS timestamps are UTC
legacy_dates = pd.to_datetime(
    orders.loc[legacy_mask, "created_at"],
    format="mixed",
    utc=True,
    errors="coerce"
).dt.tz_convert("Asia/Kolkata")

orders.loc[app_mask, "created_at_ist"] = app_dates
orders.loc[legacy_mask, "created_at_ist"] = legacy_dates

if orders["created_at_ist"].isna().any():
    raise ValueError("Some timestamps could not be parsed. Inspect these rows.")

# --------------------------------------------------
# 5. CHECK DUPLICATE ORDER ID CONSISTENCY
# --------------------------------------------------

critical_columns = [
    "customer_id",
    "store_id",
    "rider_id",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promised_minutes",
    "delivered_minutes",
    "is_test"
]

repeated = orders[
    orders.duplicated(subset=["order_id"], keep=False)
]

conflicts = (
    repeated.groupby("order_id")[critical_columns]
    .nunique(dropna=False)
)

conflicting_ids = conflicts[
    (conflicts > 1).any(axis=1)
]

print("Repeated order IDs:", repeated["order_id"].nunique())
print("Repeated rows:", len(repeated))
print("IDs with conflicting business values:", len(conflicting_ids))

if len(conflicting_ids) > 0:
    print(conflicting_ids.head(10))
    raise ValueError(
        "Some repeated order IDs have conflicting values. "
        "Do not deduplicate until these are reviewed."
    )

# --------------------------------------------------
# 6. REMOVE DUPLICATE ORDER RECORDS
# --------------------------------------------------

# Prefer app records when the same order exists in both systems.
# Retain one row for every unique order_id, including refund IDs.

orders["source_priority"] = orders["source_system"].map({
    "app": 0,
    "legacy_pos": 1
})

orders = orders.sort_values(
    ["source_priority"],
    kind="stable"
)

rows_before_deduplication = len(orders)

orders = orders.drop_duplicates(
    subset=["order_id"],
    keep="first"
).copy()

duplicates_removed = rows_before_deduplication - len(orders)

orders = orders.drop(columns=["source_priority"])

print("Duplicate rows removed:", duplicates_removed)
print("Rows after deduplication:", len(orders))

# --------------------------------------------------
# 7. KEEP REFUNDS AND TEST FLAGS
# --------------------------------------------------

# Refund rows are retained because their negative GMV
# is needed for net GMV and refund analysis.

# Test orders are retained in the master file but
# excluded from the non-test analysis dataset.

orders["is_night"] = (
    orders["created_at_ist"].dt.hour < 4
) & (
    orders["created_at_ist"].dt.hour >= 0
)

orders["order_date_ist"] = (
    orders["created_at_ist"].dt.date
)

# --------------------------------------------------
# 8. LOAD COST CONFIGURATION
# --------------------------------------------------

with open(DATA_DIR / "cost_sheet.json", "r") as file:
    cost_data = json.load(file)

print("\nCost configuration:")
print(json.dumps(cost_data, indent=2))

# --------------------------------------------------
# 9. SAVE CLEANED DATASETS
# --------------------------------------------------

# Master dataset: all statuses, including refunds and test orders
orders.to_csv(
    OUTPUT_DIR / "cleaned_orders_master.csv",
    index=False
)

# Non-test dataset: delivered, refunded and cancelled orders
non_test_orders = orders[orders["is_test"] == False].copy()

non_test_orders.to_csv(
    OUTPUT_DIR / "cleaned_orders.csv",
    index=False
)

# Delivered non-test orders for operational analysis
delivered_orders = non_test_orders[
    non_test_orders["status"] == "DELIVERED"
].copy()

delivered_orders.to_csv(
    OUTPUT_DIR / "cleaned_delivered_orders.csv",
    index=False
)

# --------------------------------------------------
# 10. CLEANING SUMMARY
# --------------------------------------------------

print("\n========== CLEANING SUMMARY ==========")

print("Raw rows:", rows_before_deduplication)
print("Duplicate rows removed:", duplicates_removed)
print("Unique orders after deduplication:", len(orders))
print("Test orders retained in master:", orders["is_test"].sum())
print("Non-test rows:", len(non_test_orders))
print("Delivered non-test orders:", len(delivered_orders))
print("Refund rows retained:", (orders["status"] == "REFUNDED").sum())
print("Cancelled rows retained:", (orders["status"] == "CANCELLED").sum())
print("Raw UTC-source rows:", utc_rows)

print("\nCleaned files saved in:", OUTPUT_DIR)
print("\n========== CLEANING COMPLETE ==========\n")
