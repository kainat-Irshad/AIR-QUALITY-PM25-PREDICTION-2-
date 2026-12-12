"""Combine, clean, validate aur features banata hai."""
from pathlib import Path

import numpy as np
import pandas as pd

from config import POLLUTANTS
from transform import clean_data, validate_rows

ROOT = Path(__file__).resolve().parents[2]


def load():
    files = sorted((ROOT / "data" / "raw").glob("*.csv"))
    if not files:
        raise SystemExit("data/raw khali hai, pehle collect.py chalayein")
    return pd.concat([pd.read_csv(f, parse_dates=["timestamp"]) for f in files],
                     ignore_index=True)


def clean(df, log):
    log.append(f"Duplicate rows removed: {df.duplicated(['city', 'timestamp']).sum()}")
    log.append(f"Negative values set to missing: {(df[POLLUTANTS] < 0).sum().sum()}")
    valid, rejected = validate_rows(clean_data(df))
    log.append(f"Rows rejected by schema validation: {rejected}")
    df = pd.DataFrame(valid)
    df[POLLUTANTS] = df[POLLUTANTS].astype(float)

    parts = []
    for city, g in df.groupby("city"):
        g = g.set_index("timestamp").sort_index()
        # shuru aur aakhir ke bilkul khali hours hatao
        valid = g[g[POLLUTANTS].notna().any(axis=1)].index
        g = g.loc[valid.min():valid.max()]
        # har ghanta mojood ho, warna "previous hour" ghalat ho jayega
        full = pd.date_range(g.index.min(), g.index.max(), freq="h")
        log.append(f"{city}: missing timestamps added: {len(full) - len(g)}")
        g = g.reindex(full).rename_axis("timestamp")
        g["city"] = city
        g[["latitude", "longitude"]] = g[["latitude", "longitude"]].ffill()
        parts.append(g.reset_index())
    df = pd.concat(parts, ignore_index=True)
    # 14-15 Dec 2022: Lahore/Sialkot mein achanak near-zero values (source glitch)
    bad = (df["city"].isin(["Lahore", "Sialkot"])
           & (df["timestamp"] >= "2022-12-14") & (df["timestamp"] < "2022-12-16"))
    df.loc[bad, POLLUTANTS] = np.nan
    log.append(f"Suspicious rows set to missing (14-15 Dec 2022): {bad.sum()}")
    return df


def investigate(df, log):
    log.append("\n## Missing values (%)\n")
    for col in POLLUTANTS:
        log.append(f"- {col}: {df[col].isna().mean() * 100:.2f}")
    # outliers sirf flag hotay hain: smog ke spikes asli ho sakte hain
    log.append("\n## PM2.5 outliers (IQR rule, per city, not removed)\n")
    df["pm2_5_outlier"] = 0
    for city, g in df.groupby("city"):
        q1, q3 = g["pm2_5"].quantile([0.25, 0.75])
        flag = g["pm2_5"] > q3 + 1.5 * (q3 - q1)
        df.loc[g.index[flag], "pm2_5_outlier"] = 1
        log.append(f"- {city}: {flag.sum()}")
    return df


def add_features(df):
    t = df["timestamp"].dt
    df["hour"], df["day_of_week"], df["month"] = t.hour, t.day_of_week, t.month
    df["is_weekend"] = (t.day_of_week >= 5).astype(int)
    df["hour_sin"] = np.sin(2 * np.pi * t.hour / 24)
    df["hour_cos"] = np.cos(2 * np.pi * t.hour / 24)
    by_city = df.groupby("city")
    df["pm2_5_prev_1h"] = by_city["pm2_5"].shift(1)
    df["pm10_prev_1h"] = by_city["pm10"].shift(1)
    df["target_pm2_5_next_1h"] = by_city["pm2_5"].shift(-1)
    return df


def validate(df):
    assert not df.duplicated(["city", "timestamp"]).any(), "duplicates"
    assert (df[POLLUTANTS].min().fillna(0) >= 0).all(), "negative values"
    for city, g in df.groupby("city"):
        gaps = g["timestamp"].diff().dropna()
        assert (gaps == pd.Timedelta("1h")).all(), f"{city}: hourly gap"


if __name__ == "__main__":
    log = ["# Data quality report\n"]
    df = add_features(investigate(clean(load(), log), log))
    validate(df)
    df = df.dropna(subset=["target_pm2_5_next_1h"])
    df = df.sort_values(["timestamp", "city"])
    log.append(f"\nFinal rows: {len(df)}")
    (ROOT / "data" / "processed").mkdir(parents=True, exist_ok=True)
    (ROOT / "reports").mkdir(exist_ok=True)
    df.to_csv(ROOT / "data" / "processed" / "air_quality.csv", index=False)
    (ROOT / "reports" / "data_quality.md").write_text("\n".join(log))
    print("\n".join(log))