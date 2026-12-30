# Phase 12 -- Final Validation Report

## 1. Phase overview

**Project:** MediPredict -- Disease-Aware Medicine Demand Forecasting and Dynamic Inventory Optimization  
**Phase:** 12 -- Dataset and forecasting-input verification  
**Report purpose:** Record the validation checks performed, their results, and any remaining limitations.

This report documents the checks completed during the Phase 12 review. It does not modify project datasets, retrain the original DeepAR model, or change saved forecast results.

## 2. Dataset information

The saved forecasting input inspected during this review was:

`outputs/phase18/forecast_input.csv`

- Rows: **1,310**
- Medicines: **10**
- Weeks: **131**
- Date range: **2019-12-30 to 2022-06-27**
- Columns: 16

The dataset contains weekly medicine sales, disease-related variables, calendar variables, and lag features.

## 3. Sales and weekly aggregation checks

The original notebook code was inspected.

- Weekly medicine sales were aggregated by week, medicine, and category.
- A complete week-by-medicine grid was created and left-joined with the weekly sales data.
- The left join preserved missing medicine-week combinations as missing values at that stage.
- Missing category values were filled using a medicine-to-category mapping.
- Disease features were merged using a left join, preserving medicine-week rows.

The inspected aggregation and merge code did not itself fill missing sales with zero.

## 4. Missing-value handling

The saved forecasting input contained:

| Column | Missing values |
|---|---:|
| `sales` | 83 |
| `sales_lag_1` | 90 |
| `sales_lag_4` | 119 |
| `ADD_cases_lag_1` | 10 |
| `Dengue_cases_lag_1` | 10 |

The `sales_observed` indicator was verified:

- `sales_observed = 1`: 1,227 records
- `sales_observed = 0`: 83 records
- All 83 missing sales records had `sales_observed = 0`.
- All 1,227 observed sales records had `sales_observed = 1`.
- No inconsistent records were found.

The reconstructed training-period check, using the saved forecasting input and the known training cutoff of 2021-09-20, contained:

- Training records: **910**
- Unique medicines: **10**
- Unique weeks: **91**
- Available sales: **851**
- Missing sales: **59**
- Missing training sales percentage: **6.48%**

These 59 missing training values were reconstructed from the saved `forecast_input.csv`; the original training output was not recovered directly.

## 5. DeepAR missing-target transformation verification

The original notebook training-input code was inspected. It converted each medicine's sales series to a floating-point NumPy array and passed the entries to GluonTS `ListDataset`. The inspected code did not explicitly drop or fill missing sales before creating those entries.

The original DeepAR estimator configuration did not provide a custom `imputation_method`.

The installed GluonTS source was inspected and confirmed that, when no custom method is supplied, the estimator uses:

- **Imputation method:** `DummyValueImputation`
- **Imputation value:** `0.0`

The estimator transformation source was also inspected and confirmed that it uses `AddObservedValuesIndicator` for the target.

A controlled transformation test was then performed with the target:

`[100, 150, NaN, 200, 250]`

The actual result was:

| Original target | Transformed target | Observed indicator |
|---:|---:|---:|
| 100 | 100 | 1 |
| 150 | 150 | 1 |
| NaN | 0 | 0 |
| 200 | 200 | 1 |
| 250 | 250 | 1 |

This verifies that the installed transformation replaces the missing target with `0.0` and marks that position as unobserved, while retaining the observed values and marking them as observed.

**Limitation:** The original DeepAR training batch output and its exact post-transformation values were not recovered from the earlier notebook session. The controlled test verifies the installed transformation behaviour, but it is not a replay of the original training batch.

## 6. Saved forecast output verification

The saved forecast output inspected during this review was:

`outputs/phase18/medicine_demand_forecasts.csv`

- Rows: **10**
- Unique medicines: **10**
- Forecast week: **2022-07-04** for all records
- Missing values: **0**
- Duplicate medicine forecasts: **0**
- Forecast and interval values: finite for all records

The following interval checks passed for every record:

- `lower_10_percent <= predicted_sales`
- `predicted_sales <= upper_90_percent`

These checks confirm the saved output's basic structure and interval ordering. They do not establish forecast accuracy.

## 7. Required-file verification

Both files were present and had non-zero sizes during the earlier check:

| File | Exists | Size |
|---|---|---:|
| `outputs/phase18/forecast_input.csv` | Yes | 116,182 bytes |
| `outputs/phase18/medicine_demand_forecasts.csv` | Yes | 833 bytes |

The Phase 12 report itself was also confirmed to exist in `outputs/phase12/`.

## 8. Phase 12 checklist

| Check | Result |
|---|---|
| Compare forecast sales with original India sales | Completed in the earlier review |
| Investigate the 83 missing sales records | Completed in the earlier review |
| Verify missing-value and zero-sales treatment | Completed in the earlier review |
| Verify `sales_observed` and lag features | Completed |
| Inspect DeepAR training-input creation code | Completed |
| Verify default DeepAR imputation method and value | Completed |
| Verify `AddObservedValuesIndicator` transformation behaviour | Completed using a controlled test |
| Recover the exact original training-batch output | Not recovered |
| Verify saved forecast output structure and interval ordering | Completed |
| Final validation documentation | Updated |

## 9. Conclusion

The Phase 12 review verified the saved forecasting input, the `sales_observed` indicators, the relevant original notebook aggregation and training-input code, and the installed DeepAR missing-target transformation behaviour.

The default DeepAR imputation method was confirmed as `DummyValueImputation` with value `0.0`. A controlled test confirmed that missing target values are imputed with zero and marked as unobserved by the observed-values indicator.

The exact original training-batch output was not recovered. This limitation is documented rather than presented as a direct verification of the original batch.

No project dataset, saved forecast, or original trained model was modified during these checks.

**Report file:** `PHASE12_VALIDATION_REPORT.md`  
**Project:** MediPredict
