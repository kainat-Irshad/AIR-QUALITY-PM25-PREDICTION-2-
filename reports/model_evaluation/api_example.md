# API: POST /predict

## Request

```json
{
  "city": "lahore",
  "latitude": 31.5204,
  "longitude": 74.3587,
  "pm10": 90,
  "pm2_5": 60,
  "carbon_monoxide": 500,
  "nitrogen_dioxide": 20,
  "sulphur_dioxide": 15,
  "ozone": 60,
  "hour": 12,
  "day_of_week": 5,
  "month": 12,
  "is_weekend": 1,
  "hour_sin": 0.0,
  "hour_cos": -1.0,
  "pm2_5_prev_1h": 58,
  "pm10_prev_1h": 88
}
```

## Response

```json
{
  "city": "Lahore",
  "predicted_pm2_5_next_1h": 62.02,
  "unit": "µg/m³",
  "disclaimer": "Model estimate, not an official AQI or health warning."
}
```
