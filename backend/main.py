import json
import math
import os
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

import joblib
import numpy as np
import pandas as pd
import requests

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.schemas import PredictionInput


# --------------------------------------------------
# PATHS AND CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

MODEL_PATH = ROOT / "models" / "best_model.joblib"

INFO_PATH = (
    ROOT / "reports" / "model_evaluation" / "model_info.json"
)

TEST_PREDICTIONS_PATH = (
    ROOT / "reports" / "model_evaluation" / "test_predictions.csv"
)


# --------------------------------------------------
# CITIES
# --------------------------------------------------

CITIES = {
    "Lahore",
    "Islamabad",
    "Rawalpindi",
    "Sialkot",
    "Karachi",
}

CITY_COORDS = {
    "Lahore": (31.5204, 74.3587),
    "Islamabad": (33.6844, 73.0479),
    "Rawalpindi": (33.5651, 73.0169),
    "Sialkot": (32.4945, 74.5229),
    "Karachi": (24.8607, 67.0011),
}


POLLUTANTS = [
    "pm10",
    "pm2_5",
    "carbon_monoxide",
    "nitrogen_dioxide",
    "sulphur_dioxide",
    "ozone",
    "pm2_5_prev_1h",
    "pm10_prev_1h",
]


OPEN_METEO_URL = (
    "https://air-quality-api.open-meteo.com/v1/air-quality"
)

TIMEZONE = ZoneInfo("Asia/Karachi")


# --------------------------------------------------
# LOAD TRAINED MODEL
# --------------------------------------------------

model = (
    joblib.load(MODEL_PATH)
    if MODEL_PATH.exists()
    else None
)


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="Air Quality Prediction API",
    description="API for predicting next-hour PM2.5 levels.",
    version="1.0.0",
)


# --------------------------------------------------
# CORS CONFIGURATION
# --------------------------------------------------

allowed_origins = [
    "http://localhost:5173",
    "http://localhost:3000",
    "https://air-quality-dashboard-sandy.vercel.app",
]

# Allow additional frontend origins through environment variable.
extra_origins = os.getenv("FRONTEND_ORIGIN", "")

if extra_origins:
    allowed_origins.extend(
        origin.strip()
        for origin in extra_origins.split(",")
        if origin.strip()
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


# --------------------------------------------------
# REQUEST SCHEMA FOR CITY-ONLY PREDICTION
# --------------------------------------------------

class CityRequest(BaseModel):
    city: str


# --------------------------------------------------
# FETCH LIVE AIR QUALITY DATA
# --------------------------------------------------

def fetch_air_quality(city):

    latitude, longitude = CITY_COORDS[city]

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": (
            "pm2_5,pm10,carbon_monoxide,"
            "nitrogen_dioxide,sulphur_dioxide,ozone"
        ),
        "past_hours": 3,
        "forecast_hours": 3,
        "timezone": "Asia/Karachi",
    }

    try:
        response = requests.get(
            OPEN_METEO_URL,
            params=params,
            timeout=30,
        )

        response.raise_for_status()

        hourly = response.json().get("hourly")

        if not hourly or not hourly.get("time"):
            raise HTTPException(
                status_code=502,
                detail="No hourly air-quality data available.",
            )

        return pd.DataFrame(hourly), latitude, longitude

    except requests.RequestException as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Open-Meteo request failed: {exc}",
        )


# --------------------------------------------------
# SELECT CURRENT AND PREVIOUS HOURLY READINGS
# --------------------------------------------------

def prepare_city_features(city):

    df, latitude, longitude = fetch_air_quality(city)

    df["time"] = pd.to_datetime(
        df["time"],
        errors="coerce",
    )

    df = df.dropna(subset=["time"])
    df = df.sort_values("time").reset_index(drop=True)

    now = pd.Timestamp(datetime.now(TIMEZONE))
    current_hour = now.floor("h").tz_localize(None)

    # Select latest available completed hour.
    available = df[df["time"] <= current_hour]

    if len(available) < 2:
        raise HTTPException(
            status_code=503,
            detail="Current and previous hourly readings are unavailable.",
        )

    current = available.iloc[-1]
    previous = available.iloc[-2]

    # Verify readings are exactly one hour apart.
    difference = current["time"] - previous["time"]

    if difference != pd.Timedelta(hours=1):
        raise HTTPException(
            status_code=503,
            detail="Consecutive hourly readings are not available.",
        )

    timestamp = current["time"]

    values = {
        "city": city,
        "latitude": latitude,
        "longitude": longitude,

        "pm10": current["pm10"],
        "pm2_5": current["pm2_5"],
        "carbon_monoxide": current["carbon_monoxide"],
        "nitrogen_dioxide": current["nitrogen_dioxide"],
        "sulphur_dioxide": current["sulphur_dioxide"],
        "ozone": current["ozone"],

        "hour": int(timestamp.hour),
        "day_of_week": int(timestamp.dayofweek),
        "month": int(timestamp.month),

        "is_weekend": int(timestamp.dayofweek >= 5),

        "hour_sin": math.sin(
            2 * math.pi * timestamp.hour / 24
        ),

        "hour_cos": math.cos(
            2 * math.pi * timestamp.hour / 24
        ),

        "pm2_5_prev_1h": previous["pm2_5"],
        "pm10_prev_1h": previous["pm10"],
    }

    return values, timestamp


