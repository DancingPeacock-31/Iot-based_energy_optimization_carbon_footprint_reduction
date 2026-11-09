from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from app.api.routes import power_prediction as route


@pytest.fixture
def mock_model(monkeypatch):
    model = Mock()
    model.predict.return_value = [123.456]
    monkeypatch.setattr(route, "model", model)
    return model


def test_power_prediction_returns_watts(client, mock_model):
    response = client.post(
        "/predictions/power",
        json={
            "latest_power_w": 150,
            "previous_power_w": 140,
            "third_previous_power_w": 130,
            "next_timestamp": "2026-10-28T12:10:00+00:00",
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["predicted_power_w"] == 123.46
    assert body["units"] == "W"
    assert body["forecast_horizon_minutes"] == 10
    assert body["forecast_timestamp"] == "2026-10-28T12:10:00Z"


def test_power_prediction_normalizes_timestamp_to_utc(client, mock_model):
    response = client.post(
        "/predictions/power",
        json={
            "latest_power_w": 150,
            "previous_power_w": 140,
            "third_previous_power_w": 130,
            "next_timestamp": "2026-10-28T17:40:00+05:30",
        },
    )

    assert response.status_code == 200, response.text
    assert response.json()["forecast_timestamp"] == "2026-10-28T12:10:00Z"

    features = mock_model.predict.call_args.args[0]
    assert features.loc[0, "hour"] == 12


def test_power_prediction_rejects_timestamp_without_timezone(client):
    response = client.post(
        "/predictions/power",
        json={
            "latest_power_w": 150,
            "previous_power_w": 140,
            "third_previous_power_w": 130,
            "next_timestamp": "2026-10-28T12:10:00",
        },
    )

    assert response.status_code == 422


def test_power_prediction_rejects_negative_power(client):
    response = client.post(
        "/predictions/power",
        json={
            "latest_power_w": -1,
            "previous_power_w": 140,
            "third_previous_power_w": 130,
        },
    )

    assert response.status_code == 422


def test_power_prediction_returns_503_when_model_unavailable(
    client, monkeypatch
):
    monkeypatch.setattr(route, "model", None)
    monkeypatch.setattr(route, "MODEL_LOAD_ERROR", "test model unavailable")

    response = client.post(
        "/predictions/power",
        json={
            "latest_power_w": 150,
            "previous_power_w": 140,
            "third_previous_power_w": 130,
        },
    )

    assert response.status_code == 503
    assert "unavailable" in response.json()["detail"].lower()


def test_power_prediction_clips_negative_model_output(client, monkeypatch):
    model = Mock()
    model.predict.return_value = [-25.0]
    monkeypatch.setattr(route, "model", model)

    response = client.post(
        "/predictions/power",
        json={
            "latest_power_w": 150,
            "previous_power_w": 140,
            "third_previous_power_w": 130,
            "next_timestamp": "2026-10-28T12:10:00+00:00",
        },
    )

    assert response.status_code == 200, response.text
    assert response.json()["predicted_power_w"] == 0.0


def test_latest_prediction_requires_three_public_readings(client, monkeypatch):
    class EmptyResult:
        def all(self):
            return []

    class EmptyScalars:
        def all(self):
            return []

    db = Mock()
    db.scalars.return_value = EmptyScalars()

    from app.core.database import get_db

    def override_db():
        yield db

    from app.main import app

    previous_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_db
    monkeypatch.setattr(route, "model", Mock())

    try:
        response = client.get("/predictions/power/latest")
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)

    assert response.status_code == 404
    assert "three valid public power readings" in response.json()["detail"]
