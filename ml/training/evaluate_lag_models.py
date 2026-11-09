
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import text
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import engine

DATASET_ID = 3


def metrics(name, actual, predicted):
    print(f"\n{name}")
    print(f"  MAE:  {mean_absolute_error(actual, predicted):.3f} W")
    print(
        f"  RMSE: {np.sqrt(mean_squared_error(actual, predicted)):.3f} W"
    )
    print(f"  R²:   {r2_score(actual, predicted):.4f}")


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

    # Exclude any gaps: this experiment assumes adjacent rows are
    # consecutive 10-minute observations.
    time_diff = df["recorded_at"].diff()
    print("Most common interval:")
    print(time_diff.value_counts().head(3))

    df["lag_1"] = df["power_w"].shift(1)
    df["lag_2"] = df["power_w"].shift(2)
    df["lag_3"] = df["power_w"].shift(3)

    df["hour"] = df["recorded_at"].dt.hour
    df["day_of_week"] = df["recorded_at"].dt.day_of_week

    # Keep the same chronological test boundary.
    split = int(len(df) * 0.8)

    # Lag features are formed from past readings only.
    features = ["lag_1", "lag_2", "lag_3", "hour", "day_of_week"]
    valid = df[features + ["power_w"]].notna().all(axis=1)
    data = df.loc[valid].copy()

    train = data[data.index < split]
    test = data[data.index >= split]

    X_train = train[features]
    y_train = train["power_w"]
    X_test = test[features]
    y_test = test["power_w"]

    # Persistence: predict the next reading using the previous reading.
    persistence = X_test["lag_1"].to_numpy()
    metrics("Persistence (previous reading)", y_test, persistence)

    model = LinearRegression()
    model.fit(X_train, y_train)
    predictions = model.predict(X_test)
    metrics("Lag-based Linear Regression", y_test, predictions)


if __name__ == "__main__":
    main()

