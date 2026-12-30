# MediPredict - Phase 20 Final Report

## 1. Objective
Integrate DeepAR medicine-demand forecasts with the existing Phase 17 inventory
summary to estimate four-week stock shortages.

## 2. Forecast model
- Algorithm: DeepAR
- Medicines: 10
- Forecast records: 40
- Forecast period: 2026-01-05 to 2026-01-26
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

- Medicines integrated: 10
- Medicines with projected shortages: 10
- Total estimated shortfall across medicines: 12296 units

Output: PHASE20_FORECAST_INVENTORY_INTEGRATION.csv

## 5. Validation
- Integration rows: 10
- Unique medicines: 10
- Missing values: 0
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


## Final Advanced Inventory Audit

Audit date: 2026-12-30

### Automated validation results

- Phase 17 validation: 9/9 checks passed.
- Phase 20 FEFO ordering: 5/5 checks passed.
- Phase 20 inventory scenarios: 3/3 checks passed.
- Forecast inventory plan: 10 medicines.
- All 10 medicines are flagged as requiring verified supplier/incoming-stock inputs.

### Inventory integration

The forecast-based gross shortfall is calculated from predicted demand and current stock. The output is a planning estimate, not a confirmed purchase order quantity.

The following operational inputs remain unavailable for all 10 medicines:
- Incoming stock quantities.
- Supplier lead times.
- Numeric minimum order quantities (MOQ).

Therefore, final order quantities are not calculated. Existing Phase 17 MOQ-adjusted quantities are retained only as references.

### FEFO and batch limitations

- Five sample batches were checked.
- All five passed FEFO ordering validation.
- All five have batch-to-current-stock reconciliation warnings.
- Complete batch records are required before FEFO can be applied reliably to all inventory.

### Forecast and model limitations

- Phase 20 forecasts cover four weeks beginning January 2026.
- These forecasts are historical projections as of the audit date, not current operational forecasts.
- Evaluation metrics use the available four-week validation and test windows, not full 26-week holdouts.
- The saved model artifact is a prediction-network state dictionary; successful loading does not by itself verify full predictor reconstruction and inference.

### Final status

Advanced inventory calculations and available automated checks are complete. Operational deployment is pending verified supplier data, incoming purchase orders, numeric MOQ values, complete batch records, and refreshed forecasts.

Do not treat gross shortage estimates as approved purchase orders.

## Phase 20 – 26-Week Evaluation and Final Technical Verification
**Audit date:** 30 December 2026

### 1. Extended DeepAR Evaluation

A separate 26-week evaluation was completed without overwriting the earlier four-week Phase 20 outputs.

| Metric | Validation | Test |
|---|---:|---:|
| Observations | 244 | 243 |
| MAE | 515.19 | 353.68 |
| RMSE | 766.73 | 526.02 |
| MAPE | 47.45% | 60.80% |
| WAPE | 45.05% | 49.55% |
| WQL | 25.27% | 25.78% |
| Prediction interval coverage | 67.21% | 72.84% |

The validation model was trained using 262 weeks and evaluated on the following 26 weeks. The test model was trained using 288 weeks and evaluated on the final 26 weeks.

### 2. Final Forecast and Model Verification

- Forecast horizon: 26 weeks.
- Medicines forecast: 10.
- Weekly forecast records: 260.
- Forecast period: 5 January 2026 to 29 June 2026.
- Missing predictions: 0.
- Negative predictions: 0.
- Validation, test and final predictors serialized successfully.
- Final predictor was deserialized and successfully used for inference.

**Important:** The source sales history ends on 29 December 2025. These forecasts are historical projections, not live forecasts for December 2026.

### 3. Extended Inventory Integration

The 26-week forecast was integrated with the Phase 17 inventory summary.

- Medicines integrated: 10.
- Missing forecast values: 0.
- Negative forecast values: 0.
- Gross shortfall calculations: passed.
- Projected stock calculations: passed.
- Medicines with a projected gross shortfall: 10.

The gross shortfall is calculated from forecast demand minus the Phase 17 sample current stock. It is not a final purchase order quantity.

### 4. FEFO and Scenario Verification

- FEFO ordering checks: 5/5 passed.
- Inventory scenario tests: 3/3 passed.
- All five sample batch records have quantities that do not reconcile with the corresponding current stock.
- Recalculated days to expiry on 30 December 2026: 75, 233, 42, 116 and 182 days for the five listed records.
- The original days-to-expiry values in the older batch file are stale; use recalculated values for current reference.

### 5. Remaining Operational Limitations

The following information has not been verified and must not be assumed:

- Actual incoming purchase-order quantities.
- Supplier lead times.
- Numeric supplier minimum order quantities (MOQ).
- Complete and reconciled batch-level inventory.
- Updated real-world stock balances and current sales after 29 December 2025.

Therefore, the system produces historical demand forecasts and inventory planning estimates, but it is not yet ready to generate operational purchase orders or live forecasts.

### 6. Final Technical Status

Completed:
- 26-week validation and test evaluation.
- Final 26-week forecast generation.
- Complete predictor serialization and reload verification.
- 26-week inventory integration.
- FEFO ordering verification.
- Inventory scenario testing.
- Documentation of outstanding operational inputs.

**Phase 20 technical implementation: completed for the available historical data.**

**Operational deployment: pending updated sales, verified inventory and supplier data.**
