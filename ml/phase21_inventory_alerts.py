from pathlib import Path
import json
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
INVENTORY_FILE = BASE / "outputs/phase20_26week/INVENTORY_INTEGRATION_26W.csv"
BATCH_FILE = BASE / "outputs/phase20/PHASE20_FEFO_VALIDATION.csv"
OUT = BASE / "outputs/phase21"
OUT.mkdir(parents=True, exist_ok=True)

# Load the latest available inventory and forecast integration.
inventory = pd.read_csv(INVENTORY_FILE)
batches = pd.read_csv(BATCH_FILE)

required = {
    "medicine", "current_stock", "predicted_26week_demand",
    "expiry_risk_level", "batch_status"
}
missing = required - set(inventory.columns)
if missing:
    raise ValueError(f"Missing inventory columns: {sorted(missing)}")

for col in ["current_stock", "predicted_26week_demand"]:
    inventory[col] = pd.to_numeric(inventory[col], errors="coerce")

if inventory[["current_stock", "predicted_26week_demand"]].isna().any().any():
    raise ValueError("Missing or invalid stock/demand values found.")

def stock_alert(row):
    stock = row["current_stock"]
    demand = row["predicted_26week_demand"]
    if stock < demand:
        return "SHORTAGE"
    if stock > 1.5 * demand:
        return "OVERSTOCK"
    return "NORMAL"

inventory["stock_alert"] = inventory.apply(stock_alert, axis=1)
inventory["stock_surplus_or_shortfall"] = (
    inventory["current_stock"] - inventory["predicted_26week_demand"]
).round(2)

# Calculate expiry risk from actual expiry dates using today's date.
today = pd.Timestamp.today().normalize()
if "expiry_date" in batches.columns:
    batches["expiry_date"] = pd.to_datetime(
        batches["expiry_date"], errors="coerce"
    )
    batches["days_to_expiry_current"] = (
        batches["expiry_date"] - today
    ).dt.days

    def expiry_alert(days):
        if pd.isna(days):
            return "EXPIRY DATA UNAVAILABLE"
        if days < 0:
            return "EXPIRED"
        if days <= 90:
            return "EXPIRY URGENT"
        if days <= 180:
            return "EXPIRY WARNING"
        return "LOW EXPIRY RISK"

    batches["expiry_alert"] = batches["days_to_expiry_current"].apply(
        expiry_alert
    )
    batch_summary = batches.groupby("medicine").agg(
        recorded_batch_count=("batch_number", "count"),
        earliest_expiry_days=("days_to_expiry_current", "min"),
        expiry_alert=("expiry_alert", lambda x: (
            "EXPIRED" if "EXPIRED" in x.values else
            "EXPIRY URGENT" if "EXPIRY URGENT" in x.values else
            "EXPIRY WARNING" if "EXPIRY WARNING" in x.values else
            "LOW EXPIRY RISK" if "LOW EXPIRY RISK" in x.values else
            "EXPIRY DATA UNAVAILABLE"
        ))
    ).reset_index()
else:
    batch_summary = pd.DataFrame(columns=[
        "medicine", "recorded_batch_count",
        "earliest_expiry_days", "expiry_alert"
    ])

result = inventory.merge(batch_summary, on="medicine", how="left")
result["recorded_batch_count"] = (
    result["recorded_batch_count"].fillna(0).astype(int)
)
result["expiry_alert"] = result["expiry_alert"].fillna(
    "BATCH DATA NOT ENTERED"
)
result["earliest_expiry_days"] = pd.to_numeric(
    result["earliest_expiry_days"], errors="coerce"
)

# Flag incomplete batch records and quantity reconciliation warnings.
if "batch_status" in result.columns:
    result["batch_data_status"] = result["batch_status"].apply(
        lambda x: "BATCH DATA AVAILABLE" if str(x).strip().lower()
        == "batch data entered" else "BATCH DATA INCOMPLETE"
    )

if "batch_reconciliation_status" in batches.columns:
    reconciliation = batches.groupby("medicine")[
        "batch_reconciliation_status"
    ].apply(
        lambda x: "RECONCILIATION REQUIRED"
        if (x.astype(str) != "Reconciled").any()
        else "RECONCILED"
    ).rename("batch_reconciliation_alert").reset_index()
    result = result.merge(reconciliation, on="medicine", how="left")
else:
    result["batch_reconciliation_alert"] = "NOT VERIFIED"

result["batch_reconciliation_alert"] = (
    result["batch_reconciliation_alert"].fillna("NO BATCH RECORDS")
)

