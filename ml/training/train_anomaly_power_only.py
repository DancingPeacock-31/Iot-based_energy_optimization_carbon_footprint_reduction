
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import confusion_matrix
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed/appliances_energy_processed.csv"

df = pd.read_csv(DATA)
X = df[["Appliances"]].apply(pd.to_numeric, errors="coerce")
X = X.replace([np.inf, -np.inf], np.nan).dropna()

split = int(len(X) * 0.8)
train = X.iloc[:split]
test = X.iloc[split:]

for contamination in [0.01, 0.03, 0.05]:
    model = make_pipeline(
        StandardScaler(),
        IsolationForest(
            n_estimators=200,
            contamination=contamination,
            random_state=42,
        ),
    )

    model.fit(train)
    train_flags = model.predict(train) == -1
    test_flags = model.predict(test) == -1

    print(f"\nContamination setting: {contamination:.0%}")
    print(f"Training anomaly rate: {train_flags.mean():.2%}")
    print(f"Test anomaly rate:     {test_flags.mean():.2%}")
    print(
        "Test appliance power summary (W):",
        test["Appliances"].describe()[["min", "50%", "mean", "max"]]
        .round(2).to_dict(),
    )

