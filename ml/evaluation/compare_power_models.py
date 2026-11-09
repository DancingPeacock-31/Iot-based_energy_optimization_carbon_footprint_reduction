from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import TimeSeriesSplit


ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "processed" / "telemetry_features.csv"
STATE_PATH = ROOT / "data" / "sample" / "synthetic_telemetry_elapsed.csv"

FEATURES = [
    "elapsed_seconds",
    "ambient_temperature_c",
    "humidity_pct",
    "light_lux",
    "fan_on",
    "led_on",
]
TARGET = "power_w"
N_SPLITS = 5


def main() -> None:
    if not DATA_PATH.is_file():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")

    df = pd.read_csv(DATA_PATH)
    if not STATE_PATH.is_file():
        raise FileNotFoundError(f"Diagnostic state data not found: {STATE_PATH}")
    states = pd.read_csv(STATE_PATH)
    if len(states) != len(df) or not states["elapsed_seconds"].equals(df["elapsed_seconds"]):
        raise ValueError("Original and processed rows are not aligned; refusing fold diagnostics.")
    if not {"operating_state", "fan_on", "led_on"}.issubset(states.columns):
        raise ValueError("Original dataset lacks operating-state or activation columns.")
    required = FEATURES + [TARGET]

    missing = sorted(set(required) - set(df.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    if df[required].isna().any().any():
        raise ValueError("Required features or target contain missing values.")
    if len(df) < 10:
        raise ValueError("At least 10 readings are required.")
    if not df["elapsed_seconds"].is_monotonic_increasing:
        raise ValueError("Readings must be in chronological order.")

    models = {
        "Linear Regression": lambda: LinearRegression(),
        "Random Forest (default)": lambda: RandomForestRegressor(
            n_estimators=200,
            random_state=42,
            n_jobs=-1,
        ),
        "Random Forest (depth=5)": lambda: RandomForestRegressor(
            n_estimators=200,
            max_depth=5,
            random_state=42,
            n_jobs=-1,
        ),
    }

    splitter = TimeSeriesSplit(n_splits=N_SPLITS)
    rows = []
    print("Fold-level operating-state coverage (diagnostic only; not model inputs):")
    for fold, (train_idx, test_idx) in enumerate(splitter.split(df[FEATURES]), start=1):
        train_states = states.iloc[train_idx]
        test_states = states.iloc[test_idx]
        train_counts = train_states["operating_state"].value_counts().to_dict()
        test_counts = test_states["operating_state"].value_counts().to_dict()
        unseen = sorted(set(test_counts) - set(train_counts))
        print(f"Fold {fold}: train states={train_counts}; test states={test_counts}")
        print(f"  Unseen test states: {unseen if unseen else "None"}")
        print(f"  Fan ON: train={int(train_states['fan_on'].sum())}, test={int(test_states['fan_on'].sum())}; LED ON: train={int(train_states['led_on'].sum())}, test={int(test_states['led_on'].sum())}")
    print()
    rows = []

    for fold, (train_idx, test_idx) in enumerate(
        splitter.split(df[FEATURES]), start=1
    ):
        train = df.iloc[train_idx]
        test = df.iloc[test_idx]

        for model_name, make_model in models.items():
            model = make_model()
            model.fit(train[FEATURES], train[TARGET])
            predicted = model.predict(test[FEATURES])
            actual = test[TARGET].to_numpy()

            rows.append(
                {
                    "fold": fold,
                    "model": model_name,
                    "train_rows": len(train),
                    "test_rows": len(test),
                    "mae_w": mean_absolute_error(actual, predicted),
                    "rmse_w": np.sqrt(
                        mean_squared_error(actual, predicted)
                    ),
                    "r2": r2_score(actual, predicted),
                }
            )

    results = pd.DataFrame(rows)
    summary = (
        results.groupby("model", sort=False)
        .agg(
            mean_mae_w=("mae_w", "mean"),
            std_mae_w=("mae_w", "std"),
            mean_rmse_w=("rmse_w", "mean"),
            std_rmse_w=("rmse_w", "std"),
            mean_r2=("r2", "mean"),
            std_r2=("r2", "std"),
        )
        .reset_index()
        .sort_values("mean_mae_w")
    )

    print("Chronological time-series cross-validation")
    print(f"Dataset: {DATA_PATH}")
    print(f"Rows: {len(df)} | Folds: {N_SPLITS}")
    print("\nPer-fold results:")
    print(results.round(4).to_string(index=False))
    print("\nSummary (lower MAE/RMSE is better; higher R² is better):")
    print(summary.round(4).to_string(index=False))
    print(
        "\nNote: results use synthetic telemetry and do not establish "
        "real-device performance. Model selection should consider all "
        "folds and operating-state coverage, not only the mean score."
    )


if __name__ == "__main__":
    main()