def overall_alert(row):
    if row["stock_alert"] == "SHORTAGE" or row["expiry_alert"] in [
        "EXPIRED", "EXPIRY URGENT"
    ]:
        return "CRITICAL"
    if row["stock_alert"] == "OVERSTOCK" or row["expiry_alert"] in [
        "EXPIRY WARNING", "BATCH DATA NOT ENTERED",
        "EXPIRY DATA UNAVAILABLE"
    ]:
        return "WARNING"
    if row["batch_reconciliation_alert"] == "RECONCILIATION REQUIRED":
        return "WARNING"
    return "NORMAL"

result["overall_alert"] = result.apply(overall_alert, axis=1)
result["alert_generated_on"] = today.strftime("%Y-%m-%d")

# Put the most useful columns first, retaining other source fields.
priority = [
    "medicine", "current_stock", "predicted_26week_demand",
    "stock_surplus_or_shortfall", "stock_alert", "overall_alert",
    "expiry_alert", "earliest_expiry_days", "recorded_batch_count",
    "batch_data_status", "batch_reconciliation_alert",
    "alert_generated_on"
]
columns = priority + [c for c in result.columns if c not in priority]
result = result[columns].sort_values(
    ["overall_alert", "medicine"]
)

csv_path = OUT / "PHASE21_INVENTORY_ALERTS.csv"
result.to_csv(csv_path, index=False)

# Save batch-level expiry alerts separately for traceability.
batch_output = batches.copy()
batch_output.to_csv(OUT / "PHASE21_BATCH_EXPIRY_ALERTS.csv", index=False)

counts = result["stock_alert"].value_counts().to_dict()
expiry_counts = result["expiry_alert"].value_counts().to_dict()
overall_counts = result["overall_alert"].value_counts().to_dict()

validation = {
    "generated_on": today.strftime("%Y-%m-%d"),
    "inventory_medicines": int(len(result)),
    "unique_medicines": int(result["medicine"].nunique()),
    "stock_alert_counts": {str(k): int(v) for k, v in counts.items()},
    "expiry_alert_counts": {str(k): int(v) for k, v in expiry_counts.items()},
    "overall_alert_counts": {str(k): int(v) for k, v in overall_counts.items()},
    "missing_stock_or_demand": int(
        result[["current_stock", "predicted_26week_demand"]].isna().any(axis=1).sum()
    ),
    "batch_records_checked": int(len(batches)),
    "alert_csv_created": csv_path.exists(),
    "batch_expiry_csv_created": (OUT / "PHASE21_BATCH_EXPIRY_ALERTS.csv").exists()
}

(OUT / "PHASE21_VALIDATION.json").write_text(
    json.dumps(validation, indent=4), encoding="utf-8"
)

report = f"""# PHASE 21 — Inventory Alert System

Generated on: {today.strftime("%Y-%m-%d")}

## Purpose
Automatically compare current inventory with predicted 26-week medicine demand
and identify shortage, normal stock, overstock, and expiry risks.

## Stock alert rules
- SHORTAGE: current stock is below predicted 26-week demand.
- NORMAL: stock covers demand and is no more than 150% of demand.
- OVERSTOCK: stock is more than 150% of predicted 26-week demand.

## Expiry alert rules
- EXPIRED: expiry date is before the report generation date.
- EXPIRY URGENT: expires within 90 days.
- EXPIRY WARNING: expires within 180 days.
- LOW EXPIRY RISK: expires after 180 days.
- BATCH DATA NOT ENTERED: no batch expiry records are available.

## Results
- Medicines checked: {len(result)}
- Stock alert counts: {counts}
- Expiry alert counts: {expiry_counts}
- Overall alert counts: {overall_counts}
- Batch records checked: {len(batches)}

## Limitations
Alerts use the available Phase 20 26-week forecast and Phase 17 inventory
reference values. Verify current stock before operational use. Missing batch
records and batch quantity reconciliation issues are explicitly flagged.
The overstock threshold of 150% is a configurable project rule, not a
supplier or regulatory standard.

## Generated files
- PHASE21_INVENTORY_ALERTS.csv
- PHASE21_BATCH_EXPIRY_ALERTS.csv
- PHASE21_VALIDATION.json
"""
(OUT / "PHASE21_ALERT_REPORT.md").write_text(report, encoding="utf-8")

print("PHASE 21 ALERT SYSTEM COMPLETED")
print("Medicines checked:", len(result))
print("Stock alerts:", counts)
print("Expiry alerts:", expiry_counts)
print("Overall alerts:", overall_counts)
print("Output folder:", OUT)
