from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import TimeSeriesSplit


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = PROJECT_ROOT / "data" / "processed" / "telemetry_features.csv"

FEATURE_COLUMNS = [
    "ambient_temperature_c",
    "light_lux",
    "fan_on",
    "led_on",
]
TARGET_COLUMN = "power_w"
DEVICE_COLUMN = "device_id"
TIME_COLUMN = "elapsed_seconds"
N_SPLITS = 5


def main() -> None:
    if not DATA_PATH.is_file():
        raise FileNotFoundError(f"Processed dataset not found: {DATA_PATH}")

    df = pd.read_csv(DATA_PATH)

    required = [
        DEVICE_COLUMN,
        TIME_COLUMN,
        *FEATURE_COLUMNS,
        TARGET_COLUMN,
    ]
    missing = sorted(set(required) - set(df.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    if df[required].isna().any().any():
        raise ValueError("Required columns contain missing values.")

    if df[DEVICE_COLUMN].nunique() < 1:
        raise ValueError("At least one device is required.")

    results = []

    for device_id, device_df in df.groupby(DEVICE_COLUMN, sort=True):
        device_df = device_df.sort_values(TIME_COLUMN).reset_index(drop=True)

        if device_df[TIME_COLUMN].duplicated().any():
            raise ValueError(f"Duplicate timestamps found for {device_id}.")

        if not device_df[TIME_COLUMN].is_monotonic_increasing:
            raise ValueError(f"Timeline is not chronological for {device_id}.")

        if len(device_df) <= N_SPLITS:
            raise ValueError(
                f"{device_id} needs more than {N_SPLITS} readings."
            )

        splitter = TimeSeriesSplit(n_splits=N_SPLITS)

        for fold, (train_idx, test_idx) in enumerate(
            splitter.split(device_df), start=1
        ):
            train_df = device_df.iloc[train_idx]
            test_df = device_df.iloc[test_idx]

            model = LinearRegression()
            model.fit(train_df[FEATURE_COLUMNS], train_df[TARGET_COLUMN])
            predictions = model.predict(test_df[FEATURE_COLUMNS])
            actual = test_df[TARGET_COLUMN].to_numpy()

            results.append(
                {
                    "device": device_id,
                    "fold": fold,
                    "train_rows": len(train_df),
                    "test_rows": len(test_df),
                    "MAE_W": mean_absolute_error(actual, predictions),
                    "RMSE_W": np.sqrt(
                        mean_squared_error(actual, predictions)
                    ),
                    "R2": r2_score(actual, predictions),
                }
            )

    results_df = pd.DataFrame(results)

    print("Per-device expanding-window power model evaluation")
    print(f"Dataset: {DATA_PATH}")
    print(f"Features: {FEATURE_COLUMNS}")
    print(f"Validation folds per device: {N_SPLITS}")
    print("\nMEAN METRICS BY DEVICE")
    print(
        results_df.groupby("device")[["MAE_W", "RMSE_W", "R2"]]
        .mean()
        .round(4)
        .to_string()
    )

    print("\nMEAN METRICS ACROSS DEVICES AND FOLDS")
    print(
        results_df[["MAE_W", "RMSE_W", "R2"]]
        .mean()
        .round(4)
        .to_string()
    )

    print("\nPER-FOLD RESULTS")
    print(results_df.round(4).to_string(index=False))

    print(
        "\nNote: Results use synthetic telemetry and do not establish "
        "real-hardware performance. No files or database records were changed."
    )


if __name__ == "__main__":
    main()
