from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from sklearn.base import clone
from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import (
    accuracy_score,
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)
from sqlalchemy import text


# ---------------------------------------------------------
# PROJECT AND DATABASE CONFIGURATION
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"

EXPECTED_DATABASE = "iot_energy_db"
DEVICE_ID = 4
DATASET_ID = 4

MODEL_DIR = PROJECT_ROOT / "ml" / "models" / "simulator_appliance_runs"
REPORT_DIR = PROJECT_ROOT / "ml" / "reports" / "simulator_appliance_runs"

SENSOR_FEATURES = [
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

CONTROL_FEATURES = [
    "fan_pwm_pct",
    "led_level_pct",
    "motor_state",
    "heater_power_pct",
]

TARGET_COLUMNS = [
    "fan_power_w",
    "led_power_w",
    "motor_power_w",
    "heater_power_w",
]

EXPERIMENTS = {
    "sensor_only": SENSOR_FEATURES,
    "control_aware": SENSOR_FEATURES + CONTROL_FEATURES,
}

MINIMUM_ROWS = 50
MINIMUM_TRAIN_ROWS = 20
MINIMUM_TEST_ROWS = 10
MINIMUM_STRESS_ROWS = 10

load_dotenv(BACKEND_DIR / ".env")
sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import engine  # noqa: E402


# ---------------------------------------------------------
# READ-ONLY DATABASE QUERY
# ---------------------------------------------------------

SQL = text("""
    SELECT
        reading_id,
        dataset_id,
        device_id,
        recorded_at,
        data_source,

        voltage_v,
        current_a,
        temperature_c,
        humidity_pct,
        pressure_hpa,
        light_lux,
        occupancy,

        fan_pwm_pct,
        led_level_pct,
        motor_state,

        NULLIF(
            original_record->'actuators'->>'heater_power_pct', ''
        )::double precision AS heater_power_pct,

        original_record->>'scenario' AS scenario,

        COALESCE(
            (original_record->>'anomaly_active')::boolean,
            FALSE
        ) AS anomaly_active,

        NULLIF(
            original_record->'individual_load_power_w'->>'fan', ''
        )::double precision AS fan_power_w,

        NULLIF(
            original_record->'individual_load_power_w'->>'led', ''
        )::double precision AS led_power_w,

        NULLIF(
            original_record->'individual_load_power_w'->>'motor', ''
        )::double precision AS motor_power_w,

        NULLIF(
            original_record->'individual_load_power_w'->>'heater', ''
        )::double precision AS heater_power_w

    FROM sensor_readings
    WHERE device_id = :device_id
      AND dataset_id = :dataset_id
    ORDER BY recorded_at ASC, reading_id ASC
""")


# ---------------------------------------------------------
# MODEL CANDIDATES
# ---------------------------------------------------------

def build_models() -> dict:
    return {
        "linear_regression": LinearRegression(),

        "random_forest": RandomForestRegressor(
            n_estimators=200,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
        ),

        "extra_trees": ExtraTreesRegressor(
            n_estimators=200,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
        ),
    }


# ---------------------------------------------------------
# DATA EXTRACTION AND VALIDATION
# ---------------------------------------------------------

def fetch_latest_readings() -> pd.DataFrame:
    if not (BACKEND_DIR / ".env").exists():
        raise FileNotFoundError(
            f"Backend environment file not found: {BACKEND_DIR / '.env'}"
        )

    with engine.connect() as connection:
        transaction = connection.begin()

        try:
            connection.execute(text("SET TRANSACTION READ ONLY"))

            database_name = connection.execute(
                text("SELECT current_database()")
            ).scalar_one()

            if database_name != EXPECTED_DATABASE:
                raise RuntimeError(
                    f"Connected to {database_name}; "
                    f"expected {EXPECTED_DATABASE}."
                )

            df = pd.read_sql_query(
                SQL,
                connection,
                params={
                    "device_id": DEVICE_ID,
                    "dataset_id": DATASET_ID,
                },
            )

            transaction.rollback()

        except Exception:
            if transaction.is_active:
                transaction.rollback()
            raise

    return df


def validate_and_prepare(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        raise ValueError("No simulator readings were found.")

    required = [
        "reading_id",
        "dataset_id",
        "device_id",
        "recorded_at",
        "data_source",
        "scenario",
        "anomaly_active",
        *[
            column for column in SENSOR_FEATURES
            if column not in {"hour", "day_of_week", "month", "is_weekend"}
        ],
        *CONTROL_FEATURES,
        *TARGET_COLUMNS,
    ]

    missing_columns = sorted(set(required) - set(df.columns))
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    if df[required].isna().any().any():
        missing = df[required].isna().sum()
        raise ValueError(
            f"Missing required values: {missing[missing > 0].to_dict()}"
        )

    if df["reading_id"].duplicated().any():
        raise ValueError("Duplicate reading IDs detected.")

    df["recorded_at"] = pd.to_datetime(
        df["recorded_at"], utc=True, errors="raise"
    )

    if not df["recorded_at"].is_monotonic_increasing:
        raise ValueError("Database readings are not chronologically ordered.")

    if not df["data_source"].eq("synthetic").all():
        raise ValueError("Unexpected non-synthetic readings detected.")

    if not df["dataset_id"].eq(DATASET_ID).all():
        raise ValueError("Unexpected dataset ID detected.")

    if not df["device_id"].eq(DEVICE_ID).all():
        raise ValueError("Unexpected device ID detected.")

    # Derive calendar features before validating the complete
    # numeric feature set. These columns come from recorded_at,
    # not directly from the database.
    df["hour"] = df["recorded_at"].dt.hour
    df["day_of_week"] = df["recorded_at"].dt.day_of_week
    df["month"] = df["recorded_at"].dt.month
    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)

    numeric_columns = [
        *SENSOR_FEATURES,
        *CONTROL_FEATURES,
        *TARGET_COLUMNS,
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="raise")

        values = df[column].to_numpy(dtype=float)

        if not np.isfinite(values).all():
            raise ValueError(f"Non-finite values detected in {column}.")

    for column in TARGET_COLUMNS:
        if not df[column].ge(0).all():
            raise ValueError(f"Negative target values found in {column}.")

    for column in [
        "fan_pwm_pct",
        "led_level_pct",
        "heater_power_pct",
        "humidity_pct",
    ]:
        if not df[column].between(0, 100).all():
            raise ValueError(f"Values outside 0–100 found in {column}.")

    for column in ["occupancy", "motor_state", "anomaly_active"]:
        if not df[column].isin([True, False, 0, 1]).all():
            raise ValueError(f"Unexpected values found in {column}.")

        df[column] = df[column].astype(int)

    return df.reset_index(drop=True)


# ---------------------------------------------------------
# EVALUATION METRICS
# ---------------------------------------------------------

def evaluate_predictions(
    actual: pd.DataFrame,
    predicted: np.ndarray,
) -> dict:
    results = {}

    for index, target in enumerate(TARGET_COLUMNS):
        y_true = actual[target].to_numpy(dtype=float)
        y_pred = predicted[:, index]

        results[target] = {
            "mae_w": float(mean_absolute_error(y_true, y_pred)),
            "rmse_w": float(np.sqrt(mean_squared_error(y_true, y_pred))),
            "r2": float(r2_score(y_true, y_pred)),
        }

    motor_actual = (
        actual["motor_power_w"].to_numpy(dtype=float) > 0
    ).astype(int)

    motor_predicted = (
        predicted[:, TARGET_COLUMNS.index("motor_power_w")] > 0
    ).astype(int)

    results["motor_on_off"] = {
        "accuracy": float(
            accuracy_score(motor_actual, motor_predicted)
        ),
        "note": "Motor is considered ON when predicted power is greater than 0 W.",
    }

    results["macro_average"] = {
        "mae_w": float(np.mean([
            results[target]["mae_w"] for target in TARGET_COLUMNS
        ])),
        "rmse_w": float(np.mean([
            results[target]["rmse_w"] for target in TARGET_COLUMNS
        ])),
    }

    return results


# ---------------------------------------------------------
# CHRONOLOGICAL EVALUATION
# ---------------------------------------------------------

def chronological_split(df: pd.DataFrame):
    split_index = int(len(df) * 0.8)

    if split_index < MINIMUM_TRAIN_ROWS:
        raise ValueError("Not enough rows for the training portion.")

    if len(df) - split_index < MINIMUM_TEST_ROWS:
        raise ValueError("Not enough rows for the testing portion.")

    train = df.iloc[:split_index].copy()
    test = df.iloc[split_index:].copy()

    if train["recorded_at"].max() >= test["recorded_at"].min():
        raise ValueError("Chronological split boundary is invalid.")

    return train, test


def run_primary_evaluation(train: pd.DataFrame, test: pd.DataFrame):
    results = {}
    final_models = {}
    prediction_columns = {}

    for experiment_name, features in EXPERIMENTS.items():
        print(f"\n========== {experiment_name.upper()} ==========")

        final_models[experiment_name] = {}

        X_train = train[features]
        X_test = test[features]
        y_train = train[TARGET_COLUMNS]
        y_test = test[TARGET_COLUMNS]

        for model_name, prototype in build_models().items():
            model = clone(prototype)
            model.fit(X_train, y_train)

            predictions = np.asarray(model.predict(X_test), dtype=float)

            if predictions.shape != (len(test), len(TARGET_COLUMNS)):
                raise ValueError(
                    f"Unexpected prediction shape from {model_name}: "
                    f"{predictions.shape}"
                )

            metrics = evaluate_predictions(y_test, predictions)

            results[f"{experiment_name}/{model_name}"] = {
                "experiment": experiment_name,
                "model": model_name,
                "features": features,
                "metrics": metrics,
            }

            print(f"\n{model_name}")

            for target in TARGET_COLUMNS:
                metric = metrics[target]
                print(
                    f"  {target}: "
                    f"MAE={metric['mae_w']:.4f} W | "
                    f"RMSE={metric['rmse_w']:.4f} W | "
                    f"R2={metric['r2']:.4f}"
                )

            print(
                "  Motor ON/OFF accuracy: "
                f"{metrics['motor_on_off']['accuracy']:.4f}"
            )

            # Refit a deployment candidate using every eligible row
            # only after the chronological evaluation has completed.
            deployment_model = clone(prototype)
            deployment_model.fit(
                df_features(train, features, test),
                pd.concat([train[TARGET_COLUMNS], test[TARGET_COLUMNS]])
                .reset_index(drop=True),
            )

            final_models[experiment_name][model_name] = deployment_model

            prefix = f"{experiment_name}_{model_name}"

            for index, target in enumerate(TARGET_COLUMNS):
                prediction_columns[f"{prefix}_{target}_predicted"] = (
                    predictions[:, index]
                )

    return results, final_models, prediction_columns


def df_features(train, features, test):
    # The chronological training and test portions are concatenated
    # in their original order for final deployment-model fitting.
    return pd.concat(
        [train[features], test[features]],
        ignore_index=True,
    )


# ---------------------------------------------------------
# VARIABLE-LOAD STRESS TEST
# ---------------------------------------------------------

def run_variable_load_stress_test(
    normal_training: pd.DataFrame,
    variable_loads: pd.DataFrame,
) -> dict:
    if len(variable_loads) < MINIMUM_STRESS_ROWS:
        return {
            "status": "skipped",
            "reason": (
                f"Only {len(variable_loads)} variable-load rows; "
                f"at least {MINIMUM_STRESS_ROWS} are required."
            ),
            "rows": int(len(variable_loads)),
        }

    if len(normal_training) < MINIMUM_TRAIN_ROWS:
        return {
            "status": "skipped",
            "reason": "Insufficient normal-operation training rows.",
            "rows": int(len(variable_loads)),
        }

    results = {}

    for experiment_name, features in EXPERIMENTS.items():
        results[experiment_name] = {}

        for model_name, prototype in build_models().items():
            model = clone(prototype)

            model.fit(
                normal_training[features],
                normal_training[TARGET_COLUMNS],
            )

            predictions = np.asarray(
                model.predict(variable_loads[features]),
                dtype=float,
            )

            results[experiment_name][model_name] = {
                "metrics": evaluate_predictions(
                    variable_loads[TARGET_COLUMNS],
                    predictions,
                ),
            }

    return {
        "status": "evaluated",
        "rows": int(len(variable_loads)),
        "training_source": "normal-operation readings from chronological training portion",
        "test_scenario": "variable_loads",
        "results": results,
        "caveat": (
            "This is a small simulator scenario stress test, not a "
            "representative estimate of real-world generalization."
        ),
    }


# ---------------------------------------------------------
# UNIQUE OUTPUTS
# ---------------------------------------------------------

def write_json_temp(data: dict, directory: Path) -> Path:
    with tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".json.tmp",
        dir=directory,
        delete=False,
        encoding="utf-8",
    ) as temp:
        path = Path(temp.name)
        json.dump(data, temp, indent=2, allow_nan=False)

    return path


