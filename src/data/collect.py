"""First project ke fetch_city ka updated version: past 7 days ki jagah poori history."""
import time
from pathlib import Path

import pandas as pd
import requests

from config import CITIES, START_DATE, END_DATE, POLLUTANTS

URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
RAW = Path(__file__).resolve().parents[2] / "data" / "raw"


def fetch(city, lat, lon):
    params = {"latitude": lat, "longitude": lon, "hourly": ",".join(POLLUTANTS),
              "start_date": START_DATE, "end_date": END_DATE, "timezone": "Asia/Karachi"}
    for attempt in range(3):
        try:
            r = requests.get(URL, params=params, timeout=120)
            r.raise_for_status()
            break
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(10)
    df = pd.DataFrame(r.json()["hourly"]).rename(columns={"time": "timestamp"})
    df.insert(0, "city", city)
    df["latitude"], df["longitude"] = lat, lon
    return df


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    for city, (lat, lon) in CITIES.items():
        df = fetch(city, lat, lon)
        df.to_csv(RAW / f"{city.lower()}.csv", index=False)
        print(city, len(df), "rows")
