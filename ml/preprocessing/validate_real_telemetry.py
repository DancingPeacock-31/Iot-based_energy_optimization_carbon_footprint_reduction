import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "data" / "schemas" / "real_telemetry_schema.json"


def main() -> int:
    if len(sys.argv) != 2:
        print(
            "Usage: python ../ml/preprocessing/validate_real_telemetry.py "
            "<path-to-csv>"
        )
        return 2

    csv_path = Path(sys.argv[1]).expanduser().resolve()

    if not csv_path.is_file():
        print(f"ERROR: CSV file not found: {csv_path}")
        return 2

    if not SCHEMA_PATH.is_file():
        print(f"ERROR: Schema file not found: {SCHEMA_PATH}")
        return 2

    schema = json.loads(SCHEMA_PATH.read_text())
    fields = schema["fields"]
    expected_columns = list(fields)

    try:
        df = pd.read_csv(csv_path)
    except Exception as exc:
        print(f"ERROR: Unable to read CSV: {exc}")
        return 2

    errors = []

    missing_columns = [c for c in expected_columns if c not in df.columns]
    extra_columns = [c for c in df.columns if c not in expected_columns]

    if missing_columns:
        errors.append(f"Missing columns: {missing_columns}")
    if extra_columns:
        errors.append(f"Unexpected columns: {extra_columns}")
    if df.empty:
        errors.append("CSV contains no data rows")

    if missing_columns or extra_columns or df.empty:
        for error in errors:
            print(f"FAIL: {error}")
        return 1

    if df["device_id"].isna().any() or df["device_id"].astype(str).str.strip().eq("").any():
        errors.append("device_id must not be empty")

    if not fields["operating_state"].get("nullable", False):
        if df["operating_state"].isna().any() or df["operating_state"].astype(str).str.strip().eq("").any():
            errors.append("operating_state must not be empty")

    numeric_columns = [
        name for name, spec in fields.items()
        if spec["type"] in ("number", "integer")
    ]

    for column in numeric_columns:
        converted = pd.to_numeric(df[column], errors="coerce")
        invalid_text = df[column].notna() & converted.isna()
        if invalid_text.any():
            errors.append(f"{column} contains non-numeric values")

        values = converted.dropna().to_numpy(dtype=float)
        if not np.isfinite(values).all():
            errors.append(f"{column} contains non-finite values")

    nullable_numeric = [
        "ambient_temperature_c", "humidity_pct", "light_lux",
        "pir_motion", "bus_voltage_v", "current_ma",
        "power_w", "energy_wh", "fan_on", "led_on"
    ]

    for column in ("pir_motion", "fan_on", "led_on"):
        values = pd.to_numeric(df[column], errors="coerce").dropna()
        if not values.isin([0, 1]).all():
            errors.append(f"{column} must contain only 0 or 1")

    for column in ("humidity_pct",):
        values = pd.to_numeric(df[column], errors="coerce").dropna()
        if not values.between(0, 100).all():
            errors.append(f"{column} must be between 0 and 100")

    for column in ("light_lux", "bus_voltage_v", "current_ma", "power_w", "energy_wh"):
        values = pd.to_numeric(df[column], errors="coerce").dropna()
        if (values < 0).any():
            errors.append(f"{column} contains negative values")

    elapsed = pd.to_numeric(df["elapsed_seconds"], errors="coerce")
    if elapsed.isna().any():
        errors.append("elapsed_seconds must not be missing")
    else:
        if (elapsed < 0).any():
            errors.append("elapsed_seconds cannot be negative")
        if not elapsed.is_monotonic_increasing:
            errors.append(
                "elapsed_seconds must be non-decreasing throughout this CSV; split data at device reboots before validation"
            )

    if errors:
        print(f"VALIDATION FAILED: {csv_path.name}")
        for error in errors:
            print(f"- {error}")
        return 1

    print(f"VALIDATION PASSED: {csv_path.name}")
    print(f"Rows: {len(df)}")
    print(f"Columns: {len(df.columns)}")
    print(f"Device IDs: {df['device_id'].nunique()}")
    print(f"Missing sensor cells: {int(df[nullable_numeric].isna().sum().sum())}")
    print(
        "Elapsed seconds:",
        f"{elapsed.iloc[0]:g} to {elapsed.iloc[-1]:g}"
    )
    print("Input file was read only; no data was changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
