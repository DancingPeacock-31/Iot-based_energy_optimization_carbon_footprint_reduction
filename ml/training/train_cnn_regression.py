from pathlib import Path
import json
import time
import warnings

import numpy as np
import pandas as pd
from joblib import dump
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import StandardScaler

try:
    from sklearn.exceptions import ConvergenceWarning
except ImportError:
    ConvergenceWarning = Warning

try:
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers
except ImportError as exc:
    raise SystemExit(
        "TensorFlow is not installed in this virtual environment.\n"
        "Try: python -m pip install tensorflow\n"
        "If installation fails on your Mac, send me the error."
    ) from exc


ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data/processed/appliances_energy_processed.csv"
MODEL_DIR = ROOT / "ml/models"
REPORT_DIR = ROOT / "ml/reports"

TARGET = "Appliances"
WINDOW = 30
SEED = 42


def main():
    tf.keras.utils.set_random_seed(SEED)
    print("Loading real UCI appliances dataset...", flush=True)

    df = pd.read_csv(DATA_PATH, parse_dates=["date"])
    df = df.sort_values("date").reset_index(drop=True)

    if TARGET not in df or "date" not in df:
        raise ValueError("Dataset must contain date and Appliances columns.")

    gaps = df["date"].diff().dropna()
    expected = pd.Timedelta(minutes=10)
    if not gaps.eq(expected).all():
        raise ValueError(
            "Timestamp gaps are not consistently 10 minutes. "
            "Do not build sequence windows until gaps are handled."
        )

    power = df[TARGET].to_numpy(dtype=np.float32)
    split = int(len(power) * 0.8)

    # Split the raw series first. No test-period data is used to fit the scaler.
    train_power = power[:split]
    scaler = StandardScaler()
    scaler.fit(train_power.reshape(-1, 1))
    scaled_power = scaler.transform(power.reshape(-1, 1)).astype(np.float32).ravel()

    # Window ending immediately before the target timestamp.
    X, y, target_indices = [], [], []
    for target_idx in range(WINDOW, len(power)):
        X.append(scaled_power[target_idx - WINDOW:target_idx])
        y.append(scaled_power[target_idx])
        target_indices.append(target_idx)

    X = np.asarray(X, dtype=np.float32)[..., np.newaxis]
    y = np.asarray(y, dtype=np.float32)
    target_indices = np.asarray(target_indices)

    train_mask = target_indices < split
    test_mask = target_indices >= split

    X_train, y_train = X[train_mask], y[train_mask]
    X_test, y_test = X[test_mask], y[test_mask]

    print(f"Window: {WINDOW} readings (5 hours)", flush=True)
    print(f"Training sequences: {len(X_train)}", flush=True)
    print(f"Test sequences: {len(X_test)}", flush=True)

    model = keras.Sequential([
        keras.Input(shape=(WINDOW, 1)),
        layers.Conv1D(32, kernel_size=3, activation="relu"),
        layers.Conv1D(32, kernel_size=3, activation="relu"),
        layers.GlobalAveragePooling1D(),
        layers.Dense(32, activation="relu"),
        layers.Dense(1),
    ])

    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=0.001),
        loss="mse",
        metrics=["mae"],
    )

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    callbacks = [
        keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=10,
            restore_best_weights=True,
        )
    ]

    # The validation set comes from the end of the training period.
    start = time.time()
    history = model.fit(
        X_train,
        y_train,
        epochs=100,
        batch_size=64,
        validation_split=0.1,
        shuffle=False,
        callbacks=callbacks,
        verbose=1,
    )
    training_seconds = round(time.time() - start, 2)

    pred_scaled = model.predict(X_test, verbose=0).ravel()
    predictions_w = scaler.inverse_transform(
        pred_scaled.reshape(-1, 1)
    ).ravel()
    actual_w = scaler.inverse_transform(
        y_test.reshape(-1, 1)
    ).ravel()

    result = {
        "model": "1D CNN Regressor",
        "mae_w": float(mean_absolute_error(actual_w, predictions_w)),
        "rmse_w": float(np.sqrt(mean_squared_error(actual_w, predictions_w))),
        "r2": float(r2_score(actual_w, predictions_w)),
        "window_readings": WINDOW,
        "window_minutes": WINDOW * 10,
        "forecast_horizon_minutes": 10,
        "train_sequences": len(X_train),
        "test_sequences": len(X_test),
        "raw_train_cutoff_index": split,
        "epochs_completed": len(history.history["loss"]),
        "training_seconds": training_seconds,
        "features": [TARGET],
        "target": TARGET,
        "scaler_fit": "training period only",
        "split": "chronological 80/20",
    }

    model_path = MODEL_DIR / "cnn_1d_regressor.keras"
    scaler_path = MODEL_DIR / "cnn_1d_power_scaler.joblib"
    report_path = REPORT_DIR / "cnn_regression_report.json"

    model.save(model_path)
    dump(scaler, scaler_path)

    report = {
        "dataset": DATA_PATH.name,
        "results": [result],
        "warning": (
            "CNN uses 30 consecutive power readings; its metrics should be "
            "compared cautiously with models using different input features. "
            "Historical dataset results do not establish performance on other "
            "buildings or hardware."
        ),
    }
    report_path.write_text(json.dumps(report, indent=2))

    print("\n1D CNN RESULTS", flush=True)
    print(f"MAE:  {result['mae_w']:.3f} W", flush=True)
    print(f"RMSE: {result['rmse_w']:.3f} W", flush=True)
    print(f"R²:   {result['r2']:.4f}", flush=True)
    print(f"Epochs completed: {result['epochs_completed']}", flush=True)
    print(f"Training time: {training_seconds}s", flush=True)
    print(f"\nModel saved: {model_path}", flush=True)
    print(f"Scaler saved: {scaler_path}", flush=True)
    print(f"Report saved: {report_path}", flush=True)


if __name__ == "__main__":
    main()
