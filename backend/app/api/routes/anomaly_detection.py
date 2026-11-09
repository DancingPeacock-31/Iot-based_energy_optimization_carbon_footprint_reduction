
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from joblib import load
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import AnomalyResult, ModelRun, SensorReading

router = APIRouter(prefix="/ml/anomaly", tags=["Anomaly Detection"])

ROOT = Path(__file__).resolve().parents[4]
MODEL_PATH = ROOT / "ml" / "models" / "appliance_power_anomaly_model.joblib"
MODEL_NAME = "Isolation Forest (power-only)"
MODEL_VERSION = "1.0.0"

_model_bundle = None


def get_model_bundle():
    """Load the trained model once and reuse it."""
    global _model_bundle

    if _model_bundle is None:
        if not MODEL_PATH.exists():
            raise HTTPException(
                status_code=503,
                detail="Trained anomaly model file was not found.",
            )
        try:
            _model_bundle = load(MODEL_PATH)
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail="Unable to load the trained anomaly model.",
            ) from exc

    return _model_bundle


def get_or_create_model_run(db: Session):
    """Find or register this specific anomaly model."""
    existing = db.scalars(
        select(ModelRun)
        .where(
            ModelRun.model_name == MODEL_NAME,
            ModelRun.model_version == MODEL_VERSION,
            ModelRun.model_file_path
            == "ml/models/appliance_power_anomaly_model.joblib",
        )
        .order_by(ModelRun.model_run_id.desc())
        .limit(1)
    ).first()

    if existing is not None:
        return existing

    bundle = get_model_bundle()
    model_run = ModelRun(
        model_name=MODEL_NAME,
        model_type="anomaly_detection",
        model_version=MODEL_VERSION,
        dataset_id=3,
        target_variable="power_w",
        feature_names=["Appliances"],
        parameters={
            "algorithm": "IsolationForest",
            "feature_mode": "power_only",
            "contamination": float(bundle["contamination"]),
        },
        metrics={
            "note": "Unsupervised anomaly detection; score is not a probability."
        },
        model_file_path="ml/models/appliance_power_anomaly_model.joblib",
    )
    db.add(model_run)
    db.flush()
    return model_run


class AnomalyRequest(BaseModel):
    power_w: float | None = Field(
        default=None,
        ge=0,
        le=100000,
        description="Power in watts",
    )
    reading_id: int | None = Field(
        default=None,
        gt=0,
        description="Existing sensor_readings ID",
    )

    @model_validator(mode="after")
    def require_power_or_reading(self):
        if self.power_w is None and self.reading_id is None:
            raise ValueError("Provide either power_w or reading_id.")
        return self


@router.post("/predict")
def predict_anomaly(
    request: AnomalyRequest,
    db: Session = Depends(get_db),
):
    reading = None
    power_w = request.power_w

    if request.reading_id is not None:
        reading = db.get(SensorReading, request.reading_id)

        if reading is None:
            raise HTTPException(
                status_code=404,
                detail="reading_id does not identify an existing sensor reading.",
            )

        if reading.power_w is None:
            raise HTTPException(
                status_code=422,
                detail="The referenced sensor reading has no power_w value.",
            )

        stored_power = float(reading.power_w)

        # Reject conflicting input instead of silently ignoring it.
        if (
            request.power_w is not None
            and abs(stored_power - request.power_w) > 1e-6
        ):
            raise HTTPException(
                status_code=422,
                detail="power_w must match the referenced sensor reading.",
            )

        # The stored reading is authoritative.
        power_w = stored_power

    if power_w is None:
        raise HTTPException(
            status_code=422,
            detail="No power value is available for prediction.",
        )

    bundle = get_model_bundle()
    pipeline = bundle["pipeline"]
    features = pd.DataFrame({"Appliances": [power_w]})

    try:
        prediction = int(pipeline.predict(features)[0])
        score = float(pipeline.decision_function(features)[0])
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Anomaly inference failed.",
        ) from exc

    is_anomaly = prediction == -1

    if is_anomaly:
        severity = "medium"
        explanation = (
            f"Power reading {power_w:.2f} W was flagged as unusual "
            f"by the power-only Isolation Forest (score {score:.6f}). "
            "This flag does not establish a fault or energy waste."
        )
    else:
        severity = "low"
        explanation = (
            f"Power reading {power_w:.2f} W was not flagged as unusual "
            "by the power-only Isolation Forest. This does not guarantee "
            "that the appliance is operating safely."
        )

    try:
        model_run = get_or_create_model_run(db)

        result = AnomalyResult(
            reading_id=request.reading_id,
            model_run_id=model_run.model_run_id,
            anomaly_score=score,
            is_anomaly=is_anomaly,
            severity=severity,
            explanation=explanation,
            detected_at=datetime.now(timezone.utc),
        )
        db.add(result)
        db.flush()

        anomaly_id = result.anomaly_id
        model_run_id = model_run.model_run_id
        db.commit()

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to save the anomaly result to PostgreSQL.",
        ) from exc

    return {
        "anomaly_id": anomaly_id,
        "model_run_id": model_run_id,
        "model": MODEL_NAME,
        "power_w": power_w,
        "is_anomaly": is_anomaly,
        "status": "Unusual pattern" if is_anomaly else "Normal pattern",
        "anomaly_score": round(score, 6),
        "score_note": (
            "Lower scores indicate more unusual observations. "
            "This score is not a probability."
        ),
        "severity": severity,
        "reading_id": request.reading_id,
        "data_source": reading.data_source if reading is not None else None,
        "saved_to_database": True,
        "contamination_setting": bundle["contamination"],
        "warning": (
            "An unusual pattern is not proof of an equipment fault. "
            "Interpret the result using device-specific operating limits."
        ),
    }
