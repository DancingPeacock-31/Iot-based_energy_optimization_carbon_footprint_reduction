from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import SensorReading, CarbonFactor, CarbonEmission

router = APIRouter(prefix="/carbon", tags=["Carbon Footprint"])


class CarbonCalculationResponse(BaseModel):
    reading_id: int
    carbon_factor_id: int
    power_w: float
    interval_minutes: int
    energy_kwh: float
    factor_kg_co2e_per_kwh: float
    emissions_kg_co2e: float
    calculation_method: str


@router.post("/calculate/latest", response_model=CarbonCalculationResponse)
def calculate_latest_emissions(db: Session = Depends(get_db)):
    """Estimate emissions for the latest public-dataset power reading."""

    reading = db.scalars(
        select(SensorReading)
        .where(
            SensorReading.dataset_id == 3,
            SensorReading.power_w.is_not(None),
        )
        .order_by(SensorReading.recorded_at.desc())
        .limit(1)
    ).first()

    if reading is None:
        raise HTTPException(
            status_code=404,
            detail="No valid public-dataset power reading was found.",
        )

    factor = db.scalars(
        select(CarbonFactor)
        .where(
            CarbonFactor.region == "India",
            CarbonFactor.reference_year == 2017,
        )
        .order_by(CarbonFactor.carbon_factor_id.desc())
        .limit(1)
    ).first()

    if factor is None:
        raise HTTPException(
            status_code=404,
            detail="No matching India carbon factor was found.",
        )

    interval_minutes = 10
    energy_kwh = float(reading.power_w) * interval_minutes / 60.0 / 1000.0
    emissions = energy_kwh * float(factor.factor_kg_co2e_per_kwh)

    method = (
        "Estimated from a single power sample assumed constant for "
        "10 minutes; not directly measured energy."
    )

    record = CarbonEmission(
        reading_id=reading.reading_id,
        carbon_factor_id=factor.carbon_factor_id,
        energy_kwh=energy_kwh,
        factor_kg_co2e_per_kwh=float(factor.factor_kg_co2e_per_kwh),
        emissions_kg_co2e=emissions,
        calculation_method=method,
        calculated_at=datetime.now(timezone.utc),
    )

    try:
        db.add(record)
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to save carbon calculation.",
        ) from exc

    return CarbonCalculationResponse(
        reading_id=reading.reading_id,
        carbon_factor_id=factor.carbon_factor_id,
        power_w=float(reading.power_w),
        interval_minutes=interval_minutes,
        energy_kwh=round(energy_kwh, 8),
        factor_kg_co2e_per_kwh=float(factor.factor_kg_co2e_per_kwh),
        emissions_kg_co2e=round(emissions, 10),
        calculation_method=method,
    )
