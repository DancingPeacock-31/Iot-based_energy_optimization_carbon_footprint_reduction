
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sqlalchemy import text
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import engine

ROOT = Path(__file__).resolve().parents[2]
DATASET_ID = 3
FEATURES = ["lag_1", "lag_2", "lag_3", "hour", "day_of_week"]


def main():
    query = text("""
        SELECT recorded_at, power_w
        FROM public.sensor_readings
        WHERE dataset_id = :dataset_id
          AND data_source = 'public'
        ORDER BY recorded_at ASC
    """)

    with engine.connect() as connection:
        df = pd.read_sql(
            query, connection, params={"dataset_id": DATASET_ID}
        )

    df["recorded_at"] = pd.to_datetime(df["recorded_at"], utc=True)
    df = df.sort_values("recorded_at").reset_index(drop=True)

    if df["recorded_at"].diff().dropna().ne(pd.Timedelta(minutes=10)).any():
        raise ValueError(
            "Timestamps are not consistently 10 minutes apart. "
            "Handle gaps before training lag features."
        )

    df["lag_1"] = df["power_w"].shift(1)
    df["lag_2"] = df["power_w"].shift(2)
    df["lag_3"] = df["power_w"].shift(3)
    df["hour"] = df["recorded_at"].dt.hour
    df["day_of_week"] = df["recorded_at"].dt.day_of_week

    df = df.dropna(subset=FEATURES + ["power_w"]).reset_index(drop=True)

    # Match the chronological split used in the evaluation experiment.
    original_boundary = int(19735 * 0.8)
    train = df[df.index < original_boundary - 3]
    test = df[df.index >= original_boundary - 3]

    X_train, y_train = train[FEATURES], train["power_w"]
    X_test, y_test = test[FEATURES], test["power_w"]

    model = LinearRegression()
    model.fit(X_train, y_train)
    predictions = model.predict(X_test)

    report = {
        "dataset_id": DATASET_ID,
        "model": "Lag-based Linear Regression",
        "target": "next appliance power reading",
        "target_units": "watts",
        "forecast_horizon": "one 10-minute step",
        "split": "chronological",
        "training_rows": int(len(train)),
        "testing_rows": int(len(test)),
        "features": FEATURES,
        "metrics": {
            "MAE_W": float(mean_absolute_error(y_test, predictions)),
            "RMSE_W": float(
                np.sqrt(mean_squared_error(y_test, predictions))
            ),
            "R2": float(r2_score(y_test, predictions)),
        },
        "caveat": (
            "Performance is measured on a later period from the same "
            "building dataset. Generalization to other buildings and "
            "hardware is not established."
        ),
    }

    model_dir = ROOT / "ml" / "models"
    report_dir = ROOT / "ml" / "reports"
    model_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)

    joblib.dump(
        {
            "model": model,
            "features": FEATURES,
            "dataset_id": DATASET_ID,
            "target_units": "watts",
            "forecast_horizon_minutes": 10,
        },
        model_dir / "lag_power_model.joblib",
    )

    (report_dir / "lag_power_model_evaluation.json").write_text(
        json.dumps(report, indent=2)
    )

    print(json.dumps(report, indent=2))
    print("\nSaved model to ml/models/lag_power_model.joblib")


if __name__ == "__main__":
    main()

