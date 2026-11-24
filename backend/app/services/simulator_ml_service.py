"""Inference service for simulator-specific multi-output appliance models."""

from pathlib import Path
import math

import joblib
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]

MODEL_PATH = (
    PROJECT_ROOT
    / "ml"
    / "models"
    / "simulator_appliance_deployment"
    / "simulator_appliance_deployment_20261122T173109277037Z.joblib"
)

EXPECTED_DATABASE = "iot_energy_db"
EXPECTED_DEVICE_ID = 4
EXPECTED_DATASET_ID = 4

EXPECTED_FEATURES = [
    "temperature_c",
    "humidity_pct",
    "pressure_hpa",
    "light_lux",
    "occupancy",
    "voltage_v",
    "current_a",
    "hour",
    "day_of_week",
    "month",
    "is_weekend",
    "fan_pwm_pct",
    "led_level_pct",
    "motor_state",
    "heater_power_pct",
]

EXPECTED_SENSOR_FEATURES = [
    "temperature_c",
    "humidity_pct",
    "pressure_hpa",
    "light_lux",
    "occupancy",
    "voltage_v",
    "current_a",
    "hour",
    "day_of_week",
    "month",
    "is_weekend",
]

EXPECTED_CONTROL_FEATURES = [
    "fan_pwm_pct",
    "led_level_pct",
    "motor_state",
    "heater_power_pct",
]

EXPECTED_TARGETS = [
    "fan_power_w",
    "led_power_w",
    "motor_power_w",
    "heater_power_w",
]


def _load_deployment():
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(
            f"Simulator deployment model not found: {MODEL_PATH}"
        )

    artifact = joblib.load(MODEL_PATH)

    required_keys = {
        "model",
        "algorithm",
        "experiment",
        "database",
        "device_id",
        "dataset_id",
        "feature_columns",
        "sensor_features",
        "control_features",
        "target_columns",
        "target_units",
        "motor_on_threshold_w",
        "run_id",
        "training_rows",
        "created_at_utc",
    }

    missing_keys = required_keys.difference(artifact)

    if missing_keys:
        raise ValueError(
            f"Deployment artifact is missing keys: {sorted(missing_keys)}"
        )

    if artifact["database"] != EXPECTED_DATABASE:
        raise ValueError("Deployment artifact database mismatch.")

    if artifact["device_id"] != EXPECTED_DEVICE_ID:
        raise ValueError("Deployment artifact device ID mismatch.")

    if artifact["dataset_id"] != EXPECTED_DATASET_ID:
        raise ValueError("Deployment artifact dataset ID mismatch.")

    if artifact["algorithm"] != "LinearRegression":
        raise ValueError("Unexpected deployment algorithm.")

    if artifact["experiment"] != "control_aware":
        raise ValueError("Unexpected deployment experiment.")

    if artifact["target_units"] != "watts":
        raise ValueError("Unexpected deployment target units.")

    if artifact["feature_columns"] != EXPECTED_FEATURES:
        raise ValueError("Deployment feature order mismatch.")

    if artifact["sensor_features"] != EXPECTED_SENSOR_FEATURES:
        raise ValueError("Deployment sensor feature mismatch.")

    if artifact["control_features"] != EXPECTED_CONTROL_FEATURES:
        raise ValueError("Deployment control feature mismatch.")

    if artifact["target_columns"] != EXPECTED_TARGETS:
        raise ValueError("Deployment target order mismatch.")

    model = artifact["model"]

    if not hasattr(model, "predict"):
        raise TypeError("Deployment model does not support predict().")

    if getattr(model, "n_features_in_", None) != len(EXPECTED_FEATURES):
        raise ValueError("Deployment model input dimension mismatch.")

    coefficients = np.asarray(getattr(model, "coef_", None))
    intercepts = np.asarray(getattr(model, "intercept_", None))

    if coefficients.shape != (len(EXPECTED_TARGETS), len(EXPECTED_FEATURES)):
        raise ValueError("Deployment coefficient dimensions are invalid.")

    if intercepts.shape != (len(EXPECTED_TARGETS),):
        raise ValueError("Deployment intercept dimensions are invalid.")

    if not np.isfinite(coefficients).all():
        raise ValueError("Deployment coefficients contain non-finite values.")

    if not np.isfinite(intercepts).all():
        raise ValueError("Deployment intercepts contain non-finite values.")

    threshold = float(artifact["motor_on_threshold_w"])

    if not math.isfinite(threshold) or threshold < 0:
        raise ValueError("Invalid motor ON threshold.")

    return artifact


