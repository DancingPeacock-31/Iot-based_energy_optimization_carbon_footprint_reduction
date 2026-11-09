
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler


ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = ROOT / "data/processed/appliances_energy_processed.csv"
MODEL_DIR = ROOT / "ml/models"
REPORT_DIR = ROOT / "ml/reports"
OUTPUT_DIR = ROOT / "data/processed"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(DATA_PATH, parse_dates=["date"])

# These columns exist in the real UCI Appliances dataset.
feature_cols = [
    "Appliances",
    "lights",
    "T1",
    "T2",
    "T3",
    "T_out",
    "RH_1",
    "RH_2",
    "RH_out",
    "hour",
    "day_of_week",
]

missing = [c for c in feature_cols if c not in df.columns]
if missing:
    raise ValueError(f"Missing required dataset columns: {missing}")

# Do not silently fabricate sensor values.
X = df[feature_cols].replace([np.inf, -np.inf], np.nan)
valid = X.notna().all(axis=1)
X = X.loc[valid].copy()

if len(X) < 20:
    raise ValueError("Not enough valid observations for clustering.")

# Scale all features so their numerical units are comparable.
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# Evaluate candidate cluster counts using a fixed sample for
# reproducible, reasonably fast silhouette-score calculation.
rng = np.random.default_rng(42)
sample_size = min(5000, len(X_scaled))
sample_indices = rng.choice(
    len(X_scaled), size=sample_size, replace=False
)
X_sample = X_scaled[sample_indices]

scores = {}
models = {}

for k in range(2, 7):
    if k >= len(X_scaled):
        continue

    candidate = KMeans(
        n_clusters=k,
        random_state=42,
        n_init=10,
    )
    candidate.fit(X_scaled)

    sample_labels = candidate.predict(X_sample)
    score = silhouette_score(X_sample, sample_labels)

    scores[str(k)] = round(float(score), 5)
    models[k] = candidate

if not models:
    raise ValueError("No valid cluster count could be evaluated.")

best_k = max(models, key=lambda k: scores[str(k)])
model = models[best_k]

labels = model.labels_

results = df.loc[X.index, ["date"]].copy()
results["power_w"] = X["Appliances"]
results["lights_w"] = X["lights"]
results["cluster_id"] = labels

# Order cluster IDs by mean appliance power for readable reporting.
cluster_power = results.groupby("cluster_id")["power_w"].mean()
ordered_ids = cluster_power.sort_values().index.tolist()

name_map = {
    cluster_id: (
        "Low consumption"
        if rank == 0
        else "High consumption"
        if rank == len(ordered_ids) - 1
        else "Moderate consumption"
    )
    for rank, cluster_id in enumerate(ordered_ids)
}

results["consumption_pattern"] = results["cluster_id"].map(name_map)

profile = (
    results.groupby(["cluster_id", "consumption_pattern"])
    .agg(
        observations=("power_w", "size"),
        average_power_w=("power_w", "mean"),
        median_power_w=("power_w", "median"),
        maximum_power_w=("power_w", "max"),
        average_lights_w=("lights_w", "mean"),
    )
    .reset_index()
)

results.to_csv(
    OUTPUT_DIR / "usage_clusters.csv",
    index=False,
)

profile.to_csv(
    REPORT_DIR / "usage_cluster_profiles.csv",
    index=False,
)

joblib.dump(
    {
        "scaler": scaler,
        "model": model,
        "feature_columns": feature_cols,
        "cluster_name_map": name_map,
        "best_k": best_k,
    },
    MODEL_DIR / "usage_kmeans_model.joblib",
)

report = {
    "model": "K-Means",
    "dataset": "UCI Appliances Energy Prediction",
    "dataset_path": str(DATA_PATH.relative_to(ROOT)),
    "input_rows": int(len(df)),
    "rows_used": int(len(X)),
    "features": feature_cols,
    "candidate_silhouette_scores": scores,
    "selected_cluster_count": int(best_k),
    "selected_silhouette_score": scores[str(best_k)],
    "cluster_profiles": [
        {
            "cluster_id": int(row.cluster_id),
            "pattern": row.consumption_pattern,
            "observations": int(row.observations),
            "average_power_w": round(float(row.average_power_w), 2),
            "median_power_w": round(float(row.median_power_w), 2),
            "maximum_power_w": round(float(row.maximum_power_w), 2),
            "average_lights_w": round(float(row.average_lights_w), 2),
        }
        for row in profile.itertuples(index=False)
    ],
    "limitations": [
        "Clusters describe patterns in this historical building dataset.",
        "Cluster names are assigned by average appliance power.",
        "Clustering does not prove that a pattern is wasteful.",
        "Hardware-only measurements are not present in this dataset.",
    ],
}

with open(REPORT_DIR / "usage_clustering_report.json", "w") as f:
    json.dump(report, f, indent=2)

print("\nK-MEANS TRAINING COMPLETE")
print(f"Dataset rows: {len(df)}")
print(f"Rows used: {len(X)}")
print(f"Selected clusters: {best_k}")
print(f"Silhouette score: {scores[str(best_k)]}")

print("\nCandidate silhouette scores:")
for k, score in scores.items():
    print(f"  k={k}: {score}")

print("\nCluster profiles:")
print(profile.round(2).to_string(index=False))

print("\nSaved files:")
print("  ml/models/usage_kmeans_model.joblib")
print("  ml/reports/usage_clustering_report.json")
print("  ml/reports/usage_cluster_profiles.csv")
print("  data/processed/usage_clusters.csv")

