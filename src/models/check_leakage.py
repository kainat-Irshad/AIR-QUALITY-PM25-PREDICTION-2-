"""Verify the target is the SAME city's PM2.5 exactly one hour later."""
import pandas as pd

from src.models.common import DROP, TARGET, load

df = load("air_quality.csv")
nxt = df[["city", "timestamp", "pm2_5"]].copy()
nxt["timestamp"] -= pd.Timedelta("1h")
m = df.merge(nxt, on=["city", "timestamp"], how="inner", suffixes=("", "_next"))
m = m.dropna(subset=["pm2_5_next"])
wrong = ((m[TARGET] - m["pm2_5_next"]).abs() > 1e-6).sum()
print("Rows checked:", len(m), "| wrong targets:", wrong)
assert wrong == 0

train, test = load("train.csv"), load("test.csv")
assert train["timestamp"].max() < test["timestamp"].min(), "train/test overlap"
print("Features:", [c for c in train.columns if c not in DROP])
print("No leakage problems found by these checks.")
