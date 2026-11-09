from pathlib import Path
import json
import time

import numpy as np
import pandas as pd
from joblib import dump
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data/processed/appliances_energy_processed.csv"
MODEL_DIR = ROOT / "ml/models"
REPORT_DIR = ROOT / "ml/reports"

TARGET = "Appliances"
FEATURES = ["lag_1", "lag_2", "lag_3", "hour", "day_of_week"]


def main():
    print("Loading real UCI appliances dataset...", flush=True)

    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")

    df = pd.read_csv(DATA_PATH, parse_dates=["date"])
    df = df.sort_values("date").reset_index(drop=True)

    required = [TARGET, "date"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    df["lag_1"] = df[TARGET].shift(1)
    df["lag_2"] = df[TARGET].shift(2)
    df["lag_3"] = df[TARGET].shift(3)
    df["hour"] = df["date"].dt.hour
    df["day_of_week"] = df["date"].dt.day_of_week
    df = df.dropna(subset=FEATURES + [TARGET]).reset_index(drop=True)

    split = int(len(df) * 0.8)
    train, test = df.iloc[:split], df.iloc[split:]
    X_train, y_train = train[FEATURES], train[TARGET]
    X_test, y_test = test[FEATURES], test[TARGET]

    print(f"Training rows: {len(train)} | Test rows: {len(test)}", flush=True)

    models = {
        "Lag Linear Regression": Pipeline([
            ("scaler", StandardScaler()),
            ("model", LinearRegression()),
        ]),
        "Decision Tree": DecisionTreeRegressor(
            max_depth=12, min_samples_leaf=10, random_state=42
        ),
        "Random Forest": RandomForestRegressor(
            n_estimators=200, max_depth=16, min_samples_leaf=5,
            n_jobs=-1, random_state=42
        ),
        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=150, learning_rate=0.05, max_depth=3,
            random_state=42
        ),
    }

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    results = []

    for name, model in models.items():
        print(f"\nTraining {name}...", flush=True)
        start = time.time()
        model.fit(X_train, y_train)
        predictions = model.predict(X_test)

        result = {
            "model": name,
            "mae_w": float(mean_absolute_error(y_test, predictions)),
            "rmse_w": float(np.sqrt(mean_squared_error(y_test, predictions))),
            "r2": float(r2_score(y_test, predictions)),
            "train_rows": len(train),
            "test_rows": len(test),
            "features": FEATURES,
            "target": TARGET,
            "training_seconds": round(time.time() - start, 2),
        }
        results.append(result)

        filename = name.lower().replace(" ", "_") + ".joblib"
        dump(model, MODEL_DIR / filename)

        print(
            f"MAE={result['mae_w']:.3f} W | "
            f"RMSE={result['rmse_w']:.3f} W | "
            f"R2={result['r2']:.4f} | "
            f"time={result['training_seconds']}s",
            flush=True,
        )

    report = {
        "dataset": DATA_PATH.name,
        "split": "chronological 80/20",
        "target": TARGET,
        "results": sorted(results, key=lambda row: row["mae_w"]),
        "warning": (
            "Historical UCI dataset results do not establish performance "
            "on other buildings or hardware."
        ),
    }

    output = REPORT_DIR / "regression_benchmark_report.json"
    output.write_text(json.dumps(report, indent=2))

    print(f"\nReport saved to: {output}", flush=True)
    print("\nFINAL RANKING — lowest MAE first", flush=True)
    for rank, result in enumerate(report["results"], start=1):
        print(
            f"{rank}. {result['model']}: "
            f"MAE={result['mae_w']:.3f} W, "
            f"RMSE={result['rmse_w']:.3f} W, "
            f"R2={result['r2']:.4f}",
            flush=True,
        )


if __name__ == "__main__":
    main()
