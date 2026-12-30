from pathlib import Path
import json
import numpy as np
import pandas as pd
import torch

from gluonts.dataset.common import ListDataset
from gluonts.torch.model.deepar import DeepAREstimator
from gluonts.transform import DummyValueImputation

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------
torch.set_num_threads(2)

FREQ = "W-MON"
PREDICTION_LENGTH = 4
CONTEXT_LENGTH = 52
EPOCHS = 10
BATCHES = 30

ROOT = Path(".")
OUTPUT = ROOT / "outputs" / "phase20"
MODEL_DIR = ROOT / "models" / "phase20"

OUTPUT.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

for name in ["deepar_evaluation", "deepar_final"]:
    if (MODEL_DIR / name).exists():
        raise FileExistsError(
            f"{MODEL_DIR / name} already exists. "
            "Preserving existing files; choose a new model folder."
        )

# --------------------------------------------------
# LOAD AND PREPARE INDIA WEEKLY SALES
# --------------------------------------------------
df = pd.read_csv("datasets/raw/global_pharma_sales.csv")
df["date"] = pd.to_datetime(df["date"])
df = df[df["country"] == "India"].copy()

df["week_start"] = (
    df["date"] -
    pd.to_timedelta(df["date"].dt.weekday, unit="D")
)

weekly = df.groupby(
    ["medicine", "week_start"]
)["units_sold"].sum()

medicines = sorted(df["medicine"].unique())

weeks = pd.date_range(
    "2019-12-30", "2025-12-29", freq=FREQ
)

grid = pd.MultiIndex.from_product(
    [medicines, weeks],
    names=["medicine", "week_start"]
)

weekly = weekly.reindex(grid)

series = {
    medicine: weekly.loc[medicine].to_numpy(dtype=np.float32)
    for medicine in medicines
}

assert len(medicines) == 10
assert len(weeks) == 314
assert sum(np.isfinite(v).sum() for v in series.values()) == 2942

# Split boundaries
TRAIN_END = 262
VAL_END = 288

# --------------------------------------------------
# DATASET CREATION
# --------------------------------------------------
def make_dataset(end_index):
    entries = []

    for medicine_id, medicine in enumerate(medicines):
        entries.append({
            "start": pd.Period(weeks[0], freq=FREQ),
            "target": series[medicine][:end_index].copy(),
            "feat_static_cat": [medicine_id]
        })

    return ListDataset(entries, freq=FREQ)

# --------------------------------------------------
# MODEL CONFIGURATION
# --------------------------------------------------
def make_estimator():
    return DeepAREstimator(
        freq=FREQ,
        prediction_length=PREDICTION_LENGTH,
        context_length=CONTEXT_LENGTH,
        num_layers=2,
        hidden_size=40,
        dropout_rate=0.1,
        lr=0.001,
        num_feat_static_cat=1,
        cardinality=[len(medicines)],
        embedding_dimension=[5],
        batch_size=32,
        num_batches_per_epoch=BATCHES,
        imputation_method=DummyValueImputation(0.0),
        trainer_kwargs={
            "max_epochs": EPOCHS,
            "accelerator": "cpu",
            "devices": 1,
            "enable_progress_bar": False,
            "logger": False
        }
    )

# --------------------------------------------------
# FORECAST AND METRICS
# --------------------------------------------------
def get_forecasts(predictor, end_index):
    predictions = predictor.predict(make_dataset(end_index))
    result = {}

    for medicine, forecast in zip(medicines, predictions):
        result[medicine] = {
            "mean": np.asarray(forecast.mean).reshape(-1),
            "q10": np.asarray(forecast.quantile(0.1)).reshape(-1),
            "q90": np.asarray(forecast.quantile(0.9)).reshape(-1)
        }

    return result


def evaluate(predictions, actual_start, label):
    rows = []

    for medicine in medicines:
        actual = series[medicine][
            actual_start:actual_start + PREDICTION_LENGTH
        ]

        pred = predictions[medicine]["mean"]
        q10 = predictions[medicine]["q10"]
        q90 = predictions[medicine]["q90"]

        mask = np.isfinite(actual)
        y = actual[mask]
        p = pred[mask]
        lo = q10[mask]
        hi = q90[mask]

        if len(y) == 0:
            continue

        rows.append({
            "period": label,
            "medicine": medicine,
            "observations": len(y),
            "MAE": np.mean(np.abs(y - p)),
            "RMSE": np.sqrt(np.mean((y - p) ** 2)),
            "MAPE": np.mean(
                np.abs((y[y != 0] - p[y != 0]) / y[y != 0])
            ) * 100 if np.any(y != 0) else np.nan,
            "absolute_error": np.abs(y - p).sum(),
            "actual_total": np.abs(y).sum(),
            "q10_loss": (
                2 * np.maximum(0.1 * (y - lo), -0.9 * (y - lo))
            ).sum(),
            "q90_loss": (
                2 * np.maximum(0.9 * (y - hi), -0.1 * (y - hi))
            ).sum(),
            "interval_covered": np.sum((y >= lo) & (y <= hi))
        })

    result = pd.DataFrame(rows)

    total_actual = result["actual_total"].sum()
    wape = (
        result["absolute_error"].sum() / total_actual * 100
        if total_actual else np.nan
    )

    q10 = result["q10_loss"].sum() / total_actual * 100
    q90 = result["q90_loss"].sum() / total_actual * 100

    summary = {
        "period": label,
        "observations": int(result["observations"].sum()),
        "MAE": float(
            np.average(result["MAE"], weights=result["observations"])
        ),
        "RMSE": float(np.sqrt(
            np.average(
                result["RMSE"] ** 2,
                weights=result["observations"]
            )
        )),
        "MAPE": float(
            result.loc[result["observations"] > 0, "MAPE"].mean()
        ),
        "WAPE": float(wape),
        "WQL": float((q10 + q90) / 2),
        "interval_coverage": float(
            result["interval_covered"].sum() /
            result["observations"].sum() * 100
        )
    }

    return result, summary


