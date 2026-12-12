"""EDA graphs reports/figures mein save karta hai."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
df = pd.read_csv(ROOT / "data" / "processed" / "air_quality.csv",
                 parse_dates=["timestamp"])


def save(name, title, ylabel="PM2.5 (µg/m³)"):
    plt.title(title)
    plt.ylabel(ylabel)
    plt.tight_layout()
    plt.savefig(OUT / f"{name}.png", dpi=150)
    plt.close()


daily = df.pivot_table(index="timestamp", columns="city", values="pm2_5").resample("D").mean()
daily.plot(figsize=(12, 5))
save("daily_trend", "Daily average PM2.5")

df.groupby("city")["pm2_5"].mean().sort_values().plot.bar()
save("city_average", "Average PM2.5 by city")

for col in ["hour", "month"]:
    df.groupby([col, "city"])["pm2_5"].mean().unstack().plot(figsize=(9, 5))
    save(f"by_{col}", f"PM2.5 by {col}")

df["pm2_5"].plot.hist(bins=60)
save("distribution", "PM2.5 distribution", "Hours")

cols = ["pm2_5", "pm10", "carbon_monoxide", "nitrogen_dioxide", "sulphur_dioxide",
        "ozone", "pm2_5_prev_1h", "target_pm2_5_next_1h"]
corr = df[cols].corr()
plt.figure(figsize=(8, 7))
plt.imshow(corr, cmap="coolwarm", vmin=-1, vmax=1)
plt.colorbar()
plt.xticks(range(len(cols)), cols, rotation=90)
plt.yticks(range(len(cols)), cols)
save("correlation", "Correlation", "")
print("Graphs saved:", OUT)
