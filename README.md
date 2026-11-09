# EnergyFlow — IoT-Based Energy Optimization and Carbon Footprint Reduction System

EnergyFlow is an experimental IoT and machine-learning platform for monitoring electrical energy consumption, analyzing usage patterns, estimating carbon emissions, and exploring energy optimization strategies.

The project combines a Python FastAPI backend, PostgreSQL database, React dashboard, and machine-learning workflows. Its planned hardware platform uses an ESP32 with sensors and low-voltage electrical loads.

> **Project status:** Backend APIs, ML workflows, and the React dashboard are implemented. Physical ESP32 telemetry integration through MQTT is a planned development milestone. Historical and synthetic datasets must not be confused with live hardware measurements.

## 1. Project Objectives

- Monitor voltage, current, power, energy, and environmental conditions.
- Develop an ESP32-based experimental energy-monitoring system.
- Store and manage timestamped sensor readings.
- Analyze energy usage patterns using machine learning.
- Predict electrical power consumption.
- Detect unusual power-consumption patterns.
- Estimate carbon emissions using documented grid emission factors.
- Generate optimization recommendations and estimated savings.
- Present energy insights through a web dashboard.

## 2. System Architecture

### Current software architecture

```text
Historical / Synthetic Data
          |
          v
Data Preprocessing
          |
          v
ML Training and Evaluation
          |
          v
FastAPI Backend <----> PostgreSQL
          |
          v
React + TypeScript Dashboard
          |
          v
Energy Insights, Predictions,
Carbon Estimates and Recommendations
```

### Planned IoT architecture

```text
ESP32 + Sensors + Low-Voltage Loads
                |
                v
             MQTT
                |
                v
        FastAPI Telemetry Receiver
                |
                v
           PostgreSQL
                |
                v
       ML and Energy Analytics
                |
                v
          React Dashboard
```

The MQTT-based physical telemetry pipeline is planned and should not be considered operational until hardware-to-backend communication has been tested.

## 3. Implemented Features

### Backend

The FastAPI backend provides functionality for:

- Device and sensor-reading management.
- Power prediction.
- Anomaly detection.
- Usage clustering.
- Carbon-emission calculations and daily summaries.
- Energy optimization recommendations.
- Dataset and model-run management.
- Prediction and experiment records.

### Machine Learning

The repository includes workflows for:

- Data preprocessing and feature engineering.
- Regression-based power prediction.
- Per-device power-model experiments.
- Artificial neural network regression.
- CNN regression experiments.
- Lag-based forecasting experiments.
- Anomaly detection.
- Usage clustering.
- Model comparison and evaluation reports.

### Frontend Dashboard

The React dashboard provides pages for:

- Dashboard overview.
- Device management.
- Energy monitoring.
- Carbon analysis.
- Optimization scenarios.
- Power forecasts.
- Anomaly alerts.
- Reports and settings.

The dashboard communicates with the FastAPI backend.

## 4. Technology Stack

| Area | Technologies |
|---|---|
| Microcontroller | ESP32 (planned hardware integration) |
| Sensors | INA219, BMP280, BH1750, PIR |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| Frontend | React, TypeScript, Vite |
| Data processing | Pandas, NumPy |
| Machine learning | Scikit-learn |
| Deep learning experiments | TensorFlow / Keras |
| Communication | MQTT (planned integration) |
| Version control | Git and GitHub |

## 5. Repository Structure

```text
iot-energy-optimization-carbon-footprint-reduction/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes/
│   │   ├── core/
│   │   └── main.py
│   ├── scripts/
│   └── tests/
│
├── frontend/
│   ├── public/
│   ├── src/
│   ├── package.json
│   └── README.md
│
├── data/
│   ├── raw/
│   ├── processed/
│   ├── sample/
│   ├── schemas/
│   └── README.md
│
├── ml/
│   ├── evaluation/
│   ├── preprocessing/
│   ├── regression/
│   ├── reports/
│   └── training/
│
├── iot/
├── experiments/
├── docs/
└── README.md
```

Some directories represent planned hardware and experiment documentation and may still be under development.

## 6. Backend Setup

### Requirements

- Python compatible with the backend dependencies.
- PostgreSQL.
- A configured database and environment variables.

### Start the backend

From the project root:

```bash
cd backend
```

Activate the existing virtual environment:

```bash
source .venv/bin/activate
```

Install dependencies if needed:

```bash
pip install -r requirements.txt
```