def write_csv_temp(data: pd.DataFrame, directory: Path) -> Path:
    with tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".csv.tmp",
        dir=directory,
        delete=False,
        encoding="utf-8",
    ) as temp:
        path = Path(temp.name)

    data.to_csv(path, index=False)
    return path


# ---------------------------------------------------------
# MAIN
# ---------------------------------------------------------

def main() -> None:
    print("SIMULATOR MULTI-OUTPUT TRAINING")
    print("Fetching the latest database snapshot...", flush=True)

    raw = fetch_latest_readings()
    df = validate_and_prepare(raw)

    anomaly_count = int(df["anomaly_active"].sum())

    # Anomaly-active readings are excluded from the primary experiment.
    eligible = df.loc[df["anomaly_active"] == 0].copy()
    eligible = eligible.reset_index(drop=True)

    if len(eligible) < MINIMUM_ROWS:
        raise ValueError(
            f"Only {len(eligible)} non-anomalous readings; "
            f"at least {MINIMUM_ROWS} are required."
        )

    train, test = chronological_split(eligible)

    # Primary chronological evaluation.
    primary_results, final_models, prediction_columns = (
        run_primary_evaluation(train, test)
    )

    # Variable-load evaluation uses models trained only on normal
    # readings from the primary chronological training portion.
    normal_training = train.loc[
        train["scenario"] == "normal"
    ].copy()

    variable_loads = eligible.loc[
        eligible["scenario"] == "variable_loads"
    ].copy()

    stress_results = run_variable_load_stress_test(
        normal_training,
        variable_loads,
    )

    run_id = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%S%fZ"
    )

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    model_path = MODEL_DIR / f"simulator_models_{run_id}.joblib"
    report_path = REPORT_DIR / f"simulator_evaluation_{run_id}.json"
    predictions_path = (
        REPORT_DIR / f"simulator_predictions_{run_id}.csv"
    )

    outputs = [model_path, report_path, predictions_path]

    if any(path.exists() for path in outputs):
        raise FileExistsError(
            "A run output already exists. Refusing to overwrite."
        )

    # Prediction CSV includes identifiers, actual targets and
    # predictions from all six primary evaluation candidates.
    prediction_frame = test[
        ["reading_id", "recorded_at", "scenario", *TARGET_COLUMNS]
    ].copy()

    prediction_frame = prediction_frame.rename(
        columns={
            target: f"{target}_actual"
            for target in TARGET_COLUMNS
        }
    )

    for column, values in prediction_columns.items():
        prediction_frame[column] = values

    report = {
        "run_id": run_id,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "database": EXPECTED_DATABASE,
        "device_id": DEVICE_ID,
        "dataset_id": DATASET_ID,
        "dataset": {
            "total_rows_fetched": int(len(df)),
            "anomaly_active_rows_excluded": anomaly_count,
            "eligible_rows": int(len(eligible)),
            "training_rows": int(len(train)),
            "testing_rows": int(len(test)),
            "timestamp_start_utc": eligible["recorded_at"].min().isoformat(),
            "timestamp_end_utc": eligible["recorded_at"].max().isoformat(),
            "training_end_utc": train["recorded_at"].max().isoformat(),
            "testing_start_utc": test["recorded_at"].min().isoformat(),
            "scenario_distribution": {
                str(key): int(value)
                for key, value in eligible["scenario"].value_counts().items()
            },
        },
        "split": {
            "method": "chronological",
            "training_fraction": 0.8,
            "testing_fraction": 0.2,
            "shuffle": False,
        },
        "experiments": {
            name: {
                "features": features,
                "targets": TARGET_COLUMNS,
            }
            for name, features in EXPERIMENTS.items()
        },
        "primary_evaluation": primary_results,
        "variable_load_stress_test": stress_results,
        "deployment_models": {
            "description": (
                "All six candidates refitted on all eligible non-anomalous "
                "rows after evaluation. Use evaluation metrics from the "
                "chronological holdout, not training-set scores."
            ),
            "experiments": list(EXPERIMENTS),
            "models": list(build_models()),
        },
        "limitations": [
            "All readings are synthetic simulator telemetry.",
            "Anomaly-active readings are excluded from primary training.",
            "Variable-load stress-test sample size may be small.",
            "The chronological test set may not contain every scenario.",
            "UTC timestamps are used for calendar-derived features.",
            "Results do not establish real-hardware performance.",
        ],
    }

    model_bundle = {
        "run_id": run_id,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "database": EXPECTED_DATABASE,
        "device_id": DEVICE_ID,
        "dataset_id": DATASET_ID,
        "experiments": final_models,
        "sensor_features": SENSOR_FEATURES,
        "control_features": CONTROL_FEATURES,
        "target_columns": TARGET_COLUMNS,
        "target_units": "watts",
        "training_rows": int(len(eligible)),
        "training_timestamp_start_utc": eligible["recorded_at"].min().isoformat(),
        "training_timestamp_end_utc": eligible["recorded_at"].max().isoformat(),
        "evaluation_report": str(report_path.relative_to(PROJECT_ROOT)),
    }

    temporary_paths = []

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".joblib.tmp",
            dir=MODEL_DIR,
            delete=False,
        ) as temp:
            model_temp = Path(temp.name)

        temporary_paths.append(model_temp)
        joblib.dump(model_bundle, model_temp)

        report_temp = write_json_temp(report, REPORT_DIR)
        temporary_paths.append(report_temp)

        predictions_temp = write_csv_temp(
            prediction_frame,
            REPORT_DIR,
        )
        temporary_paths.append(predictions_temp)

        if any(path.exists() for path in outputs):
            raise FileExistsError(
                "An output appeared during training. Refusing to overwrite."
            )

        os.replace(model_temp, model_path)
        temporary_paths.remove(model_temp)

        os.replace(report_temp, report_path)
        temporary_paths.remove(report_temp)

        os.replace(predictions_temp, predictions_path)
        temporary_paths.remove(predictions_temp)

    finally:
        for path in temporary_paths:
            if path.exists():
                path.unlink()

    print("\n========== TRAINING COMPLETE ==========")
    print(f"Run ID: {run_id}")
    print(f"Database: {EXPECTED_DATABASE}")
    print(f"Rows fetched: {len(df)}")
    print(f"Anomaly-active rows excluded: {anomaly_count}")
    print(f"Eligible rows: {len(eligible)}")
    print(f"Training rows: {len(train)}")
    print(f"Testing rows: {len(test)}")
    print(f"Variable-load stress-test rows: {len(variable_loads)}")
    print(f"\nModel bundle: {model_path}")
    print(f"Evaluation report: {report_path}")
    print(f"Test predictions: {predictions_path}")


if __name__ == "__main__":
    main()
