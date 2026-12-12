
from pydantic import BaseModel, Field


class PredictionInput(BaseModel):
    # Location information
    city: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)

    # Current pollutant readings
    pm10: float | None = None
    pm2_5: float | None = None
    carbon_monoxide: float | None = None
    nitrogen_dioxide: float | None = None
    sulphur_dioxide: float | None = None
    ozone: float | None = None

    # Time-based features
    hour: int = Field(ge=0, le=23)
    day_of_week: int = Field(ge=0, le=6)
    month: int = Field(ge=1, le=12)
    is_weekend: int = Field(ge=0, le=1)
    hour_sin: float
    hour_cos: float

    # Previous-hour readings
    pm2_5_prev_1h: float | None = None
    pm10_prev_1h: float | None = None
