from pathlib import Path
import json
import numpy as np
import pandas as pd
import torch

from gluonts.dataset.common import ListDataset
from gluonts.torch.model.deepar import DeepAREstimator
from gluonts.torch.model.predictor import PyTorchPredictor
from gluonts.transform import DummyValueImputation

torch.set_num_threads(2)

FREQ = "W-MON"
HORIZON = 26
CONTEXT = 52
EPOCHS = 10
BATCHES = 30

OUT = Path("outputs/phase20_26week")
MODELS = Path("models/phase20_26week")

if OUT.exists() and any(OUT.iterdir()):
    raise FileExistsError(f"{OUT} is not empty. Existing results preserved.")
if MODELS.exists() and any(MODELS.iterdir()):
    raise FileExistsError(f"{MODELS} is not empty. Existing models preserved.")

OUT.mkdir(parents=True, exist_ok=True)
MODELS.mkdir(parents=True, exist_ok=True)

print("Loading India pharmacy sales...", flush=True)

df = pd.read_csv("datasets/raw/global_pharma_sales.csv")
df["date"] = pd.to_datetime(df["date"])
df = df[df["country"] == "India"].copy()

df["week_start"] = (
    df["date"] -
    pd.to_timedelta(df["date"].dt.weekday, unit="D")
)

weekly = df.groupby(["medicine", "week_start"])["units_sold"].sum()
medicines = sorted(df["medicine"].unique())

weeks = pd.date_range("2019-12-30", "2025-12-29", freq=FREQ)

grid = pd.MultiIndex.from_product(
    [medicines, weeks], names=["medicine", "week_start"]
)
weekly = weekly.reindex(grid)

series = {
    m: weekly.loc[m].to_numpy(dtype=np.float32)
    for m in medicines
}

assert len(medicines) == 10
assert len(weeks) == 314
assert sum(np.isfinite(v).sum() for v in series.values()) == 2942

TRAIN_END = 262
VAL_END = 288

def make_dataset(end_index):
    entries = []
    for i, medicine in enumerate(medicines):
        entries.append({
            "start": pd.Period(weeks[0], freq=FREQ),
            "target": series[medicine][:end_index].copy(),
            "feat_static_cat": [i]
        })
    return ListDataset(entries, freq=FREQ)

