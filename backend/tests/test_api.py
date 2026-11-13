def test_root_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "IoT Energy Optimization Backend API",
        "status": "active",
    }


def test_create_and_update_device(client):
    create_response = client.post(
        "/devices",
        json={
            "device_name": "pytest-temporary-device",
            "device_type": "test_sensor",
            "data_source": "synthetic",
            "location_label": "isolated-test",
            "is_active": True,
        },
    )

    assert create_response.status_code == 201, create_response.text
    created = create_response.json()
    assert created["device_name"] == "pytest-temporary-device"
    assert isinstance(created["device_id"], int)

    update_response = client.patch(
        f"/devices/{created['device_id']}",
        json={"device_name": "pytest-updated-device"},
    )

    assert update_response.status_code == 200, update_response.text
    updated = update_response.json()
    assert updated["device_id"] == created["device_id"]
    assert updated["device_name"] == "pytest-updated-device"


def test_create_device_rejects_invalid_data_source(client):
    response = client.post(
        "/devices",
        json={
            "device_name": "invalid-source-test",
            "device_type": "test_sensor",
            "data_source": "invalid",
        },
    )
    assert response.status_code == 422, response.text


def test_create_device_requires_device_name(client):
    response = client.post(
        "/devices",
        json={
            "device_type": "test_sensor",
            "data_source": "synthetic",
        },
    )
    assert response.status_code == 422, response.text


def test_create_device_rejects_unknown_fields(client):
    response = client.post(
        "/devices",
        json={
            "device_name": "unknown-field-test",
            "device_type": "test_sensor",
            "data_source": "synthetic",
            "unexpected_field": "not-allowed",
        },
    )
    assert response.status_code == 422, response.text


def test_patch_device_rejects_empty_payload(client):
    response = client.patch("/devices/1", json={})
    assert response.status_code == 400, response.text


def test_patch_nonexistent_device_returns_404(client):
    response = client.patch(
        "/devices/999999999",
        json={"device_name": "should-not-exist"},
    )
    assert response.status_code == 404, response.text


def test_create_prediction_rejects_invalid_model_run_id(client):
    response = client.post(
        "/predictions",
        json={
            "model_run_id": 999999999,
            "reading_id": None,
            "experiment_id": None,
            "target_variable": "energy_kwh",
        },
    )
    assert response.status_code == 422, response.text
    assert "model_run_id" in response.text


def test_create_prediction_rejects_invalid_reading_id(client):
    model_response = client.post(
        "/model-runs",
        json={"model_name": "pytest-temporary-model", "model_type": "test"},
    )
    assert model_response.status_code == 201, model_response.text
    model_run_id = model_response.json()["model_run_id"]

    response = client.post(
        "/predictions",
        json={
            "model_run_id": model_run_id,
            "reading_id": 999999999,
            "experiment_id": None,
            "target_variable": "energy_kwh",
        },
    )
    assert response.status_code == 422, response.text
    assert "reading_id" in response.text


def test_create_prediction_rejects_invalid_experiment_id(client):
    model_response = client.post(
        "/model-runs",
        json={"model_name": "pytest-temporary-model", "model_type": "test"},
    )
    assert model_response.status_code == 201, model_response.text
    model_run_id = model_response.json()["model_run_id"]

    response = client.post(
        "/predictions",
        json={
            "model_run_id": model_run_id,
            "reading_id": None,
            "experiment_id": 999999999,
            "target_variable": "energy_kwh",
        },
    )
    assert response.status_code == 422, response.text
    assert "experiment_id" in response.text


def test_create_sensor_reading_rejects_invalid_data_source(client):
    response = client.post(
        "/sensor-readings",
        json={
            "recorded_at": "2026-10-22T10:00:00",
            "data_source": "invalid",
        },
    )
    assert response.status_code == 422, response.text


def test_create_sensor_reading_requires_recorded_at(client):
    response = client.post(
        "/sensor-readings",
        json={"data_source": "synthetic"},
    )
    assert response.status_code == 422, response.text


def test_create_sensor_reading_rejects_unknown_fields(client):
    response = client.post(
        "/sensor-readings",
        json={
            "recorded_at": "2026-10-22T10:00:00",
            "data_source": "synthetic",
            "unexpected_field": "not-allowed",
        },
    )
    assert response.status_code == 422, response.text


def test_create_sensor_reading_rejects_invalid_dataset_id(client):
    response = client.post(
        "/sensor-readings",
        json={
            "dataset_id": 999999999,
            "recorded_at": "2026-10-22T10:00:00",
            "data_source": "synthetic",
        },
    )
    assert response.status_code == 404, response.text
    assert "dataset_id" in response.text


def test_create_sensor_reading_rejects_invalid_device_id(client):
    response = client.post(
        "/sensor-readings",
        json={
            "device_id": 999999999,
            "recorded_at": "2026-10-22T10:00:00",
            "data_source": "synthetic",
        },
    )
    assert response.status_code == 404, response.text
    assert "device_id" in response.text


def test_create_sensor_reading_rejects_invalid_experiment_id(client):
    response = client.post(
        "/sensor-readings",
        json={
            "experiment_id": 999999999,
            "recorded_at": "2026-10-22T10:00:00",
            "data_source": "synthetic",
        },
    )
    assert response.status_code == 404, response.text
    assert "experiment_id" in response.text


def test_create_sensor_reading_rejects_negative_power(client):
    response = client.post(
        "/sensor-readings",
        json={
            "recorded_at": "2026-10-22T10:00:00",
            "data_source": "synthetic",
            "power_w": -1,
        },
    )
    assert response.status_code == 422, response.text


def test_create_sensor_reading_rejects_negative_energy(client):
    response = client.post(
        "/sensor-readings",
        json={
            "recorded_at": "2026-10-22T10:00:00",
            "data_source": "synthetic",
            "energy_wh": -1,
        },
    )
    assert response.status_code == 422, response.text


def test_create_sensor_reading_rejects_humidity_above_100(client):
    response = client.post(
        "/sensor-readings",
        json={
            "recorded_at": "2026-10-22T10:00:00",
            "data_source": "synthetic",
            "humidity_pct": 101,
        },
    )
    assert response.status_code == 422, response.text


def test_create_sensor_reading_rejects_fan_pwm_above_100(client):
    response = client.post(
        "/sensor-readings",
        json={
            "recorded_at": "2026-10-22T10:00:00",
            "data_source": "synthetic",
            "fan_pwm_pct": 101,
        },
    )
    assert response.status_code == 422, response.text


def test_all_resource_list_endpoints_return_200(client):
    endpoints = [
        "/datasets",
        "/devices",
        "/experiments",
        "/sensor-readings",
        "/model-runs",
        "/predictions",
        "/carbon-factors",
        "/anomaly-results",
        "/carbon-emissions",
        "/optimization-recommendations",
    ]

    failures = []
    for endpoint in endpoints:
        response = client.get(endpoint)
        if response.status_code != 200:
            failures.append(
                f"{endpoint}: expected 200, got "
                f"{response.status_code}; response={response.text}"
            )

    assert not failures, "\n".join(failures)


def test_all_resource_detail_endpoints_return_404_for_missing_ids(client):
    endpoints = [
        "/datasets/999999999",
        "/devices/999999999",
        "/experiments/999999999",
        "/sensor-readings/999999999",
        "/model-runs/999999999",
        "/predictions/999999999",
        "/carbon-factors/999999999",
        "/anomaly-results/999999999",
        "/carbon-emissions/999999999",
        "/optimization-recommendations/999999999",
    ]

    failures = []
    for endpoint in endpoints:
        response = client.get(endpoint)
        if response.status_code != 404:
            failures.append(
                f"{endpoint}: expected 404, got "
                f"{response.status_code}; response={response.text}"
            )

    assert not failures, "\n".join(failures)


def test_all_patch_endpoints_reject_empty_payloads(client):
    cases = [
        ("/datasets/999999999", 400),
        ("/carbon-factors/999999999", 422),
        ("/devices/999999999", 400),
        ("/experiments/999999999", 400),
        ("/sensor-readings/999999999", 400),
        ("/model-runs/999999999", 400),
        ("/predictions/999999999", 400),
        ("/optimization-recommendations/999999999", 422),
    ]

    failures = []
    for endpoint, expected_status in cases:
        response = client.patch(endpoint, json={})
        if response.status_code != expected_status:
            failures.append(
                f"{endpoint}: expected {expected_status}, "
                f"got {response.status_code}; response={response.text}"
            )

    assert not failures, "\n".join(failures)


def test_all_patch_endpoints_return_404_for_missing_ids(client):
    cases = [
        ("/datasets/999999999", {"name": "pytest-missing"}),
        ("/carbon-factors/999999999", {"factor_kg_co2e_per_kwh": 1.0}),
        ("/devices/999999999", {"device_name": "pytest-missing"}),
        ("/experiments/999999999", {"experiment_name": "pytest-missing"}),
        ("/sensor-readings/999999999", {"power_w": 1.0}),
        ("/model-runs/999999999", {"model_name": "pytest-missing"}),
        ("/predictions/999999999", {"target_variable": "energy_kwh"}),
        (
            "/optimization-recommendations/999999999",
            {"title": "pytest-missing"},
        ),
    ]

    failures = []
    for endpoint, payload in cases:
        response = client.patch(endpoint, json=payload)
        if response.status_code != 404:
            failures.append(
                f"{endpoint}: expected 404, got {response.status_code}; "
                f"response={response.text}"
            )

    assert not failures, "\n".join(failures)


def test_create_dataset_requires_name(client):
    response = client.post("/datasets", json={"data_type": "synthetic"})
    assert response.status_code == 422


def test_create_dataset_requires_data_type(client):
    response = client.post("/datasets", json={"name": "pytest-dataset"})
    assert response.status_code == 422


def test_create_dataset_rejects_invalid_data_type(client):
    response = client.post(
        "/datasets",
        json={"name": "pytest-dataset", "data_type": "invalid"},
    )
    assert response.status_code == 422


def test_create_dataset_rejects_empty_name(client):
    response = client.post(
        "/datasets",
        json={"name": "", "data_type": "synthetic"},
    )
    assert response.status_code == 422


def test_create_device_requires_device_type(client):
    response = client.post(
        "/devices",
        json={"device_name": "pytest-device", "data_source": "synthetic"},
    )
    assert response.status_code == 422


def test_create_device_requires_data_source(client):
    response = client.post(
        "/devices",
        json={"device_name": "pytest-device", "device_type": "sensor"},
    )
    assert response.status_code == 422


def test_create_device_rejects_empty_device_type(client):
    response = client.post(
        "/devices",
        json={
            "device_name": "pytest-device",
            "device_type": "",
            "data_source": "synthetic",
        },
    )
    assert response.status_code == 422


def test_create_experiment_requires_experiment_name(client):
    response = client.post(
        "/experiments",
        json={"data_source": "synthetic"},
    )
    assert response.status_code == 422


def test_create_experiment_requires_data_source(client):
    response = client.post(
        "/experiments",
        json={"experiment_name": "pytest-experiment"},
    )
    assert response.status_code == 422


def test_create_experiment_rejects_invalid_data_source(client):
    response = client.post(
        "/experiments",
        json={
            "experiment_name": "pytest-experiment",
            "data_source": "invalid",
        },
    )
    assert response.status_code == 422