ARTIFACT = _load_deployment()
MODEL = ARTIFACT["model"]
MOTOR_ON_THRESHOLD_W = float(ARTIFACT["motor_on_threshold_w"])


def _validate_inputs(values: dict) -> pd.DataFrame:
    if not isinstance(values, dict):
        raise TypeError("Prediction inputs must be a dictionary.")

    missing = set(EXPECTED_FEATURES).difference(values)
    extra = set(values).difference(EXPECTED_FEATURES)

    if missing:
        raise ValueError(f"Missing model inputs: {sorted(missing)}")

    if extra:
        raise ValueError(f"Unexpected model inputs: {sorted(extra)}")

    ordered_values = {}

    for feature in EXPECTED_FEATURES:
        value = values[feature]

        if isinstance(value, (bool, np.bool_)):
            numeric_value = float(value)
        else:
            try:
                numeric_value = float(value)
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"{feature} must be numeric."
                ) from exc

        if not math.isfinite(numeric_value):
            raise ValueError(f"{feature} must be finite.")

        ordered_values[feature] = numeric_value

    percentage_features = [
        "fan_pwm_pct",
        "led_level_pct",
        "heater_power_pct",
    ]

    for feature in percentage_features:
        if not 0.0 <= ordered_values[feature] <= 100.0:
            raise ValueError(f"{feature} must be between 0 and 100.")

    for feature in ("occupancy", "motor_state", "is_weekend"):
        if ordered_values[feature] not in (0.0, 1.0):
            raise ValueError(f"{feature} must be either 0 or 1.")

    if ordered_values["voltage_v"] <= 0:
        raise ValueError("voltage_v must be greater than zero.")

    if ordered_values["current_a"] < 0:
        raise ValueError("current_a cannot be negative.")

    if ordered_values["light_lux"] < 0:
        raise ValueError("light_lux cannot be negative.")

    if ordered_values["humidity_pct"] < 0 or ordered_values["humidity_pct"] > 100:
        raise ValueError("humidity_pct must be between 0 and 100.")

    if not 0 <= ordered_values["hour"] <= 23:
        raise ValueError("hour must be between 0 and 23.")

    if not 0 <= ordered_values["day_of_week"] <= 6:
        raise ValueError("day_of_week must be between 0 and 6.")

    if not 1 <= ordered_values["month"] <= 12:
        raise ValueError("month must be between 1 and 12.")

    return pd.DataFrame(
        [ordered_values],
        columns=EXPECTED_FEATURES,
    )


def predict_appliance_power(values: dict) -> dict:
    """Predict fan, LED, motor, and heater power for one simulator reading."""

    features = _validate_inputs(values)

    predictions = np.asarray(MODEL.predict(features), dtype=float)

    if predictions.shape != (1, len(EXPECTED_TARGETS)):
        raise RuntimeError("Unexpected model prediction dimensions.")

    if not np.isfinite(predictions).all():
        raise RuntimeError("Model returned non-finite predictions.")

    # Appliance power cannot be negative.
    predictions = np.maximum(predictions, 0.0)[0]

    result = {
        target: round(float(value), 6)
        for target, value in zip(EXPECTED_TARGETS, predictions)
    }

    motor_power = result["motor_power_w"]

    return {
        "predictions": result,
        "motor_predicted_state": int(
            motor_power >= MOTOR_ON_THRESHOLD_W
        ),
        "motor_on_threshold_w": MOTOR_ON_THRESHOLD_W,
        "units": "W",
        "model": {
            "algorithm": ARTIFACT["algorithm"],
            "experiment": ARTIFACT["experiment"],
            "run_id": ARTIFACT["run_id"],
        },
    }


def get_model_info() -> dict:
    """Return safe deployment metadata without exposing model coefficients."""

    return {
        "algorithm": ARTIFACT["algorithm"],
        "experiment": ARTIFACT["experiment"],
        "run_id": ARTIFACT["run_id"],
        "created_at_utc": ARTIFACT["created_at_utc"],
        "database": ARTIFACT["database"],
        "device_id": ARTIFACT["device_id"],
        "dataset_id": ARTIFACT["dataset_id"],
        "training_rows": ARTIFACT["training_rows"],
        "feature_columns": list(EXPECTED_FEATURES),
        "target_columns": list(EXPECTED_TARGETS),
        "target_units": ARTIFACT["target_units"],
        "motor_on_threshold_w": MOTOR_ON_THRESHOLD_W,
    }
