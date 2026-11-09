
from pathlib import Path

import joblib
import pandas as pd
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field


router = APIRouter(prefix="/ml/clustering", tags=["Machine Learning"])

PROJECT_ROOT = Path(__file__).resolve().parents[4]
MODEL_PATH = PROJECT_ROOT / "ml" / "models" / "usage_kmeans_model.joblib"


class ClusteringRequest(BaseModel):
    Appliances: float = Field(ge=0, description="Appliance power in W")
    lights: float = Field(ge=0, description="Lighting power in W")
    T1: float
    T2: float
    T3: float
    T_out: float
    RH_1: float = Field(ge=0, le=100)
    RH_2: float = Field(ge=0, le=100)
    RH_out: float = Field(ge=0, le=100)
    hour: int = Field(ge=0, le=23)
    day_of_week: int = Field(ge=0, le=6)


@router.post("/predict")
def predict_usage_cluster(request: ClusteringRequest):
    if not MODEL_PATH.exists():
        raise HTTPException(
            status_code=503,
            detail="Clustering model has not been trained yet.",
        )

    bundle = joblib.load(MODEL_PATH)
    feature_cols = bundle["feature_columns"]

    values = request.model_dump()
    features = pd.DataFrame(
        [[values[column] for column in feature_cols]],
        columns=feature_cols,
    )

    scaled = bundle["scaler"].transform(features)
    cluster_id = int(bundle["model"].predict(scaled)[0])

    cluster_name = bundle["cluster_name_map"][cluster_id]

    return {
        "model": "K-Means",
        "cluster_id": cluster_id,
        "consumption_pattern": cluster_name,
        "input_power_w": request.Appliances,
        "note": (
            "Cluster describes similarity to historical usage patterns; "
            "it does not by itself establish energy waste."
        ),
    }

