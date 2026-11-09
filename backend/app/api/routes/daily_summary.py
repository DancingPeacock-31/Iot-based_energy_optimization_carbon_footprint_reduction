
from datetime import date, datetime, time, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import SensorReading, CarbonEmission

router = APIRouter(prefix="/carbon", tags=["Carbon Footprint"])


class DailySummaryItem(BaseModel):
    date: date
    reading_count: int
    readings_with_power: int
    average_power_w: float | None
    estimated_energy_kwh: float
    estimated_emissions_kg_co2e: float


class DailySummaryResponse(BaseModel):
    dataset_id: int
    note: str
    days: list[DailySummaryItem]


@router.get("/daily-summary", response_model=DailySummaryResponse)
def get_daily_summary(
    start_date: date = Query(..., description="First date, inclusive"),
    end_date: date = Query(..., description="Last date, inclusive"),
    dataset_id: int = Query(3, ge=1),
    db: Session = Depends(get_db),
):
    if end_date < start_date:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=400,
            detail="end_date must be on or after start_date.",
        )

    if (end_date - start_date).days > 366:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=400,
            detail="Date range cannot exceed 367 calendar days.",
        )

    start_dt = datetime.combine(start_date, time.min, tzinfo=timezone.utc)
    end_dt = datetime.combine(
        end_date + timedelta(days=1),
        time.min,
        tzinfo=timezone.utc,
    )

    reading_date = func.date(
        func.timezone("UTC", SensorReading.recorded_at)
    )

    readings_query = (
        select(
            reading_date.label("day"),
            func.count(SensorReading.reading_id).label("reading_count"),
            func.count(SensorReading.power_w).label("readings_with_power"),
            func.avg(SensorReading.power_w).label("average_power_w"),
            func.sum(
                SensorReading.power_w * (10.0 / 60.0 / 1000.0)
            ).label("estimated_energy_kwh"),
        )
        .where(
            SensorReading.dataset_id == dataset_id,
            SensorReading.recorded_at >= start_dt,
            SensorReading.recorded_at < end_dt,
        )
        .group_by(reading_date)
        .order_by(reading_date)
    )

    readings = db.execute(readings_query).all()

    emissions_query = (
        select(
            reading_date.label("day"),
            func.sum(CarbonEmission.emissions_kg_co2e).label(
                "emissions_kg_co2e"
            ),
        )
        .join(
            SensorReading,
            CarbonEmission.reading_id == SensorReading.reading_id,
        )
        .where(
            SensorReading.dataset_id == dataset_id,
            SensorReading.recorded_at >= start_dt,
            SensorReading.recorded_at < end_dt,
        )
        .group_by(reading_date)
    )

    emissions_by_day = {
        row.day: float(row.emissions_kg_co2e or 0.0)
        for row in db.execute(emissions_query).all()
    }

    days = []
    for row in readings:
        days.append(
            DailySummaryItem(
                date=row.day,
                reading_count=int(row.reading_count),
                readings_with_power=int(row.readings_with_power),
                average_power_w=(
                    round(float(row.average_power_w), 2)
                    if row.average_power_w is not None
                    else None
                ),
                estimated_energy_kwh=round(
                    float(row.estimated_energy_kwh or 0.0), 6
                ),
                estimated_emissions_kg_co2e=round(
                    emissions_by_day.get(row.day, 0.0), 8
                ),
            )
        )

    return DailySummaryResponse(
        dataset_id=dataset_id,
        note=(
            "Energy is estimated from each power sample assuming "
            "10 minutes at constant power. Emissions include only "
            "carbon calculations saved in carbon_emissions; days "
            "without saved calculations report zero emissions here, "
            "not proof of zero actual emissions. Dates use UTC."
        ),
        days=days,
    )

