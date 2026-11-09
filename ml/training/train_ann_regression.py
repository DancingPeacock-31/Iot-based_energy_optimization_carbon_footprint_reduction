from pathlib import Path
import json
import time
import warnings

import numpy as np
import pandas as pd
from joblib import dump
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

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
    print("Building ANN/MLP model...", flush=True)

    model = Pipeline([
        ("scaler", StandardScaler()),
        ("ann", MLPRegressor(
            hidden_layer_sizes=(64, 32),
            activation="relu",
            solver="adam",
            alpha=0.001,
            learning_rate_init=0.001,
            max_iter=500,
            early_stopping=True,
            validation_fraction=0.1,
            n_iter_no_change=20,
            random_state=42,
        )),
    ])

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    start = time.time()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        model.fit(X_train, y_train)

    elapsed = round(time.time() - start, 2)
    predictions = model.predict(X_test)
    ann = model.named_steps["ann"]

    result = {
        "model": "ANN / MLP Regressor",
        "mae_w": float(mean_absolute_error(y_test, predictions)),
        "rmse_w": float(np.sqrt(mean_squared_error(y_test, predictions))),
        "r2": float(r2_score(y_test, predictions)),
        "train_rows": len(train),
        "test_rows": len(test),
        "features": FEATURES,
        "target": TARGET,
        "hidden_layer_sizes": list(ann.hidden_layer_sizes),
        "iterations": int(ann.n_iter_),
        "training_seconds": elapsed,
        "converged_before_max_iter": bool(ann.n_iter_ < ann.max_iter),
        "warnings": [str(w.message) for w in caught],
    }

    model_path = MODEL_DIR / "ann_mlp_regressor.joblib"
    dump(model, model_path)

    report = {
        "dataset": DATA_PATH.name,
        "split": "chronological 80/20",
        "results": [result],
        "warning": (
            "Historical UCI dataset results do not establish performance "
            "on other buildings or hardware. Compare with existing models "
            "using the same test period."
        ),
    }

    report_path = REPORT_DIR / "ann_regression_report.json"
    report_path.write_text(json.dumps(report, indent=2))

    print("\nANN RESULTS", flush=True)
    print(f"MAE:  {result['mae_w']:.3f} W", flush=True)
    print(f"RMSE: {result['rmse_w']:.3f} W", flush=True)
    print(f"R²:   {result['r2']:.4f}", flush=True)
    print(f"Iterations: {result['iterations']}", flush=True)
    print(f"Training time: {elapsed}s", flush=True)

    if not result["converged_before_max_iter"]:
        print(
            "NOTE: ANN reached max_iter. Consider more iterations "
            "or tuning if performance is unsatisfactory.",
            flush=True,
        )

    for warning_text in result["warnings"]:
        if "ConvergenceWarning" in warning_text or "converge" in warning_text.lower():
            print(f"Training warning: {warning_text}", flush=True)

    print(f"\nModel saved: {model_path}", flush=True)
    print(f"Report saved: {report_path}", flush=True)


if __name__ == "__main__":
    main()