def test_create_carbon_factor_requires_region(client):
    response = client.post(
        "/carbon-factors",
        json={
            "factor_kg_co2e_per_kwh": 0.5,
            "source_name": "pytest-source",
            "reference_year": 2026,
        },
    )
    assert response.status_code == 422


def test_create_carbon_factor_requires_source_name(client):
    response = client.post(
        "/carbon-factors",
        json={
            "region": "pytest-region",
            "factor_kg_co2e_per_kwh": 0.5,
            "reference_year": 2026,
        },
    )
    assert response.status_code == 422


def test_create_carbon_factor_rejects_negative_factor(client):
    response = client.post(
        "/carbon-factors",
        json={
            "region": "pytest-region",
            "factor_kg_co2e_per_kwh": -0.1,
            "source_name": "pytest-source",
            "reference_year": 2026,
        },
    )
    assert response.status_code == 422


def test_create_carbon_factor_rejects_year_below_minimum(client):
    response = client.post(
        "/carbon-factors",
        json={
            "region": "pytest-region",
            "factor_kg_co2e_per_kwh": 0.5,
            "source_name": "pytest-source",
            "reference_year": 1899,
        },
    )
    assert response.status_code == 422


def test_create_carbon_factor_rejects_year_above_maximum(client):
    response = client.post(
        "/carbon-factors",
        json={
            "region": "pytest-region",
            "factor_kg_co2e_per_kwh": 0.5,
            "source_name": "pytest-source",
            "reference_year": 2201,
        },
    )
    assert response.status_code == 422


def test_create_model_run_requires_model_name(client):
    response = client.post(
        "/model-runs",
        json={"model_type": "pytest-model"},
    )
    assert response.status_code == 422


def test_create_model_run_requires_model_type(client):
    response = client.post(
        "/model-runs",
        json={"model_name": "pytest-model"},
    )
    assert response.status_code == 422


def test_create_model_run_rejects_empty_model_name(client):
    response = client.post(
        "/model-runs",
        json={
            "model_name": "",
            "model_type": "pytest-model",
        },
    )
    assert response.status_code == 422


def test_create_model_run_rejects_empty_model_type(client):
    response = client.post(
        "/model-runs",
        json={
            "model_name": "pytest-model",
            "model_type": "",
        },
    )
    assert response.status_code == 422


def test_create_model_run_rejects_nonpositive_dataset_id(client):
    response = client.post(
        "/model-runs",
        json={
            "model_name": "pytest-model",
            "model_type": "pytest-model",
            "dataset_id": 0,
        },
    )
    assert response.status_code == 422


def test_create_anomaly_result_requires_is_anomaly(client):
    response = client.post(
        "/anomaly-results",
        json={},
    )
    assert response.status_code == 422


def test_create_anomaly_result_rejects_nonpositive_reading_id(client):
    response = client.post(
        "/anomaly-results",
        json={"is_anomaly": True, "reading_id": 0},
    )
    assert response.status_code == 422


def test_create_anomaly_result_rejects_nonpositive_model_run_id(client):
    response = client.post(
        "/anomaly-results",
        json={"is_anomaly": True, "model_run_id": 0},
    )
    assert response.status_code == 422


def test_create_anomaly_result_rejects_invalid_severity(client):
    response = client.post(
        "/anomaly-results",
        json={"is_anomaly": True, "severity": "extreme"},
    )
    assert response.status_code == 422


def test_create_anomaly_result_rejects_infinite_score():
    import math
    from pydantic import ValidationError
    from app.main import AnomalyResultCreate

    try:
        AnomalyResultCreate(
            is_anomaly=True,
            anomaly_score=math.inf,
        )
    except ValidationError as exc:
        assert any(
            error["type"] == "finite_number"
            for error in exc.errors()
        )
    else:
        raise AssertionError("Infinite anomaly_score should be rejected")


def test_create_optimization_recommendation_requires_type(client):
    response = client.post(
        "/optimization-recommendations",
        json={
            "title": "pytest recommendation",
            "description": "pytest description",
        },
    )
    assert response.status_code == 422


def test_create_optimization_recommendation_requires_title(client):
    response = client.post(
        "/optimization-recommendations",
        json={
            "recommendation_type": "energy_saving",
            "description": "pytest description",
        },
    )
    assert response.status_code == 422


def test_create_optimization_recommendation_rejects_empty_title(client):
    response = client.post(
        "/optimization-recommendations",
        json={
            "recommendation_type": "energy_saving",
            "title": "",
            "description": "pytest description",
        },
    )
    assert response.status_code == 422


def test_create_optimization_recommendation_rejects_invalid_status(client):
    response = client.post(
        "/optimization-recommendations",
        json={
            "recommendation_type": "energy_saving",
            "title": "pytest recommendation",
            "description": "pytest description",
            "status": "unknown",
        },
    )
    assert response.status_code == 422


def test_create_optimization_recommendation_rejects_nonpositive_device_id(client):
    response = client.post(
        "/optimization-recommendations",
        json={
            "recommendation_type": "energy_saving",
            "title": "pytest recommendation",
            "description": "pytest description",
            "device_id": 0,
        },
    )
    assert response.status_code == 422


def test_create_optimization_recommendation_rejects_negative_energy_saving(client):
    response = client.post(
        "/optimization-recommendations",
        json={
            "recommendation_type": "energy_saving",
            "title": "pytest recommendation",
            "description": "pytest description",
            "estimated_energy_saving_kwh": -1,
        },
    )
    assert response.status_code == 422


def test_update_model_run_rejects_nonexistent_dataset(client):
    model_response = client.post(
        "/model-runs",
        json={
            "model_name": "pytest-update-dataset-check",
            "model_type": "test",
        },
    )
    assert model_response.status_code == 201, model_response.text
    model_run_id = model_response.json()["model_run_id"]

    response = client.patch(
        f"/model-runs/{model_run_id}",
        json={"dataset_id": 999999999},
    )

    assert response.status_code == 404, response.text
    assert "Dataset 999999999 not found" in response.text


def test_update_model_run_rejects_completed_time_before_started_time(client):
    response = client.patch(
        "/model-runs/999999999",
        json={
            "training_started_at": "2026-01-02T10:00:00",
            "training_completed_at": "2026-01-01T10:00:00",
        },
    )

    assert response.status_code == 422, response.text
    assert "training_completed_at must be >= training_started_at" in response.text


def test_update_model_run_rejects_incompatible_timestamp_timezones(client):
    response = client.patch(
        "/model-runs/999999999",
        json={
            "training_started_at": "2026-01-01T10:00:00Z",
            "training_completed_at": "2026-01-01T11:00:00",
        },
    )

    assert response.status_code == 422, response.text
    assert "Training timestamps must use compatible timezones" in response.text


def test_update_model_run_rejects_completed_time_before_started_time_in_existing_record_mocked(client):
    from datetime import datetime
    from unittest.mock import MagicMock
    import app.main as main

    fake_session = MagicMock()
    existing_row = {
        "model_run_id": 999992,
        "model_name": "pytest-timestamp-order-model",
        "model_type": "pytest-model",
        "model_version": None,
        "dataset_id": None,
        "target_variable": None,
        "feature_names": None,
        "parameters": None,
        "metrics": None,
        "model_file_path": None,
        "training_started_at": datetime(2026, 1, 2, 10, 0),
        "training_completed_at": datetime(2026, 1, 3, 10, 0),
        "created_at": datetime(2026, 1, 1, 0, 0),
    }
    fake_session.execute.return_value.mappings.return_value.first.return_value = existing_row

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.patch(
            "/model-runs/999992",
            json={"training_completed_at": "2026-01-01T10:00:00"},
        )

        assert response.status_code == 422, response.text
        assert response.json()["detail"] == (
            "training_completed_at must be >= training_started_at"
        )
        fake_session.execute.assert_called_once()
        fake_session.rollback.assert_called_once()
        fake_session.commit.assert_not_called()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_update_model_run_rejects_incompatible_timezones_in_existing_record_mocked(client):
    from datetime import datetime, timezone
    from unittest.mock import MagicMock
    import app.main as main

    fake_session = MagicMock()
    existing_row = {
        "model_run_id": 999993,
        "model_name": "pytest-timezone-model",
        "model_type": "pytest-model",
        "model_version": None,
        "dataset_id": None,
        "target_variable": None,
        "feature_names": None,
        "parameters": None,
        "metrics": None,
        "model_file_path": None,
        "training_started_at": datetime(2026, 1, 1, 10, 0, tzinfo=timezone.utc),
        "training_completed_at": datetime(2026, 1, 1, 11, 0),
        "created_at": datetime(2026, 1, 1, 0, 0),
    }
    fake_session.execute.return_value.mappings.return_value.first.return_value = existing_row

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.patch(
            "/model-runs/999993",
            json={"model_name": "pytest-timezone-updated"},
        )

        assert response.status_code == 422, response.text
        assert response.json()["detail"] == (
            "Training timestamps must use compatible timezones"
        )
        fake_session.execute.assert_called_once()
        fake_session.rollback.assert_called_once()
        fake_session.commit.assert_not_called()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_update_model_run_returns_503_on_database_error_mocked(client):
    from datetime import datetime
    from unittest.mock import MagicMock
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    fake_session = MagicMock()
    existing_row = {
        "model_run_id": 999991,
        "model_name": "pytest-database-error-model",
        "model_type": "pytest-model",
        "model_version": None,
        "dataset_id": None,
        "target_variable": None,
        "feature_names": None,
        "parameters": None,
        "metrics": None,
        "model_file_path": None,
        "training_started_at": None,
        "training_completed_at": None,
        "created_at": datetime(2026, 1, 1, 0, 0),
    }

    fake_session.execute.side_effect = [
        MagicMock(mappings=MagicMock(
            return_value=MagicMock(first=MagicMock(return_value=existing_row))
        )),
        SQLAlchemyError("simulated update failure"),
    ]

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.patch(
            "/model-runs/999991",
            json={"model_name": "pytest-database-error-updated"},
        )

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to update model run"
        assert fake_session.execute.call_count == 2
        fake_session.rollback.assert_called_once()
        fake_session.commit.assert_not_called()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_update_model_run_updates_model_name(client):
    create_response = client.post(
        "/model-runs",
        json={
            "model_name": "pytest-model-before-update",
            "model_type": "test",
        },
    )
    assert create_response.status_code == 201, create_response.text
    model_run_id = create_response.json()["model_run_id"]

    response = client.patch(
        f"/model-runs/{model_run_id}",
        json={"model_name": "pytest-model-after-update"},
    )

    assert response.status_code == 200, response.text
    assert response.json()["model_run_id"] == model_run_id
    assert response.json()["model_name"] == "pytest-model-after-update"


def test_update_experiment_rejects_empty_payload(client):
    response = client.patch("/experiments/999999999", json={})

    assert response.status_code == 400, response.text
    assert "Provide at least one field to update" in response.text


def test_update_experiment_rejects_nonexistent_id(client):
    response = client.patch(
        "/experiments/999999999",
        json={"experiment_name": "pytest-updated-experiment"},
    )

    assert response.status_code == 404, response.text
    assert "Experiment not found" in response.text


def test_update_experiment_rejects_end_before_start(client):
    response = client.patch(
        "/experiments/999999999",
        json={
            "started_at": "2026-01-02T10:00:00",
            "ended_at": "2026-01-01T10:00:00",
        },
    )

    assert response.status_code == 422, response.text
    assert "ended_at must be >= started_at" in response.text


