from pathlib import Path
import numpy as np
import pandas as pd

base = Path("outputs")
out = base / "phase20_26week"

inventory = pd.read_csv(base / "phase17/final_inventory_summary.csv")
forecast = pd.read_csv(out / "INVENTORY_DEMAND_FORECASTS_26W.csv")

required_inventory = {"medicine", "current_stock", "reorder_point"}
required_forecast = {"medicine", "predicted_26week_demand"}

assert required_inventory.issubset(inventory.columns)
assert required_forecast.issubset(forecast.columns)

assert inventory["medicine"].is_unique
assert forecast["medicine"].is_unique

result = inventory.merge(
    forecast,
    on="medicine",
    how="left",
    validate="one_to_one"
)

assert len(result) == 10
assert result["predicted_26week_demand"].notna().all()

result["projected_stock_after_26_weeks"] = (
    result["current_stock"] - result["predicted_26week_demand"]
)

result["estimated_26week_gross_shortfall"] = np.ceil(
    np.maximum(
        result["predicted_26week_demand"] - result["current_stock"], 0
    )
).astype(int)

result["forecast_stock_status"] = np.where(
    result["estimated_26week_gross_shortfall"] > 0,
    "Projected Gross Shortfall",
    "Stock Covers Forecast Demand"
)

result["order_quantity_status"] = (
    "Historical gross estimate only; incoming stock, lead time and numeric MOQ not applied"
)

result["inventory_reference_status"] = (
    "Phase 17 sample inventory values; verify before operational use"
)

path = out / "INVENTORY_INTEGRATION_26W.csv"
result.to_csv(path, index=False)

checks = {
    "inventory_rows": len(result),
    "unique_medicines": result["medicine"].nunique(),
    "missing_forecast_values": int(result["predicted_26week_demand"].isna().sum()),
    "negative_forecasts": int((result["predicted_26week_demand"] < 0).sum()),
    "shortfall_calculation_valid": bool(
        (
            result["estimated_26week_gross_shortfall"]
            == np.ceil(np.maximum(
                result["predicted_26week_demand"] -
                result["current_stock"], 0
            )).astype(int)
        ).all()
    ),
    "projected_stock_calculation_valid": bool(np.allclose(
        result["projected_stock_after_26_weeks"],
        result["current_stock"] - result["predicted_26week_demand"]
    )),
    "projected_shortage_medicines": int(
        (result["estimated_26week_gross_shortfall"] > 0).sum()
    ),
    "status": "PASSED"
}

assert checks["inventory_rows"] == 10
assert checks["unique_medicines"] == 10
assert checks["missing_forecast_values"] == 0
assert checks["negative_forecasts"] == 0
assert checks["shortfall_calculation_valid"]
assert checks["projected_stock_calculation_valid"]

pd.Series(checks).to_json(
    out / "INVENTORY_INTEGRATION_VALIDATION.json",
    indent=2
)

print("26-WEEK INVENTORY INTEGRATION: PASSED")
print(pd.DataFrame([checks]).to_string(index=False))
print("\nMEDICINE-WISE RESULTS:")
print(result[[
    "medicine",
    "current_stock",
    "predicted_26week_demand",
    "estimated_26week_gross_shortfall",
    "forecast_stock_status"
]].to_string(index=False))
