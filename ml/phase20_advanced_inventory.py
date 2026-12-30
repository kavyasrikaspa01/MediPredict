from pathlib import Path
from datetime import date
import pandas as pd
import numpy as np

out = Path("outputs/phase20")
inv = pd.read_csv("outputs/phase17/final_inventory_summary.csv")
demand = pd.read_csv(out / "PHASE20_INVENTORY_DEMAND_FORECASTS.csv")
batches = pd.read_csv("outputs/phase17/fefo_batch_inventory.csv")
recon = pd.read_csv("outputs/phase17/batch_stock_reconciliation.csv")

files = [
    "PHASE20_ADVANCED_INVENTORY_PLAN.csv",
    "PHASE20_FEFO_VALIDATION.csv",
    "PHASE20_SCENARIO_TESTS.csv",
    "PHASE20_PENDING_INPUTS.md"
]
if any((out / f).exists() for f in files):
    raise FileExistsError("An advanced Phase 20 output already exists. Nothing overwritten.")

# 1. Forecast-based inventory plan
plan = inv.merge(demand, on="medicine", validate="one_to_one")
plan["forecast_gross_shortfall"] = np.ceil(
    (plan.predicted_4week_demand - plan.current_stock).clip(lower=0)
).astype(int)
plan["forecast_reorder_status"] = np.where(
    plan.forecast_gross_shortfall > 0,
    "Replenishment Required",
    "Stock Covers Forecast"
)
plan["existing_phase17_moq_quantity_reference"] = plan["moq_adjusted_order_qty"]
plan["incoming_stock"] = np.nan
plan["supplier_lead_time_days"] = np.nan
plan["numeric_moq"] = np.nan
plan["constraint_status"] = "Requires verified supplier/incoming-stock inputs"
plan["order_quantity_status"] = "Gross estimate only; MOQ and incoming stock not applied"

plan.to_csv(out / files[0], index=False)

# 2. FEFO validation using actual expiry dates
batches["expiry_date"] = pd.to_datetime(batches["expiry_date"], errors="coerce")
today = pd.Timestamp(date.today())
batches["days_to_expiry_recalculated"] = (
    batches["expiry_date"] - today
).dt.days

batches = batches.sort_values(
    ["medicine", "expiry_date", "batch_number"]
).reset_index(drop=True)

batches["fefo_priority_recalculated"] = (
    batches.groupby("medicine").cumcount() + 1
)
batches["fefo_order_valid"] = (
    batches["fefo_priority"].astype(int)
    == batches["fefo_priority_recalculated"]
)

coverage = recon[["medicine", "current_stock", "total_batch_quantity",
                  "batch_reconciliation_status"]]
batches = batches.merge(coverage, on="medicine", how="left",
                        suffixes=("_batch", "_recon"))
batches["batch_record_warning"] = np.where(
    batches["batch_reconciliation_status"].eq("Quantity Difference"),
    "Batch quantities do not reconcile with current stock",
    "Review batch records"
)
batches.to_csv(out / files[1], index=False)

# 3. Scenario tests (synthetic test inputs, not actual pharmacy data)
scenarios = [
    ("Stock covers demand", 500, 400, 0, 100),
    ("Shortage with partial incoming stock", 200, 400, 100, 100),
    ("Incoming stock covers shortage", 200, 400, 250, 50),
]
results = []
for name, stock, forecast, incoming, expected in scenarios:
    net = max(0, int(np.ceil(forecast - stock - incoming)))
    results.append({
        "scenario": name,
        "test_stock": stock,
        "test_forecast_demand": forecast,
        "test_incoming_stock": incoming,
        "calculated_net_requirement": net,
        "expected_net_requirement": expected,
        "passed": net == expected
    })

scenario_df = pd.DataFrame(results)
scenario_df.to_csv(out / files[2], index=False)

# 4. Missing operational inputs
pending = """# Phase 20 - Pending Operational Inputs

The following values were not available as verified numeric inputs:

- Supplier lead time for each medicine.
- Incoming purchase orders and quantities.
- Numeric MOQ for each supplier/medicine.
- Complete batch records for all current stock.

The existing Phase 17 MOQ-adjusted order quantity is retained as a reference,
not treated as a verified numeric MOQ.

Forecast gross shortfall is demand minus current stock. It is not a final
purchase order quantity. Incoming stock, supplier lead time, safety stock
and MOQ must be verified before operational ordering.

FEFO validation uses the five supplied sample batches only. Batch records
must be completed and reconciled before applying FEFO to all inventory.
"""
(out / files[3]).write_text(pending, encoding="utf-8")

print("ADVANCED INVENTORY OUTPUTS CREATED")
print("Forecast medicines:", len(plan))
print("Gross shortage medicines:", int((plan.forecast_gross_shortfall > 0).sum()))
print("FEFO batches:", len(batches))
print("FEFO order checks passed:", int(batches.fefo_order_valid.sum()), "/", len(batches))
print("Scenario tests passed:", int(scenario_df.passed.sum()), "/", len(scenario_df))
print("Supplier/incoming-stock constraints: flagged for verification")
print("Created:")
for f in files:
    print(" -", f)