def test_update_experiment_updates_name(client):
    create_response = client.post(
        "/experiments",
        json={
            "experiment_name": "pytest-experiment-before-update",
            "data_source": "synthetic",
        },
    )
    assert create_response.status_code == 201, create_response.text
    experiment_id = create_response.json()["experiment_id"]

    response = client.patch(
        f"/experiments/{experiment_id}",
        json={"experiment_name": "pytest-experiment-after-update"},
    )

    assert response.status_code == 200, response.text
    assert response.json()["experiment_id"] == experiment_id
    assert response.json()["experiment_name"] == "pytest-experiment-after-update"


def test_update_sensor_reading_rejects_empty_payload(client):
    response = client.patch("/sensor-readings/999999999", json={})

    assert response.status_code == 400, response.text
    assert "Provide at least one field to update" in response.text


def test_update_sensor_reading_rejects_nonexistent_reading(client):
    response = client.patch(
        "/sensor-readings/999999999",
        json={"energy_wh": 10.0},
    )

    assert response.status_code == 404, response.text
    assert "Sensor reading not found" in response.text


def test_update_sensor_reading_rejects_nonexistent_dataset(client):
    create_response = client.post(
        "/sensor-readings",
        json={
            "recorded_at": "2026-10-22T10:00:00",
            "data_source": "synthetic",
        },
    )
    assert create_response.status_code == 201, create_response.text
    reading_id = create_response.json()["reading_id"]

    response = client.patch(
        f"/sensor-readings/{reading_id}",
        json={"dataset_id": 999999999},
    )

    assert response.status_code == 404, response.text
    assert "Referenced dataset_id 999999999 not found" in response.text


def test_update_sensor_reading_rejects_nonexistent_device(client):
    create_response = client.post(
        "/sensor-readings",
        json={
            "recorded_at": "2026-10-22T10:00:00",
            "data_source": "synthetic",
        },
    )
    assert create_response.status_code == 201, create_response.text
    reading_id = create_response.json()["reading_id"]

    response = client.patch(
        f"/sensor-readings/{reading_id}",
        json={"device_id": 999999999},
    )

    assert response.status_code == 404, response.text
    assert "Referenced device_id 999999999 not found" in response.text


def test_update_sensor_reading_rejects_nonexistent_experiment(client):
    create_response = client.post(
        "/sensor-readings",
        json={
            "recorded_at": "2026-10-22T10:00:00",
            "data_source": "synthetic",
        },
    )
    assert create_response.status_code == 201, create_response.text
    reading_id = create_response.json()["reading_id"]

    response = client.patch(
        f"/sensor-readings/{reading_id}",
        json={"experiment_id": 999999999},
    )

    assert response.status_code == 404, response.text
    assert "Referenced experiment_id 999999999 not found" in response.text


def test_update_model_run_rejects_empty_payload(client):
    response = client.patch("/model-runs/999999999", json={})

    assert response.status_code == 400, response.text
    assert "Provide at least one field to update" in response.text


def test_update_model_run_rejects_nonexistent_id(client):
    response = client.patch(
        "/model-runs/999999999",
        json={"model_name": "pytest-missing-model-run"},
    )

    assert response.status_code == 404, response.text
    assert "Model run not found" in response.text


def test_create_carbon_emission_rejects_invalid_reading_id(client):
    response = client.post(
        "/carbon-emissions",
        json={
            "reading_id": 999999999,
            "energy_kwh": 10.0,
            "factor_kg_co2e_per_kwh": 0.5,
            "calculation_method": "pytest",
        },
    )

    assert response.status_code == 422, response.text
    assert "Invalid reading_id" in response.text




def test_create_carbon_emission_rejects_invalid_carbon_factor_id(client):
    response = client.post(
        "/carbon-emissions",
        json={
            "carbon_factor_id": 999999999,
            "energy_kwh": 10.0,
            "factor_kg_co2e_per_kwh": 0.5,
            "calculation_method": "pytest",
        },
    )

    assert response.status_code == 422, response.text
    assert "Invalid carbon_factor_id" in response.text


def test_create_carbon_emission_calculates_emissions(client):
    response = client.post(
        "/carbon-emissions",
        json={
            "energy_kwh": 10.0,
            "factor_kg_co2e_per_kwh": 0.5,
            "calculation_method": "pytest",
        },
    )

    assert response.status_code == 201, response.text

    data = response.json()
    assert data["emissions_kg_co2e"] == 5.0


def test_create_carbon_emission_rejects_mismatched_carbon_factor(client):
    factor_response = client.post(
        "/carbon-factors",
        json={
            "region": "pytest-region",
            "factor_kg_co2e_per_kwh": 0.4,
            "source_name": "pytest",
            "reference_year": 2026,
        },
    )

    assert factor_response.status_code == 201, factor_response.text
    factor_id = factor_response.json()["carbon_factor_id"]

    response = client.post(
        "/carbon-emissions",
        json={
            "carbon_factor_id": factor_id,
            "energy_kwh": 10.0,
            "factor_kg_co2e_per_kwh": 0.5,
            "calculation_method": "pytest",
        },
    )

    assert response.status_code == 422, response.text
    assert (
        "factor_kg_co2e_per_kwh must match the referenced carbon factor"
        in response.text
    )


def test_create_anomaly_result_rejects_invalid_reading_id(client):
    response = client.post(
        "/anomaly-results",
        json={
            "reading_id": 999999999,
            "is_anomaly": True,
        },
    )

    assert response.status_code == 422, response.text
    assert "Invalid reading_id" in response.text


def test_create_anomaly_result_rejects_invalid_model_run_id(client):
    response = client.post(
        "/anomaly-results",
        json={
            "model_run_id": 999999999,
            "is_anomaly": True,
        },
    )

    assert response.status_code == 422, response.text
    assert "Invalid model_run_id" in response.text


def test_list_anomaly_results_rejects_invalid_severity(client):
    response = client.get("/anomaly-results?severity=extreme")

    assert response.status_code == 422, response.text


def test_list_anomaly_results_returns_paginated_structure(client):
    response = client.get("/anomaly-results?limit=5&offset=0")

    assert response.status_code == 200, response.text

    data = response.json()
    assert set(data.keys()) == {"items", "total", "limit", "offset"}
    assert isinstance(data["items"], list)
    assert isinstance(data["total"], int)
    assert data["limit"] == 5
    assert data["offset"] == 0


def test_list_anomaly_results_rejects_zero_limit(client):
    response = client.get("/anomaly-results?limit=0")

    assert response.status_code == 422, response.text


def test_list_anomaly_results_rejects_limit_over_100(client):
    response = client.get("/anomaly-results?limit=101")

    assert response.status_code == 422, response.text


def test_list_anomaly_results_rejects_negative_offset(client):
    response = client.get("/anomaly-results?offset=-1")

    assert response.status_code == 422, response.text


def test_get_anomaly_result_returns_404_for_nonexistent_id(client):
    response = client.get("/anomaly-results/999999999")

    assert response.status_code == 404, response.text
    assert "Anomaly result not found" in response.text




def test_create_optimization_recommendation_rejects_invalid_experiment_id(client):
    response = client.post(
        "/optimization-recommendations",
        json={
            "experiment_id": 999999999,
            "recommendation_type": "energy_saving",
            "title": "Pytest recommendation",
            "description": "Testing invalid experiment reference",
        },
    )

    assert response.status_code == 422, response.text
    assert "Invalid experiment_id" in response.text




def test_create_optimization_recommendation_rejects_invalid_device_id(client):
    response = client.post(
        "/optimization-recommendations",
        json={
            "device_id": 999999999,
            "recommendation_type": "energy_saving",
            "title": "Pytest recommendation",
            "description": "Testing invalid device reference",
        },
    )

    assert response.status_code == 422, response.text
    assert "Invalid device_id" in response.text


def test_create_optimization_recommendation_rejects_invalid_reading_id(client):
    response = client.post(
        "/optimization-recommendations",
        json={
            "reading_id": 999999999,
            "recommendation_type": "energy_saving",
            "title": "Pytest recommendation",
            "description": "Testing invalid sensor reading reference",
        },
    )

    assert response.status_code == 422, response.text
    assert "Invalid reading_id" in response.text


def test_list_optimization_recommendations_returns_paginated_structure(client):
    response = client.get("/optimization-recommendations?limit=5&offset=0")

    assert response.status_code == 200, response.text
    data = response.json()

    assert set(data.keys()) == {"items", "total", "limit", "offset"}
    assert isinstance(data["items"], list)
    assert isinstance(data["total"], int)
    assert data["limit"] == 5
    assert data["offset"] == 0


def test_list_optimization_recommendations_rejects_zero_limit(client):
    response = client.get("/optimization-recommendations?limit=0")

    assert response.status_code == 422, response.text


def test_list_optimization_recommendations_rejects_limit_over_100(client):
    response = client.get("/optimization-recommendations?limit=101")

    assert response.status_code == 422, response.text


def test_list_optimization_recommendations_rejects_negative_offset(client):
    response = client.get("/optimization-recommendations?offset=-1")

    assert response.status_code == 422, response.text


def test_get_optimization_recommendation_returns_404_for_nonexistent_id(client):
    response = client.get("/optimization-recommendations/999999999")

    assert response.status_code == 404, response.text
    assert "Optimization recommendation not found" in response.text


def test_health_returns_503_when_database_connection_fails(client, monkeypatch):
    from sqlalchemy.exc import OperationalError
    import app.main as main

    def fail_connect(*args, **kwargs):
        raise OperationalError(
            "SELECT 1",
            {},
            Exception("Simulated database connection failure"),
        )

    monkeypatch.setattr(main.engine, "connect", fail_connect)

    response = client.get("/health")

    assert response.status_code == 503, response.text
    assert response.json()["detail"] == "Database connection failed"


def test_create_dataset_returns_503_on_database_error(client, monkeypatch):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    def fail_execute(*args, **kwargs):
        raise SQLAlchemyError("Simulated database failure")

    monkeypatch.setattr(main, "get_db", lambda: None)
    from app.core.database import get_db as original_get_db
    main.app.dependency_overrides[original_get_db] = lambda: failing_session()

    class FailingSession:
        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

        def rollback(self):
            pass

    def failing_session():
        return FailingSession()

    try:
        response = client.post(
            "/datasets",
            json={"name": "pytest-error-case", "data_type": "synthetic"},
        )
        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to create dataset"
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)
        main.app.dependency_overrides.pop(main.get_db, None)


