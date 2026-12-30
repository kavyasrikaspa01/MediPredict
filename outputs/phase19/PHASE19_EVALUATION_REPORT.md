# Phase 19 ? DeepAR Model Evaluation Report

## 1. Objective
Inspect available DeepAR artifacts and independently evaluate available forecasts.

## 2. Model artifacts inspected
- Two Lightning checkpoints were found.
- Checkpoint 1: epoch 29, global step 1500, LSTM input size 24.
- Checkpoint 2: epoch 26, global step 1350, LSTM input size 28.
- Both have two LSTM layers and hidden size 40.
- Checkpoint hyperparameters were not saved.
- TensorBoard logs contain training loss and epoch, but no validation/test metrics.
- No separate historical validation or test prediction files were found.

The exact mapping of checkpoints to sales-only and disease-aware variants could not be confirmed.

## 3. Independent evaluation

Evaluation period: 4?10 July 2022.
Actual data: Global Pharmacy Sales Dataset, filtered to India.
Forecast data: Phase 18 saved forecasts.

| Metric | Result |
|---|---:|
| Medicines evaluated | 8 of 10 |
| MAE | 755.16 |
| RMSE | 853.69 |
| MAPE | 256.23% |
| WAPE | 94.84% |
| 10th quantile normalized pinball loss | 18.13% |
| 90th quantile normalized pinball loss | 25.47% |
| Mean normalized pinball loss | 21.80% |
| Standard two-quantile WQL | 43.60% |
| 10th?90th interval coverage | 50.00% |

Two medicines had no recorded India sales during this evaluation week. They were excluded rather than treated as zero.

## 4. Quantile evaluation
The saved lower_10_percent and upper_90_percent columns were treated as the 10th and 90th quantile forecasts.

Standard WQL is calculated as:
2 ? total pinball loss across the two quantiles ? sum of absolute actual values.

The mean normalized pinball loss is also reported separately to distinguish it from standard WQL.

## 5. Teammate-reported metrics ? not independently verified

### Sales-only DeepAR

| Metric | Validation | Test |
|---|---:|---:|
| MAE | 557.15 | 670.37 |
| RMSE | 763.83 | 935.81 |
| MAPE | 64.70% | 87.14% |
| WAPE | 48.83% | 59.08% |

### Disease-aware DeepAR

| Metric | Validation | Test |
|---|---:|---:|
| MAE | 569.17 | 699.92 |
| RMSE | 759.73 | 952.98 |
| MAPE | 58.89% | 104.81% |
| WAPE | Not available | Not available |
| WQL | Not available | Not available |

The above reported metrics could not be independently reproduced because the corresponding historical predictions, targets, evaluation splits, and complete training configurations were unavailable.

## 6. Visual and detailed evaluation artifacts
- PHASE19_ACTUAL_VS_PREDICTED.png: actual-versus-predicted graph.
- PHASE19_PER_MEDICINE_EVALUATION.csv: individual medicine errors and interval coverage.
- This report: overall evaluation and limitations.

## 7. Limitations
1. Independent evaluation covers only one forecast week.
2. Full validation and test metrics remain unverified.
3. Checkpoint-to-model mapping remains unconfirmed.
4. WQL assumes the saved lower and upper columns represent the 10th and 90th quantiles.
5. The forecasts refer to July 2022, not current demand.
6. A single-week evaluation cannot establish overall model generalization or superiority.

## 8. Conclusion
The available Phase 18 forecasts were independently evaluated against India-specific actual sales. Error metrics, two-quantile WQL, interval coverage, and per-medicine results were calculated. An actual-versus-predicted graph was saved.

The teammate-reported validation and test metrics remain unverified. A fair comparison of sales-only and disease-aware DeepAR models requires their original evaluation predictions and targets.
