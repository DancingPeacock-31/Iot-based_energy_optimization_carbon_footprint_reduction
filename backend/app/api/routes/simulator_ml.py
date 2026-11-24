"""FastAPI routes for simulator-specific multi-output appliance inference."""

from datetime import timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import SensorReading
from app.services.simulator_ml_service import (
    EXPECTED_DATASET_ID,
    EXPECTED_DEVICE_ID,
    get_model_info,
    predict_appliance_power,
)


router = APIRouter(
    prefix="/ml/simulator-appliances",
    tags=["Simulator ML"],
)


class SimulatorPredictionRequest(BaseModel):
    """Validated input for one simulator appliance prediction."""

    model_config = ConfigDict(extra="forbid")

    temperature_c: float = Field(allow_inf_nan=False)
    humidity_pct: float = Field(ge=0, le=100, allow_inf_nan=False)
    pressure_hpa: float = Field(gt=0, allow_inf_nan=False)
    light_lux: float = Field(ge=0, allow_inf_nan=False)

    occupancy: bool
    voltage_v: float = Field(gt=0, allow_inf_nan=False)
    current_a: float = Field(ge=0, allow_inf_nan=False)

    hour: int = Field(ge=0, le=23)
    day_of_week: int = Field(ge=0, le=6)
    month: int = Field(ge=1, le=12)
    is_weekend: bool

    fan_pwm_pct: float = Field(ge=0, le=100, allow_inf_nan=False)
    led_level_pct: float = Field(ge=0, le=100, allow_inf_nan=False)
    motor_state: bool
    heater_power_pct: float = Field(ge=0, le=100, allow_inf_nan=False)


@router.post("/predict")
def predict_from_input(request: SimulatorPredictionRequest):
    """Predict four appliance power values from supplied simulator inputs."""

    try:
        return predict_appliance_power(request.model_dump())
    except (ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc


@router.get("/model-info")
def simulator_model_info():
    """Return metadata for the active simulator deployment model."""

    return get_model_info()


@router.get("/latest")
def predict_latest_simulator_reading(
    db: Session = Depends(get_db),
):
    """Predict appliance power using the latest stored simulator reading."""

    statement = (
        select(SensorReading)
        .where(
            SensorReading.device_id == EXPECTED_DEVICE_ID,
            SensorReading.dataset_id == EXPECTED_DATASET_ID,
            SensorReading.data_source == "synthetic",
        )
        .order_by(
            SensorReading.recorded_at.desc(),
            SensorReading.reading_id.desc(),
        )
        .limit(1)
    )

    reading = db.scalars(statement).first()

    if reading is None:
        raise HTTPException(
            status_code=404,
            detail="No simulator reading was found for the deployment device and dataset.",
        )

    original_record = reading.original_record

    if not isinstance(original_record, dict):
        raise HTTPException(
            status_code=409,
            detail="Latest simulator reading has no valid original_record object.",
        )

    actuators = original_record.get("actuators")

    if not isinstance(actuators, dict):
        raise HTTPException(
            status_code=409,
            detail="Latest simulator reading has no valid actuator information.",
        )

    heater_power_pct = actuators.get("heater_power_pct")

    if heater_power_pct is None:
        raise HTTPException(
            status_code=409,
            detail="Latest simulator reading is missing heater_power_pct.",
        )

    recorded_at = reading.recorded_at

    if recorded_at is None:
        raise HTTPException(
            status_code=409,
            detail="Latest simulator reading is missing recorded_at.",
        )

    if recorded_at.tzinfo is None:
        recorded_at = recorded_at.replace(tzinfo=timezone.utc)
    else:
        recorded_at = recorded_at.astimezone(timezone.utc)

    values = {
        "temperature_c": reading.temperature_c,
        "humidity_pct": reading.humidity_pct,
        "pressure_hpa": reading.pressure_hpa,
        "light_lux": reading.light_lux,
        "occupancy": reading.occupancy,
        "voltage_v": reading.voltage_v,
        "current_a": reading.current_a,
        "hour": recorded_at.hour,
        "day_of_week": recorded_at.weekday(),
        "month": recorded_at.month,
        "is_weekend": int(recorded_at.weekday() >= 5),
        "fan_pwm_pct": reading.fan_pwm_pct,
        "led_level_pct": reading.led_level_pct,
        "motor_state": reading.motor_state,
        "heater_power_pct": heater_power_pct,
    }

    missing_features = [
        key for key, value in values.items() if value is None
    ]

    if missing_features:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Latest simulator reading is incomplete.",
                "missing_features": missing_features,
            },
        )

    try:
        prediction = predict_appliance_power(values)
    except (ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=409,
            detail=f"Latest simulator reading failed model input validation: {exc}",
        ) from exc

    return {
        "reading": {
            "reading_id": reading.reading_id,
            "device_id": reading.device_id,
            "dataset_id": reading.dataset_id,
            "data_source": reading.data_source,
            "recorded_at": recorded_at.isoformat(),
            "scenario": original_record.get("scenario"),
        },
        "prediction": prediction,
    }