def test_create_dataset_returns_created_record(client, monkeypatch):
    import app.main as main

    from datetime import datetime, timezone

    expected = {
        "dataset_id": 987654,
        "name": "pytest-mocked-dataset",
        "source_url": None,
        "source_organization": None,
        "license_name": None,
        "data_type": "synthetic",
        "file_path": None,
        "description": None,
        "downloaded_at": None,
        "created_at": datetime.now(timezone.utc),
    }

    class FakeResult:
        def mappings(self):
            return self

        def one(self):
            return expected

    class FakeSession:
        committed = False

        def execute(self, *args, **kwargs):
            return FakeResult()

        def commit(self):
            self.committed = True

        def rollback(self):
            pass

    fake_session = FakeSession()
    original_get_db = main.get_db

    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.post(
            "/datasets",
            json={"name": "pytest-mocked-dataset", "data_type": "synthetic"},
        )

        assert response.status_code == 201, response.text
        assert response.json()["dataset_id"] == expected["dataset_id"]
        assert response.json()["name"] == expected["name"]
        assert fake_session.committed is True
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_update_dataset_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FailingSession:
        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

        def rollback(self):
            self.rolled_back = True

    fake_session = FailingSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.patch(
            "/datasets/987654",
            json={"name": "pytest-updated-name"},
        )

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to update dataset"
        assert fake_session.rolled_back is True
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_update_dataset_returns_updated_record(client):
    from datetime import datetime, timezone
    import app.main as main

    expected = {
        "dataset_id": 987654,
        "name": "pytest-updated-dataset",
        "source_url": None,
        "source_organization": None,
        "license_name": None,
        "data_type": "synthetic",
        "file_path": None,
        "description": None,
        "downloaded_at": None,
        "created_at": datetime.now(timezone.utc),
    }

    class FakeResult:
        def mappings(self):
            return self

        def first(self):
            return expected

    class FakeSession:
        committed = False

        def execute(self, *args, **kwargs):
            return FakeResult()

        def commit(self):
            self.committed = True

        def rollback(self):
            pass

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.patch(
            "/datasets/987654",
            json={"name": "pytest-updated-dataset"},
        )

        assert response.status_code == 200, response.text
        assert response.json()["dataset_id"] == expected["dataset_id"]
        assert response.json()["name"] == expected["name"]
        assert fake_session.committed is True
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_list_datasets_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/datasets")

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to retrieve datasets"
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_create_device_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        rollback_called = False

        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

        def rollback(self):
            self.rollback_called = True

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.post(
            "/devices",
            json={
                "device_name": "pytest-device",
                "device_type": "energy_meter",
                "data_source": "iot",
            },
        )

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to create device"
        assert fake_session.rollback_called is True
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_list_devices_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/devices")

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to retrieve devices"
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_create_experiment_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        rollback_called = False

        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

        def rollback(self):
            self.rollback_called = True

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.post(
            "/experiments",
            json={
                "experiment_name": "pytest-experiment",
                "data_source": "synthetic",
            },
        )

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to create experiment"
        assert fake_session.rollback_called is True
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_list_experiments_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/experiments")

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to retrieve experiments"
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_create_sensor_reading_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        rollback_called = False

        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

        def rollback(self):
            self.rollback_called = True

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.post(
            "/sensor-readings",
            json={
                "recorded_at": "2026-01-01T12:00:00Z",
                "data_source": "synthetic",
            },
        )

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to create sensor reading"
        assert fake_session.rollback_called is True
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_list_sensor_readings_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/sensor-readings")

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to retrieve sensor readings"
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_list_carbon_factors_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/carbon-factors")

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to retrieve carbon factors"
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_create_carbon_factor_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        rollback_called = False

        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

        def rollback(self):
            self.rollback_called = True

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.post(
            "/carbon-factors",
            json={
                "region": "pytest-region",
                "factor_kg_co2e_per_kwh": 0.5,
                "source_name": "pytest-test-source",
                "reference_year": 2026,
            },
        )

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to create carbon factor"
        assert fake_session.rollback_called is True
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_get_carbon_factor_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/carbon-factors/999999")

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to retrieve carbon factor"
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_update_carbon_factor_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        rollback_called = False

        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

        def rollback(self):
            self.rollback_called = True

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.patch(
            "/carbon-factors/999999",
            json={"source_name": "pytest-updated-source"},
        )

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to update carbon factor"
        assert fake_session.rollback_called is True
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_get_dataset_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/datasets/999999")

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to retrieve dataset"
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_get_device_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/devices/999999")

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to retrieve device"
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_get_experiment_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/experiments/999999")

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to retrieve experiment"
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_get_sensor_reading_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/sensor-readings/999999")

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to retrieve sensor reading"
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_get_carbon_emission_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/carbon-emissions/999999")

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to retrieve carbon emission"
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_get_anomaly_result_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/anomaly-results/999999")

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to retrieve anomaly result"
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_get_optimization_recommendation_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/optimization-recommendations/999999")

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == (
            "Unable to retrieve optimization recommendation"
        )
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_get_model_run_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/model-runs/999999")

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to retrieve model run"
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_update_carbon_factor_rejects_invalid_date_range(client):
    from datetime import date
    import app.main as main

    class FakeResult:
        def mappings(self):
            return self

        def first(self):
            return {
                "carbon_factor_id": 999999,
                "region": "pytest-region",
                "factor_kg_co2e_per_kwh": 0.5,
                "source_name": "pytest-source",
                "source_url": None,
                "reference_year": 2026,
                "valid_from": date(2026, 6, 1),
                "valid_to": date(2026, 12, 31),
            }

    class FakeSession:
        rollback_called = False

        def execute(self, *args, **kwargs):
            return FakeResult()

        def rollback(self):
            self.rollback_called = True

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.patch(
            "/carbon-factors/999999",
            json={
                "valid_from": "2026-12-31",
                "valid_to": "2026-06-01",
            },
        )

        assert response.status_code == 422, response.text
        assert (
            response.json()["detail"]
            == "valid_to must be on or after valid_from"
        )
        assert fake_session.rollback_called is True
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_update_carbon_factor_success_commits_and_returns_updated_record(client):
    from datetime import date, datetime
    import app.main as main

    updated_record = {
        "carbon_factor_id": 999999,
        "region": "pytest-region",
        "factor_kg_co2e_per_kwh": 0.5,
        "source_name": "pytest-updated-source",
        "source_url": None,
        "reference_year": 2026,
        "valid_from": date(2026, 1, 1),
        "valid_to": date(2026, 12, 31),
        "created_at": datetime(2026, 1, 1),
    }

    class FakeResult:
        def mappings(self):
            return self

        def first(self):
            return dict(updated_record)

        def one(self):
            return dict(updated_record)

    class FakeSession:
        commit_called = False
        rollback_called = False
        execute_calls = 0

        def execute(self, *args, **kwargs):
            self.execute_calls += 1
            return FakeResult()

        def commit(self):
            self.commit_called = True

        def rollback(self):
            self.rollback_called = True

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.patch(
            "/carbon-factors/999999",
            json={"source_name": "pytest-updated-source"},
        )

        assert response.status_code == 200, response.text
        assert response.json()["source_name"] == "pytest-updated-source"
        assert fake_session.execute_calls == 2
        assert fake_session.commit_called is True
        assert fake_session.rollback_called is False
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_get_dataset_returns_record_successfully(client):
    from datetime import datetime
    import app.main as main

    dataset_record = {
        "dataset_id": 999999,
        "name": "pytest-dataset",
        "source_url": None,
        "source_organization": None,
        "license_name": None,
        "data_type": "synthetic",
        "file_path": None,
        "description": "Mock dataset for API testing",
        "downloaded_at": None,
        "created_at": datetime(2026, 1, 1),
    }

    class FakeResult:
        def mappings(self):
            return self

        def first(self):
            return dict(dataset_record)

    class FakeSession:
        def execute(self, *args, **kwargs):
            return FakeResult()

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/datasets/999999")

        assert response.status_code == 200, response.text
        assert response.json()["dataset_id"] == 999999
        assert response.json()["name"] == "pytest-dataset"
        assert response.json()["data_type"] == "synthetic"
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_get_device_returns_record_successfully(client, monkeypatch):
    from datetime import datetime
    from unittest.mock import MagicMock
    import app.main as main

    device_record = {
        "device_id": 999999,
        "device_name": "Mock Test Device",
        "device_type": "smart_meter",
        "data_source": "iot",
        "location_label": "Test Location",
        "is_active": True,
        "created_at": datetime(2026, 1, 1, 12, 0, 0),
    }

    fake_session = MagicMock()
    fake_session.execute.return_value.mappings.return_value.first.return_value = (
        device_record
    )

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/devices/999999")

        assert response.status_code == 200
        assert response.json()["device_id"] == 999999
        assert response.json()["device_name"] == "Mock Test Device"
        assert response.json()["device_type"] == "smart_meter"
        assert response.json()["data_source"] == "iot"
        assert response.json()["is_active"] is True
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_get_experiment_returns_record_successfully(client, monkeypatch):
    from datetime import datetime
    from unittest.mock import MagicMock
    import app.main as main

    experiment_record = {
        "experiment_id": 999999,
        "experiment_name": "Mock Test Experiment",
        "description": "Test description",
        "scenario_label": "baseline",
        "data_source": "synthetic",
        "started_at": datetime(2026, 1, 1, 10, 0, 0),
        "ended_at": datetime(2026, 1, 1, 11, 0, 0),
        "notes": "Mocked retrieval test",
        "created_at": datetime(2026, 1, 1, 9, 0, 0),
    }

    fake_session = MagicMock()
    fake_session.execute.return_value.mappings.return_value.first.return_value = (
        experiment_record
    )

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/experiments/999999")

        assert response.status_code == 200
        assert response.json()["experiment_id"] == 999999
        assert response.json()["experiment_name"] == "Mock Test Experiment"
        assert response.json()["data_source"] == "synthetic"
        assert response.json()["scenario_label"] == "baseline"
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_get_sensor_reading_returns_record_successfully(client, monkeypatch):
    from datetime import datetime
    from unittest.mock import MagicMock
    import app.main as main

    reading_record = {
        "reading_id": 999999,
        "dataset_id": None,
        "device_id": None,
        "experiment_id": None,
        "recorded_at": datetime(2026, 1, 1, 12, 0, 0),
        "data_source": "synthetic",
        "voltage_v": 230.0,
        "current_a": 2.0,
        "power_w": 460.0,
        "energy_wh": 120.0,
        "temperature_c": 25.0,
        "humidity_pct": 45.0,
        "pressure_hpa": 1013.0,
        "light_lux": 300.0,
        "occupancy": True,
        "fan_pwm_pct": 50.0,
        "led_level_pct": 75.0,
        "motor_state": False,
        "original_record": None,
        "created_at": datetime(2026, 1, 1, 12, 1, 0),
    }

    fake_session = MagicMock()
    fake_session.execute.return_value.mappings.return_value.first.return_value = (
        reading_record
    )

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/sensor-readings/999999")

        assert response.status_code == 200
        assert response.json()["reading_id"] == 999999
        assert response.json()["data_source"] == "synthetic"
        assert response.json()["voltage_v"] == 230.0
        assert response.json()["power_w"] == 460.0
        assert response.json()["occupancy"] is True
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_get_carbon_emission_returns_record_successfully(client, monkeypatch):
    from datetime import datetime
    from unittest.mock import MagicMock
    import app.main as main

    emission_record = {
        "emission_id": 999999,
        "reading_id": None,
        "carbon_factor_id": None,
        "energy_kwh": 12.5,
        "factor_kg_co2e_per_kwh": 0.42,
        "emissions_kg_co2e": 5.25,
        "calculation_method": "grid_factor",
        "calculated_at": datetime(2026, 1, 1, 12, 0, 0),
    }

    fake_session = MagicMock()
    fake_session.execute.return_value.mappings.return_value.first.return_value = (
        emission_record
    )

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/carbon-emissions/999999")

        assert response.status_code == 200
        assert response.json()["emission_id"] == 999999
        assert response.json()["energy_kwh"] == 12.5
        assert response.json()["factor_kg_co2e_per_kwh"] == 0.42
        assert response.json()["emissions_kg_co2e"] == 5.25
        assert response.json()["calculation_method"] == "grid_factor"
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_get_anomaly_result_returns_record_successfully(client, monkeypatch):
    from datetime import datetime
    from unittest.mock import MagicMock
    import app.main as main

    anomaly_record = {
        "anomaly_id": 999999,
        "reading_id": None,
        "model_run_id": None,
        "anomaly_score": 0.95,
        "is_anomaly": True,
        "severity": "high",
        "explanation": "Mocked anomaly detection result",
        "detected_at": datetime(2026, 1, 1, 12, 0, 0),
    }

    fake_session = MagicMock()
    fake_session.execute.return_value.mappings.return_value.first.return_value = (
        anomaly_record
    )

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/anomaly-results/999999")

        assert response.status_code == 200
        assert response.json()["anomaly_id"] == 999999
        assert response.json()["anomaly_score"] == 0.95
        assert response.json()["is_anomaly"] is True
        assert response.json()["severity"] == "high"
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_list_sensor_readings_applies_optional_filters(client):
    from unittest.mock import MagicMock
    import app.main as main

    fake_session = MagicMock()
    fake_session.execute.side_effect = [
        MagicMock(scalar_one=MagicMock(return_value=0)),
        MagicMock(
            mappings=MagicMock(
                return_value=MagicMock(all=MagicMock(return_value=[]))
            )
        ),
    ]

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get(
            "/sensor-readings",
            params={
                "dataset_id": 1,
                "device_id": 1,
                "experiment_id": 1,
            },
        )

        assert response.status_code == 200, response.text
        assert response.json()["items"] == []
        assert response.json()["total"] == 0
        assert fake_session.execute.call_count == 2

        executed_sql = [
            str(call.args[0])
            for call in fake_session.execute.call_args_list
        ]

        for column in ("dataset_id", "device_id", "experiment_id"):
            assert all(column in sql for sql in executed_sql), (
                f"Expected {column} filter in both SQL statements"
            )
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_list_carbon_factors_applies_optional_filters(client):
    from unittest.mock import MagicMock
    import app.main as main

    fake_session = MagicMock()
    fake_session.execute.side_effect = [
        MagicMock(scalar_one=MagicMock(return_value=0)),
        MagicMock(
            mappings=MagicMock(
                return_value=MagicMock(all=MagicMock(return_value=[]))
            )
        ),
    ]

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get(
            "/carbon-factors",
            params={
                "region": "India",
                "reference_year": 2026,
            },
        )

        assert response.status_code == 200, response.text
        assert response.json()["items"] == []
        assert response.json()["total"] == 0
        assert fake_session.execute.call_count == 2

        executed_sql = [
            str(call.args[0])
            for call in fake_session.execute.call_args_list
        ]

        for column in ("region", "reference_year"):
            assert all(column in sql for sql in executed_sql), (
                f"Expected {column} filter in both SQL statements"
            )
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_get_carbon_factor_returns_record_successfully(client):
    from datetime import date, datetime
    from unittest.mock import MagicMock
    import app.main as main

    carbon_factor_record = {
        "carbon_factor_id": 999999,
        "region": "India",
        "source_name": "Mock test source",
        "source_url": "https://example.com/mock-source",
        "factor_kg_co2e_per_kwh": 0.42,
        "reference_year": 2026,
        "valid_from": date(2026, 1, 1),
        "valid_to": date(2026, 12, 31),
        "created_at": datetime(2026, 1, 1, 12, 0, 0),
    }

    fake_session = MagicMock()
    fake_session.execute.return_value.mappings.return_value.first.return_value = (
        carbon_factor_record
    )

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/carbon-factors/999999")

        assert response.status_code == 200, response.text
        assert response.json()["carbon_factor_id"] == 999999
        assert response.json()["region"] == "India"
        assert response.json()["source_name"] == "Mock test source"
        assert response.json()["factor_kg_co2e_per_kwh"] == 0.42
        assert response.json()["reference_year"] == 2026
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_update_device_returns_503_and_rolls_back_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    from unittest.mock import MagicMock
    import app.main as main

    fake_session = MagicMock()
    fake_session.execute.side_effect = SQLAlchemyError(
        "Simulated device update failure"
    )

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.patch(
            "/devices/999999",
            json={"device_name": "Mock updated device"},
        )

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to update device"
        fake_session.rollback.assert_called_once()
        fake_session.commit.assert_not_called()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_update_experiment_normalizes_timezone_aware_datetimes(client):
    from datetime import datetime
    from unittest.mock import MagicMock
    import app.main as main

    existing_experiment = {
        "experiment_id": 999999,
        "experiment_name": "Mock experiment",
        "data_source": "synthetic",
        "description": None,
        "scenario_label": None,
        "notes": None,
        "started_at": datetime(2026, 1, 1, 10, 0, 0),
        "ended_at": datetime(2026, 1, 1, 11, 0, 0),
        "created_at": datetime(2026, 1, 1, 9, 0, 0),
    }

    updated_experiment = {
        **existing_experiment,
        "started_at": datetime(2026, 1, 1, 10, 0, 0),
        "ended_at": datetime(2026, 1, 1, 12, 0, 0),
    }

    fake_session = MagicMock()
    fake_session.execute.side_effect = [
        MagicMock(
            mappings=MagicMock(
                return_value=MagicMock(first=MagicMock(return_value=existing_experiment))
            )
        ),
        MagicMock(
            mappings=MagicMock(
                return_value=MagicMock(one=MagicMock(return_value=updated_experiment))
            )
        ),
    ]

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.patch(
            "/experiments/999999",
            json={
                "started_at": "2026-01-01T10:00:00+05:30",
                "ended_at": "2026-01-01T12:00:00+05:30",
            },
        )

        assert response.status_code == 200, response.text
        assert response.json()["experiment_id"] == 999999
        fake_session.commit.assert_called_once()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_update_experiment_returns_503_on_database_error(client):
    from unittest.mock import MagicMock
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    fake_session = MagicMock()
    fake_session.execute.side_effect = SQLAlchemyError(
        "Simulated database failure"
    )

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.patch(
            "/experiments/999999",
            json={"experiment_name": "Updated mock experiment"},
        )

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to update experiment"
        fake_session.rollback.assert_called_once()
        fake_session.commit.assert_not_called()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_update_experiment_accepts_mixed_aware_and_naive_datetimes(client):
    from datetime import datetime
    from unittest.mock import MagicMock
    import app.main as main

    existing_experiment = {
        "experiment_id": 999998,
        "experiment_name": "Mixed timezone test",
        "data_source": "synthetic",
        "description": None,
        "scenario_label": None,
        "notes": None,
        "started_at": datetime(2026, 1, 1, 10, 0, 0),
        "ended_at": datetime(2026, 1, 1, 11, 0, 0),
        "created_at": datetime(2026, 1, 1, 9, 0, 0),
    }

    updated_experiment = {
        **existing_experiment,
        "started_at": datetime(2026, 1, 1, 10, 0, 0),
        "ended_at": datetime(2026, 1, 1, 12, 0, 0),
    }

    fake_session = MagicMock()
    fake_session.execute.side_effect = [
        MagicMock(
            mappings=MagicMock(
                return_value=MagicMock(first=MagicMock(return_value=existing_experiment))
            )
        ),
        MagicMock(
            mappings=MagicMock(
                return_value=MagicMock(one=MagicMock(return_value=updated_experiment))
            )
        ),
    ]

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.patch(
            "/experiments/999998",
            json={
                "started_at": "2026-01-01T10:00:00+05:30",
                "ended_at": "2026-01-01T12:00:00",
            },
        )

        assert response.status_code == 200, response.text
        assert response.json()["experiment_id"] == 999998
        fake_session.commit.assert_called_once()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_get_db_yields_session_and_closes_it(monkeypatch):
    from unittest.mock import MagicMock
    import app.core.database as database

    fake_session = MagicMock()
    monkeypatch.setattr(database, "SessionLocal", lambda: fake_session)

    generator = database.get_db()

    yielded_session = next(generator)
    assert yielded_session is fake_session
    fake_session.close.assert_not_called()

    try:
        next(generator)
    except StopIteration:
        pass
    else:
        raise AssertionError("get_db() should finish after yielding once")

    fake_session.close.assert_called_once_with()


