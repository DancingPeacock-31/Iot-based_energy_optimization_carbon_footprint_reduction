from pathlib import Path
import json

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data/processed/appliances_energy_processed.csv"
OUTPUT_PATH = ROOT / "ml/reports/power_baseline_comparison.json"

TARGET = "Appliances"
FEATURES = ["lag_1", "lag_2", "lag_3", "hour", "day_of_week"]


def calculate_metrics(actual, predicted):
    return {
        "error_mae_w": float(mean_absolute_error(actual, predicted)),
        "large_error_penalty_rmse_w": float(
            np.sqrt(mean_squared_error(actual, predicted))
        ),
        "explained_variation_r2": float(r2_score(actual, predicted)),
    }


def main():
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")

    df = pd.read_csv(DATA_PATH, parse_dates=["date"])
    df = df.sort_values("date").reset_index(drop=True)

    required = [TARGET, "date"]
    missing = sorted(set(required) - set(df.columns))
    if missing:
        raise ValueError(f"Missing columns: {missing}")

    df["lag_1"] = df[TARGET].shift(1)
    df["lag_2"] = df[TARGET].shift(2)
    df["lag_3"] = df[TARGET].shift(3)
    df["hour"] = df["date"].dt.hour
    df["day_of_week"] = df["date"].dt.day_of_week
    df = df.dropna(subset=FEATURES + [TARGET]).reset_index(drop=True)

    split = int(len(df) * 0.8)
    train = df.iloc[:split]
    test = df.iloc[split:]

    X_train, y_train = train[FEATURES], train[TARGET]
    X_test, y_test = test[FEATURES], test[TARGET]

    results = []

    # Baseline: predict the next reading using the latest observed reading.
    persistence_prediction = X_test["lag_1"].to_numpy()
    results.append({
        "model": "Persistence",
        **calculate_metrics(y_test, persistence_prediction),
        "training_rows": len(train),
        "testing_rows": len(test),
    })

    models = {
        "Lag Linear Regression": Pipeline([
            ("scaler", StandardScaler()),
            ("model", LinearRegression()),
        ]),
        "Decision Tree": DecisionTreeRegressor(
            max_depth=12, min_samples_leaf=10, random_state=42
        ),
        "Random Forest": RandomForestRegressor(
            n_estimators=200,
            max_depth=16,
            min_samples_leaf=5,
            n_jobs=-1,
            random_state=42,
        ),
        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=150,
            learning_rate=0.05,
            max_depth=3,
            random_state=42,
        ),
    }

    for name, model in models.items():
        print(f"Evaluating {name}...", flush=True)
        model.fit(X_train, y_train)
        prediction = model.predict(X_test)
        results.append({
            "model": name,
            **calculate_metrics(y_test, prediction),
            "training_rows": len(train),
            "testing_rows": len(test),
        })

    results.sort(key=lambda item: item["error_mae_w"])

    report = {
        "dataset": DATA_PATH.name,
        "target": "Appliances power",
        "units": "watts",
        "forecast_horizon": "one 10-minute step",
        "split": "chronological 80/20",
        "features": FEATURES,
        "results": results,
        "metric_guide": {
            "error_mae_w": "Lower is better; average absolute prediction error.",
            "large_error_penalty_rmse_w": (
                "Lower is better; gives larger errors more weight."
            ),
            "explained_variation_r2": (
                "Higher is better; 1 is perfect, 0 matches a mean-value "
                "baseline, and negative values indicate worse performance "
                "than that mean-value baseline."
            ),
        },
        "warning": (
            "Results use historical UCI data and do not establish "
            "performance on other buildings or physical IoT hardware."
        ),
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(report, indent=2))

    print("\nRESULTS — lower Error is better")
    for rank, result in enumerate(results, start=1):
        print(
            f"{rank}. {result['model']}: "
            f"Error={result['error_mae_w']:.3f} W | "
            f"Large-Error Penalty="
            f"{result['large_error_penalty_rmse_w']:.3f} W | "
            f"Explained Variation={result['explained_variation_r2']:.4f}"
        )

    print(f"\nReport saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
