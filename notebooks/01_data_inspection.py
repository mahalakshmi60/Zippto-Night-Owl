
from pathlib import Path
import pandas as pd
import json

# Project folders
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "raw" / "1797833337810-zippto_night_owl_v1.1"

print("\n========== ZIPPTO DATA INSPECTION ==========\n")

# Inspect all CSV files
for file_path in sorted(DATA_DIR.glob("*.csv")):
    print(f"\n{'=' * 60}")
    print(f"FILE: {file_path.name}")
    print("=" * 60)

    df = pd.read_csv(file_path)

    print(f"Rows and columns: {df.shape}")
    print("\nColumn names:")
    print(df.columns.tolist())

    print("\nData types:")
    print(df.dtypes)

    print("\nMissing values:")
    print(df.isna().sum())

    print("\nDuplicate rows:", df.duplicated().sum())

    print("\nFirst 3 rows:")
    print(df.head(3).to_string(index=False))

# Inspect cost_sheet.json
json_path = DATA_DIR / "cost_sheet.json"

print("\n" + "=" * 60)
print("FILE: cost_sheet.json")
print("=" * 60)

with open(json_path, "r") as file:
    cost_data = json.load(file)

print(json.dumps(cost_data, indent=2))

print("\n========== INSPECTION COMPLETE ==========\n")


print("\n========== ADDITIONAL DATA CHECKS ==========\n")

orders = pd.read_csv(DATA_DIR / "orders.csv")

print("1. ORDER STATUS COUNTS")
print(orders["status"].value_counts(dropna=False))

print("\n2. SOURCE SYSTEM COUNTS")
print(orders["source_system"].value_counts(dropna=False))

print("\n3. CITY VALUES")
print(orders["city"].value_counts(dropna=False))

print("\n4. TEST ORDER COUNTS")
print(orders["is_test"].value_counts(dropna=False))

print("\n5. DUPLICATE ORDER IDs")
print("Rows with repeated order IDs:",
      orders.duplicated(subset=["order_id"], keep=False).sum())

print("Number of repeated order IDs:",
      orders.loc[orders.duplicated(subset=["order_id"], keep=False),
                 "order_id"].nunique())

print("\nExample repeated order IDs:")
print(
    orders[orders.duplicated(subset=["order_id"], keep=False)]
    .sort_values("order_id")
    .head(10)
    .to_string(index=False)
)

print("\n6. TIMESTAMP EXAMPLES BY SOURCE")
for source in orders["source_system"].dropna().unique():
    print(f"\n{source}:")
    print(
        orders.loc[orders["source_system"] == source, "created_at"]
        .head(5).to_list()
    )

print("\n7. NEGATIVE GMV ROWS")
print("Negative GMV rows:", (orders["gmv"] < 0).sum())
print("Negative discount rows:", (orders["discount"] < 0).sum())

print("\n========== ADDITIONAL CHECKS COMPLETE ==========\n")


print("\n========== REFUND AND DUPLICATE VALIDATION ==========\n")

# Check statuses of repeated order IDs
repeated = orders[
    orders.duplicated(subset=["order_id"], keep=False)
].copy()

print("Repeated order IDs by status:")
print(pd.crosstab(repeated["status"], repeated["source_system"]))

print("\nRepeated order IDs with different statuses:")
status_counts = repeated.groupby("order_id")["status"].nunique()
print((status_counts > 1).sum())

# Check whether repeated order IDs have matching GMV
gmv_counts = repeated.groupby("order_id")["gmv"].nunique()
print("\nRepeated IDs with different GMV values:")
print((gmv_counts > 1).sum())

# Check refund examples
print("\nFirst 10 refunded rows:")
print(
    orders[orders["status"] == "REFUNDED"]
    .head(10)
    .to_string(index=False)
)

# Check duplicate rows by source system
print("\nExact duplicate rows by source system:")
print(
    orders.loc[orders.duplicated(keep=False), "source_system"]
    .value_counts()
)

print("\n========== VALIDATION COMPLETE ==========\n")
