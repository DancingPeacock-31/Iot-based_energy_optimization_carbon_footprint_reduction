# EnergyFlow — IoT-Based Energy Optimization and Carbon Footprint Reduction

EnergyFlow is a simulator-driven IoT and machine-learning platform for monitoring electrical energy consumption, analyzing appliance usage, predicting power consumption, estimating carbon emissions, and exploring intelligent energy optimization strategies.

The project combines a **Virtual ESP32 simulator**, MQTT-based telemetry communication, a Python FastAPI backend, PostgreSQL database, machine-learning models, and a React dashboard.

The current implementation focuses on software simulation rather than requiring a physical ESP32 device. This allows the complete energy-monitoring and analytics workflow to be developed and tested in a controlled environment.

> **Project status:** Backend APIs, PostgreSQL integration, simulator, MQTT subscriber implementation, ML workflows, and React dashboard have been developed. Local simulator telemetry ingestion has been tested. Cloud MQTT connectivity and complete frontend deployment are still being verified.

---

## 1. Project Objectives

- Simulate electrical energy monitoring using a Virtual ESP32.
- Generate timestamped sensor and appliance telemetry.
- Transfer simulator telemetry through MQTT.
- Store energy readings in PostgreSQL.
- Predict individual appliance power consumption using multi-output machine learning.
- Analyze historical and simulated energy consumption.
- Detect anomalous energy usage.
- Cluster energy usage patterns.
- Forecast power consumption.
- Estimate carbon emissions using grid emission factors.
- Generate energy optimization recommendations.
- Display energy insights through an interactive dashboard.

## 2. System Architecture

### Software architecture

```text
             Virtual ESP32 Simulator
                       |
                       v
              Scenario Management
                       |
                       v
                Sensor Simulation
                       |
                       v
              Appliance Load Models
                       |
                       v
                 MQTT Publisher
                       |
                       v
                  MQTT Broker
                       |
                       v
             FastAPI MQTT Subscriber
                       |
                       v
               PostgreSQL Database
                       |
             +---------+---------+
             |                   |
             v                   v
        ML Prediction       Energy Analytics
             |                   |
             +---------+---------+
                       |
                       v
                FastAPI REST API
                       |
                       v
               React + TypeScript
                   Dashboard
```

### Intended cloud architecture

| Component | Platform | Purpose |
|---|---|---|
| Frontend | Vercel Hobby | React dashboard hosting |
| Backend | Render Free | FastAPI application hosting |
| Database | Neon Free | PostgreSQL database |
| MQTT broker | EMQX Serverless | Simulator telemetry messaging |
| Version control | GitHub | Source code and project history |

Cloud MQTT connectivity and complete frontend integration remain under verification.

## 3. Virtual ESP32 Simulator

The project uses a software-based Virtual ESP32 instead of requiring physical hardware.

The simulator generates environmental readings, appliance states, and electrical measurements.

### Simulator configuration

| Property | Value |
|---|---|
| Device ID | 4 |
| Dataset ID | 4 |
| Device name | EnergyFlow Virtual ESP32 |
| Data source | synthetic |
| Environment | Software Simulation Environment |
| MQTT topic | `energyflow/simulator-01/telemetry` |
| Default interval | 5 seconds |

### Simulated sensors

- Temperature
- Humidity
- Atmospheric pressure
- Ambient light
- Occupancy

### Simulated appliances

- Fan
- LED
- Motor
- Heater

### Appliance power configuration

| Appliance | Reference power |
|---|---:|
| Fan | 3 W |
| LED | 1.2 W |
| Motor | 2.4 W |
| Heater | 18 W |

These values represent simulator configuration assumptions, not independently measured physical appliance ratings.

### Simulation scenarios

| Scenario | Description |
|---|---|
| `normal` | Normal operating conditions |
| `variable_loads` | Changing appliance loads |
| `anomaly` | Simulated abnormal operating conditions |

The simulator publishes telemetry containing sensor readings, appliance states, scenario information, and individual appliance power information.

## 4. MQTT Communication

The project uses MQTT for asynchronous telemetry communication.

### Simulator telemetry flow

