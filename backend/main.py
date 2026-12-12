import json
import math
import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.schemas import PredictionInput

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "models" / "best_model.joblib"
INFO_PATH = ROOT / "reports" / "model_evaluation" / "model_info.json"
CITIES = {"Lahore", "Islamabad", "Rawalpindi", "Sialkot", "Karachi"}
POLLUTANTS = ["pm10", "pm2_5", "carbon_monoxide", "nitrogen_dioxide",
              "sulphur_dioxide", "ozone", "pm2_5_prev_1h", "pm10_prev_1h"]

model = joblib.load(MODEL_PATH) if MODEL_PATH.exists() else None

app = FastAPI(
    title="Air Quality Prediction API",
    description="API for predicting next-hour PM2.5 levels.",
    version="1.0.0"
)
# Lets Shiza's React app call the API. Set FRONTEND_ORIGIN when deployed.
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("FRONTEND_ORIGIN", "http://localhost:5173,http://localhost:3000").split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "Air Quality Prediction API is running"}


@app.get("/health")
def health_check():
    return {"status": "healthy", "model_loaded": model is not None}


@app.get("/model-info")
def model_info():
    if not INFO_PATH.exists():
        raise HTTPException(503, "Model info not found")
    return json.loads(INFO_PATH.read_text(encoding="utf-8"))


@app.post("/predict")
def predict(data: PredictionInput):
    if model is None:
        raise HTTPException(503, "Model not found. Run the training scripts first")
    values = data.model_dump()
    values["city"] = values["city"].strip().title()
    if values["city"] not in CITIES:
        raise HTTPException(422, f"city must be one of {sorted(CITIES)}")
    if any(values[c] is not None and values[c] < 0 for c in POLLUTANTS):
        raise HTTPException(422, "pollutant values cannot be negative")
    # Derived features are recalculated so they always match hour/day
    values["hour_sin"] = math.sin(2 * math.pi * values["hour"] / 24)
    values["hour_cos"] = math.cos(2 * math.pi * values["hour"] / 24)
    values["is_weekend"] = int(values["day_of_week"] >= 5)
    # None -> NaN so the pipeline's imputer can fill it
    row = pd.DataFrame([{k: np.nan if v is None else v for k, v in values.items()}])
    value = max(0.0, float(model.predict(row)[0]))
    return {"city": values["city"], "predicted_pm2_5_next_1h": round(value, 2),
            "unit": "µg/m³", "disclaimer": "Model estimate, not an official AQI or health warning."}
