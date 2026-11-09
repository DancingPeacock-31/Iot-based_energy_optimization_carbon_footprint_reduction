
from pathlib import Path
import json

import numpy as np
import pandas as pd
from joblib import dump
from sklearn.ensemble import IsolationForest
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed/appliances_energy_processed.csv"
MODEL_DIR = ROOT / "ml/models"
REPORT_DIR = ROOT / "ml/reports"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

CONTAMINATION = 0.03

df = pd.read_csv(DATA)
X = df[["Appliances"]].apply(pd.to_numeric, errors="coerce")
X = X.replace([np.inf, -np.inf], np.nan).dropna()

model = make_pipeline(
    StandardScaler(),
    IsolationForest(
        n_estimators=200,
        contamination=CONTAMINATION,
        random_state=42,
        n_jobs=-1,
    ),
)

model.fit(X)

train_flags = model.predict(X) == -1

bundle = {
    "pipeline": model,
    "feature_columns": ["Appliances"],
    "contamination": CONTAMINATION,
    "dataset": "UCI Appliances Energy Prediction",
    "limitations": (
        "Unsupervised outlier flags, not verified equipment faults. "
        "Appliances represents power in watts in the source dataset."
    ),
}

model_path = MODEL_DIR / "appliance_power_anomaly_model.joblib"
report_path = REPORT_DIR / "anomaly_power_only_report.json"

dump(bundle, model_path)

report = {
    "model": "IsolationForest",
    "features": ["Appliances"],
    "contamination_setting": CONTAMINATION,
    "rows_used": int(len(X)),
    "rows_flagged_on_training_data": int(train_flags.sum()),
    "training_anomaly_percentage": round(
        float(train_flags.mean() * 100), 3
    ),
    "model_file": str(model_path.relative_to(ROOT)),
    "limitations": bundle["limitations"],
}

report_path.write_text(json.dumps(report, indent=2))

print("Final power-only anomaly model trained.")
print(f"Rows used: {len(X)}")
print(f"Training anomaly rate: {train_flags.mean():.2%}")
print(f"Model saved: {model_path}")
print(f"Report saved: {report_path}")
print("Reminder: anomaly flags are not verified faults.")