1. The Virtual ESP32 generates sensor readings.
2. The simulator calculates appliance operating states and power consumption.
3. The MQTT publisher serializes the telemetry.
4. The message is published to the simulator MQTT topic.
5. The backend MQTT subscriber receives the message.
6. The subscriber associates telemetry with simulator device ID 4 and dataset ID 4.
7. The backend stores the reading in PostgreSQL.
8. FastAPI endpoints expose the stored data to the dashboard.

### MQTT environment configuration

| Variable | Description |
|---|---|
| `MQTT_ENABLED` | Enables or disables MQTT integration |
| `MQTT_HOST` | MQTT broker hostname |
| `MQTT_PORT` | MQTT broker port |
| `MQTT_USERNAME` | MQTT authentication username |
| `MQTT_PASSWORD` | MQTT authentication password |
| `MQTT_TLS` | Enables TLS communication |
| `MQTT_TOPIC` | Primary MQTT topic |
| `MQTT_SIMULATOR_TOPIC` | Simulator telemetry topic |

Never commit actual MQTT credentials or environment files to GitHub.

## 5. Backend Features

The backend is developed using Python and FastAPI.

Implemented functionality includes:

- Device and sensor-reading management.
- MQTT subscriber integration.
- Dataset management.
- Power prediction.
- Simulator-specific appliance power prediction.
- Anomaly detection.
- Usage clustering.
- Daily energy summaries.
- Carbon-emission calculations.
- Energy optimization recommendations.
- Experiment and model-run management.
- Prediction record management.

### Backend technologies

- Python
- FastAPI
- SQLAlchemy
- Pydantic
- Paho MQTT
- PostgreSQL
- Psycopg

## 6. Machine Learning

The project includes historical-data ML workflows and simulator-specific appliance power prediction.

### Existing ML foundations

The repository includes experiments and workflows involving:

- Regression-based power prediction.
- Feature engineering and preprocessing.
- Linear Regression.
- Random Forest models.
- Tree-based regression models.
- Artificial neural network regression experiments.
- CNN regression experiments.
- Lag-based forecasting experiments.
- Anomaly detection.
- Usage clustering.
- Model evaluation and comparison.

### Simulator-specific multi-output ML

A dedicated simulator appliance power prediction pipeline predicts four appliance power outputs simultaneously.

| Target | Prediction |
|---|---|
| `fan_power_w` | Fan power consumption |
| `led_power_w` | LED power consumption |
| `motor_power_w` | Motor power consumption |
| `heater_power_w` | Heater power consumption |

Two feature configurations are evaluated.

**Sensor-only model**
- Uses environmental and sensor-related features.

**Control-aware model**
- Uses sensor features and appliance control-state information.
- Includes fan PWM, LED level, motor state, and heater power percentage.

### Evaluated algorithms

- Linear Regression
- Random Forest Regressor
- Extra Trees Regressor

The training workflow includes:

- Dataset extraction from PostgreSQL.
- Preprocessing and feature selection.
- Training and evaluation.
- Train/test splitting.
- Variable-load stress testing.
- Model comparison.
- Deployment artifact generation.

The selected deployment model uses a control-aware Linear Regression configuration with four prediction targets.

The simulator inference pipeline exposes model information and latest appliance predictions through dedicated FastAPI endpoints.

> Model performance on synthetic data should not be interpreted as proof of generalization to real physical appliances.

## 7. Frontend Dashboard

The frontend is developed using React, TypeScript, and Vite.

| Module | Functionality |
|---|---|
| Dashboard | Energy overview and simulator telemetry |
| Devices | Device information and monitoring |
| Energy | Energy consumption analysis |
| Carbon | Carbon-emission analysis |
| Optimization | Energy optimization recommendations |
| Forecast | Measured versus predicted appliance power |
| Alerts | Anomaly and alert information |
| Reports | Energy and analytics reports |
| Settings | Application configuration |

### Simulator dashboard integration

The dashboard includes simulator-related monitoring functionality:

- Simulator device status.
- Telemetry reading counts.
- Appliance power information.
- Measured versus predicted power comparisons.
- Periodic API data refresh.

### Frontend technologies

- React
- TypeScript
- Vite
- Recharts
- Lucide React
- CSS

## 8. Database Architecture

The project uses PostgreSQL for persistent storage.

