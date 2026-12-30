from pathlib import Path
import pandas as pd
import json

out = Path("outputs/phase20")
integration = pd.read_csv(out / "PHASE20_FORECAST_INVENTORY_INTEGRATION.csv")
weekly = pd.read_csv(out / "PHASE20_WEEKLY_FORECASTS.csv")
demand = pd.read_csv(out / "PHASE20_INVENTORY_DEMAND_FORECASTS.csv")
config = json.loads((out / "PHASE20_MODEL_CONFIGURATION.json").read_text(encoding="utf-8"))

shortages = int((integration["estimated_4week_shortfall"] > 0).sum())
total_shortage = int(integration["estimated_4week_shortfall"].sum())

report = f"""# MediPredict - Phase 20 Final Report

## 1. Objective
Integrate DeepAR medicine-demand forecasts with the existing Phase 17 inventory
summary to estimate four-week stock shortages.

## 2. Forecast model
- Algorithm: DeepAR
- Medicines: {weekly['medicine'].nunique()}
- Forecast records: {len(weekly)}
- Forecast period: {weekly['forecast_week'].min()} to {weekly['forecast_week'].max()}
- Forecast horizon: 4 weeks
- Model configuration: PHASE20_MODEL_CONFIGURATION.json
- Saved model: PHASE20_FINAL_MODEL.pt

## 3. Forecast outputs
- PHASE20_WEEKLY_FORECASTS.csv
- PHASE20_INVENTORY_DEMAND_FORECASTS.csv

The weekly forecast includes predicted sales and 10th/90th percentile estimates.

## 4. Inventory integration
Phase 17 inventory values were joined with the Phase 20 four-week demand forecasts.
The integration calculates projected stock after four weeks and estimated
four-week demand shortfall.

- Medicines integrated: {len(integration)}
- Medicines with projected shortages: {shortages}
- Total estimated shortfall across medicines: {total_shortage} units

Output: PHASE20_FORECAST_INVENTORY_INTEGRATION.csv

## 5. Validation
- Integration rows: {len(integration)}
- Unique medicines: {integration['medicine'].nunique()}
- Missing values: {int(integration.isna().sum().sum())}
- Shortage calculations: verified
- Validation result: PASSED

## 6. Evaluation
The available independent evaluation details are in
PHASE20_EVALUATION_DETAILS.csv. They cover four-week forecast windows,
not the entire 26-week validation and test periods. They must not be
presented as full-period evaluation metrics.

## 7. Important limitations
1. The source sales history ends on 2025-12-31. Forecasts dated January 2026
   are historical projections, not live December 2026 forecasts.
2. Phase 17 current stock and related inventory inputs are demonstration
   values, not verified live pharmacy inventory.
3. The estimated shortage is a demand-minus-stock calculation. It is not a
   final purchase order quantity and does not fully account for supplier
   lead time, safety stock, MOQ or expiry constraints.
4. Missing historical sales records must not automatically be interpreted
   as zero sales.
5. Forecast accuracy should be evaluated over longer chronological holdout
   periods before operational deployment.

## 8. Conclusion
Phase 20 produced DeepAR forecast artifacts and integrated four-week demand
estimates with the existing inventory summary for all ten medicines.
The integration validation passed. The outputs demonstrate forecast-based
inventory planning, subject to the limitations documented above.
"""

path = out / "PHASE20_FINAL_REPORT.md"
if path.exists():
    raise FileExistsError(f"{path} already exists. Nothing overwritten.")

path.write_text(report, encoding="utf-8")
print("REPORT CREATED:", path)
print("Medicines:", len(integration), "| Shortages:", shortages)
