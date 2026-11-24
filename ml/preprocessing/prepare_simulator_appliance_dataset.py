from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import text


PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"

DEVICE_ID = 4
DATASET_ID = 4
EXPECTED_DATABASE = "iot_energy_db"

OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_PATH = OUTPUT_DIR / "simulator_appliance_power.csv"
REPORT_PATH = OUTPUT_DIR / "simulator_appliance_power_report.json"

load_dotenv(BACKEND_DIR / ".env")
sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import engine  # noqa: E402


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


REQUIRED_COLUMNS = [
    "reading_id",
    "dataset_id",
    "device_id",
    "recorded_at",
    "data_source",
    "voltage_v",
    "current_a",
    "temperature_c",
    "humidity_pct",
    "pressure_hpa",
    "light_lux",
    "occupancy",
    "fan_pwm_pct",
    "led_level_pct",
    "motor_state",
    "heater_power_pct",
    "scenario",
    "anomaly_active",
    "fan_power_w",
    "led_power_w",
    "motor_power_w",
    "heater_power_w",
]

NUMERIC_COLUMNS = [
    "voltage_v",
    "current_a",
    "temperature_c",
    "humidity_pct",
    "pressure_hpa",
    "light_lux",
    "fan_pwm_pct",
    "led_level_pct",
    "heater_power_pct",
    "fan_power_w",
    "led_power_w",
    "motor_power_w",
    "heater_power_w",
]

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


def validate_dataset(df: pd.DataFrame) -> None:
    if df.empty:
        raise ValueError("No simulator readings were found.")

    if len(df) < 10:
        raise ValueError(
            f"Only {len(df)} readings found. At least 10 are required."
        )

    missing_columns = sorted(set(REQUIRED_COLUMNS) - set(df.columns))
    if missing_columns:
        raise ValueError(f"Missing columns: {missing_columns}")

    missing_cells = int(df[REQUIRED_COLUMNS].isna().sum().sum())
    if missing_cells:
        missing = df[REQUIRED_COLUMNS].isna().sum()
        missing = missing[missing > 0].to_dict()
        raise ValueError(f"Missing values detected: {missing}")

    if df["reading_id"].duplicated().any():
        raise ValueError("Duplicate reading IDs detected.")

    if not df["recorded_at"].is_monotonic_increasing:
        raise ValueError("Readings are not in chronological order.")

    if not df["data_source"].eq("synthetic").all():
        raise ValueError("Unexpected non-synthetic data source found.")

    for column in NUMERIC_COLUMNS:
        df[column] = pd.to_numeric(df[column], errors="raise")

        if not df[column].map(
            lambda value: pd.notna(value) and abs(value) != float("inf")
        ).all():
            raise ValueError(f"Invalid numeric values in {column}.")

    nonnegative_columns = [
        "voltage_v",
        "current_a",
        "light_lux",
        *TARGET_COLUMNS,
    ]

    for column in nonnegative_columns:
        if not df[column].ge(0).all():
            raise ValueError(f"Negative values found in {column}.")

    percentage_columns = [
        "fan_pwm_pct",
        "led_level_pct",
        "heater_power_pct",
        "humidity_pct",
    ]

    for column in percentage_columns:
        if not df[column].between(0, 100).all():
            raise ValueError(f"Values outside 0–100 found in {column}.")

    for column in ["occupancy", "motor_state", "anomaly_active"]:
        if not df[column].isin([True, False, 0, 1]).all():
            raise ValueError(f"Unexpected values found in {column}.")