def test_settings_raises_error_when_database_url_is_missing(monkeypatch):
    import pytest
    from app.core.config import Settings

    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(
        RuntimeError,
        match=r"DATABASE_URL is missing\. Configure it in backend/\.env",
    ):
        Settings()


def test_update_sensor_reading_returns_record_successfully_mocked(client):
    from datetime import datetime
    from unittest.mock import MagicMock
    import app.main as main

    reading_record = {
        "reading_id": 999997,
        "dataset_id": None,
        "device_id": None,
        "experiment_id": None,
        "recorded_at": datetime(2026, 1, 1, 12, 0, 0),
        "data_source": "synthetic",
        "voltage_v": 230.0,
        "current_a": 2.0,
        "power_w": 460.0,
        "energy_wh": 120.0,
        "temperature_c": 25.0,
        "humidity_pct": 45.0,
        "pressure_hpa": 1013.0,
        "light_lux": 300.0,
        "occupancy": True,
        "fan_pwm_pct": 50.0,
        "led_level_pct": 75.0,
        "motor_state": False,
        "original_record": None,
        "created_at": datetime(2026, 1, 1, 12, 1, 0),
    }

    fake_session = MagicMock()
    fake_session.execute.return_value.mappings.return_value.first.return_value = (
        reading_record
    )
    fake_session.execute.return_value.mappings.return_value.one.return_value = (
        reading_record
    )

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.patch(
            "/sensor-readings/999997",
            json={"energy_wh": 150.0},
        )

        assert response.status_code == 200, response.text
        assert response.json()["reading_id"] == 999997
        assert response.json()["energy_wh"] == 120.0
        fake_session.commit.assert_called_once_with()
        fake_session.rollback.assert_not_called()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

def test_update_sensor_reading_returns_503_on_database_error(client):
    from datetime import datetime
    from unittest.mock import MagicMock
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    reading_record = {
        "reading_id": 999996,
        "dataset_id": None,
        "device_id": None,
        "experiment_id": None,
        "recorded_at": datetime(2026, 1, 1, 12, 0, 0),
        "data_source": "synthetic",
        "voltage_v": 230.0,
        "current_a": 2.0,
        "power_w": 460.0,
        "energy_wh": 120.0,
        "temperature_c": 25.0,
        "humidity_pct": 45.0,
        "pressure_hpa": 1013.0,
        "light_lux": 300.0,
        "occupancy": True,
        "fan_pwm_pct": 50.0,
        "led_level_pct": 75.0,
        "motor_state": False,
        "original_record": None,
        "created_at": datetime(2026, 1, 1, 12, 1, 0),
    }

    fake_session = MagicMock()
    fake_session.execute.return_value.mappings.return_value.first.return_value = (
        reading_record
    )
    fake_session.execute.side_effect = [
        MagicMock(
            mappings=MagicMock(
                return_value=MagicMock(first=MagicMock(return_value=reading_record))
            )
        ),
        SQLAlchemyError("simulated database failure"),
    ]

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.patch(
            "/sensor-readings/999996",
            json={"energy_wh": 150.0},
        )

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to update sensor reading"
        fake_session.rollback.assert_called_once_with()
        fake_session.commit.assert_not_called()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_create_model_run_returns_404_for_missing_dataset_mocked(client):
    from unittest.mock import MagicMock
    import app.main as main

    fake_session = MagicMock()
    fake_session.execute.return_value.first.return_value = None

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.post(
            "/model-runs",
            json={
                "model_name": "pytest-missing-dataset",
                "model_type": "pytest-model",
                "dataset_id": 999999999,
            },
        )

        assert response.status_code == 404, response.text
        assert response.json()["detail"] == "Dataset 999999999 not found"
        fake_session.execute.assert_called_once()
        fake_session.rollback.assert_called_once_with()
        fake_session.commit.assert_not_called()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

