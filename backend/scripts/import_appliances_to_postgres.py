import sys
from pathlib import Path

# Add the backend directory to Python's module search path
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

import pandas as pd
from sqlalchemy import text

from app.core.database import engine

import json
from pathlib import Path

import pandas as pd
from sqlalchemy import text

from app.core.database import engine

ROOT = Path(__file__).resolve().parents[2]
CSV_PATH = ROOT / "data" / "processed" / "appliances_energy_processed.csv"

DATASET_NAME = "UCI Appliances Energy Prediction"
SOURCE_URL = (
    "https://archive.ics.uci.edu/dataset/374/"
    "appliances+energy+prediction"
)
EXPECTED_ROWS = 19_735
BATCH_SIZE = 500

INSERT_READING = text("""
    INSERT INTO public.sensor_readings (
        dataset_id,
        recorded_at,
        data_source,
        power_w,
        original_record
    )
    VALUES (
        :dataset_id,
        :recorded_at,
        'public',
        :power_w,
        CAST(:original_record AS jsonb)
    )
""")


def json_safe(value):
    """Convert pandas/numpy values to JSON-compatible Python values."""
    if value is None or pd.isna(value):
        return None

    if hasattr(value, "isoformat"):
        return value.isoformat()

    if hasattr(value, "item"):
        return value.item()

    return value


def main():
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"Processed CSV not found: {CSV_PATH}")

    df = pd.read_csv(CSV_PATH)

    required = {"date", "Appliances", "lights"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"CSV is missing required columns: {sorted(missing)}")

    if df.empty:
        raise ValueError("CSV contains no readings.")

    df["date"] = pd.to_datetime(df["date"], errors="raise")

    if df["date"].isna().any():
        raise ValueError("CSV contains missing timestamps.")

    if df["date"].duplicated().any():
        raise ValueError("Duplicate timestamps found in CSV; import stopped.")

    if df["Appliances"].isna().any():
        raise ValueError("Appliances contains missing values; import stopped.")

    if (df["Appliances"] < 0).any():
        raise ValueError("Negative appliance power found; import stopped.")

    print(f"CSV: {CSV_PATH}")
    print(f"Rows to import: {len(df):,}")
    print("Checking database and importing in batches...")

    with engine.begin() as conn:
        existing = conn.execute(
            text("""
                SELECT dataset_id
                FROM public.datasets
                WHERE name = :name AND source_url = :url
                ORDER BY dataset_id
                LIMIT 1
            """),
            {"name": DATASET_NAME, "url": SOURCE_URL},
        ).scalar_one_or_none()

        if existing is None:
            dataset_id = conn.execute(
                text("""
                    INSERT INTO public.datasets (
                        name,
                        source_url,
                        source_organization,
                        license_name,
                        data_type,
                        file_path,
                        description,
                        downloaded_at
                    )
                    VALUES (
                        :name,
                        :url,
                        'UCI Machine Learning Repository',
                        'CC BY 4.0',
                        'public',
                        :file_path,
                        :description,
                        now()
                    )
                    RETURNING dataset_id
                """),
                {
                    "name": DATASET_NAME,
                    "url": SOURCE_URL,
                    "file_path": str(
                        CSV_PATH.relative_to(ROOT)
                    ),
                    "description": (
                        "Public appliance-energy dataset with "
                        "10-minute observations. Appliances and lights "
                        "are power measurements in watts. Other source "
                        "fields and engineered features are preserved "
                        "in original_record. Hardware-only fields not "
                        "present in the source are left NULL."
                    ),
                },
            ).scalar_one()
        else:
            dataset_id = existing

        existing_count = conn.execute(
            text("""
                SELECT COUNT(*)
                FROM public.sensor_readings
                WHERE dataset_id = :dataset_id
                  AND data_source = 'public'
            """),
            {"dataset_id": dataset_id},
        ).scalar_one()

        if existing_count:
            if existing_count == len(df):
                print(
                    f"Import skipped: dataset {dataset_id} already has "
                    f"{existing_count:,} public readings."
                )
                return

            raise RuntimeError(
                f"Found {existing_count:,} existing readings for dataset "
                f"{dataset_id}, but CSV has {len(df):,}. "
                "Import stopped to prevent duplicates. Inspect the "
                "existing rows before deciding how to proceed."
            )

        for start in range(0, len(df), BATCH_SIZE):
            batch_df = df.iloc[start : start + BATCH_SIZE]
            records = []

            for row in batch_df.to_dict(orient="records"):
                timestamp = pd.Timestamp(row["date"])

                # Source timestamps have no timezone information.
                # UTC is used as a consistent storage convention;
                # it is not a claim about the original local timezone.
                if timestamp.tzinfo is None:
                    timestamp = timestamp.tz_localize("UTC")
                else:
                    timestamp = timestamp.tz_convert("UTC")

                power = float(row["Appliances"])

                original_record = {
                    key: json_safe(value)
                    for key, value in row.items()
                }

                records.append({
                    "dataset_id": dataset_id,
                    "recorded_at": timestamp.to_pydatetime(),
                    "power_w": power,
                    "original_record": json.dumps(
                        original_record,
                        allow_nan=False,
                    ),
                })

            conn.execute(INSERT_READING, records)

            completed = min(start + len(records), len(df))
            print(f"Inserted {completed:,} / {len(df):,} readings")

    print("\nImport completed successfully!")
    print(f"Dataset ID: {dataset_id}")
    print(f"Readings imported: {len(df):,}")


if __name__ == "__main__":
    main()

