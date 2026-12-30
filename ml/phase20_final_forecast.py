from pathlib import Path
import numpy as np
import pandas as pd
import torch
import json

from gluonts.dataset.common import ListDataset
from gluonts.torch.model.deepar import DeepAREstimator
from gluonts.transform import DummyValueImputation

torch.set_num_threads(2)

out = Path("outputs/phase20")
model_dir = Path("models/phase20")
out.mkdir(parents=True, exist_ok=True)
model_dir.mkdir(parents=True, exist_ok=True)

files = [
    out / "PHASE20_WEEKLY_FORECASTS.csv",
    out / "PHASE20_INVENTORY_DEMAND_FORECASTS.csv",
    out / "PHASE20_FINAL_MODEL.pt",
]

if any(p.exists() for p in files):
    raise FileExistsError("A final forecast artifact already exists. Nothing overwritten.")

df = pd.read_csv("datasets/raw/global_pharma_sales.csv")
df["date"] = pd.to_datetime(df["date"])
df = df[df["country"] == "India"].copy()
df["week_start"] = df["date"] - pd.to_timedelta(df["date"].dt.weekday, unit="D")

weekly = df.groupby(["medicine", "week_start"])["units_sold"].sum()
medicines = sorted(df["medicine"].unique())
weeks = pd.date_range("2019-12-30", "2025-12-29", freq="W-MON")

grid = pd.MultiIndex.from_product(
    [medicines, weeks], names=["medicine", "week_start"]
)
weekly = weekly.reindex(grid)

entries = []
for i, medicine in enumerate(medicines):
    entries.append({
        "start": pd.Period(weeks[0], freq="W-MON"),
        "target": weekly.loc[medicine].to_numpy(dtype=np.float32),
        "feat_static_cat": [i]
    })

dataset = ListDataset(entries, freq="W-MON")

print("Training final DeepAR model...")
estimator = DeepAREstimator(
    freq="W-MON",
    prediction_length=4,
    context_length=52,
    num_layers=2,
    hidden_size=40,
    dropout_rate=0.1,
    lr=0.001,
    num_feat_static_cat=1,
    cardinality=[len(medicines)],
    embedding_dimension=[5],
    batch_size=32,
    num_batches_per_epoch=30,
    imputation_method=DummyValueImputation(0.0),
    trainer_kwargs={
        "max_epochs": 10,
        "accelerator": "cpu",
        "devices": 1,
        "enable_progress_bar": False,
        "logger": False
    }
)

predictor = estimator.train(training_data=dataset)

print("Generating forecasts...")
predictions = list(predictor.predict(dataset))

dates = pd.date_range("2026-01-05", periods=4, freq="W-MON")
weekly_rows, summary_rows = [], []

for medicine, forecast in zip(medicines, predictions):
    mean = np.maximum(0, np.asarray(forecast.mean).reshape(-1))
    low = np.maximum(0, np.asarray(forecast.quantile(0.1)).reshape(-1))
    high = np.maximum(0, np.asarray(forecast.quantile(0.9)).reshape(-1))

    for i, date in enumerate(dates):
        weekly_rows.append({
            "medicine": medicine,
            "forecast_week": str(date.date()),
            "predicted_sales": round(float(mean[i]), 2),
            "lower_10_percent": round(float(low[i]), 2),
            "upper_90_percent": round(float(high[i]), 2)
        })

    summary_rows.append({
        "medicine": medicine,
        "forecast_start": str(dates[0].date()),
        "forecast_end": str(dates[-1].date()),
        "forecast_horizon_weeks": 4,
        "predicted_4week_demand": round(float(mean.sum()), 2),
        "predicted_average_weekly_demand": round(float(mean.mean()), 2)
    })

pd.DataFrame(weekly_rows).to_csv(
    out / "PHASE20_WEEKLY_FORECASTS.csv", index=False
)
pd.DataFrame(summary_rows).to_csv(
    out / "PHASE20_INVENTORY_DEMAND_FORECASTS.csv", index=False
)

torch.save(
    predictor.prediction_net.state_dict(),
    out / "PHASE20_FINAL_MODEL.pt"
)

metadata = {
    "model": "DeepAR",
    "frequency": "W-MON",
    "prediction_length": 4,
    "context_length": 52,
    "hidden_size": 40,
    "num_layers": 2,
    "training_epochs": 10,
    "training_data_end": "2025-12-29",
    "forecast_dates": [str(d.date()) for d in dates],
    "country": "India",
    "medicines": medicines
}
(out / "PHASE20_MODEL_CONFIGURATION.json").write_text(
    json.dumps(metadata, indent=2), encoding="utf-8"
)

print("\nSUCCESS")
print("Medicines:", len(medicines))
print("Weekly forecasts:", len(weekly_rows))
print("Forecast period: 2026-01-05 to 2026-01-26")
print("Model, configuration and forecast files saved.")
print(pd.DataFrame(summary_rows)[
    ["medicine", "predicted_4week_demand"]
].to_string(index=False))