The database includes tables and views for:

- Devices
- Datasets
- Sensor readings
- Experiments
- Model runs
- Predictions
- Anomaly results
- Carbon emissions
- Carbon factors
- Optimization recommendations

The simulator uses:

| Property | Value |
|---|---|
| Device ID | 4 |
| Dataset ID | 4 |
| Data source | synthetic |

Simulator readings retain structured telemetry information, including scenario and appliance-related information.

Power is represented in watts (W), and energy is represented in watt-hours (Wh).

## 9. Technology Stack

| Category | Technology |
|---|---|
| Programming language | Python |
| Backend | FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| MQTT communication | Paho MQTT |
| MQTT broker | EMQX |
| Frontend | React |
| Frontend language | TypeScript |
| Build tool | Vite |
| Data processing | NumPy, Pandas |
| Machine learning | Scikit-learn |
| Model persistence | Joblib |
| Visualization | Recharts |
| Version control | Git, GitHub |
| Backend hosting | Render |
| Database hosting | Neon |
| Frontend hosting | Vercel |

## 10. Repository Structure

```text
iot-energy-optimization-carbon-footprint-reduction/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes/
│   │   ├── core/
│   │   ├── services/
│   │   └── main.py
│   ├── database/
│   ├── scripts/
│   ├── tests/
│   └── requirements.txt
│
├── frontend/
│   ├── public/
│   ├── src/
│   ├── package.json
│   └── README.md
│
├── iot/
│   └── simulator/
│       ├── mqtt/
│       └── run.py
│
├── ml/
│   ├── evaluation/
│   ├── preprocessing/
│   ├── regression/
│   ├── reports/
│   └── training/
│
├── data/
│   ├── raw/
│   ├── processed/
│   ├── sample/
│   └── schemas/
│
├── experiments/
├── docs/
└── README.md
```

This is a representative structure. Individual directories contain additional implementation and experiment files.

## 11. Local Development Setup

### Prerequisites

- Git
- Python compatible with backend dependencies
- PostgreSQL
- Node.js and npm
- An MQTT broker when testing MQTT communication

### Backend setup

From the project root:

```bash
cd backend
```

Activate the virtual environment:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure the required environment variables using your local environment configuration.

Start FastAPI:

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8002
```

Backend:

```text
http://127.0.0.1:8002
```

API documentation:

```text
http://127.0.0.1:8002/docs
```

Ensure PostgreSQL is running and the database configuration is valid.

### Frontend setup

Open another terminal:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Start the frontend:

```bash
npm run dev
```

The Vite development server will display its local URL, typically:

```text
http://localhost:5173
```

### Run the Virtual ESP32 simulator

From the project root:

```bash
backend/.venv/bin/python -u -m iot.simulator.run \
  --scenario normal \
  --interval 5 \
  --mqtt
```

Other available scenarios:

```bash
backend/.venv/bin/python -u -m iot.simulator.run \
  --scenario variable_loads \
  --interval 5 \
  --mqtt
```

```bash
backend/.venv/bin/python -u -m iot.simulator.run \
  --scenario anomaly \
  --interval 5 \
  --mqtt
```

The MQTT broker must be configured and accessible before starting MQTT publishing.

## 12. API Overview

The backend provides API groups for the following functionality:

| API group | Purpose |
|---|---|
| `/health` | Backend health check |
| `/devices` | Device management |
| `/sensor-readings` | Sensor-reading records |
| `/datasets` | Dataset management |
| `/model-runs` | Model-run records |
| `/predictions` | Prediction records |
| `/predictions/power` | Power prediction |
| `/ml/anomaly/predict` | Anomaly detection |
| `/ml/clustering/predict` | Usage clustering |
| `/carbon-emissions` | Carbon-emission records |
| `/carbon/calculate/latest` | Latest carbon calculation |
| `/carbon/daily-summary` | Daily carbon summary |
| `/optimization/generate` | Optimization recommendations |
| `/optimization-recommendations` | Recommendation records |
| `/ml/simulator-appliances/model-info` | Simulator model information |
| `/ml/simulator-appliances/latest` | Latest simulator appliance predictions |

For exact request formats and response schemas, use the application's OpenAPI documentation at `/docs`.

## 13. Energy and Carbon Calculations

Energy consumption can be estimated from power and elapsed time:

```text
energy_Wh = power_W * elapsed_seconds / 3600
```

Energy conversion:

```text
energy_kWh = energy_Wh / 1000
```

Carbon emissions:

```text
carbon_kgCO2e =
    energy_kWh * grid_emission_factor_kgCO2e_per_kWh