def make_estimator():
    return DeepAREstimator(
        freq=FREQ,
        prediction_length=HORIZON,
        context_length=CONTEXT,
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

def get_predictions(predictor, end_index):
    forecasts = list(predictor.predict(make_dataset(end_index)))
    if len(forecasts) != len(medicines):
        raise ValueError("Forecast count does not match medicine count.")

    result = {}
    for medicine, forecast in zip(medicines, forecasts):
        result[medicine] = {
            "mean": np.asarray(forecast.mean).reshape(-1),
            "q10": np.asarray(forecast.quantile(0.1)).reshape(-1),
            "q90": np.asarray(forecast.quantile(0.9)).reshape(-1)
        }
    return result

def evaluate(predictions, start_index, label):
    rows = []
    all_y, all_p, all_lo, all_hi = [], [], [], []

    for medicine in medicines:
        actual = series[medicine][start_index:start_index + HORIZON]
        pred = predictions[medicine]["mean"]
        lo = predictions[medicine]["q10"]
        hi = predictions[medicine]["q90"]

        mask = np.isfinite(actual)
        y, p, lower, upper = actual[mask], pred[mask], lo[mask], hi[mask]

        if len(y) == 0:
            continue

        error = y - p
        nonzero = y != 0

        rows.append({
            "period": label,
            "medicine": medicine,
            "observations": len(y),
            "MAE": float(np.mean(np.abs(error))),
            "RMSE": float(np.sqrt(np.mean(error ** 2))),
            "MAPE": float(np.mean(np.abs(error[nonzero] / y[nonzero])) * 100)
                    if nonzero.any() else np.nan,
            "actual_total": float(np.abs(y).sum()),
            "absolute_error": float(np.abs(error).sum()),
            "interval_covered": int(((y >= lower) & (y <= upper)).sum())
        })

        all_y.extend(y.tolist())
        all_p.extend(p.tolist())
        all_lo.extend(lower.tolist())
        all_hi.extend(upper.tolist())

    y = np.asarray(all_y)
    p = np.asarray(all_p)
    lo = np.asarray(all_lo)
    hi = np.asarray(all_hi)

    error = y - p
    total = np.abs(y).sum()
    q10_loss = 2 * np.maximum(0.1 * (y - lo), -0.9 * (y - lo)).sum()
    q90_loss = 2 * np.maximum(0.9 * (y - hi), -0.1 * (y - hi)).sum()

    summary = {
        "period": label,
        "observations": len(y),
        "MAE": float(np.mean(np.abs(error))),
        "RMSE": float(np.sqrt(np.mean(error ** 2))),
        "MAPE": float(np.mean(np.abs(error[y != 0] / y[y != 0])) * 100)
                if np.any(y != 0) else None,
        "WAPE": float(np.abs(error).sum() / total * 100) if total else None,
        "WQL": float((q10_loss + q90_loss) / (2 * total) * 100)
               if total else None,
        "interval_coverage": float(np.mean((y >= lo) & (y <= hi)) * 100)
    }

    return pd.DataFrame(rows), summary

# 1. Validation model: train on 262 weeks, evaluate next 26.
print("\n1/3 Training validation model...", flush=True)
val_model = make_estimator().train(make_dataset(TRAIN_END))
(MODELS / "validation").mkdir(parents=True, exist_ok=True)
val_model.serialize(MODELS / "validation")
val_pred = get_predictions(val_model, TRAIN_END)
val_details, val_metrics = evaluate(val_pred, TRAIN_END, "VALIDATION")

# 2. Test model: train on 288 weeks, evaluate final 26.
print("\n2/3 Training test model...", flush=True)
test_model = make_estimator().train(make_dataset(VAL_END))
(MODELS / "test").mkdir(parents=True, exist_ok=True)
test_model.serialize(MODELS / "test")
test_pred = get_predictions(test_model, VAL_END)
test_details, test_metrics = evaluate(test_pred, VAL_END, "TEST")

details = pd.concat([val_details, test_details], ignore_index=True)
details.to_csv(OUT / "EVALUATION_DETAILS_26W.csv", index=False)

# 3. Final model: train on all 314 weeks.
print("\n3/3 Training final model...", flush=True)
final_model = make_estimator().train(make_dataset(len(weeks)))

final_path = MODELS / "final"
final_path.mkdir(parents=True, exist_ok=True)
final_model.serialize(final_path)

# Reload the complete predictor and test real inference.
print("\nReloading complete final predictor...", flush=True)
loaded_model = PyTorchPredictor.deserialize(final_path, device="cpu")
final_pred = get_predictions(loaded_model, len(weeks))

assert len(final_pred) == 10
assert all(len(v["mean"]) == HORIZON for v in final_pred.values())

dates = pd.date_range(
    weeks[-1] + pd.Timedelta(days=7),
    periods=HORIZON,
    freq=FREQ
)

forecast_rows = []
summary_rows = []

for medicine in medicines:
    pred = final_pred[medicine]
    mean = np.maximum(0, pred["mean"])
    lower = np.maximum(0, pred["q10"])
    upper = np.maximum(0, pred["q90"])

    for i, date in enumerate(dates):
        forecast_rows.append({
            "medicine": medicine,
            "forecast_week": str(date.date()),
            "predicted_sales": float(mean[i]),
            "lower_10_percent": float(lower[i]),
            "upper_90_percent": float(upper[i])
        })

    summary_rows.append({
        "medicine": medicine,
        "forecast_start": str(dates[0].date()),
        "forecast_end": str(dates[-1].date()),
        "forecast_horizon_weeks": HORIZON,
        "predicted_26week_demand": float(mean.sum()),
        "predicted_average_weekly_demand": float(mean.mean())
    })

pd.DataFrame(forecast_rows).to_csv(
    OUT / "WEEKLY_FORECASTS_26W.csv", index=False
)
pd.DataFrame(summary_rows).to_csv(
    OUT / "INVENTORY_DEMAND_FORECASTS_26W.csv", index=False
)

metadata = {
    "model": "DeepAR",
    "prediction_length": HORIZON,
    "context_length": CONTEXT,
    "training_epochs": EPOCHS,
    "medicines": len(medicines),
    "source_data_end": str(weeks[-1].date()),
    "validation_training_weeks": TRAIN_END,
    "validation_weeks": HORIZON,
    "test_training_weeks": VAL_END,
    "test_weeks": HORIZON,
    "final_training_weeks": len(weeks),
    "forecast_start": str(dates[0].date()),
    "forecast_end": str(dates[-1].date()),
    "predictor_reload_and_inference": "PASSED",
    "validation": val_metrics,
    "test": test_metrics,
    "forecast_status": "Historical projection; source data ends 2025-12-29"
}

(OUT / "METRICS_26W.json").write_text(
    json.dumps(metadata, indent=2), encoding="utf-8"
)

print("\n--- 26-WEEK VALIDATION ---")
print(json.dumps(val_metrics, indent=2))
print("\n--- 26-WEEK TEST ---")
print(json.dumps(test_metrics, indent=2))
print("\nForecast rows:", len(forecast_rows))
print("Medicines:", len(medicines))
print("Predictor reload and inference: PASSED")
print("Forecast period:", dates[0].date(), "to", dates[-1].date())
print("New outputs:", OUT.resolve())
print("New models:", MODELS.resolve())