def main() -> None:
    if OUTPUT_PATH.exists() or REPORT_PATH.exists():
        raise FileExistsError(
            "Refusing to overwrite an existing output. "
            f"CSV exists: {OUTPUT_PATH.exists()}; "
            f"report exists: {REPORT_PATH.exists()}."
        )

    if not (BACKEND_DIR / ".env").exists():
        raise FileNotFoundError(
            f"Backend environment file not found: {BACKEND_DIR / '.env'}"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with engine.connect() as connection:
        transaction = connection.begin()

        try:
            connection.execute(text("SET TRANSACTION READ ONLY"))

            database_name = connection.execute(
                text("SELECT current_database()")
            ).scalar_one()

            if database_name != EXPECTED_DATABASE:
                raise RuntimeError(
                    f"Wrong database: {database_name}. "
                    f"Expected: {EXPECTED_DATABASE}."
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

    df["recorded_at"] = pd.to_datetime(df["recorded_at"])

    validate_dataset(df)

    # Time-derived features.
    df["hour"] = df["recorded_at"].dt.hour
    df["day_of_week"] = df["recorded_at"].dt.dayofweek
    df["month"] = df["recorded_at"].dt.month
    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)

    # Explicit export columns. Combined power_w and energy_wh are
    # deliberately excluded from model inputs to avoid target leakage.
    export_columns = [
        "reading_id",
        "dataset_id",
        "device_id",
        "recorded_at",
        "data_source",
        "scenario",
        "anomaly_active",
        *SENSOR_FEATURES,
        *CONTROL_FEATURES,
        *TARGET_COLUMNS,
    ]

    output = df[export_columns].copy()

    report = {
        "dataset": "IoT simulator four-appliance power dataset",
        "database": EXPECTED_DATABASE,
        "device_id": DEVICE_ID,
        "dataset_id": DATASET_ID,
        "rows": int(len(output)),
        "columns": list(output.columns),
        "timestamp_start": str(output["recorded_at"].min()),
        "timestamp_end": str(output["recorded_at"].max()),
        "missing_cells": int(output.isna().sum().sum()),
        "duplicate_reading_ids": int(
            output["reading_id"].duplicated().sum()
        ),
        "scenario_distribution": {
            str(key): int(value)
            for key, value in output["scenario"].value_counts().items()
        },
        "anomaly_distribution": {
            str(key): int(value)
            for key, value in output["anomaly_active"].value_counts().items()
        },
        "sensor_features": SENSOR_FEATURES,
        "actuator_control_features": CONTROL_FEATURES,
        "target_columns": TARGET_COLUMNS,
        "target_statistics": {
            column: {
                "minimum_w": float(output[column].min()),
                "mean_w": float(output[column].mean()),
                "maximum_w": float(output[column].max()),
                "distinct_values": int(output[column].nunique()),
            }
            for column in TARGET_COLUMNS
        },
        "excluded_from_features": [
            "power_w",
            "energy_wh",
        ],
        "notes": [
            "Read-only extraction from the simulator telemetry database.",
            "Original database records are not modified.",
            "Targets are individual appliance powers in watts.",
            "Chronological ordering is preserved.",
            "Sensor-only and control-aware feature sets are retained "
            "for separate experiments.",
            "This is synthetic simulator data, not real hardware validation.",
        ],
    }

    csv_temp = None
    report_temp = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".csv.tmp",
            dir=OUTPUT_DIR,
            delete=False,
            encoding="utf-8",
        ) as temp:
            csv_temp = Path(temp.name)

        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".json.tmp",
            dir=OUTPUT_DIR,
            delete=False,
            encoding="utf-8",
        ) as temp:
            report_temp = Path(temp.name)

        output.to_csv(csv_temp, index=False)
        report_temp.write_text(
            json.dumps(report, indent=2),
            encoding="utf-8",
        )

        # Check again immediately before publishing the new files.
        if OUTPUT_PATH.exists() or REPORT_PATH.exists():
            raise FileExistsError(
                "An output appeared during preparation. "
                "Refusing to overwrite it."
            )

        os.replace(csv_temp, OUTPUT_PATH)
        csv_temp = None

        os.replace(report_temp, REPORT_PATH)
        report_temp = None

    finally:
        for temporary_path in [csv_temp, report_temp]:
            if temporary_path and temporary_path.exists():
                temporary_path.unlink()

    print("\nSIMULATOR DATASET PREPARATION PASSED")
    print(f"Database: {EXPECTED_DATABASE}")
    print(f"Device ID: {DEVICE_ID}")
    print(f"Dataset ID: {DATASET_ID}")
    print(f"Rows exported: {len(output)}")
    print(f"Columns exported: {len(output.columns)}")
    print(f"Date range: {output['recorded_at'].min()} to "
          f"{output['recorded_at'].max()}")
    print(f"CSV: {OUTPUT_PATH}")
    print(f"Report: {REPORT_PATH}")

    print("\nSCENARIO DISTRIBUTION")
    print(output["scenario"].value_counts().to_string())

    print("\nTARGET PREVIEW")
    print(output[TARGET_COLUMNS].head().to_string(index=False))


if __name__ == "__main__":
    main()
