"""
Read-only ORM mapping for the existing PostgreSQL schema.

This module reflects existing tables. It does not create, alter,
or delete database objects.
"""

from sqlalchemy.ext.automap import automap_base

from app.core.database import Base, engine

# Read the existing table definitions into SQLAlchemy metadata.
# This performs database inspection only; it executes no DDL.
Base.metadata.reflect(bind=engine, schema="public")

# Generate ORM mappings from the reflected tables.
ReflectedBase = automap_base(metadata=Base.metadata)
ReflectedBase.prepare()

# Expose stable, readable names for the existing tables.
Dataset = ReflectedBase.classes.datasets
Device = ReflectedBase.classes.devices
Experiment = ReflectedBase.classes.experiments
SensorReading = ReflectedBase.classes.sensor_readings
ModelRun = ReflectedBase.classes.model_runs
Prediction = ReflectedBase.classes.predictions
CarbonFactor = ReflectedBase.classes.carbon_factors
AnomalyResult = ReflectedBase.classes.anomaly_results
CarbonEmission = ReflectedBase.classes.carbon_emissions
OptimizationRecommendation = (
    ReflectedBase.classes.optimization_recommendations
)

__all__ = [
    "Dataset",
    "Device",
    "Experiment",
    "SensorReading",
    "ModelRun",
    "Prediction",
    "CarbonFactor",
    "AnomalyResult",
    "CarbonEmission",
    "OptimizationRecommendation",
    "ReflectedBase",
]
