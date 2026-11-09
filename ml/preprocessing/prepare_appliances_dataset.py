from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data/raw/public/energydata_complete.csv"
OUTPUT_DIR = ROOT / "data/processed"
OUTPUT = OUTPUT_DIR / "appliances_energy_processed.csv"
REPORT = OUTPUT_DIR / "appliances_energy_report.json"

def main():
    if not SOURCE.exists():
        raise FileNotFoundError(f"Dataset not found: {SOURCE}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(SOURCE)
    original_rows, original_columns = df.shape

    required = {"date", "Appliances", "lights"}
    missing_columns = required - set(df.columns)
    if missing_columns:
        raise ValueError(f"Missing required columns: {sorted(missing_columns)}")

    df["date"] = pd.to_datetime(df["date"], errors="coerce")

    if df["date"].isna().any():
        raise ValueError("Invalid or missing timestamps found.")

    df = df.sort_values("date").reset_index(drop=True)

    duplicate_timestamps = int(df["date"].duplicated().sum())
    missing_cells = int(df.isna().sum().sum())

    if missing_cells:
        raise ValueError(
            f"Found {missing_cells} missing cells. "
            "Review them before preprocessing."
        )

    if (df["Appliances"] < 0).any() or (df["lights"] < 0).any():
        raise ValueError("Negative energy-use measurements found.")

    # Time-based features for later ML experiments.
    df["hour"] = df["date"].dt.hour
    df["day_of_week"] = df["date"].dt.dayofweek
    df["month"] = df["date"].dt.month
    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)

    df.to_csv(OUTPUT, index=False, date_format="%Y-%m-%d %H:%M:%S")

    report = {
        "dataset": "UCI Appliances Energy Prediction",
        "source_file": str(SOURCE.relative_to(ROOT)),
        "processed_file": str(OUTPUT.relative_to(ROOT)),
        "original_rows": original_rows,
        "original_columns": original_columns,
        "processed_rows": len(df),
        "processed_columns": len(df.columns),
        "missing_cells": missing_cells,
        "duplicate_timestamps": duplicate_timestamps,
        "start_timestamp": str(df["date"].min()),
        "end_timestamp": str(df["date"].max()),
        "target_column": "Appliances",
        "additional_time_features": [
            "hour", "day_of_week", "month", "is_weekend"
        ],
        "notes": [
            "Original CSV preserved unchanged.",
            "Appliances and lights are source power measurements in watts.",
            "rv1 and rv2 are retained but should generally be excluded from model features.",
            "This dataset does not provide all planned ESP32 telemetry fields."
        ]
    }

    REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("PREPROCESSING PASSED")
    print(f"Original rows: {original_rows}")
    print(f"Processed shape: {df.shape}")
    print(f"Duplicate timestamps: {duplicate_timestamps}")
    print(f"Missing cells: {missing_cells}")
    print(f"Date range: {df['date'].min()} to {df['date'].max()}")
    print(f"Processed dataset: {OUTPUT}")
    print(f"Report: {REPORT}")

if __name__ == "__main__":
    main()
