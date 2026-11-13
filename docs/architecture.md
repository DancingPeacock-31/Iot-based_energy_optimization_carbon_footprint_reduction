# System architecture

## Project overview

The IoT Energy Optimization & Carbon Footprint Reduction project collects
energy and environmental telemetry, stores readings in PostgreSQL, and
provides an API for accessing and analyzing the collected data.

The backend is implemented using FastAPI, SQLAlchemy, PostgreSQL, and
Paho MQTT.

## Implemented telemetry data path

1. An ESP32 or another telemetry publisher produces sensor readings.
2. The publisher sends JSON telemetry through the MQTT broker.
3. Mosquitto receives messages on the configured MQTT topic.
4. The Python MQTT subscriber receives telemetry from the broker.
5. Incoming payloads are validated using the Pydantic sensor-reading schema.
6. Valid readings are stored in the PostgreSQL `sensor_readings` table.
7. FastAPI exposes endpoints to create, retrieve, and update sensor readings.
8. The API also provides access to datasets, devices, experiments, model runs,
   predictions, carbon factors, emissions, anomaly results, and optimization
   recommendations.

## MQTT integration

The backend MQTT subscriber is implemented in:

`backend/app/services/mqtt_subscriber.py`

The FastAPI application manages the subscriber through its application
lifespan.

When `MQTT_ENABLED=true`, the subscriber starts during application startup
and stops during application shutdown.

MQTT configuration is loaded through environment variables. Broker
credentials must remain in environment configuration and must not be
committed to source control.

The configured telemetry topic is:

`energyflow/esp32-01/telemetry`

The subscriber validates incoming messages before database insertion.
Invalid messages must not be stored as valid sensor readings.

## Backend components

| Component | Responsibility |
|---|---|
| FastAPI | REST API and application lifecycle |
| Pydantic | Request validation |
| SQLAlchemy | Database access |
| PostgreSQL | Persistent project data |
| Mosquitto | MQTT message broker |
| Paho MQTT | MQTT client and subscriber |
| Alembic | Database migration tooling |
| Pytest | Automated backend testing |

## Database responsibilities

The PostgreSQL database contains the following main entities:

- `datasets`: identifies telemetry datasets and their sources.
- `devices`: stores device information.
- `experiments`: stores controlled experiment metadata.
- `sensor_readings`: stores sensor and energy telemetry.
- `model_runs`: records model training or execution metadata.
- `predictions`: stores model predictions.
- `carbon_factors`: stores electricity emissions factors.
- `anomaly_results`: stores detected anomalies.
- `carbon_emissions`: stores calculated emissions.
- `optimization_recommendations`: stores energy optimization suggestions.

Database relationships and validation constraints are defined in the
database schema.

## Machine learning workflow

The planned machine learning workflow is organized separately from the API:

1. Collect and validate telemetry.
2. Prepare data through preprocessing.
3. Perform clustering and exploratory analysis.
4. Train baseline regression and classification models.
5. Develop and evaluate ANN and CNN approaches where appropriate.
6. Compare models using documented evaluation metrics.
7. Store approved model metadata and predictions through the backend.

Model training and evaluation are separate from the MQTT ingestion process.

## Dashboard integration

The frontend dashboard consumes backend REST API endpoints to display
telemetry, device information, energy trends, predictions, anomaly results,
carbon estimates, and optimization recommendations.

The dashboard is a separate application component.

## Carbon estimate caveat

Carbon emissions are estimated using energy consumption and an explicitly
documented electricity-grid emissions factor.

The factor's source, geographical scope, reference year, and units must be
recorded.

Carbon estimates are calculated values, not direct sensor measurements.
Any claimed energy or carbon reduction must be compared against a clearly
defined baseline under comparable experimental conditions.
