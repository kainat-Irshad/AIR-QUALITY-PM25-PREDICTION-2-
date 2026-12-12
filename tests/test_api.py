from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)
SAMPLE = {"city": "lahore", "latitude": 31.5204, "longitude": 74.3587, "pm10": 90,
          "pm2_5": 60, "carbon_monoxide": 500, "nitrogen_dioxide": 20,
          "sulphur_dioxide": 15, "ozone": 60, "hour": 12, "day_of_week": 5,
          "month": 12, "is_weekend": 1, "hour_sin": 0.0, "hour_cos": -1.0,
          "pm2_5_prev_1h": 58, "pm10_prev_1h": 88}


def post(**change):
    return client.post("/predict", json={**SAMPLE, **change})


def test_model_loaded():
    assert client.get("/health").json()["model_loaded"]
    assert client.get("/model-info").status_code == 200


def test_predict():
    r = post()
    assert r.status_code == 200
    assert r.json()["predicted_pm2_5_next_1h"] >= 0


def test_missing_pollutant_is_ok():
    assert post(ozone=None).status_code == 200


def test_bad_input_rejected():
    assert post(hour=25).status_code == 422
    assert post(city="Paris").status_code == 422
    assert post(pm2_5=-5).status_code == 422