# --------------------------------------------------
# TRAIN EVALUATION MODEL
# --------------------------------------------------
print("\nTRAINING EVALUATION MODEL...")
evaluation_predictor = make_estimator().train(
    training_data=make_dataset(TRAIN_END)
)

print("Predicting validation period...")
val_predictions = get_forecasts(
    evaluation_predictor, TRAIN_END
)

val_details, val_metrics = evaluate(
    val_predictions, TRAIN_END, "VALIDATION"
)

print("Predicting test period...")
test_predictions = get_forecasts(
    evaluation_predictor, VAL_END
)

test_details, test_metrics = evaluate(
    test_predictions, VAL_END, "TEST"
)

evaluation_details = pd.concat(
    [val_details, test_details], ignore_index=True
)

evaluation_details.to_csv(
    OUTPUT / "PHASE20_EVALUATION_DETAILS.csv", index=False
)

# Save the evaluation predictor
evaluation_predictor.serialize(
    MODEL_DIR / "deepar_evaluation"
)

# --------------------------------------------------
# TRAIN FINAL MODEL ON ALL AVAILABLE DATA
# --------------------------------------------------
print("\nTRAINING FINAL MODEL ON ALL 314 WEEKS...")

final_predictor = make_estimator().train(
    training_data=make_dataset(len(weeks))
)

final_predictor.serialize(MODEL_DIR / "deepar_final")

# --------------------------------------------------
# FOUR-WEEK FORECAST
# --------------------------------------------------
print("\nGENERATING FINAL FORECAST...")

final_predictions = get_forecasts(
    final_predictor, len(weeks)
)

weekly_rows = []
summary_rows = []

forecast_dates = pd.date_range(
    weeks[-1] + pd.Timedelta(days=7),
    periods=PREDICTION_LENGTH,
    freq=FREQ
)

for medicine in medicines:
    pred = final_predictions[medicine]

    for i, date in enumerate(forecast_dates):
        weekly_rows.append({
            "medicine": medicine,
            "forecast_week": date.date(),
            "predicted_sales": max(0, float(pred["mean"][i])),
            "lower_10_percent": max(0, float(pred["q10"][i])),
            "upper_90_percent": max(0, float(pred["q90"][i]))
        })

    summary_rows.append({
        "medicine": medicine,
        "forecast_start": forecast_dates[0].date(),
        "forecast_end": forecast_dates[-1].date(),
        "forecast_horizon_weeks": PREDICTION_LENGTH,
        "predicted_4week_demand": max(
            0, float(pred["mean"].sum())
        ),
        "predicted_average_weekly_demand": max(
            0, float(pred["mean"].mean())
        )
    })

pd.DataFrame(weekly_rows).to_csv(
    OUTPUT / "PHASE20_WEEKLY_FORECASTS.csv", index=False
)

pd.DataFrame(summary_rows).to_csv(
    OUTPUT / "PHASE20_INVENTORY_DEMAND_FORECASTS.csv",
    index=False
)

# --------------------------------------------------
# SAVE METRICS AND SUMMARY
# --------------------------------------------------
metrics = {
    "training_cutoff": str(weeks[TRAIN_END - 1].date()),
    "validation_forecast_start": str(weeks[TRAIN_END].date()),
    "test_forecast_start": str(weeks[VAL_END].date()),
    "forecast_horizon_weeks": PREDICTION_LENGTH,
    "training_epochs": EPOCHS,
    "training_medicines": len(medicines),
    "missing_value_imputation": "0.0 with observed indicator",
    "validation": val_metrics,
    "test": test_metrics,
    "final_training_data_end": str(weeks[-1].date()),
    "final_forecast_dates": [
        str(d.date()) for d in forecast_dates
    ]
}

with open(
    OUTPUT / "PHASE20_METRICS.json", "w", encoding="utf-8"
) as f:
    json.dump(metrics, f, indent=4)

print("\nVALIDATION METRICS")
print(json.dumps(val_metrics, indent=2))

print("\nTEST METRICS")
print(json.dumps(test_metrics, indent=2))

print("\nFINAL FORECAST SUMMARY")
print(pd.DataFrame(summary_rows).round(2).to_string(index=False))

print("\nPHASE 20 MODEL TRAINING AND FORECASTING COMPLETED.")
print("Outputs:", OUTPUT.resolve())
print("Models:", MODEL_DIR.resolve())
print("Note: forecast is based on data ending 29-Dec-2025.")