```

Emission factors should be documented with their source, geography, and year.

Carbon-emission values are estimates based on energy consumption and the selected emission factor. They are not direct sensor measurements.

Optimization savings are estimates until validated using controlled baseline and post-optimization measurements.

## 14. Dataset and Model Evaluation

The project uses historical energy datasets and synthetic simulator telemetry.

The UCI Appliances Energy Prediction dataset is historical household energy data. It must not be confused with the simulator's individual appliance power measurements.

Simulator-specific training data is extracted from the PostgreSQL simulator dataset.

The model evaluation process includes:

- Data preprocessing.
- Feature selection.
- Training and testing splits.
- Multiple algorithm comparisons.
- Multi-output prediction evaluation.
- Variable-load stress testing.

Model performance reports should identify:

- Dataset and sample size.
- Feature configuration.
- Prediction targets.
- Training and testing methodology.
- Evaluation metrics.
- Model artifacts and experiment identifiers.

Synthetic data performance does not establish real-world appliance accuracy.

## 15. Testing and Validation

### Backend tests

From the project root:

```bash
cd backend
.venv/bin/python -m pytest -q
```

A previous backend test run completed successfully. Run the command again after subsequent code changes to verify the current repository state.

### Frontend production build

```bash
cd frontend
npm run build
```

The previously recorded frontend production build completed successfully. Vite reported a bundle-size warning that can be addressed through future code splitting.

### Deployment validation

The cloud deployment requires verification of:

1. Render backend startup.
2. PostgreSQL connectivity.
3. MQTT broker connectivity.
4. Simulator telemetry ingestion.
5. Database persistence.
6. API responses.
7. Frontend-to-backend communication.

## 16. Deployment Architecture and Status

The intended deployment architecture uses free-tier services.

| Component | Provider | Current status |
|---|---|---|
| Source code | GitHub | Repository pushed |
| Backend | Render Free | Build succeeds; startup verification pending |
| Database | Neon Free | Database configured; credential security update required |
| MQTT broker | EMQX Serverless | Broker configured; cloud connection verification pending |
| Frontend | Vercel Hobby | Deployment and integration verification pending |

Deployment availability, quotas, and service limits are subject to provider policies.

No paid upgrades are required by the intended architecture.

## 17. Current Limitations

- Cloud MQTT connectivity is not yet confirmed.
- Complete cloud simulator-to-database ingestion still requires end-to-end verification.
- Frontend cloud deployment and integration require final validation.
- The simulator uses synthetic sensor and appliance measurements.
- Model accuracy on synthetic data does not prove accuracy on physical appliances.
- Carbon estimates depend on configured grid emission factors.
- Optimization savings are estimates rather than independently verified savings.
- Long-term simulator operation and cloud service availability depend on hosting provider limits.

## 18. Remaining Development Milestones

- Complete cloud MQTT broker connectivity.
- Verify authenticated TLS communication.
- Verify simulator telemetry ingestion into Neon PostgreSQL.
- Validate deployed simulator ML endpoints.
- Complete Vercel frontend deployment.
- Verify dashboard modules against the deployed backend.
- Improve dashboard responsiveness and data visualization.
- Expand simulator scenarios and model evaluation.
- Improve deployment and operational documentation.

## 19. Security Considerations

- Never commit `.env` files or credentials.
- Use environment variables for database and MQTT configuration.
- Use TLS for cloud MQTT connections.
- Restrict database and broker credentials.
- Rotate credentials if they are exposed.
- Avoid including private database URLs in logs, screenshots, or public documentation.

## 20. Project Repository

GitHub:

https://github.com/DancingPeacock-31/Iot-based_energy_optimization_carbon_footprint_reduction

---

**EnergyFlow — Monitoring energy, understanding consumption, and exploring smarter energy optimization.**
