from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
INPUT_PATH = PROJECT_ROOT / "data" / "sample" / "synthetic_telemetry_elapsed.csv"
OUTPUT_PATH = PROJECT_ROOT / "data" / "processed" / "telemetry_features.csv"

REQUIRED_COLUMNS = [
    "elapsed_seconds",
    "device_id",
    "ambient_temperature_c",
    "humidity_pct",
    "light_lux",
    "fan_on",
    "led_on",
    "operating_state",
    "power_w",
    "energy_wh",
]

FEATURE_COLUMNS = [
    "elapsed_seconds",
    "ambient_temperature_c",
    "humidity_pct",
    "light_lux",
    "fan_on",
    "led_on",
]

TARGET_COLUMN = "power_w"


def main() -> None:
    if not INPUT_PATH.exists():
        raise FileNotFoundError(f"Input dataset not found: {INPUT_PATH}")

    if OUTPUT_PATH.exists():
        raise FileExistsError(
            f"Refusing to overwrite existing processed data: {OUTPUT_PATH}"
        )

    df = pd.read_csv(INPUT_PATH)

    missing = sorted(set(REQUIRED_COLUMNS) - set(df.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    if df.empty:
        raise ValueError("Input dataset is empty.")

    if df[REQUIRED_COLUMNS].isna().any().any():
        raise ValueError("Input dataset contains missing values.")

    if df.duplicated().any():
        raise ValueError("Input dataset contains duplicate rows.")

    if not df["elapsed_seconds"].is_monotonic_increasing:
        raise ValueError("Elapsed time must be in increasing order.")

    if not df["fan_on"].isin([0, 1]).all():
        raise ValueError("fan_on must contain only 0 or 1.")

    if not df["led_on"].isin([0, 1]).all():
        raise ValueError("led_on must contain only 0 or 1.")

    if not df[TARGET_COLUMN].ge(0).all():
        raise ValueError("Power target contains negative values.")

    output = df[["elapsed_seconds", "device_id", *FEATURE_COLUMNS[1:], TARGET_COLUMN, "energy_wh"]].copy()

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(OUTPUT_PATH, index=False)

    print("Preprocessing completed successfully.")
    print(f"Input rows: {len(df)}")
    print(f"Feature columns: {FEATURE_COLUMNS}")
    print(f"Target column: {TARGET_COLUMN}")
    print(f"Processed dataset: {OUTPUT_PATH}")
    print("\nPreview:")
    print(output.head().to_string(index=False))


if __name__ == "__main__":
    main()
