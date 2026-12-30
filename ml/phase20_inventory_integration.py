from pathlib import Path
import pandas as pd
import numpy as np

inventory_path = Path("outputs/phase17/final_inventory_summary.csv")
demand_path = Path("outputs/phase20/PHASE20_INVENTORY_DEMAND_FORECASTS.csv")
output_path = Path("outputs/phase20/PHASE20_FORECAST_INVENTORY_INTEGRATION.csv")

if output_path.exists():
    raise FileExistsError(f"{output_path} already exists. Nothing overwritten.")

inventory = pd.read_csv(inventory_path)
demand = pd.read_csv(demand_path)

df = inventory.merge(demand, on="medicine", how="inner", validate="one_to_one")

if len(df) != 10 or df["medicine"].nunique() != 10:
    raise ValueError("Medicine matching failed. Expected exactly 10 medicines.")

df["projected_stock_after_4_weeks"] = (
    df["current_stock"] - df["predicted_4week_demand"]
).round(2)

df["estimated_4week_shortfall"] = np.ceil(
    (df["predicted_4week_demand"] - df["current_stock"]).clip(lower=0)
).astype(int)

df["forecast_stock_status"] = np.where(
    df["estimated_4week_shortfall"] > 0,
    "Insufficient for 4-week demand",
    "Sufficient for 4-week demand"
)

df["forecast_based_order_estimate"] = df["estimated_4week_shortfall"]

df.to_csv(output_path, index=False)

print("PHASE 20 INVENTORY INTEGRATION SUCCESSFUL")
print("Medicines:", len(df))
print("Insufficient stock:", (df["estimated_4week_shortfall"] > 0).sum())
print("Output:", output_path)
print("\nSUMMARY:")
print(df[["medicine", "current_stock", "predicted_4week_demand",
          "projected_stock_after_4_weeks", "forecast_stock_status",
          "forecast_based_order_estimate"]].to_string(index=False))
