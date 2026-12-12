
from fastapi import FastAPI
from backend.schemas import PredictionInput

app = FastAPI(
    title="Air Quality Prediction API",
    description="API for predicting next-hour PM2.5 levels.",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Air Quality Prediction API is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.post("/predict")
def predict(data: PredictionInput):
    return {
        "message": "Input received and validated successfully.",
        "input_data": data.model_dump(),
        "prediction_status": "Model integration pending"
    }
