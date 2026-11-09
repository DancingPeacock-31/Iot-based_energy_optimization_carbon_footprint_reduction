from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = PROJECT_ROOT / "data" / "processed" / "telemetry_features.csv"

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
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Processed dataset not found: {DATA_PATH}")

    df = pd.read_csv(DATA_PATH)

    required = FEATURE_COLUMNS + [TARGET_COLUMN]
    missing = sorted(set(required) - set(df.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    if len(df) < 10:
        raise ValueError("At least 10 readings are required.")

    if df[required].isna().any().any():
        raise ValueError("Features or target contain missing values.")

    # Preserve chronological order: earlier readings train the model;
    # the final 20% are held out for evaluation.
    split_index = int(len(df) * 0.8)
    train_df = df.iloc[:split_index]
    test_df = df.iloc[split_index:]

    X_train = train_df[FEATURE_COLUMNS]
    y_train = train_df[TARGET_COLUMN]
    X_test = test_df[FEATURE_COLUMNS]
    y_test = test_df[TARGET_COLUMN]

    model = LinearRegression()
    model.fit(X_train, y_train)
    predictions = model.predict(X_test)

    mae = mean_absolute_error(y_test, predictions)
    rmse = np.sqrt(mean_squared_error(y_test, predictions))
    r2 = r2_score(y_test, predictions)

    print("Baseline power regression completed.")
    print(f"Dataset: {DATA_PATH}")
    print(f"Training rows: {len(train_df)}")
    print(f"Testing rows: {len(test_df)}")
    print(f"Features: {FEATURE_COLUMNS}")
    print(f"Target: {TARGET_COLUMN}")
    print(f"MAE:  {mae:.4f} W")
    print(f"RMSE: {rmse:.4f} W")
    print(f"R²:   {r2:.4f}")
    print("\nFirst 10 test predictions:")
    print(
        pd.DataFrame(
            {
                "actual_power_w": y_test.iloc[:10].to_numpy(),
                "predicted_power_w": predictions[:10].round(3),
            }
        ).to_string(index=False)
    )
    print(
        "\nNote: This is a baseline trained on synthetic data, "
        "not validated real-device performance."
    )


if __name__ == "__main__":
    main()