def test_create_model_run_returns_503_on_database_error_mocked(client):
    from unittest.mock import MagicMock
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    fake_session = MagicMock()
    fake_session.execute.side_effect = SQLAlchemyError(
        "simulated database failure"
    )

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.post(
            "/model-runs",
            json={
                "model_name": "pytest-database-error",
                "model_type": "pytest-model",
            },
        )

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to create model run"
        fake_session.rollback.assert_called_once_with()
        fake_session.commit.assert_not_called()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_list_model_runs_applies_dataset_filter_mocked(client):
    from unittest.mock import MagicMock
    import app.main as main

    fake_session = MagicMock()
    count_result = MagicMock()
    count_result.scalar_one.return_value = 1

    rows_result = MagicMock()
    rows_result.mappings.return_value.all.return_value = [
        {
            "model_run_id": 999995,
            "dataset_id": 123,
            "model_name": "pytest-filter-model",
            "model_type": "pytest-model",
        }
    ]

    fake_session.execute.side_effect = [count_result, rows_result]

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/model-runs?dataset_id=123")

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["total"] == 1
        assert len(body["items"]) == 1
        assert body["items"][0]["dataset_id"] == 123
        assert body["items"][0]["model_run_id"] == 999995
        assert fake_session.execute.call_count == 2
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_list_model_runs_returns_503_on_database_error_mocked(client):
    from unittest.mock import MagicMock
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    fake_session = MagicMock()
    fake_session.execute.side_effect = SQLAlchemyError(
        "simulated database failure"
    )

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/model-runs")

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to list model runs"
        assert fake_session.execute.call_count == 1
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

def test_get_model_run_returns_record_successfully_mocked(client):
    from unittest.mock import MagicMock
    import app.main as main

    fake_session = MagicMock()
    row = {
        "model_run_id": 999994,
        "model_name": "pytest-retrieval-model",
        "model_type": "pytest-model",
        "model_version": None,
        "dataset_id": 123,
        "target_variable": None,
        "feature_names": None,
        "parameters": None,
        "metrics": None,
        "model_file_path": None,
        "training_started_at": None,
        "training_completed_at": None,
        "created_at": "2026-01-01T00:00:00",
    }
    fake_session.execute.return_value.mappings.return_value.first.return_value = row

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/model-runs/999994")

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["model_run_id"] == 999994
        assert body["dataset_id"] == 123
        assert body["model_name"] == "pytest-retrieval-model"
        fake_session.execute.assert_called_once()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)
def test_create_prediction_returns_503_on_database_error(client, monkeypatch):
    from unittest.mock import MagicMock
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    fake_session = MagicMock()
    fake_session.execute.side_effect = SQLAlchemyError(
        "Simulated database failure"
    )

    monkeypatch.setattr(
        main,
        "validate_prediction_references",
        lambda db, values: None,
    )

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.post(
            "/predictions",
            json={
                "model_run_id": 999999,
                "reading_id": None,
                "experiment_id": None,
                "target_variable": "energy_kwh",
            },
        )

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to create prediction"
        fake_session.rollback.assert_called_once()
        fake_session.commit.assert_not_called()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)
def test_create_prediction_succeeds_with_mocked_session(client, monkeypatch):
    from unittest.mock import MagicMock
    import app.main as main

    fake_session = MagicMock()
    row = {
        "prediction_id": 987654,
        "model_run_id": 999999,
        "reading_id": None,
        "experiment_id": None,
        "predicted_at": "2026-01-01T00:00:00",
        "target_variable": "energy_kwh",
        "predicted_value": 42.5,
        "actual_value": None,
        "predicted_label": None,
        "confidence": 0.95,
    }

    fake_session.execute.return_value.mappings.return_value.one.return_value = row

    monkeypatch.setattr(
        main,
        "validate_prediction_references",
        lambda db, values: None,
    )

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.post(
            "/predictions",
            json={
                "model_run_id": 999999,
                "reading_id": None,
                "experiment_id": None,
                "target_variable": "energy_kwh",
                "predicted_value": 42.5,
                "confidence": 0.95,
            },
        )

        assert response.status_code == 201, response.text
        body = response.json()
        assert body["prediction_id"] == 987654
        assert body["model_run_id"] == 999999
        assert body["target_variable"] == "energy_kwh"
        assert body["predicted_value"] == 42.5
        assert body["confidence"] == 0.95
        fake_session.execute.assert_called_once()
        fake_session.commit.assert_called_once()
        fake_session.rollback.assert_not_called()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

def test_list_predictions_returns_503_on_database_error(client, monkeypatch):
    from unittest.mock import MagicMock
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    fake_session = MagicMock()
    fake_session.execute.side_effect = SQLAlchemyError("simulated database failure")
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/predictions")

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to list predictions"
        fake_session.execute.assert_called_once()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)
def test_list_predictions_combines_all_filters_with_mocked_session(
    client, monkeypatch
):
    from unittest.mock import MagicMock
    import app.main as main

    fake_session = MagicMock()
    count_result = MagicMock()
    count_result.scalar_one.return_value = 0
    rows_result = MagicMock()
    rows_result.mappings.return_value.all.return_value = []
    fake_session.execute.side_effect = [count_result, rows_result]

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get(
            "/predictions",
            params={
                "model_run_id": 10,
                "reading_id": 20,
                "experiment_id": 30,
                "limit": 5,
                "offset": 0,
            },
        )

        assert response.status_code == 200, response.text
        assert response.json() == {
            "items": [],
            "total": 0,
            "limit": 5,
            "offset": 0,
        }
        assert fake_session.execute.call_count == 2

        count_query = fake_session.execute.call_args_list[0].args[0]
        list_query = fake_session.execute.call_args_list[1].args[0]

        for query in (count_query, list_query):
            sql = str(query)
            assert "model_run_id" in sql
            assert "reading_id" in sql
            assert "experiment_id" in sql
            assert " AND " in sql
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)
def test_get_prediction_returns_404_when_missing(client, monkeypatch):
    from unittest.mock import MagicMock
    import app.main as main

    fake_session = MagicMock()
    fake_session.execute.return_value.mappings.return_value.first.return_value = None

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/predictions/987654321")

        assert response.status_code == 404, response.text
        assert response.json()["detail"] == "Prediction not found"
        fake_session.execute.assert_called_once()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)
def test_get_prediction_returns_503_on_database_error(client, monkeypatch):
    from unittest.mock import MagicMock
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    fake_session = MagicMock()
    fake_session.execute.side_effect = SQLAlchemyError(
        "simulated database failure"
    )

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/predictions/987654321")

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == "Unable to retrieve prediction"
        fake_session.execute.assert_called_once()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)
def test_patch_prediction_rejects_empty_payload(client):
    response = client.patch("/predictions/987654321", json={})

    assert response.status_code == 400, response.text
    assert response.json()["detail"] == "No fields supplied for update"
def test_patch_prediction_rejects_null_model_run_id(client):
    response = client.patch(
        "/predictions/987654321",
        json={"model_run_id": None},
    )

    assert response.status_code == 422, response.text
    assert response.json()["detail"] == "model_run_id cannot be null"
def test_patch_prediction_rejects_null_target_variable(client):
    response = client.patch(
        "/predictions/987654321",
        json={"target_variable": None},
    )

    assert response.status_code == 422, response.text
    assert response.json()["detail"] == "target_variable cannot be null"
def test_patch_prediction_rejects_null_predicted_at(client):
    response = client.patch(
        "/predictions/987654321",
        json={"predicted_at": None},
    )

    assert response.status_code == 422, response.text
    assert response.json()["detail"] == "predicted_at cannot be null"

def test_patch_prediction_returns_404_when_missing(client):
    from unittest.mock import MagicMock
    import app.main as main

    fake_session = MagicMock()
    fake_session.execute.return_value.mappings.return_value.first.return_value = None
    original_get_db = main.get_db

    def override_get_db():
        yield fake_session

    main.app.dependency_overrides[original_get_db] = override_get_db
    try:
        response = client.patch(
            "/predictions/987654321",
            json={"predicted_value": 43.5},
        )
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

    assert response.status_code == 404, response.text
    assert response.json()["detail"] == "Prediction not found"
    fake_session.rollback.assert_called_once()
    fake_session.commit.assert_not_called()

def test_patch_prediction_returns_503_on_database_error(client):
    from unittest.mock import MagicMock
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    fake_session = MagicMock()
    fake_session.execute.side_effect = SQLAlchemyError("simulated database failure")
    original_get_db = main.get_db

    def override_get_db():
        yield fake_session

    main.app.dependency_overrides[original_get_db] = override_get_db
    try:
        response = client.patch(
            "/predictions/987654321",
            json={"predicted_value": 43.5},
        )
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

    assert response.status_code == 503, response.text
    assert response.json()["detail"] == "Unable to update prediction"
    fake_session.rollback.assert_called_once()
    fake_session.commit.assert_not_called()

def test_patch_prediction_succeeds_with_mocked_session(client, monkeypatch):
    from unittest.mock import MagicMock
    import app.main as main

    existing = {
        "prediction_id": 987654,
        "model_run_id": 999999,
        "reading_id": None,
        "experiment_id": None,
        "predicted_at": "2026-01-01T00:00:00",
        "target_variable": "energy_kwh",
        "predicted_value": 42.5,
        "actual_value": None,
        "predicted_label": None,
        "confidence": 0.95,
    }
    updated = {**existing, "predicted_value": 43.5}

    first_result = MagicMock()
    first_result.mappings.return_value.first.return_value = existing
    update_result = MagicMock()
    update_result.mappings.return_value.one.return_value = updated

    fake_session = MagicMock()
    fake_session.execute.side_effect = [first_result, update_result]
    original_get_db = main.get_db

    monkeypatch.setattr(main, "validate_prediction_references", lambda db, updates: None)

    def override_get_db():
        yield fake_session

    main.app.dependency_overrides[original_get_db] = override_get_db
    try:
        response = client.patch(
            "/predictions/987654",
            json={"predicted_value": 43.5},
        )
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

    assert response.status_code == 200, response.text
    assert response.json()["prediction_id"] == 987654
    assert response.json()["predicted_value"] == 43.5
    assert fake_session.execute.call_count == 2
    fake_session.commit.assert_called_once()
    fake_session.rollback.assert_not_called()