Start FastAPI:

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8002
```

Backend URL:

```text
http://127.0.0.1:8002
```

Interactive API documentation:

```text
http://127.0.0.1:8002/docs
```

Ensure PostgreSQL is running and the backend database configuration is set before starting the application.

## 7. Frontend Setup

Open another Terminal window:

```bash
cd ~/Downloads/iot-energy-optimization-carbon-footprint-reduction/frontend
```

Install dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

Frontend URL:

```text
http://localhost:5173
```

Keep the backend running separately on port `8002`.

## 8. API Overview

The backend includes the following API groups:

| API group | Purpose |
|---|---|
| `/devices` | Device management |
| `/sensor-readings` | Sensor-reading records |
| `/datasets` | Dataset management |
| `/model-runs` | Model-run records |
| `/predictions` | Prediction records |
| `/predictions/power` | Power prediction |
| `/ml/anomaly/predict` | Anomaly detection |
| `/ml/clustering/predict` | Usage clustering |
| `/carbon-emissions` | Carbon-emission records |
| `/carbon/calculate/latest` | Carbon calculation |
| `/carbon/daily-summary` | Daily carbon summary |
| `/optimization/generate` | Optimization recommendations |
| `/optimization-recommendations` | Recommendation records |

For the exact request fields and response formats, use the running application's OpenAPI documentation at `/docs`.

## 9. Energy and Carbon Calculations

Energy consumption can be estimated from measured power and elapsed time:

```text
energy_Wh = power_W * elapsed_seconds / 3600
```

Associated carbon emissions can be estimated using:

```text
carbon_kgCO2e =
    energy_kWh * grid_emission_factor_kgCO2e_per_kWh
```

Emission factors must be documented with their source, geography, and year.

An estimated carbon value is not a direct sensor measurement. Optimization savings are estimates until verified through controlled experiments using measured baseline and post-optimization consumption.

## 10. Dataset and Model Evaluation

The project includes historical energy data, processed datasets, synthetic telemetry examples, and model evaluation reports.

The UCI Appliances Energy Prediction dataset is historical household energy data. It does not represent live measurements from the project's physical ESP32 loads.

Model results must be reported with their dataset, preprocessing method, chronological split, features, target, and evaluation metrics.

Do not claim that historical or synthetic dataset performance proves generalization to the physical prototype.

Refer to:

- `data/README.md`
- `data/schemas/real_telemetry_schema.json`
- `ml/reports/`
- `ml/evaluation/`

## 11. Testing

Run backend tests from the project root:

```bash
cd backend
.venv/bin/python -m pytest -q
```

The latest recorded test run completed with:

```text
187 passed
```

Frontend production build:

```bash
cd frontend
npm run build
```

The latest recorded frontend build completed successfully. Vite reported a bundle-size warning that can be addressed through future code splitting.

## 12. Hardware Platform

The planned prototype uses:

- ESP32 development board.
- INA219 voltage/current/power sensor.
- BMP280 temperature and pressure sensor.
- BH1750 ambient-light sensor.
- PIR motion sensor.
- LED lighting load.
- DC fan.
- Small DC motor.
- Appropriate low-voltage load drivers and power supplies.

A separate low-voltage heating element and independent thermal protection are still required if the heating-control experiment is to use a real heater.

The current hardware inventory and final circuit design must be verified before assembly.

### Safety

- Use low-voltage DC experimental circuits.
- Never drive motors or other loads directly from ESP32 GPIO pins.
- Verify voltage, current, polarity, and component ratings.
- Use appropriately rated drivers, fuses, wiring, and connectors.
- Do not use solderless breadboards for high-current load paths.
- Provide independent thermal protection for any heating experiment.
- Do not connect homemade experimental circuits directly to mains electricity.

## 13. Planned MQTT and ESP32 Integration

The planned communication flow is:

1. ESP32 collects sensor and load measurements.
2. ESP32 publishes telemetry through MQTT.
3. A backend MQTT subscriber validates incoming messages.
4. Validated readings are stored in PostgreSQL.
5. The dashboard retrieves updated readings through FastAPI.
6. Control commands are sent to the ESP32 through MQTT.
7. The ESP32 validates commands and publishes acknowledgements.

The MQTT broker, firmware, telemetry subscriber, and command/acknowledgement workflow require implementation and end-to-end testing.

## 14. Current Limitations

- Physical ESP32-to-backend MQTT integration is not yet confirmed as operational.
- Historical and synthetic datasets are not live hardware telemetry.
- ML evaluation results on historical data do not establish real-world device performance.
- Carbon estimates depend on the selected emission factor.
- Optimization recommendations represent estimated savings, not verified savings.
- One INA219 measures one selected load at a time; independent simultaneous measurement requires additional suitable measurement channels.
- The BMP280 does not measure humidity.
- Real heater integration requires suitable hardware and independent thermal protection.

## 15. Future Work

- Complete ESP32 firmware and sensor integration.
- Implement MQTT telemetry publishing and backend ingestion.
- Implement MQTT device-control commands and acknowledgements.
- Validate all four experimental loads.
- Collect real hardware telemetry.
- Retrain and evaluate models using real experimental data.
- Validate optimization recommendations through controlled experiments.
- Improve dashboard data freshness and device status monitoring.
- Add deployment, security, and operational documentation.

## 16. Project Repository

GitHub:

https://github.com/DancingPeacock-31/Iot-based_energy_optimization_carbon_footprint_reduction

---

**EnergyFlow — Monitoring energy, understanding consumption, and exploring smarter energy optimization.**