# --------------------------------------------------
# HOME ENDPOINT
# --------------------------------------------------

@app.get("/")
def home():

    return {
        "message": "Air Quality Prediction API is running"
    }


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "model_loaded": model is not None,
    }


# --------------------------------------------------
# MODEL INFORMATION
# --------------------------------------------------

@app.get("/model-info")
def model_info():

    if not INFO_PATH.exists():
        raise HTTPException(
            status_code=503,
            detail="Model information not found.",
        )

    return json.loads(
        INFO_PATH.read_text(encoding="utf-8")
    )


# --------------------------------------------------
# TEST-SET ACTUAL VS PREDICTED
# --------------------------------------------------

@app.get("/test-predictions")
def test_predictions():

    if not TEST_PREDICTIONS_PATH.exists():
        raise HTTPException(
            status_code=404,
            detail=(
                "test_predictions.csv not found. "
                "Run: python -m src.models.evaluate"
            ),
        )

    df = pd.read_csv(TEST_PREDICTIONS_PATH)

    df = df.dropna(
        subset=["actual", "predicted"]
    )

    return df.to_dict(orient="records")


# --------------------------------------------------
# EXISTING MANUAL PREDICTION ENDPOINT
# --------------------------------------------------

@app.post("/predict")
def predict(data: PredictionInput):

    if model is None:
        raise HTTPException(
            status_code=503,
            detail="Trained model not found.",
        )

    values = data.model_dump()

    values["city"] = values["city"].strip().title()

    if values["city"] not in CITIES:
        raise HTTPException(
            status_code=422,
            detail=f"City must be one of {sorted(CITIES)}",
        )

    if any(
        values[c] is not None and values[c] < 0
        for c in POLLUTANTS
    ):
        raise HTTPException(
            status_code=422,
            detail="Pollutant values cannot be negative.",
        )

    values["hour_sin"] = math.sin(
        2 * math.pi * values["hour"] / 24
    )

    values["hour_cos"] = math.cos(
        2 * math.pi * values["hour"] / 24
    )

    values["is_weekend"] = int(
        values["day_of_week"] >= 5
    )

    row = pd.DataFrame([
        {
            key: np.nan if value is None else value
            for key, value in values.items()
        }
    ])

    try:
        prediction = float(model.predict(row)[0])

    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Model prediction failed: {exc}",
        )

    prediction = max(0.0, prediction)

    return {
        "city": values["city"],
        "predicted_pm2_5_next_1h": round(prediction, 2),
        "unit": "µg/m³",
        "disclaimer": (
            "Model estimate, not an official AQI "
            "or health warning."
        ),
    }


# --------------------------------------------------
# AUTOMATIC CITY-BASED PREDICTION ENDPOINT
# --------------------------------------------------

@app.post("/predict-by-city")
def predict_by_city(data: CityRequest):

    if model is None:
        raise HTTPException(
            status_code=503,
            detail="Trained model not found.",
        )

    city = data.city.strip().title()

    if city not in CITIES:
        raise HTTPException(
            status_code=422,
            detail=f"City must be one of {sorted(CITIES)}",
        )

    values, timestamp = prepare_city_features(city)

    row = pd.DataFrame([
        {
            key: np.nan if value is None else value
            for key, value in values.items()
        }
    ])

    try:
        prediction = float(model.predict(row)[0])

    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail=(
                "Model prediction failed. Check the trained "
                f"pipeline and missing-value handling: {exc}"
            ),
        )

    prediction = max(0.0, prediction)

    return {
        "city": city,
        "timestamp": timestamp.isoformat(),

        "predicted_pm2_5_next_1h": round(prediction, 2),

        "current_pm2_5": (
            None if pd.isna(values["pm2_5"])
            else float(values["pm2_5"])
        ),

        "current_pm10": (
            None if pd.isna(values["pm10"])
            else float(values["pm10"])
        ),

        "unit": "µg/m³",

        "disclaimer": (
            "Model estimate, not an official AQI "
            "or health warning."
        ),
    }