def test_list_carbon_emissions_returns_503_on_database_error(client):
    from unittest.mock import MagicMock
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    fake_session = MagicMock()
    fake_session.execute.side_effect = SQLAlchemyError(
        "simulated database failure"
    )
    original_get_db = main.get_db

    def override_get_db():
        yield fake_session

    main.app.dependency_overrides[original_get_db] = override_get_db
    try:
        response = client.get("/carbon-emissions")
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

    assert response.status_code == 503, response.text
    assert response.json()["detail"] == "Unable to list carbon emissions"
    fake_session.execute.assert_called_once()

def test_list_carbon_emissions_combines_filters_with_mocked_session(client):
    from unittest.mock import MagicMock
    import app.main as main

    row = {
        "emission_id": 7,
        "reading_id": 20,
        "carbon_factor_id": 30,
        "energy_kwh": 2.0,
        "factor_kg_co2e_per_kwh": 0.5,
        "emissions_kg_co2e": 1.0,
    }

    count_result = MagicMock()
    count_result.scalar_one.return_value = 1

    rows_result = MagicMock()
    rows_result.mappings.return_value.all.return_value = [row]

    fake_session = MagicMock()
    fake_session.execute.side_effect = [count_result, rows_result]
    original_get_db = main.get_db

    def override_get_db():
        yield fake_session

    main.app.dependency_overrides[original_get_db] = override_get_db
    try:
        response = client.get(
            "/carbon-emissions",
            params={
                "reading_id": 20,
                "carbon_factor_id": 30,
                "limit": 5,
                "offset": 0,
            },
        )
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["items"] == [row]
    assert body["total"] == 1
    assert body["limit"] == 5
    assert body["offset"] == 0
    assert fake_session.execute.call_count == 2

    count_sql = str(fake_session.execute.call_args_list[0].args[0])
    rows_sql = str(fake_session.execute.call_args_list[1].args[0])
    for sql in (count_sql, rows_sql):
        assert "reading_id" in sql
        assert "carbon_factor_id" in sql
        assert " AND " in sql

def test_get_carbon_emission_returns_404_when_missing(client):
    from unittest.mock import MagicMock
    import app.main as main

    fake_session = MagicMock()
    fake_session.execute.return_value.mappings.return_value.first.return_value = None
    original_get_db = main.get_db

    def override_get_db():
        yield fake_session

    main.app.dependency_overrides[original_get_db] = override_get_db
    try:
        response = client.get("/carbon-emissions/987654321")
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

    assert response.status_code == 404, response.text
    assert response.json()["detail"] == "Carbon emission not found"
    fake_session.execute.assert_called_once()

def test_create_anomaly_result_returns_503_on_database_error(client):
    from unittest.mock import MagicMock
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    fake_session = MagicMock()
    fake_session.execute.side_effect = SQLAlchemyError(
        "simulated database failure"
    )

    original_get_db = main.get_db

    def override_get_db():
        yield fake_session

    main.app.dependency_overrides[original_get_db] = override_get_db
    try:
        response = client.post(
            "/anomaly-results",
            json={
                "reading_id": None,
                "model_run_id": None,
                "anomaly_score": 0.95,
                "is_anomaly": True,
                "severity": "high",
                "explanation": "Mocked anomaly test",
            },
        )
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

    assert response.status_code == 503, response.text
    assert response.json()["detail"] == "Unable to create anomaly result"
    fake_session.rollback.assert_called_once()

def test_list_anomaly_results_returns_503_on_database_error(client):
    from unittest.mock import MagicMock
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    fake_session = MagicMock()
    fake_session.execute.side_effect = SQLAlchemyError(
        "simulated database failure"
    )

    original_get_db = main.get_db

    def override_get_db():
        yield fake_session

    main.app.dependency_overrides[original_get_db] = override_get_db
    try:
        response = client.get("/anomaly-results")
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

    assert response.status_code == 503, response.text
    assert response.json()["detail"] == "Unable to list anomaly results"
    fake_session.execute.assert_called_once()

def test_list_anomaly_results_combines_filters_with_mocked_session(client):
    from datetime import datetime
    from unittest.mock import MagicMock
    import app.main as main

    anomaly_record = {
        "anomaly_id": 7,
        "reading_id": 20,
        "model_run_id": 30,
        "anomaly_score": 0.95,
        "is_anomaly": True,
        "severity": "high",
        "explanation": "Mocked anomaly result",
        "detected_at": datetime(2026, 1, 1, 12, 0, 0),
    }

    fake_session = MagicMock()
    count_result = MagicMock()
    count_result.scalar_one.return_value = 1
    rows_result = MagicMock()
    rows_result.mappings.return_value.all.return_value = [anomaly_record]
    fake_session.execute.side_effect = [count_result, rows_result]

    original_get_db = main.get_db

    def override_get_db():
        yield fake_session

    main.app.dependency_overrides[original_get_db] = override_get_db
    try:
        response = client.get(
            "/anomaly-results"
            "?reading_id=20&model_run_id=30&is_anomaly=true"
            "&severity=high&limit=5&offset=0"
        )
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

    assert response.status_code == 200, response.text
    data = response.json()
    assert data["total"] == 1
    assert data["limit"] == 5
    assert data["offset"] == 0
    assert len(data["items"]) == 1
    assert data["items"][0]["anomaly_id"] == 7
    assert data["items"][0]["reading_id"] == 20
    assert data["items"][0]["model_run_id"] == 30
    assert data["items"][0]["is_anomaly"] is True
    assert data["items"][0]["severity"] == "high"
    assert fake_session.execute.call_count == 2

    count_sql = str(fake_session.execute.call_args_list[0].args[0])
    rows_sql = str(fake_session.execute.call_args_list[1].args[0])

    for column in ("reading_id", "model_run_id", "is_anomaly", "severity"):
        assert column in count_sql, f"{column} missing from count query"
        assert column in rows_sql, f"{column} missing from results query"

def test_list_optimization_recommendations_combines_filters_with_mocked_session(client, monkeypatch):
    from unittest.mock import MagicMock
    import app.main as main

    recommendation_record = {
        "recommendation_id": 7,
        "experiment_id": 10,
        "device_id": 20,
        "reading_id": 30,
        "recommendation_type": "energy_saving",
        "title": "Mocked recommendation",
        "description": "Combined-filter test",
        "estimated_energy_saving_kwh": 12.5,
        "status": "approved",
    }

    fake_session = MagicMock()
    count_result = MagicMock()
    count_result.scalar_one.return_value = 1
    rows_result = MagicMock()
    rows_result.mappings.return_value.all.return_value = [recommendation_record]
    fake_session.execute.side_effect = [count_result, rows_result]

    def override_get_db():
        yield fake_session

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = override_get_db
    try:
        response = client.get(
            "/optimization-recommendations",
            params={
                "experiment_id": 10,
                "device_id": 20,
                "reading_id": 30,
                "status": "approved",
                "limit": 5,
                "offset": 0,
            },
        )
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

    assert response.status_code == 200, response.text
    data = response.json()
    assert data["total"] == 1
    assert data["limit"] == 5
    assert data["offset"] == 0
    assert data["items"][0]["recommendation_id"] == 7
    assert data["items"][0]["status"] == "approved"
    assert fake_session.execute.call_count == 2

    sql_statements = [
        str(call.args[0]).lower()
        for call in fake_session.execute.call_args_list
    ]
    for field in ("experiment_id", "device_id", "reading_id", "status"):
        assert any(field in statement for statement in sql_statements), field

def test_list_optimization_recommendations_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/optimization-recommendations")

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == (
            "Unable to list optimization recommendations"
        )
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

def test_patch_optimization_recommendation_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        def __init__(self):
            self.rollback_called = False

        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

        def rollback(self):
            self.rollback_called = True

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.patch(
            "/optimization-recommendations/999999",
            json={"title": "Updated recommendation"},
        )

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == (
            "Unable to update optimization recommendation"
        )
        assert fake_session.rollback_called
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

def test_patch_optimization_recommendation_rejects_null_title(client):
    response = client.patch(
        "/optimization-recommendations/1",
        json={"title": None},
    )

    assert response.status_code == 422, response.text
    assert response.json()["detail"] == "title cannot be null"

def test_patch_optimization_recommendation_succeeds_with_mocked_session(client, monkeypatch):
    from unittest.mock import MagicMock
    import app.main as main

    updated_record = {
        "recommendation_id": 7,
        "experiment_id": 10,
        "device_id": 20,
        "reading_id": 30,
        "recommendation_type": "energy_saving",
        "title": "Updated mocked recommendation",
        "description": "Updated by mocked PATCH test",
        "estimated_energy_saving_kwh": 15.0,
        "estimated_cost_saving": None,
        "estimated_emissions_reduction_kg": None,
        "status": "approved",
        "created_at": "2026-10-22T10:00:00",
        "updated_at": "2026-10-22T10:05:00",
    }

    fake_session = MagicMock()
    existing_result = MagicMock()
    existing_result.first.return_value = (7,)
    update_result = MagicMock()
    update_result.mappings.return_value.one.return_value = updated_record
    fake_session.execute.side_effect = [existing_result, update_result]

    monkeypatch.setattr(
        main,
        "validate_recommendation_references",
        lambda db, values: None,
    )

    def override_get_db():
        yield fake_session

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = override_get_db

    try:
        response = client.patch(
            "/optimization-recommendations/7",
            json={"title": "Updated mocked recommendation"},
        )
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

    assert response.status_code == 200, response.text
    assert response.json()["recommendation_id"] == 7
    assert response.json()["title"] == "Updated mocked recommendation"
    assert fake_session.execute.call_count == 2
    fake_session.commit.assert_called_once()
    fake_session.rollback.assert_not_called()

def test_get_optimization_recommendation_returns_record_successfully_mocked(client, monkeypatch):
    from unittest.mock import MagicMock
    import app.main as main

    record = {
        "recommendation_id": 7,
        "experiment_id": 10,
        "device_id": 20,
        "reading_id": 30,
        "recommendation_type": "energy_saving",
        "title": "Mocked recommendation",
        "description": "Recommendation returned by a mocked session",
        "estimated_energy_saving_kwh": 15.0,
        "estimated_cost_saving": None,
        "estimated_emissions_reduction_kg": None,
        "status": "pending",
        "created_at": "2026-10-22T10:00:00",
        "updated_at": "2026-10-22T10:05:00",
    }

    fake_session = MagicMock()
    fake_session.execute.return_value.mappings.return_value.first.return_value = record

    def override_get_db():
        yield fake_session

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = override_get_db

    try:
        response = client.get("/optimization-recommendations/7")
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

    assert response.status_code == 200, response.text
    assert response.json()["recommendation_id"] == 7
    assert response.json()["title"] == "Mocked recommendation"
    fake_session.execute.assert_called_once()

