from datetime import datetime, timedelta, timezone
from pathlib import Path

import joblib
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Prediction, SensorReading

router = APIRouter(prefix="/predictions", tags=["ML Predictions"])

MODEL_PATH = (
    Path(__file__).resolve().parents[4]
    / "ml"
    / "models"
    / "gradient_boosting.joblib"
)

FEATURES = ["lag_1", "lag_2", "lag_3", "hour", "day_of_week"]
DATASET_ID = 3
MODEL_RUN_ID = 3


try:
    model = joblib.load(MODEL_PATH)
    MODEL_LOAD_ERROR = None
except Exception as exc:
    model = None
    MODEL_LOAD_ERROR = str(exc)


class PowerPredictionRequest(BaseModel):
    latest_power_w: float = Field(ge=0, le=10000)
    previous_power_w: float = Field(ge=0, le=10000)
    third_previous_power_w: float = Field(ge=0, le=10000)
    next_timestamp: datetime | None = None

    @field_validator("next_timestamp")
    @classmethod
    def timestamp_must_include_timezone(cls, value):
        if value is not None and value.tzinfo is None:
            raise ValueError(
                "next_timestamp must include a timezone, e.g. +00:00"
            )
        return value


class PowerPredictionResponse(BaseModel):
    predicted_power_w: float
    forecast_timestamp: datetime
    forecast_horizon_minutes: int = 10
    model_name: str = "Gradient Boosting Regressor"
    units: str = "W"


def _require_model():
    if model is None:
        raise HTTPException(
            status_code=503,
            detail=f"Prediction model is unavailable: {MODEL_LOAD_ERROR}",
        )


def _predict_power(
    latest_power_w: float,
    previous_power_w: float,
    third_previous_power_w: float,
    forecast_time: datetime,
) -> float:
    # Training used the dataset's original timestamps, interpreted under
    # the project's UTC convention. Normalize caller timestamps to UTC too.
    forecast_time = forecast_time.astimezone(timezone.utc)

    row = pd.DataFrame(
        [{
            "lag_1": latest_power_w,
            "lag_2": previous_power_w,
            "lag_3": third_previous_power_w,
            "hour": forecast_time.hour,
            "day_of_week": forecast_time.weekday(),
        }],
        columns=FEATURES,
    )

    prediction = float(model.predict(row)[0])

    # A negative power forecast is physically invalid.
    return max(0.0, prediction)


@router.post("/power", response_model=PowerPredictionResponse)
def predict_power(request: PowerPredictionRequest):
    _require_model()

    forecast_time = request.next_timestamp
    if forecast_time is None:
        forecast_time = datetime.now(timezone.utc) + timedelta(minutes=10)
    else:
        forecast_time = forecast_time.astimezone(timezone.utc)

    prediction = _predict_power(
        request.latest_power_w,
        request.previous_power_w,
        request.third_previous_power_w,
        forecast_time,
    )

    return PowerPredictionResponse(
        predicted_power_w=round(prediction, 2),
        forecast_timestamp=forecast_time,
    )


@router.get("/power/latest", response_model=PowerPredictionResponse)
def predict_latest_power(db: Session = Depends(get_db)):
    """Forecast the next 10-minute power value from the public dataset."""

    _require_model()

    statement = (
        select(SensorReading)
        .where(
            SensorReading.dataset_id == DATASET_ID,
            SensorReading.data_source == "public",
            SensorReading.power_w.is_not(None),
        )
        .order_by(SensorReading.recorded_at.desc())
        .limit(3)
    )

    readings = list(db.scalars(statement).all())

    if len(readings) < 3:
        raise HTTPException(
            status_code=404,
            detail="At least three valid public power readings are required.",
        )

    latest, previous, third_previous = readings

    timestamps = []
    for reading in readings:
        recorded_at = reading.recorded_at
        if recorded_at.tzinfo is None:
            recorded_at = recorded_at.replace(tzinfo=timezone.utc)
        else:
            recorded_at = recorded_at.astimezone(timezone.utc)
        timestamps.append(recorded_at)

    # The training series has a 10-minute cadence. Avoid forecasting from
    # gaps or mixed-time histories that don't match that assumption.
    if (
        timestamps[0] - timestamps[1] != timedelta(minutes=10)
        or timestamps[1] - timestamps[2] != timedelta(minutes=10)
    ):
        raise HTTPException(
            status_code=409,
            detail=(
                "The latest public readings are not consecutive "
                "10-minute observations."
            ),
        )

    forecast_time = timestamps[0] + timedelta(minutes=10)

    prediction = _predict_power(
        float(latest.power_w),
        float(previous.power_w),
        float(third_previous.power_w),
        forecast_time,
    )

    record = Prediction(
        model_run_id=MODEL_RUN_ID,
        reading_id=latest.reading_id,
        experiment_id=latest.experiment_id,
        predicted_at=datetime.now(timezone.utc),
        target_variable="power_w",
        predicted_value=prediction,
    )

    try:
        db.add(record)
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to save prediction to the database.",
        ) from exc

    return PowerPredictionResponse(
        predicted_power_w=round(prediction, 2),
        forecast_timestamp=forecast_time,
    )
