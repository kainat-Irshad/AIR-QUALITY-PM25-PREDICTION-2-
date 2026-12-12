"""Shared settings and helpers for training and evaluation."""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import TimeSeriesSplit

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed"
REPORTS = ROOT / "reports" / "model_evaluation"
MODELS = ROOT / "models"
TARGET = "target_pm2_5_next_1h"
# pm2_5_outlier was calculated from the whole dataset, so it would leak
DROP = ["timestamp", TARGET, "pm2_5_outlier"]


def load(name):
    df = pd.read_csv(DATA / name, parse_dates=["timestamp"])
    return df.sort_values(["timestamp", "city"]).reset_index(drop=True)


def time_splits(df, n_splits=3):
    """TimeSeriesSplit on unique timestamps, so all cities share the same period.
    gap=1: the last training target must not fall inside the validation period."""
    times = np.sort(df["timestamp"].unique())
    splits = []
    for tr, va in TimeSeriesSplit(n_splits=n_splits, gap=1).split(times):
        splits.append((np.flatnonzero(df["timestamp"].isin(times[tr])),
                       np.flatnonzero(df["timestamp"].isin(times[va]))))
    return splits


def metrics(y, pred):
    mse = mean_squared_error(y, pred)
    return {"MAE": float(mean_absolute_error(y, pred)), "MSE": float(mse),
            "RMSE": float(np.sqrt(mse)), "R2": float(r2_score(y, pred))}