def test_create_optimization_recommendation_succeeds_with_mocked_session(client, monkeypatch):
    from unittest.mock import MagicMock
    import app.main as main

    created_record = {
        "recommendation_id": 7,
        "experiment_id": None,
        "device_id": None,
        "reading_id": None,
        "recommendation_type": "energy_saving",
        "title": "Mocked created recommendation",
        "description": "Created by mocked POST test",
        "estimated_energy_saving_kwh": 15.0,
        "estimated_cost_saving": None,
        "estimated_emissions_reduction_kg": None,
        "status": "proposed",
        "created_at": "2026-10-22T10:00:00",
        "updated_at": "2026-10-22T10:00:00",
    }

    fake_session = MagicMock()
    insert_result = MagicMock()
    insert_result.mappings.return_value.one.return_value = created_record
    fake_session.execute.return_value = insert_result

    monkeypatch.setattr(
        main,
        "validate_recommendation_references",
        lambda db, values: None,
    )

    def override_get_db():
        yield fake_session

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = override_get_db

    try:
        response = client.post(
            "/optimization-recommendations",
            json={
                "recommendation_type": "energy_saving",
                "title": "Mocked created recommendation",
                "description": "Created by mocked POST test",
                "estimated_energy_saving_kwh": 15.0,
            },
        )
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

    assert response.status_code == 201, response.text
    assert response.json()["recommendation_id"] == 7
    assert response.json()["title"] == "Mocked created recommendation"
    fake_session.execute.assert_called_once()
    fake_session.commit.assert_called_once()
    fake_session.rollback.assert_not_called()

def test_create_optimization_recommendation_returns_503_on_database_error(client):
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    class FakeSession:
        def __init__(self):
            self.rollback_called = False

        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated database failure")

        def rollback(self):
            self.rollback_called = True

    fake_session = FakeSession()
    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.post(
            "/optimization-recommendations",
            json={
                "recommendation_type": "energy_saving",
                "title": "Mocked database failure",
                "description": "Testing the database-error handler",
            },
        )

        assert response.status_code == 503, response.text
        assert response.json()["detail"] == (
            "Unable to create optimization recommendation"
        )
        assert fake_session.rollback_called
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

def test_health_returns_healthy_when_database_connection_succeeds(client, monkeypatch):
    from unittest.mock import MagicMock
    import app.main as main

    connection = MagicMock()
    connection.__enter__.return_value = connection
    connection.__exit__.return_value = False
    monkeypatch.setattr(main.engine, "connect", lambda: connection)

    response = client.get("/health")

    assert response.status_code == 200, response.text
    assert response.json() == {
        "status": "healthy",
        "database": "connected",
    }
    connection.execute.assert_called_once()

def test_update_experiment_rejects_end_before_start_with_mocked_session(client):
    from datetime import datetime
    from unittest.mock import MagicMock
    import app.main as main

    existing_experiment = {
        "experiment_id": 999997,
        "experiment_name": "Mock date validation experiment",
        "data_source": "synthetic",
        "description": None,
        "scenario_label": None,
        "notes": None,
        "started_at": datetime(2026, 1, 2, 10, 0, 0),
        "ended_at": datetime(2026, 1, 3, 10, 0, 0),
        "created_at": datetime(2026, 1, 1, 9, 0, 0),
    }

    fake_session = MagicMock()
    fake_session.execute.return_value.mappings.return_value.first.return_value = (
        existing_experiment
    )

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.patch(
            "/experiments/999997",
            json={"ended_at": "2026-01-01T10:00:00"},
        )

        assert response.status_code == 422, response.text
        assert response.json()["detail"] == "ended_at must be >= started_at"
        fake_session.commit.assert_not_called()
        fake_session.rollback.assert_called_once()
        fake_session.execute.assert_called_once()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

def test_get_prediction_returns_record_successfully_mocked(client):
    from datetime import datetime
    from unittest.mock import MagicMock
    import app.main as main

    prediction = {
        "prediction_id": 987650,
        "model_run_id": 10,
        "reading_id": 20,
        "experiment_id": 30,
        "target_variable": "energy_kwh",
        "predicted_value": 12.5,
        "actual_value": 12.0,
        "predicted_label": "normal",
        "confidence": 0.95,
        "predicted_at": datetime(2026, 1, 1, 12, 0, 0),
    }

    fake_session = MagicMock()
    fake_session.execute.return_value.mappings.return_value.first.return_value = (
        prediction
    )

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.get("/predictions/987650")

        assert response.status_code == 200, response.text
        assert response.json()["prediction_id"] == 987650
        assert response.json()["target_variable"] == "energy_kwh"
        assert response.json()["predicted_value"] == 12.5
        fake_session.execute.assert_called_once()
        fake_session.commit.assert_not_called()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_create_anomaly_result_rolls_back_and_reraises_http_exception(client):
    from unittest.mock import MagicMock
    from fastapi import HTTPException
    import app.main as main

    fake_session = MagicMock()
    fake_session.execute.side_effect = HTTPException(
        status_code=409,
        detail="Simulated insert rejection",
    )

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.post(
            "/anomaly-results",
            json={
                "is_anomaly": True,
                "anomaly_score": 0.95,
                "severity": "high",
                "explanation": "Mocked anomaly test",
            },
        )

        assert response.status_code == 409, response.text
        assert response.json()["detail"] == "Simulated insert rejection"
        fake_session.execute.assert_called_once()
        fake_session.rollback.assert_called_once()
        fake_session.commit.assert_not_called()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

def test_create_anomaly_result_succeeds_with_mocked_session(client):
    from datetime import datetime
    from unittest.mock import MagicMock
    import app.main as main

    result_record = {
        "anomaly_id": 987650,
        "reading_id": None,
        "model_run_id": None,
        "anomaly_score": 0.87,
        "is_anomaly": True,
        "severity": "high",
        "explanation": "Mocked anomaly detection result",
        "detected_at": datetime(2026, 1, 1, 12, 0, 0),
    }

    fake_session = MagicMock()
    fake_session.execute.return_value.mappings.return_value.one.return_value = (
        result_record
    )

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.post(
            "/anomaly-results",
            json={
                "is_anomaly": True,
                "anomaly_score": 0.87,
                "severity": "high",
                "explanation": "Mocked anomaly detection result",
            },
        )

        assert response.status_code == 201, response.text
        data = response.json()
        assert data["anomaly_id"] == 987650
        assert data["is_anomaly"] is True
        assert data["severity"] == "high"
        fake_session.execute.assert_called_once()
        fake_session.commit.assert_called_once()
        fake_session.rollback.assert_not_called()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)


def test_create_carbon_emission_rolls_back_and_reraises_http_exception(client):
    from unittest.mock import MagicMock
    from fastapi import HTTPException
    import app.main as main

    fake_session = MagicMock()
    fake_session.execute.side_effect = HTTPException(
        status_code=409,
        detail="Simulated insert rejection",
    )

    original_get_db = main.get_db
    main.app.dependency_overrides[original_get_db] = lambda: fake_session

    try:
        response = client.post(
            "/carbon-emissions",
            json={
                "reading_id": None,
                "carbon_factor_id": None,
                "energy_kwh": 10.0,
                "factor_kg_co2e_per_kwh": 0.5,
                "calculation_method": "mocked test",
            },
        )

        assert response.status_code == 409, response.text
        assert response.json()["detail"] == "Simulated insert rejection"
        fake_session.execute.assert_called_once()
        fake_session.rollback.assert_called_once()
        fake_session.commit.assert_not_called()
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

def test_create_carbon_emission_returns_503_on_database_error(client):
    from unittest.mock import MagicMock
    from sqlalchemy.exc import SQLAlchemyError
    import app.main as main

    fake_session = MagicMock()
    fake_session.execute.side_effect = SQLAlchemyError(
        "simulated database failure"
    )

    original_get_db = main.get_db

    def override_get_db():
        yield fake_session

    main.app.dependency_overrides[original_get_db] = override_get_db
    try:
        response = client.post(
            "/carbon-emissions",
            json={
                "reading_id": None,
                "carbon_factor_id": None,
                "energy_kwh": 10.0,
                "factor_kg_co2e_per_kwh": 0.5,
                "calculation_method": "mocked test",
            },
        )
    finally:
        main.app.dependency_overrides.pop(original_get_db, None)

    assert response.status_code == 503, response.text
    assert response.json()["detail"] == "Unable to create carbon emission"
    fake_session.rollback.assert_called_once()
    fake_session.commit.assert_not_called()


def test_create_sensor_reading_persists_telemetry(client):
    payload = {
        "recorded_at": "2026-11-13T10:00:00",
        "data_source": "synthetic",
        "voltage_v": 230.0,
        "current_a": 0.5,
        "power_w": 115.0,
        "energy_wh": 15.5,
        "temperature_c": 24.5,
        "humidity_pct": 45.0,
        "fan_pwm_pct": 30.0,
        "original_record": {
            "test_marker": "real-db-sensor-post"
        },
    }

    create_response = client.post(
        "/sensor-readings",
        json=payload,
    )

    assert create_response.status_code == 201, create_response.text

    created = create_response.json()
    reading_id = created["reading_id"]

    assert created["data_source"] == "synthetic"
    assert created["voltage_v"] == 230.0
    assert created["current_a"] == 0.5
    assert created["power_w"] == 115.0
    assert created["energy_wh"] == 15.5
    assert created["temperature_c"] == 24.5
    assert created["humidity_pct"] == 45.0
    assert created["fan_pwm_pct"] == 30.0

    get_response = client.get(f"/sensor-readings/{reading_id}")

    assert get_response.status_code == 200, get_response.text

    persisted = get_response.json()

    assert persisted["reading_id"] == reading_id
    assert persisted["power_w"] == 115.0
    assert persisted["energy_wh"] == 15.5
    assert persisted["original_record"]["test_marker"] == "real-db-sensor-post"



def test_update_sensor_reading_rejects_negative_power(client):
    create_response = client.post(
        "/sensor-readings",
        json={
            "recorded_at": "2026-11-13T10:05:00",
            "data_source": "synthetic",
            "power_w": 100.0,
        },
    )

    assert create_response.status_code == 201, create_response.text
    reading_id = create_response.json()["reading_id"]

    response = client.patch(
        f"/sensor-readings/{reading_id}",
        json={"power_w": -1.0},
    )

    assert response.status_code == 422, response.text


def test_update_sensor_reading_rejects_humidity_above_100(client):
    create_response = client.post(
        "/sensor-readings",
        json={
            "recorded_at": "2026-11-13T10:05:00",
            "data_source": "synthetic",
            "humidity_pct": 45.0,
        },
    )

    assert create_response.status_code == 201, create_response.text
    reading_id = create_response.json()["reading_id"]

    response = client.patch(
        f"/sensor-readings/{reading_id}",
        json={"humidity_pct": 101.0},
    )

    assert response.status_code == 422, response.text


def test_update_sensor_reading_persists_telemetry(client):
    create_response = client.post(
        "/sensor-readings",
        json={
            "recorded_at": "2026-11-13T10:05:00",
            "data_source": "synthetic",
            "power_w": 100.0,
            "energy_wh": 10.0,
        },
    )

    assert create_response.status_code == 201, create_response.text

    reading_id = create_response.json()["reading_id"]

    patch_response = client.patch(
        f"/sensor-readings/{reading_id}",
        json={
            "power_w": 125.0,
            "energy_wh": 12.5,
            "temperature_c": 26.0,
        },
    )

    assert patch_response.status_code == 200, patch_response.text

    updated = patch_response.json()

    assert updated["reading_id"] == reading_id
    assert updated["power_w"] == 125.0
    assert updated["energy_wh"] == 12.5
    assert updated["temperature_c"] == 26.0

    get_response = client.get(f"/sensor-readings/{reading_id}")

    assert get_response.status_code == 200, get_response.text

    persisted = get_response.json()

    assert persisted["power_w"] == 125.0
    assert persisted["energy_wh"] == 12.5
    assert persisted["temperature_c"] == 26.0
