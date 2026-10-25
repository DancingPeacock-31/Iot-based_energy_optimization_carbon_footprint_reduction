from datetime import datetime
"""Pydantic schemas for API request validation and responses."""

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class DatasetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    data_type: str = Field(pattern=r"^(public|iot|synthetic)$")
    source_url: str | None = None
    source_organization: str | None = None
    license_name: str | None = None
    file_path: str | None = None
    description: str | None = None
    downloaded_at: datetime | None = None


class DatasetUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1)
    data_type: str | None = Field(
        default=None,
        pattern=r"^(public|iot|synthetic)$",
    )
    source_url: str | None = None
    source_organization: str | None = None
    license_name: str | None = None
    file_path: str | None = None
    description: str | None = None
    downloaded_at: datetime | None = None


class DatasetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dataset_id: int
    name: str
    source_url: str | None
    source_organization: str | None
    license_name: str | None
    data_type: str
    file_path: str | None
    description: str | None
    downloaded_at: datetime | None
    created_at: datetime


class DeviceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    device_name: str = Field(min_length=1)
    device_type: str = Field(min_length=1)
    data_source: str = Field(pattern=r"^(iot|synthetic|public)$")
    location_label: str | None = None
    is_active: bool = True


class DeviceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    device_name: str | None = Field(default=None, min_length=1)
    device_type: str | None = Field(default=None, min_length=1)
    data_source: str | None = Field(
        default=None, pattern=r"^(iot|synthetic|public)$"
    )
    location_label: str | None = None
    is_active: bool | None = None


class DeviceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    device_id: int
    device_name: str
    device_type: str
    data_source: str
    location_label: str | None
    is_active: bool
    created_at: datetime


# Experiment schemas

class ExperimentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    experiment_name: str = Field(min_length=1)
    description: str | None = None
    scenario_label: str | None = None
    data_source: str = Field(pattern=r"^(iot|synthetic|public)$")
    started_at: datetime | None = None
    ended_at: datetime | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def validate_time_range(self):
        if (
            self.started_at is not None
            and self.ended_at is not None
            and self.ended_at < self.started_at
        ):
            raise ValueError("ended_at must be >= started_at")
        return self


class ExperimentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    experiment_name: str | None = Field(default=None, min_length=1)
    description: str | None = None
    scenario_label: str | None = None
    data_source: str | None = Field(
        default=None, pattern=r"^(iot|synthetic|public)$"
    )
    started_at: datetime | None = None
    ended_at: datetime | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.started_at is not None and self.ended_at is not None:
            from datetime import timezone

            def comparable(value):
                if value.tzinfo is not None:
                    return value.astimezone(timezone.utc).replace(tzinfo=None)
                return value

            if comparable(self.ended_at) < comparable(self.started_at):
                raise ValueError("ended_at must be >= started_at")
        return self


class ExperimentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    experiment_id: int
    experiment_name: str
    description: str | None
    scenario_label: str | None
    data_source: str
    started_at: datetime | None
    ended_at: datetime | None
    notes: str | None
    created_at: datetime


# Sensor-reading schemas

class SensorReadingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset_id: int | None = Field(default=None, gt=0)
    device_id: int | None = Field(default=None, gt=0)
    experiment_id: int | None = Field(default=None, gt=0)
    recorded_at: datetime
    data_source: str = Field(pattern=r"^(iot|synthetic|public)$")

    voltage_v: float | None = Field(default=None, ge=0)
    current_a: float | None = Field(default=None, ge=0)
    power_w: float | None = Field(default=None, ge=0)
    energy_wh: float | None = Field(default=None, ge=0)
    temperature_c: float | None = None
    humidity_pct: float | None = Field(default=None, ge=0, le=100)
    pressure_hpa: float | None = None
    light_lux: float | None = Field(default=None, ge=0)
    occupancy: bool | None = None
    fan_pwm_pct: float | None = Field(default=None, ge=0, le=100)
    led_level_pct: float | None = Field(default=None, ge=0, le=100)
    motor_state: bool | None = None
    original_record: Any | None = None


class SensorReadingUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset_id: int | None = Field(default=None, gt=0)
    device_id: int | None = Field(default=None, gt=0)
    experiment_id: int | None = Field(default=None, gt=0)
    recorded_at: datetime | None = None
    data_source: str | None = Field(
        default=None, pattern=r"^(public|iot|synthetic)$"
    )
    voltage_v: float | None = Field(default=None, ge=0)
    current_a: float | None = Field(default=None, ge=0)
    power_w: float | None = Field(default=None, ge=0)
    energy_wh: float | None = Field(default=None, ge=0)
    temperature_c: float | None = None
    humidity_pct: float | None = Field(default=None, ge=0, le=100)
    pressure_hpa: float | None = None
    light_lux: float | None = Field(default=None, ge=0)
    occupancy: bool | None = None
    fan_pwm_pct: float | None = Field(default=None, ge=0, le=100)
    led_level_pct: float | None = Field(default=None, ge=0, le=100)
    motor_state: bool | None = None
    original_record: Any | None = None


class SensorReadingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    reading_id: int
    dataset_id: int | None
    device_id: int | None
    experiment_id: int | None
    recorded_at: datetime
    data_source: str
    voltage_v: float | None
    current_a: float | None
    power_w: float | None
    energy_wh: float | None
    temperature_c: float | None
    humidity_pct: float | None
    pressure_hpa: float | None
    light_lux: float | None
    occupancy: bool | None
    fan_pwm_pct: float | None
    led_level_pct: float | None
    motor_state: bool | None
    original_record: Any | None
    created_at: datetime


# Carbon-factor schemas

class CarbonFactorCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    region: str = Field(min_length=1)
    factor_kg_co2e_per_kwh: float = Field(ge=0)
    source_name: str = Field(min_length=1)
    source_url: str | None = None
    reference_year: int = Field(ge=1900, le=2200)
    valid_from: date | None = None
    valid_to: date | None = None

    @model_validator(mode="after")
    def validate_validity_dates(self):
        if (
            self.valid_from is not None
            and self.valid_to is not None
            and self.valid_to < self.valid_from
        ):
            raise ValueError(
                "valid_to must be on or after valid_from"
            )
        return self


class CarbonFactorUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    region: str | None = Field(default=None, min_length=1)
    factor_kg_co2e_per_kwh: float | None = Field(
        default=None, ge=0
    )
    source_name: str | None = Field(default=None, min_length=1)
    source_url: str | None = None
    reference_year: int | None = Field(
        default=None, ge=1900, le=2200
    )
    valid_from: date | None = None
    valid_to: date | None = None


class CarbonFactorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    carbon_factor_id: int
    region: str
    factor_kg_co2e_per_kwh: float
    source_name: str
    source_url: str | None
    reference_year: int
    valid_from: date | None
    valid_to: date | None
    created_at: datetime


# ML model-run schemas

class ModelRunCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model_name: str = Field(min_length=1)
    model_type: str = Field(min_length=1)
    model_version: str | None = None
    dataset_id: int | None = Field(default=None, gt=0)
    target_variable: str | None = None
    feature_names: Any | None = None
    parameters: Any | None = None
    metrics: Any | None = None
    model_file_path: str | None = None
    training_started_at: datetime | None = None
    training_completed_at: datetime | None = None

    @model_validator(mode="after")
    def validate_training_time(self):
        start = self.training_started_at
        end = self.training_completed_at

        if start is not None and end is not None:
            if start.tzinfo != end.tzinfo:
                raise ValueError(
                    "Training timestamps must use compatible timezones"
                )
            if end < start:
                raise ValueError(
                    "training_completed_at must be >= training_started_at"
                )
        return self


class ModelRunUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model_name: str | None = Field(default=None, min_length=1)
    model_type: str | None = Field(default=None, min_length=1)
    model_version: str | None = None
    dataset_id: int | None = Field(default=None, gt=0)
    target_variable: str | None = None
    feature_names: Any | None = None
    parameters: Any | None = None
    metrics: Any | None = None
    model_file_path: str | None = None
    training_started_at: datetime | None = None
    training_completed_at: datetime | None = None

    @model_validator(mode="after")
    def validate_training_time(self):
        start = self.training_started_at
        end = self.training_completed_at

        if start is not None and end is not None:
            if start.tzinfo != end.tzinfo:
                raise ValueError(
                    "Training timestamps must use compatible timezones"
                )
            if end < start:
                raise ValueError(
                    "training_completed_at must be >= training_started_at"
                )
        return self


class ModelRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    model_run_id: int
    model_name: str
    model_type: str
    model_version: str | None
    dataset_id: int | None
    target_variable: str | None
    feature_names: Any | None
    parameters: Any | None
    metrics: Any | None
    model_file_path: str | None
    training_started_at: datetime | None
    training_completed_at: datetime | None
    created_at: datetime

class PredictionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model_run_id: int = Field(gt=0)
    reading_id: int | None = Field(default=None, gt=0)
    experiment_id: int | None = Field(default=None, gt=0)
    predicted_at: datetime | None = None
    target_variable: str = Field(min_length=1)
    predicted_value: float | None = None
    actual_value: float | None = None
    predicted_label: str | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)


class PredictionUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model_run_id: int | None = Field(default=None, gt=0)
    reading_id: int | None = Field(default=None, gt=0)
    experiment_id: int | None = Field(default=None, gt=0)
    predicted_at: datetime | None = None
    target_variable: str | None = Field(default=None, min_length=1)
    predicted_value: float | None = None
    actual_value: float | None = None
    predicted_label: str | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)


class PredictionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    prediction_id: int
    model_run_id: int
    reading_id: int | None
    experiment_id: int | None
    predicted_at: datetime
    target_variable: str
    predicted_value: float | None
    actual_value: float | None
    predicted_label: str | None
    confidence: float | None


# Carbon-emission schemas

class CarbonEmissionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reading_id: int | None = Field(default=None, gt=0)
    carbon_factor_id: int | None = Field(default=None, gt=0)
    energy_kwh: float = Field(ge=0, allow_inf_nan=False)
    factor_kg_co2e_per_kwh: float = Field(ge=0, allow_inf_nan=False)
    calculation_method: str = Field(min_length=1)


class CarbonEmissionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    emission_id: int
    reading_id: int | None
    carbon_factor_id: int | None
    energy_kwh: float
    factor_kg_co2e_per_kwh: float
    emissions_kg_co2e: float
    calculation_method: str
    calculated_at: datetime

# Anomaly-result schemas

class AnomalyResultCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reading_id: int | None = Field(default=None, gt=0)
    model_run_id: int | None = Field(default=None, gt=0)
    anomaly_score: float | None = Field(default=None, allow_inf_nan=False)
    is_anomaly: bool
    severity: str | None = Field(
        default=None,
        pattern=r"^(low|medium|high|critical)$",
    )
    explanation: str | None = None


class AnomalyResultRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    anomaly_id: int
    reading_id: int | None
    model_run_id: int | None
    anomaly_score: float | None
    is_anomaly: bool
    severity: str | None
    explanation: str | None
    detected_at: datetime

# Optimization Recommendation schemas

class OptimizationRecommendationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    experiment_id: int | None = Field(default=None, gt=0)
    device_id: int | None = Field(default=None, gt=0)
    reading_id: int | None = Field(default=None, gt=0)
    recommendation_type: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=255)
    description: str = Field(min_length=1)
    estimated_energy_saving_kwh: float | None = Field(
        default=None, ge=0, allow_inf_nan=False
    )
    estimated_cost_saving: float | None = Field(
        default=None, ge=0, allow_inf_nan=False
    )
    estimated_emissions_reduction_kg: float | None = Field(
        default=None, ge=0, allow_inf_nan=False
    )
    status: str = Field(
        default="proposed",
        pattern=r"^(proposed|approved|rejected|implemented|evaluated)$",
    )


class OptimizationRecommendationUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    experiment_id: int | None = Field(default=None, gt=0)
    device_id: int | None = Field(default=None, gt=0)
    reading_id: int | None = Field(default=None, gt=0)
    recommendation_type: str | None = Field(
        default=None, min_length=1, max_length=100
    )
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, min_length=1)
    estimated_energy_saving_kwh: float | None = Field(
        default=None, ge=0, allow_inf_nan=False
    )
    estimated_cost_saving: float | None = Field(
        default=None, ge=0, allow_inf_nan=False
    )
    estimated_emissions_reduction_kg: float | None = Field(
        default=None, ge=0, allow_inf_nan=False
    )
    status: str | None = Field(
        default=None,
        pattern=r"^(proposed|approved|rejected|implemented|evaluated)$",
    )


class OptimizationRecommendationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    recommendation_id: int
    experiment_id: int | None
    device_id: int | None
    reading_id: int | None
    recommendation_type: str
    title: str
    description: str
    estimated_energy_saving_kwh: float | None
    estimated_cost_saving: float | None
    estimated_emissions_reduction_kg: float | None
    status: str
    created_at: datetime
    updated_at: datetime
