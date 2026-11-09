from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "processed" / "telemetry_features.csv"
OUTPUT_PATH = ROOT / "data" / "processed" / "power_model_evaluation.csv"

FEATURES = [
    "elapsed_seconds",
    "ambient_temperature_c",
    "humidity_pct",
    "light_lux",
    "fan_on",
    "led_on",
]
TARGET = "power_w"


def main() -> None:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")
    if OUTPUT_PATH.exists():
        raise FileExistsError(f"Refusing to overwrite: {OUTPUT_PATH}")

    df = pd.read_csv(DATA_PATH)
    required = FEATURES + [TARGET]
    missing = sorted(set(required) - set(df.columns))
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    if df[required].isna().any().any():
        raise ValueError("Features or target contain missing values.")
    if len(df) < 10:
        raise ValueError("At least 10 readings are required.")
    if not df["elapsed_seconds"].is_monotonic_increasing:
        raise ValueError("Readings must be in chronological order.")

    split = int(len(df) * 0.8)
    train, test = df.iloc[:split], df.iloc[split:]

    model = LinearRegression()
    model.fit(train[FEATURES], train[TARGET])
    predicted = model.predict(test[FEATURES])
    actual = test[TARGET].to_numpy()

    results = pd.DataFrame({
        "elapsed_seconds": test["elapsed_seconds"].to_numpy(),
        "actual_power_w": actual,
        "predicted_power_w": predicted,
        "residual_w": actual - predicted,
        "absolute_error_w": np.abs(actual - predicted),
    })

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    results.to_csv(OUTPUT_PATH, index=False)

    print("Power model evaluation completed.")
    print(f"Training rows: {len(train)}")
    print(f"Testing rows: {len(test)}")
    print(f"MAE:  {mean_absolute_error(actual, predicted):.4f} W")
    print(f"RMSE: {np.sqrt(mean_squared_error(actual, predicted)):.4f} W")
    print(f"R²:   {r2_score(actual, predicted):.4f}")
    print(f"Saved predictions and residuals: {OUTPUT_PATH}")
    print("\nPreview:")
    print(results.head(10).round(4).to_string(index=False))


if __name__ == "__main__":
    main()
