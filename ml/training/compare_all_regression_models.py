import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "ml" / "reports"
MODELS = [
    "regression_benchmark_report.json",
    "ann_regression_report.json",
    "cnn_regression_report.json",
]

results = []
for filename in MODELS:
    path = REPORTS / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing report: {path}")

    report = json.loads(path.read_text())
    for item in report["results"]:
        results.append({
            key: item[key]
            for key in (
                "model", "mae_w", "rmse_w", "r2",
                "training_seconds", "train_rows", "test_rows"
            )
            if key in item
        })

results.sort(key=lambda row: row["mae_w"])

output = {
    "dataset": "UCI Appliances Energy Prediction",
    "ranking_metric": "MAE in watts; lower is better",
    "results": results,
    "caveat": (
        "Historical dataset results only. The CNN uses 30 power readings, "
        "while the other models use three lag values and time features. "
        "Performance on other buildings and hardware is not established."
    ),
}

json_path = REPORTS / "all_regression_models_comparison.json"
json_path.write_text(json.dumps(output, indent=2))

print("\nMODEL COMPARISON — ranked by MAE")
print(f"{'Model':<26} {'MAE (W)':>10} {'RMSE (W)':>11} {'R²':>9}")
print("-" * 60)
for row in results:
    print(
        f"{row['model']:<26} "
        f"{row['mae_w']:>10.3f} "
        f"{row['rmse_w']:>11.3f} "
        f"{row['r2']:>9.4f}"
    )

labels = [row["model"] for row in results]
mae_values = [row["mae_w"] for row in results]

plt.figure(figsize=(10, 6))
plt.barh(labels[::-1], mae_values[::-1])
plt.xlabel("Mean Absolute Error (W) — lower is better")
plt.title("Power Forecast Model Comparison")
plt.tight_layout()

chart_path = REPORTS / "all_regression_models_mae.png"
plt.savefig(chart_path, dpi=160)
plt.close()

print(f"\nJSON report: {json_path}")
print(f"Chart:      {chart_path}")
