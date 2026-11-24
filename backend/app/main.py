from contextlib import asynccontextmanager
import os
from fastapi import FastAPI, Depends, HTTPException, Query
from app.api.routes.optimization_engine import router as optimization_engine_router
from app.api.routes.usage_clustering import router as usage_clustering_router
from app.api.routes.anomaly_detection import router as anomaly_detection_router
from app.api.routes.daily_summary import router as daily_summary_router
from app.api.routes.carbon_emissions import router as carbon_router
from app.api.routes.power_prediction import router as power_prediction_router
from app.api.routes.simulator_ml import router as simulator_ml_router
from sqlalchemy import select, func, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import engine, get_db
from app.core.config import settings
from app.services.mqtt_subscriber import (
    start_mqtt_subscriber,
    stop_mqtt_subscriber,
)
from app.models import Dataset, Device, Experiment, SensorReading, CarbonFactor, ModelRun, Prediction, CarbonEmission, AnomalyResult, OptimizationRecommendation
from app.schemas import (
    DatasetCreate, DatasetUpdate, DatasetRead,
    DeviceCreate, DeviceUpdate, DeviceRead,
    ExperimentCreate, ExperimentUpdate, ExperimentRead,
    SensorReadingCreate, SensorReadingRead,
    SensorReadingUpdate,
    CarbonFactorCreate, CarbonFactorUpdate, CarbonFactorRead,
    ModelRunCreate, ModelRunUpdate, ModelRunRead,
    PredictionCreate, PredictionUpdate, PredictionRead,
    CarbonEmissionCreate, CarbonEmissionRead,
    AnomalyResultCreate, AnomalyResultRead,
    OptimizationRecommendationCreate,
    OptimizationRecommendationUpdate,
    OptimizationRecommendationRead,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage optional MQTT subscriber startup and shutdown."""

    mqtt_started = False

    try:
        if settings.MQTT_ENABLED:
            start_mqtt_subscriber()
            mqtt_started = True

        yield

    finally:
        if mqtt_started:
            stop_mqtt_subscriber()


app = FastAPI(
    title="IoT Energy Optimization & Carbon Footprint Reduction API",
    version="1.0.0",
    description=(
        "Backend API for energy usage, ML predictions, "
        "and carbon emissions tracking."
    ),
    lifespan=lifespan,
)

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:5175",
        "http://127.0.0.1:5175",
        *[
            origin.strip().rstrip("/")
            for origin in os.getenv("CORS_ORIGINS", "").split(",")
            if origin.strip()
        ],
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(carbon_router)
app.include_router(optimization_engine_router)
app.include_router(anomaly_detection_router)
app.include_router(usage_clustering_router)
app.include_router(daily_summary_router)
app.include_router(power_prediction_router)
app.include_router(simulator_ml_router)


@app.get("/")
def read_root():
    return {
        "message": "IoT Energy Optimization Backend API",
        "status": "active",
    }


@app.get("/health")
def health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected",
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed",
        )


def paginate_table(
    db: Session,
    table,
    limit: int,
    offset: int,
):
    total = db.execute(
        select(func.count()).select_from(table)
    ).scalar_one()

    result = db.execute(
        select(table)
        .order_by(table.primary_key.columns.values()[0])
        .offset(offset)
        .limit(limit)
    )

    items = [dict(row) for row in result.mappings().all()]

    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
    }




@app.post(
    "/datasets",
    response_model=DatasetRead,
    status_code=201,
    tags=["Datasets"],
)
def create_dataset(
    payload: DatasetCreate,
    db: Session = Depends(get_db),
):
    try:
        result = db.execute(
            Dataset.__table__
            .insert()
            .values(**payload.model_dump())
            .returning(Dataset.__table__)
        )
        created = dict(result.mappings().one())
        db.commit()
        return created

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to create dataset",
        )




@app.patch(
    "/datasets/{dataset_id}",
    response_model=DatasetRead,
    tags=["Datasets"],
)
def update_dataset(
    dataset_id: int,
    payload: DatasetUpdate,
    db: Session = Depends(get_db),
):
    updates = payload.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=400,
            detail="Provide at least one field to update",
        )

    try:
        table = Dataset.__table__

        result = db.execute(
            table.update()
            .where(table.c.dataset_id == dataset_id)
            .values(**updates)
            .returning(table)
        )

        updated = result.mappings().first()

        if updated is None:
            db.rollback()
            raise HTTPException(
                status_code=404,
                detail="Dataset not found",
            )

        db.commit()
        return dict(updated)

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to update dataset",
        )

@app.get("/datasets", tags=["Datasets"])
def list_datasets(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    try:
        return paginate_table(
            db=db,
            table=Dataset.__table__,
            limit=limit,
            offset=offset,
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve datasets",
        )




@app.post(
    "/devices",
    response_model=DeviceRead,
    status_code=201,
    tags=["Devices"],
)
def create_device(
    payload: DeviceCreate,
    db: Session = Depends(get_db),
):
    try:
        result = db.execute(
            Device.__table__
            .insert()
            .values(**payload.model_dump())
            .returning(Device.__table__)
        )
        created = dict(result.mappings().one())
        db.commit()
        return created

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to create device",
        )


@app.get("/devices", tags=["Devices"])
def list_devices(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    try:
        return paginate_table(
            db=db,
            table=Device.__table__,
            limit=limit,
            offset=offset,
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve devices",
        )


# ------------------------------------------------------------------
# Experiments API
# ------------------------------------------------------------------

@app.post(
    "/experiments",
    response_model=ExperimentRead,
    status_code=201,
    tags=["Experiments"],
)
def create_experiment(
    payload: ExperimentCreate,
    db: Session = Depends(get_db),
):
    table = Experiment.__table__

    try:
        result = db.execute(
            table.insert()
            .values(**payload.model_dump())
            .returning(table)
        )
        created = dict(result.mappings().one())
        db.commit()
        return created
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to create experiment",
        )


@app.get("/experiments", tags=["Experiments"])
def list_experiments(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    try:
        return paginate_table(
            db=db,
            table=Experiment.__table__,
            limit=limit,
            offset=offset,
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve experiments",
        )


# ------------------------------------------------------------------
# Sensor Readings API
# ------------------------------------------------------------------

@app.post(
    "/sensor-readings",
    response_model=SensorReadingRead,
    status_code=201,
    tags=["Sensor Readings"],
)
def create_sensor_reading(
    payload: SensorReadingCreate,
    db: Session = Depends(get_db),
):
    foreign_keys = (
        ("dataset_id", Dataset, "dataset_id"),
        ("device_id", Device, "device_id"),
        ("experiment_id", Experiment, "experiment_id"),
    )

    try:
        # Check referenced records before attempting the insert.
        for field_name, model, primary_key in foreign_keys:
            referenced_id = getattr(payload, field_name)

            if referenced_id is None:
                continue

            reference_table = model.__table__
            exists = db.execute(
                select(reference_table.c[primary_key]).where(
                    reference_table.c[primary_key] == referenced_id
                )
            ).first()

            if exists is None:
                raise HTTPException(
                    status_code=404,
                    detail=f"{field_name} {referenced_id} not found",
                )

        table = SensorReading.__table__
        result = db.execute(
            table.insert()
            .values(**payload.model_dump())
            .returning(table)
        )
        created = dict(result.mappings().one())
        db.commit()
        return created

    except HTTPException:
        db.rollback()
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to create sensor reading",
        )


@app.get("/sensor-readings", tags=["Sensor Readings"])
def list_sensor_readings(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    dataset_id: int | None = Query(default=None, gt=0),
    device_id: int | None = Query(default=None, gt=0),
    experiment_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
):
    table = SensorReading.__table__

    try:
        query = select(table)
        count_query = select(func.count()).select_from(table)

        for column_name, value in (
            ("dataset_id", dataset_id),
            ("device_id", device_id),
            ("experiment_id", experiment_id),
        ):
            if value is not None:
                condition = table.c[column_name] == value
                query = query.where(condition)
                count_query = count_query.where(condition)

        total = db.execute(count_query).scalar_one()

        result = db.execute(
            query.order_by(table.c.reading_id)
            .offset(offset)
            .limit(limit)
        )

        items = [dict(row) for row in result.mappings().all()]

        return {
            "items": items,
            "total": total,
            "limit": limit,
            "offset": offset,
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve sensor readings",
        )


# Carbon-factor endpoints

@app.post(
    "/carbon-factors",
    response_model=CarbonFactorRead,
    status_code=201,
    tags=["Carbon Factors"],
)
def create_carbon_factor(
    payload: CarbonFactorCreate,
    db: Session = Depends(get_db),
):
    table = CarbonFactor.__table__

    try:
        result = db.execute(
            table.insert()
            .values(**payload.model_dump())
            .returning(table)
        )
        created = dict(result.mappings().one())
        db.commit()
        return created

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to create carbon factor",
        )


@app.get("/carbon-factors", tags=["Carbon Factors"])
def list_carbon_factors(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    region: str | None = Query(default=None, min_length=1),
    reference_year: int | None = Query(
        default=None, ge=1900, le=2200
    ),
    db: Session = Depends(get_db),
):
    table = CarbonFactor.__table__

    try:
        query = select(table)
        count_query = select(func.count()).select_from(table)

        if region is not None:
            condition = table.c.region == region
            query = query.where(condition)
            count_query = count_query.where(condition)

        if reference_year is not None:
            condition = table.c.reference_year == reference_year
            query = query.where(condition)
            count_query = count_query.where(condition)

        total = db.execute(count_query).scalar_one()
        result = db.execute(
            query.order_by(table.c.carbon_factor_id)
            .offset(offset)
            .limit(limit)
        )

        return {
            "items": [dict(row) for row in result.mappings().all()],
            "total": total,
            "limit": limit,
            "offset": offset,
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve carbon factors",
        )


@app.get(
    "/carbon-factors/{carbon_factor_id}",
    response_model=CarbonFactorRead,
    tags=["Carbon Factors"],
)
def get_carbon_factor(
    carbon_factor_id: int,
    db: Session = Depends(get_db),
):
    table = CarbonFactor.__table__

    try:
        result = db.execute(
            select(table).where(
                table.c.carbon_factor_id == carbon_factor_id
            )
        ).mappings().first()

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Carbon factor not found",
            )

        return dict(result)

    except HTTPException:
        raise
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve carbon factor",
        )


@app.patch(
    "/carbon-factors/{carbon_factor_id}",
    response_model=CarbonFactorRead,
    tags=["Carbon Factors"],
)
def update_carbon_factor(
    carbon_factor_id: int,
    payload: CarbonFactorUpdate,
    db: Session = Depends(get_db),
):
    table = CarbonFactor.__table__
    changes = payload.model_dump(exclude_unset=True)

    if not changes:
        raise HTTPException(
            status_code=422,
            detail="Provide at least one field to update",
        )

    try:
        existing = db.execute(
            select(table).where(
                table.c.carbon_factor_id == carbon_factor_id
            )
        ).mappings().first()

        if existing is None:
            raise HTTPException(
                status_code=404,
                detail="Carbon factor not found",
            )

        merged = dict(existing)
        merged.update(changes)

        valid_from = merged.get("valid_from")
        valid_to = merged.get("valid_to")

        if (
            valid_from is not None
            and valid_to is not None
            and valid_to < valid_from
        ):
            raise HTTPException(
                status_code=422,
                detail="valid_to must be on or after valid_from",
            )

        result = db.execute(
            table.update()
            .where(table.c.carbon_factor_id == carbon_factor_id)
            .values(**changes)
            .returning(table)
        )
        updated = dict(result.mappings().one())
        db.commit()
        return updated

    except HTTPException:
        db.rollback()
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to update carbon factor",
        )


# Core detail and update endpoints

@app.get(
    "/datasets/{dataset_id}",
    response_model=DatasetRead,
    tags=["Datasets"],
)
def get_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
):
    table = Dataset.__table__

    try:
        result = db.execute(
            select(table).where(table.c.dataset_id == dataset_id)
        ).mappings().first()

        if result is None:
            raise HTTPException(status_code=404, detail="Dataset not found")

        return dict(result)

    except HTTPException:
        raise
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve dataset",
        )


@app.get(
    "/devices/{device_id}",
    response_model=DeviceRead,
    tags=["Devices"],
)
def get_device(
    device_id: int,
    db: Session = Depends(get_db),
):
    table = Device.__table__

    try:
        result = db.execute(
            select(table).where(table.c.device_id == device_id)
        ).mappings().first()

        if result is None:
            raise HTTPException(status_code=404, detail="Device not found")

        return dict(result)

    except HTTPException:
        raise
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve device",
        )


@app.patch(
    "/devices/{device_id}",
    response_model=DeviceRead,
    tags=["Devices"],
)
def update_device(
    device_id: int,
    payload: DeviceUpdate,
    db: Session = Depends(get_db),
):
    updates = payload.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=400,
            detail="Provide at least one field to update",
        )

    table = Device.__table__

    try:
        result = db.execute(
            table.update()
            .where(table.c.device_id == device_id)
            .values(**updates)
            .returning(table)
        ).mappings().first()

        if result is None:
            db.rollback()
            raise HTTPException(status_code=404, detail="Device not found")

        db.commit()
        return dict(result)

    except HTTPException:
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to update device",
        )


@app.get(
    "/experiments/{experiment_id}",
    response_model=ExperimentRead,
    tags=["Experiments"],
)
def get_experiment(
    experiment_id: int,
    db: Session = Depends(get_db),
):
    table = Experiment.__table__

    try:
        result = db.execute(
            select(table).where(
                table.c.experiment_id == experiment_id
            )
        ).mappings().first()

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Experiment not found",
            )

        return dict(result)

    except HTTPException:
        raise
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve experiment",
        )


@app.patch(
    "/experiments/{experiment_id}",
    response_model=ExperimentRead,
    tags=["Experiments"],
)
def update_experiment(
    experiment_id: int,
    payload: ExperimentUpdate,
    db: Session = Depends(get_db),
):
    updates = payload.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=400,
            detail="Provide at least one field to update",
        )

    table = Experiment.__table__

    try:
        existing = db.execute(
            select(table).where(
                table.c.experiment_id == experiment_id
            )
        ).mappings().first()

        if existing is None:
            raise HTTPException(
                status_code=404,
                detail="Experiment not found",
            )

        merged = dict(existing)
        merged.update(updates)
        started_at = merged.get("started_at")
        ended_at = merged.get("ended_at")

        # PostgreSQL columns are TIMESTAMP WITHOUT TIME ZONE.
        # Normalize aware datetimes to UTC-naive before comparison
        # when an update mixes timezone-aware and naive values.
        from datetime import timezone

        def comparable(value):
            if value is not None and value.tzinfo is not None:
                return value.astimezone(timezone.utc).replace(tzinfo=None)
            return value

        if (
            started_at is not None
            and ended_at is not None
            and comparable(ended_at) < comparable(started_at)
        ):
            raise HTTPException(
                status_code=422,
                detail="ended_at must be >= started_at",
            )

        result = db.execute(
            table.update()
            .where(table.c.experiment_id == experiment_id)
            .values(**updates)
            .returning(table)
        ).mappings().one()

        db.commit()
        return dict(result)

    except HTTPException:
        db.rollback()
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to update experiment",
        )

@app.get("/sensor-readings/{reading_id}", response_model=SensorReadingRead)
def get_sensor_reading(
    reading_id: int,
    db: Session = Depends(get_db),
):
    table = SensorReading.__table__

    try:
        result = db.execute(
            select(table).where(table.c.reading_id == reading_id)
        ).mappings().first()

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Sensor reading not found",
            )

        return dict(result)

    except HTTPException:
        raise
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve sensor reading",
        )


@app.patch("/sensor-readings/{reading_id}", response_model=SensorReadingRead)
def update_sensor_reading(
    reading_id: int,
    payload: SensorReadingUpdate,
    db: Session = Depends(get_db),
):
    updates = payload.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=400,
            detail="Provide at least one field to update",
        )

    table = SensorReading.__table__

    try:
        existing = db.execute(
            select(table).where(table.c.reading_id == reading_id)
        ).mappings().first()

        if existing is None:
            raise HTTPException(
                status_code=404,
                detail="Sensor reading not found",
            )

        references = {
            "dataset_id": Dataset,
            "device_id": Device,
            "experiment_id": Experiment,
        }

        for field, model in references.items():
            value = updates.get(field)
            if field in updates and value is not None:
                ref_table = model.__table__
                pk = field
                found = db.execute(
                    select(ref_table.c[pk]).where(
                        ref_table.c[pk] == value
                    )
                ).first()

                if found is None:
                    raise HTTPException(
                        status_code=404,
                        detail=f"Referenced {field} {value} not found",
                    )

        result = db.execute(
            table.update()
            .where(table.c.reading_id == reading_id)
            .values(**updates)
            .returning(table)
        ).mappings().one()

        db.commit()
        return dict(result)

    except HTTPException:
        db.rollback()
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to update sensor reading",
)

# Model Run API

@app.post("/model-runs", response_model=ModelRunRead, status_code=201)
def create_model_run(
    payload: ModelRunCreate,
    db: Session = Depends(get_db),
):
    table = ModelRun.__table__
    values = payload.model_dump(exclude_unset=True)

    try:
        dataset_id = values.get("dataset_id")
        if dataset_id is not None:
            found = db.execute(
                select(Dataset.__table__.c.dataset_id).where(
                    Dataset.__table__.c.dataset_id == dataset_id
                )
            ).first()
            if found is None:
                raise HTTPException(
                    status_code=404,
                    detail=f"Dataset {dataset_id} not found",
                )

        result = db.execute(
            table.insert().values(**values).returning(table)
        ).mappings().one()

        db.commit()
        return dict(result)

    except HTTPException:
        db.rollback()
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to create model run",
        )


@app.get("/model-runs")
def list_model_runs(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    dataset_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
):
    table = ModelRun.__table__

    try:
        query = select(table)
        count_query = select(func.count()).select_from(table)

        if dataset_id is not None:
            condition = table.c.dataset_id == dataset_id
            query = query.where(condition)
            count_query = count_query.where(condition)

        total = db.execute(count_query).scalar_one()
        rows = db.execute(
            query.order_by(table.c.model_run_id)
            .offset(offset)
            .limit(limit)
        ).mappings().all()

        return {
            "items": [dict(row) for row in rows],
            "total": total,
            "limit": limit,
            "offset": offset,
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Unable to list model runs",
        )


@app.get("/model-runs/{model_run_id}", response_model=ModelRunRead)
def get_model_run(
    model_run_id: int,
    db: Session = Depends(get_db),
):
    table = ModelRun.__table__

    try:
        row = db.execute(
            select(table).where(
                table.c.model_run_id == model_run_id
            )
        ).mappings().first()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="Model run not found",
            )

        return dict(row)

    except HTTPException:
        raise
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve model run",
        )


@app.patch("/model-runs/{model_run_id}", response_model=ModelRunRead)
def update_model_run(
    model_run_id: int,
    payload: ModelRunUpdate,
    db: Session = Depends(get_db),
):
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=400,
            detail="Provide at least one field to update",
        )

    table = ModelRun.__table__

    try:
        existing = db.execute(
            select(table).where(
                table.c.model_run_id == model_run_id
            )
        ).mappings().first()

        if existing is None:
            raise HTTPException(
                status_code=404,
                detail="Model run not found",
            )

        merged = dict(existing)
        merged.update(updates)

        start = merged.get("training_started_at")
        end = merged.get("training_completed_at")
        if start is not None and end is not None:
            if start.tzinfo != end.tzinfo:
                raise HTTPException(
                    status_code=422,
                    detail="Training timestamps must use compatible timezones",
                )
            if end < start:
                raise HTTPException(
                    status_code=422,
                    detail="training_completed_at must be >= training_started_at",
                )

        dataset_id = updates.get("dataset_id")
        if dataset_id is not None:
            dataset_table = Dataset.__table__
            found = db.execute(
                select(dataset_table.c.dataset_id).where(
                    dataset_table.c.dataset_id == dataset_id
                )
            ).first()
            if found is None:
                raise HTTPException(
                    status_code=404,
                    detail=f"Dataset {dataset_id} not found",
                )

        result = db.execute(
            table.update()
            .where(table.c.model_run_id == model_run_id)
            .values(**updates)
            .returning(table)
        ).mappings().one()

        db.commit()
        return dict(result)

    except HTTPException:
        db.rollback()
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to update model run",
        )
# Prediction API

def validate_prediction_references(db: Session, values: dict):
    """Validate foreign-key references without changing database records."""
    checks = (
        ("model_run_id", ModelRun, "model_run_id"),
        ("reading_id", SensorReading, "reading_id"),
        ("experiment_id", Experiment, "experiment_id"),
    )

    for field, model, primary_key in checks:
        value = values.get(field)
        if value is None:
            continue

        table = model.__table__
        found = db.execute(
            select(table.c[primary_key]).where(
                table.c[primary_key] == value
            )
        ).first()

        if found is None:
            raise HTTPException(
                status_code=422,
                detail=f"{field} references a record that does not exist",
            )


@app.post(
    "/predictions",
    response_model=PredictionRead,
    status_code=201,
)
def create_prediction(
    payload: PredictionCreate,
    db: Session = Depends(get_db),
):
    table = Prediction.__table__
    values = payload.model_dump(exclude_unset=True)

    # The database supplies its default timestamp when no timestamp is given.
    if values.get("predicted_at") is None:
        values.pop("predicted_at", None)

    try:
        validate_prediction_references(db, values)

        result = db.execute(
            table.insert().values(**values).returning(table)
        ).mappings().one()

        db.commit()
        return dict(result)

    except HTTPException:
        db.rollback()
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to create prediction",
        )


@app.get("/predictions")
def list_predictions(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    model_run_id: int | None = Query(default=None, gt=0),
    reading_id: int | None = Query(default=None, gt=0),
    experiment_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
):
    table = Prediction.__table__
    query = select(table)
    count_query = select(func.count()).select_from(table)

    filters = []
    if model_run_id is not None:
        filters.append(table.c.model_run_id == model_run_id)
    if reading_id is not None:
        filters.append(table.c.reading_id == reading_id)
    if experiment_id is not None:
        filters.append(table.c.experiment_id == experiment_id)

    if filters:
        from sqlalchemy import and_
        condition = and_(*filters)
        query = query.where(condition)
        count_query = count_query.where(condition)

    try:
        total = db.execute(count_query).scalar_one()
        rows = db.execute(
            query.order_by(table.c.prediction_id)
            .offset(offset)
            .limit(limit)
        ).mappings().all()

        return {
            "items": [dict(row) for row in rows],
            "total": total,
            "limit": limit,
            "offset": offset,
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Unable to list predictions",
        )


@app.get(
    "/predictions/{prediction_id}",
    response_model=PredictionRead,
)
def get_prediction(
    prediction_id: int,
    db: Session = Depends(get_db),
):
    table = Prediction.__table__

    try:
        row = db.execute(
            select(table).where(
                table.c.prediction_id == prediction_id
            )
        ).mappings().first()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="Prediction not found",
            )

        return dict(row)

    except HTTPException:
        raise
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve prediction",
        )


@app.patch(
    "/predictions/{prediction_id}",
    response_model=PredictionRead,
)
def update_prediction(
    prediction_id: int,
    payload: PredictionUpdate,
    db: Session = Depends(get_db),
):
    table = Prediction.__table__
    updates = payload.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=400,
            detail="No fields supplied for update",
        )

    # These columns are required by the existing database schema.
    for field in ("model_run_id", "target_variable", "predicted_at"):
        if field in updates and updates[field] is None:
            raise HTTPException(
                status_code=422,
                detail=f"{field} cannot be null",
            )

    try:
        existing = db.execute(
            select(table).where(
                table.c.prediction_id == prediction_id
            )
        ).mappings().first()

        if existing is None:
            raise HTTPException(
                status_code=404,
                detail="Prediction not found",
            )

        validate_prediction_references(db, updates)

        result = db.execute(
            table.update()
            .where(table.c.prediction_id == prediction_id)
            .values(**updates)
            .returning(table)
        ).mappings().one()

        db.commit()
        return dict(result)

    except HTTPException:
        db.rollback()
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to update prediction",
        )


# ------------------------------------------------------------------
# Carbon Emissions API
# ------------------------------------------------------------------

def validate_carbon_emission_references(db: Session, values: dict):
    """Validate optional foreign keys and the referenced factor snapshot."""
    if values.get("reading_id") is not None:
        reading = db.execute(
            select(SensorReading.__table__.c.reading_id).where(
                SensorReading.__table__.c.reading_id == values["reading_id"]
            )
        ).first()
        if reading is None:
            raise HTTPException(status_code=422, detail="Invalid reading_id")

    if values.get("carbon_factor_id") is not None:
        factor_table = CarbonFactor.__table__
        factor = db.execute(
            select(factor_table.c.factor_kg_co2e_per_kwh).where(
                factor_table.c.carbon_factor_id == values["carbon_factor_id"]
            )
        ).first()

        if factor is None:
            raise HTTPException(
                status_code=422,
                detail="Invalid carbon_factor_id",
            )

        supplied_factor = values["factor_kg_co2e_per_kwh"]
        if factor[0] != supplied_factor:
            raise HTTPException(
                status_code=422,
                detail=(
                    "factor_kg_co2e_per_kwh must match the referenced "
                    "carbon factor"
                ),
            )


@app.post(
    "/carbon-emissions",
    response_model=CarbonEmissionRead,
    status_code=201,
    tags=["Carbon Emissions"],
)
def create_carbon_emission(
    payload: CarbonEmissionCreate,
    db: Session = Depends(get_db),
):
    table = CarbonEmission.__table__
    values = payload.model_dump()

    validate_carbon_emission_references(db, values)

    values["emissions_kg_co2e"] = (
        values["energy_kwh"] * values["factor_kg_co2e_per_kwh"]
    )

    try:
        result = db.execute(
            table.insert().values(**values).returning(table)
        )
        created = dict(result.mappings().one())
        db.commit()
        return created
    except HTTPException:
        db.rollback()
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to create carbon emission",
        )


@app.get("/carbon-emissions", tags=["Carbon Emissions"])
def list_carbon_emissions(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    reading_id: int | None = Query(default=None, gt=0),
    carbon_factor_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
):
    table = CarbonEmission.__table__

    try:
        query = select(table)
        count_query = select(func.count()).select_from(table)

        if reading_id is not None:
            condition = table.c.reading_id == reading_id
            query = query.where(condition)
            count_query = count_query.where(condition)

        if carbon_factor_id is not None:
            condition = table.c.carbon_factor_id == carbon_factor_id
            query = query.where(condition)
            count_query = count_query.where(condition)

        total = db.execute(count_query).scalar_one()
        rows = db.execute(
            query.order_by(table.c.emission_id)
            .limit(limit)
            .offset(offset)
        ).mappings().all()

        return {
            "items": [dict(row) for row in rows],
            "total": total,
            "limit": limit,
            "offset": offset,
        }
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Unable to list carbon emissions",
        )


@app.get(
    "/carbon-emissions/{emission_id}",
    response_model=CarbonEmissionRead,
    tags=["Carbon Emissions"],
)
def get_carbon_emission(
    emission_id: int,
    db: Session = Depends(get_db),
):
    table = CarbonEmission.__table__

    try:
        row = db.execute(
            select(table).where(table.c.emission_id == emission_id)
        ).mappings().first()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="Carbon emission not found",
            )

        return dict(row)
    except HTTPException:
        raise
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve carbon emission",
        )

# ------------------------------------------------------------------
# Anomaly Results API
# ------------------------------------------------------------------

def validate_anomaly_references(db: Session, values: dict):
    """Validate optional sensor-reading and model-run references."""
    if values.get("reading_id") is not None:
        reading_table = SensorReading.__table__
        reading = db.execute(
            select(reading_table.c.reading_id).where(
                reading_table.c.reading_id == values["reading_id"]
            )
        ).first()
        if reading is None:
            raise HTTPException(
                status_code=422,
                detail="Invalid reading_id",
            )

    if values.get("model_run_id") is not None:
        model_run_table = ModelRun.__table__
        model_run = db.execute(
            select(model_run_table.c.model_run_id).where(
                model_run_table.c.model_run_id == values["model_run_id"]
            )
        ).first()
        if model_run is None:
            raise HTTPException(
                status_code=422,
                detail="Invalid model_run_id",
            )


@app.post(
    "/anomaly-results",
    response_model=AnomalyResultRead,
    status_code=201,
    tags=["Anomaly Results"],
)
def create_anomaly_result(
    payload: AnomalyResultCreate,
    db: Session = Depends(get_db),
):
    table = AnomalyResult.__table__
    values = payload.model_dump()

    validate_anomaly_references(db, values)

    try:
        result = db.execute(
            table.insert().values(**values).returning(table)
        )
        created = dict(result.mappings().one())
        db.commit()
        return created
    except HTTPException:
        db.rollback()
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to create anomaly result",
        )


@app.get("/anomaly-results", tags=["Anomaly Results"])
def list_anomaly_results(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    reading_id: int | None = Query(default=None, gt=0),
    model_run_id: int | None = Query(default=None, gt=0),
    is_anomaly: bool | None = None,
    severity: str | None = Query(
        default=None,
        pattern=r"^(low|medium|high|critical)$",
    ),
    db: Session = Depends(get_db),
):
    table = AnomalyResult.__table__

    try:
        query = select(table)
        count_query = select(func.count()).select_from(table)

        filters = []
        if reading_id is not None:
            filters.append(table.c.reading_id == reading_id)
        if model_run_id is not None:
            filters.append(table.c.model_run_id == model_run_id)
        if is_anomaly is not None:
            filters.append(table.c.is_anomaly == is_anomaly)
        if severity is not None:
            filters.append(table.c.severity == severity)

        for condition in filters:
            query = query.where(condition)
            count_query = count_query.where(condition)

        total = db.execute(count_query).scalar_one()
        rows = db.execute(
            query.order_by(table.c.anomaly_id)
            .limit(limit)
            .offset(offset)
        ).mappings().all()

        return {
            "items": [dict(row) for row in rows],
            "total": total,
            "limit": limit,
            "offset": offset,
        }
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Unable to list anomaly results",
        )


@app.get(
    "/anomaly-results/{anomaly_id}",
    response_model=AnomalyResultRead,
    tags=["Anomaly Results"],
)
def get_anomaly_result(
    anomaly_id: int,
    db: Session = Depends(get_db),
):
    table = AnomalyResult.__table__

    try:
        row = db.execute(
            select(table).where(table.c.anomaly_id == anomaly_id)
        ).mappings().first()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="Anomaly result not found",
            )

        return dict(row)
    except HTTPException:
        raise
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve anomaly result",
        )

# ------------------------------------------------------------------
# Optimization Recommendations API
# ------------------------------------------------------------------

def validate_recommendation_references(db: Session, values: dict):
    """Validate optional foreign-key references."""
    references = (
        ("experiment_id", Experiment, "experiment_id"),
        ("device_id", Device, "device_id"),
        ("reading_id", SensorReading, "reading_id"),
    )

    for field, model, primary_key in references:
        value = values.get(field)
        if value is None:
            continue

        table = model.__table__
        found = db.execute(
            select(table.c[primary_key]).where(
                table.c[primary_key] == value
            )
        ).first()

        if found is None:
            raise HTTPException(
                status_code=422,
                detail=f"Invalid {field}",
            )


@app.post(
    "/optimization-recommendations",
    response_model=OptimizationRecommendationRead,
    status_code=201,
    tags=["Optimization Recommendations"],
)
def create_optimization_recommendation(
    payload: OptimizationRecommendationCreate,
    db: Session = Depends(get_db),
):
    table = OptimizationRecommendation.__table__
    values = payload.model_dump()

    try:
        validate_recommendation_references(db, values)
        result = db.execute(
            table.insert().values(**values).returning(table)
        )
        created = dict(result.mappings().one())
        db.commit()
        return created
    except HTTPException:
        db.rollback()
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to create optimization recommendation",
        )


@app.get(
    "/optimization-recommendations",
    tags=["Optimization Recommendations"],
)
def list_optimization_recommendations(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    experiment_id: int | None = Query(default=None, gt=0),
    device_id: int | None = Query(default=None, gt=0),
    reading_id: int | None = Query(default=None, gt=0),
    status: str | None = Query(
        default=None,
        pattern=r"^(proposed|approved|rejected|implemented|evaluated)$",
    ),
    db: Session = Depends(get_db),
):
    table = OptimizationRecommendation.__table__

    try:
        query = select(table)
        count_query = select(func.count()).select_from(table)
        filters = []

        for field, value in (
            ("experiment_id", experiment_id),
            ("device_id", device_id),
            ("reading_id", reading_id),
            ("status", status),
        ):
            if value is not None:
                filters.append(table.c[field] == value)

        for condition in filters:
            query = query.where(condition)
            count_query = count_query.where(condition)

        total = db.execute(count_query).scalar_one()
        rows = db.execute(
            query.order_by(table.c.recommendation_id)
            .limit(limit)
            .offset(offset)
        ).mappings().all()

        return {
            "items": [dict(row) for row in rows],
            "total": total,
            "limit": limit,
            "offset": offset,
        }
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Unable to list optimization recommendations",
        )


@app.get(
    "/optimization-recommendations/{recommendation_id}",
    response_model=OptimizationRecommendationRead,
    tags=["Optimization Recommendations"],
)
def get_optimization_recommendation(
    recommendation_id: int,
    db: Session = Depends(get_db),
):
    table = OptimizationRecommendation.__table__

    try:
        row = db.execute(
            select(table).where(
                table.c.recommendation_id == recommendation_id
            )
        ).mappings().first()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="Optimization recommendation not found",
            )

        return dict(row)
    except HTTPException:
        raise
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve optimization recommendation",
        )


@app.patch(
    "/optimization-recommendations/{recommendation_id}",
    response_model=OptimizationRecommendationRead,
    tags=["Optimization Recommendations"],
)
def update_optimization_recommendation(
    recommendation_id: int,
    payload: OptimizationRecommendationUpdate,
    db: Session = Depends(get_db),
):
    table = OptimizationRecommendation.__table__
    values = payload.model_dump(exclude_unset=True)

    if not values:
        raise HTTPException(
            status_code=422,
            detail="PATCH payload must contain at least one field",
        )

    required_fields = {
        "recommendation_type",
        "title",
        "description",
        "status",
    }
    for field in required_fields.intersection(values):
        if values[field] is None:
            raise HTTPException(
                status_code=422,
                detail=f"{field} cannot be null",
            )

    try:
        existing = db.execute(
            select(table.c.recommendation_id).where(
                table.c.recommendation_id == recommendation_id
            )
        ).first()

        if existing is None:
            raise HTTPException(
                status_code=404,
                detail="Optimization recommendation not found",
            )

        validate_recommendation_references(db, values)

        values["updated_at"] = func.now()
        result = db.execute(
            table.update()
            .where(table.c.recommendation_id == recommendation_id)
            .values(**values)
            .returning(table)
        )
        updated = dict(result.mappings().one())
        db.commit()
        return updated
    except HTTPException:
        db.rollback()
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to update optimization recommendation",
        )
