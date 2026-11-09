
from pathlib import Path
import json

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = PROJECT_ROOT / "data/processed/appliances_energy_processed.csv"
MODEL_PATH = PROJECT_ROOT / "ml/models/appliance_anomaly_model.joblib"
REPORT_PATH = PROJECT_ROOT / "ml/reports/anomaly_detection_report.json"
OUTPUT_PATH = PROJECT_ROOT / "data/processed/anomaly_predictions.csv"

FEATURES = [
    "Appliances",
    "lights",
    "T1",
    "T2",
    "T3",
    "T_out",
    "RH_1",
    "RH_2",
    "RH_out",
]

CONTAMINATION = 0.03
RANDOM_STATE = 42


def main():
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")

    df = pd.read_csv(DATA_PATH)

    missing = [col for col in FEATURES if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required dataset columns: {missing}")

    X = df[FEATURES].apply(pd.to_numeric, errors="coerce")
    valid = X.notna().all(axis=1) & np.isfinite(X).all(axis=1)
    X = X.loc[valid].reset_index(drop=True)

    if len(X) < 100:
        raise ValueError("Not enough valid rows to train anomaly detection.")

    # Fit on the earlier 80%; evaluate on the later 20%.
    split = int(len(X) * 0.8)
    X_train = X.iloc[:split]
    X_test = X.iloc[split:]

    pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("model", IsolationForest(
            n_estimators=200,
            contamination=CONTAMINATION,
            random_state=RANDOM_STATE,
            n_jobs=-1,
        )),
    ])

    pipeline.fit(X_train)

    # IsolationForest: -1 = anomaly, +1 = inlier.
    raw_predictions = pipeline.predict(X_test)
    test_predictions = (raw_predictions == -1).astype(int)

    test_scores = pipeline.decision_function(X_test)
    train_scores = pipeline.decision_function(X_train)

    # Fit the deployable model on all valid historical rows.
    final_pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("model", IsolationForest(
            n_estimators=200,
            contamination=CONTAMINATION,
            random_state=RANDOM_STATE,
            n_jobs=-1,
        )),
    ])
    final_pipeline.fit(X)

    all_predictions = (final_pipeline.predict(X) == -1).astype(int)
    all_scores = final_pipeline.decision_function(X)

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    joblib.dump({
        "pipeline": final_pipeline,
        "feature_columns": FEATURES,
        "contamination": CONTAMINATION,
        "model_name": "Isolation Forest",
        "anomaly_label_map": {
            0: "Normal pattern",
            1: "Unusual pattern",
        },
    }, MODEL_PATH)

    output = df.loc[valid].copy().reset_index(drop=True)
    output["anomaly_flag"] = all_predictions
    output["anomaly_score"] = all_scores
    output.to_csv(OUTPUT_PATH, index=False)

    report = {
        "model": "Isolation Forest",
        "dataset": "UCI Appliances Energy Prediction",
        "input_rows": int(len(df)),
        "rows_used": int(len(X)),
        "training_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "features": FEATURES,
        "contamination_setting": CONTAMINATION,
        "test_anomalies_flagged": int(test_predictions.sum()),
        "test_anomaly_percentage": round(
            float(test_predictions.mean() * 100), 3
        ),
        "test_score_min": float(test_scores.min()),
        "test_score_max": float(test_scores.max()),
        "train_score_min": float(train_scores.min()),
        "train_score_max": float(train_scores.max()),
        "all_rows_flagged": int(all_predictions.sum()),
        "all_rows_anomaly_percentage": round(
            float(all_predictions.mean() * 100), 3
        ),
        "evaluation_note": (
            "The dataset has no verified anomaly labels. "
            "These are unsupervised outlier flags, not measured fault-detection "
            "accuracy. The later 20% is evaluated using a model fitted on the "
            "earlier 80%; the final deployable model is then refitted on all rows."
        ),
        "limitations": [
            "Unusual does not automatically mean faulty or wasteful.",
            "Flags should be reviewed in context before taking action.",
            "The contamination setting controls the expected outlier proportion.",
            "Performance on future IoT hardware has not been established.",
        ],
    }

    REPORT_PATH.write_text(json.dumps(report, indent=2))

    print("Anomaly model training complete.")
    print(f"Valid rows: {len(X)}")
    print(f"Training rows: {len(X_train)}")
    print(f"Test rows: {len(X_test)}")
    print(f"Test anomalies flagged: {test_predictions.sum()}")
    print(f"Test anomaly percentage: {test_predictions.mean() * 100:.2f}%")
    print(f"Saved model: {MODEL_PATH}")
    print(f"Saved report: {REPORT_PATH}")
    print(f"Saved row-level results: {OUTPUT_PATH}")
    print("\nImportant: anomaly flags are not verified faults.")


if __name__ == "__main__":
    main()

