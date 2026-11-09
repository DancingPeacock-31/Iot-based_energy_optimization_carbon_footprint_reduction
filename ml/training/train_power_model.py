
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sqlalchemy import text

# Make the backend package importable when run from backend/
BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import engine

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_ID = 3

FEATURES = [
    "hour",
    "day_of_week",
    "month",
    "is_weekend",
    "T1",
    "RH_1",
    "T2",
    "RH_2",
    "T3",
    "RH_3",
    "T4",
    "RH_4",
    "T5",
    "RH_5",
    "T6",
    "RH_6",
    "T7",
    "RH_7",
    "T8",
    "RH_8",
    "T9",
    "RH_9",
    "T_out",
    "Press_mm_hg",
    "RH_out",
    "Windspeed",
    "Visibility",
    "Tdewpoint",
]

def main():
    query = text("""
        SELECT recorded_at, power_w, original_record
        FROM public.sensor_readings
        WHERE dataset_id = :dataset_id
          AND data_source = 'public'
        ORDER BY recorded_at ASC
    """)

    with engine.connect() as connection:
        rows = connection.execute(
            query, {"dataset_id": DATASET_ID}
        ).mappings().all()

    if not rows:
        raise RuntimeError(
            f"No readings found for dataset_id={DATASET_ID}"
        )

    # Rebuild a training table from the preserved source records.
    records = []
    for row in rows:
        original = row["original_record"]
        if isinstance(original, str):
            original = json.loads(original)

        record = dict(original or {})
        record["recorded_at"] = row["recorded_at"]
        record["target_power_w"] = row["power_w"]
        records.append(record)

    df = pd.DataFrame(records)
    df["recorded_at"] = pd.to_datetime(df["recorded_at"], utc=True)

    # Use the timestamp to create calendar features consistently.
    df["hour"] = df["recorded_at"].dt.hour
    df["day_of_week"] = df["recorded_at"].dt.day_of_week
    df["month"] = df["recorded_at"].dt.month
    df["is_weekend"] = (
        df["recorded_at"].dt.day_of_week >= 5
    ).astype(int)

    # These are environmental/calendar features available in the source.
    missing = [feature for feature in FEATURES if feature not in df.columns]
    if missing:
        raise ValueError(
            "Missing expected features in original_record: "
            + ", ".join(missing)
        )

    X = df[FEATURES].apply(pd.to_numeric, errors="coerce")
    y = pd.to_numeric(df["target_power_w"], errors="coerce")

    valid = X.notna().all(axis=1) & y.notna()
    X, y = X.loc[valid], y.loc[valid]

    if len(X) < 20:
        raise RuntimeError(f"Not enough valid rows for training: {len(X)}")

    # Chronological split: earlier rows train; later rows test.
    split_index = int(len(X) * 0.8)
    X_train, X_test = X.iloc[:split_index], X.iloc[split_index:]
    y_train, y_test = y.iloc[:split_index], y.iloc[split_index:]

    models = {
        "linear_regression": make_pipeline(
            StandardScaler(),
            LinearRegression(),
        ),
        "random_forest": RandomForestRegressor(
            n_estimators=150,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
        ),
    }

    results = {}
    fitted_models = {}

    for name, model in models.items():
        model.fit(X_train, y_train)
        predictions = model.predict(X_test)

        results[name] = {
            "MAE_W": float(mean_absolute_error(y_test, predictions)),
            "RMSE_W": float(
                np.sqrt(mean_squared_error(y_test, predictions))
            ),
            "R2": float(r2_score(y_test, predictions)),
        }
        fitted_models[name] = model

        print(f"\n{name}")
        print(f"  MAE:  {results[name]['MAE_W']:.3f} W")
        print(f"  RMSE: {results[name]['RMSE_W']:.3f} W")
        print(f"  R²:   {results[name]['R2']:.4f}")

    # Choose lowest test RMSE.
    best_name = min(results, key=lambda name: results[name]["RMSE_W"])

    models_dir = PROJECT_ROOT / "ml" / "models"
    reports_dir = PROJECT_ROOT / "ml" / "reports"
    models_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    model_path = models_dir / "appliance_power_model.joblib"
    report_path = reports_dir / "power_model_evaluation.json"

    joblib.dump(
        {
            "model": fitted_models[best_name],
            "model_name": best_name,
            "features": FEATURES,
            "target": "target_power_w",
            "target_units": "watts",
            "dataset_id": DATASET_ID,
        },
        model_path,
    )

    report = {
        "dataset_id": DATASET_ID,
        "source": "UCI Appliances Energy Prediction",
        "target": "Appliances power",
        "target_units": "watts",
        "rows_used": int(len(X)),
        "training_rows": int(len(X_train)),
        "testing_rows": int(len(X_test)),
        "split": "chronological 80/20",
        "features": FEATURES,
        "metrics": results,
        "selected_model": best_name,
        "selection_metric": "lowest test RMSE",
        "caveat": (
            "Evaluation is on a later time period from the same dataset. "
            "Performance on future hardware or other buildings is not "
            "guaranteed."
        ),
    }

    report_path.write_text(json.dumps(report, indent=2))

    print(f"\nSelected model: {best_name}")
    print(f"Saved model: {model_path}")
    print(f"Saved report: {report_path}")


if __name__ == "__main__":
    main()

