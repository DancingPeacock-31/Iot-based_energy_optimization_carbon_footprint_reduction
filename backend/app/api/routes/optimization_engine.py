
from pathlib import Path

import pandas as pd
from joblib import load
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import (
    OptimizationRecommendation,
    CarbonFactor,
    Device,
    Experiment,
    SensorReading,
)

router = APIRouter(
    prefix="/optimization",
    tags=["Energy Optimization"],
)

ROOT = Path(__file__).resolve().parents[4]
MODEL_PATH = ROOT / "ml/models/appliance_power_anomaly_model.joblib"
_anomaly_bundle = None


def get_anomaly_bundle():
    global _anomaly_bundle
    if _anomaly_bundle is None:
        if not MODEL_PATH.exists():
            raise HTTPException(
                status_code=503,
                detail="Trained anomaly model file was not found.",
            )
        _anomaly_bundle = load(MODEL_PATH)
    return _anomaly_bundle


class OptimizationRequest(BaseModel):
    power_w: float = Field(ge=0, le=100000)
    device_id: int | None = Field(default=None, gt=0)
    reading_id: int | None = Field(default=None, gt=0)
    experiment_id: int | None = Field(default=None, gt=0)

    # Assumptions for a transparent savings estimate
    duration_minutes: float = Field(default=10, gt=0, le=1440)
    assumed_reduction_pct: float = Field(default=10, gt=0, le=100)
    energy_price_per_kwh: float | None = Field(
        default=None, ge=0, le=100000
    )

    # Configurable rule, not a universal safety limit
    high_power_threshold_w: float = Field(default=200, gt=0)


@router.post("/generate", status_code=201)
def generate_recommendation(
    payload: OptimizationRequest,
    db: Session = Depends(get_db),
):
    # Validate optional references against the existing database.
    references = (
        (payload.device_id, Device, "device_id"),
        (payload.reading_id, SensorReading, "reading_id"),
        (payload.experiment_id, Experiment, "experiment_id"),
    )

    for value, model, primary_key in references:
        if value is not None:
            table = model.__table__
            found = db.execute(
                select(table.c[primary_key]).where(
                    table.c[primary_key] == value
                )
            ).first()
            if found is None:
                raise HTTPException(
                    status_code=422,
                    detail=f"Invalid {primary_key}",
                )

    bundle = get_anomaly_bundle()
    features = pd.DataFrame({"Appliances": [payload.power_w]})
    pipeline = bundle["pipeline"]

    prediction = int(pipeline.predict(features)[0])
    anomaly_score = float(pipeline.decision_function(features)[0])
    is_anomaly = prediction == -1
    is_high_power = (
        payload.power_w >= payload.high_power_threshold_w
    )

    if is_anomaly:
        recommendation_type = "anomaly_review"
        title = "Review unusual power consumption"
        description = (
            f"The input power was {payload.power_w:.2f} W and the "
            f"power-only anomaly model flagged it as unusual "
            f"(score {anomaly_score:.6f}). Check the appliance, "
            "operating schedule, and measurement before taking action. "
            "An anomaly flag is not proof of a fault."
        )
    elif is_high_power:
        recommendation_type = "high_power_review"
        title = "Review high power consumption"
        description = (
            f"The input power was {payload.power_w:.2f} W, at or above "
            f"the configured review threshold of "
            f"{payload.high_power_threshold_w:.2f} W. Consider whether "
            "the appliance needs to run now and whether its schedule "
            "can be optimized. This threshold is configurable and is "
            "not a device safety limit."
        )
    else:
        recommendation_type = "efficiency_review"
        title = "Review appliance operating schedule"
        description = (
            f"The input power was {payload.power_w:.2f} W and was not "
            "flagged as unusual by the power-only model or the "
            "configured high-power rule. Consider reviewing schedules "
            "and switching off loads that are not needed. No fault "
            "or actual energy waste has been established."
        )

    # Scenario estimate, not a measurement of actual savings.
    estimated_energy_kwh = (
        payload.power_w
        / 1000
        * payload.duration_minutes
        / 60
        * payload.assumed_reduction_pct
        / 100
    )

    factor_row = db.execute(
        select(CarbonFactor.__table__)
        .where(CarbonFactor.__table__.c.region == "India")
        .order_by(
            CarbonFactor.__table__.c.reference_year.desc(),
            CarbonFactor.__table__.c.carbon_factor_id.desc(),
        )
        .limit(1)
    ).mappings().first()

    emissions_reduction = None
    factor_details = None
    if factor_row is not None:
        factor = float(factor_row["factor_kg_co2e_per_kwh"])
        emissions_reduction = estimated_energy_kwh * factor
        factor_details = {
            "region": factor_row["region"],
            "factor_kg_co2e_per_kwh": factor,
            "reference_year": factor_row["reference_year"],
            "source_name": factor_row["source_name"],
            "source_url": factor_row["source_url"],
            "note": "Configured historical factor; not a current-grid claim.",
        }

    estimated_cost = None
    if payload.energy_price_per_kwh is not None:
        estimated_cost = (
            estimated_energy_kwh * payload.energy_price_per_kwh
        )

    table = OptimizationRecommendation.__table__
    values = {
        "experiment_id": payload.experiment_id,
        "device_id": payload.device_id,
        "reading_id": payload.reading_id,
        "recommendation_type": recommendation_type,
        "title": title,
        "description": description,
        "estimated_energy_saving_kwh": estimated_energy_kwh,
        "estimated_cost_saving": estimated_cost,
        "estimated_emissions_reduction_kg": emissions_reduction,
        "status": "proposed",
    }

    try:
        result = db.execute(
            table.insert().values(**values).returning(table)
        )
        created = dict(result.mappings().one())
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to save the optimization recommendation.",
        )

    return {
        "recommendation": created,
        "analysis": {
            "power_w": payload.power_w,
            "is_anomaly": is_anomaly,
            "anomaly_score": round(anomaly_score, 6),
            "is_high_power": is_high_power,
            "high_power_threshold_w": payload.high_power_threshold_w,
        },
        "savings_scenario": {
            "assumed_reduction_pct": payload.assumed_reduction_pct,
            "assumed_duration_minutes": payload.duration_minutes,
            "estimated_energy_saving_kwh": round(
                estimated_energy_kwh, 8
            ),
            "estimated_cost_saving": (
                round(estimated_cost, 6)
                if estimated_cost is not None else None
            ),
            "estimated_emissions_reduction_kg": (
                round(emissions_reduction, 8)
                if emissions_reduction is not None else None
            ),
            "carbon_factor": factor_details,
            "warning": (
                "Scenario estimates only. They assume the specified "
                "power reduction persists for the specified duration; "
                "actual savings must be measured after implementation."
            ),
        },
    }


