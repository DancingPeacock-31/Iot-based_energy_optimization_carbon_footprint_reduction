from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.main import app
from app.core.database import get_db

client = TestClient(app)


def test_missing_power_and_reading_id_is_rejected():
    response = client.post("/ml/anomaly/predict", json={})
    assert response.status_code == 422


def test_negative_power_is_rejected():
    response = client.post(
        "/ml/anomaly/predict",
        json={"power_w": -1},
    )
    assert response.status_code == 422


@patch("app.api.routes.anomaly_detection.get_model_bundle")
def test_zero_power_is_accepted(mock_bundle):
    mock_bundle.return_value = {
        "pipeline": MagicMock(),
        "contamination": 0.03,
    }
    mock_bundle.return_value["pipeline"].predict.return_value = [1]
    mock_bundle.return_value["pipeline"].decision_function.return_value = [0.1]

    db = MagicMock()
    db.get.return_value = None

    app.dependency_overrides[get_db] = lambda: db
    try:
        with patch(
            "app.api.routes.anomaly_detection.get_or_create_model_run"
        ) as mock_run:
            model_run = MagicMock()
            model_run.model_run_id = 4
            mock_run.return_value = model_run

            response = client.post(
                "/ml/anomaly/predict",
                json={"power_w": 0},
            )

        assert response.status_code == 200
        assert response.json()["power_w"] == 0
        assert response.json()["saved_to_database"] is True
        db.commit.assert_called_once()
    finally:
        app.dependency_overrides.pop(get_db, None)


@patch("app.api.routes.anomaly_detection.get_model_bundle")
def test_nonexistent_reading_id_is_rejected(mock_bundle):
    mock_bundle.return_value = {
        "pipeline": MagicMock(),
        "contamination": 0.03,
    }

    db = MagicMock()
    db.get.return_value = None

    app.dependency_overrides[get_db] = lambda: db
    try:
        response = client.post(
            "/ml/anomaly/predict",
            json={"reading_id": 999999999},
        )

        assert response.status_code == 404
        db.commit.assert_not_called()
    finally:
        app.dependency_overrides.pop(get_db, None)


@patch("app.api.routes.anomaly_detection.get_model_bundle")
def test_power_mismatch_is_rejected(mock_bundle):
    mock_bundle.return_value = {
        "pipeline": MagicMock(),
        "contamination": 0.03,
    }

    reading = MagicMock()
    reading.power_w = 430.0

    db = MagicMock()
    db.get.return_value = reading

    app.dependency_overrides[get_db] = lambda: db
    try:
        response = client.post(
            "/ml/anomaly/predict",
            json={"reading_id": 19737, "power_w": 100},
        )

        assert response.status_code == 422
        db.commit.assert_not_called()
    finally:
        app.dependency_overrides.pop(get_db, None)
