# IOT Based Energy Optimization and Carbon Footprint Reduction System

An IoT-based energy monitoring and optimization project that collects low-voltage experimental data, analyzes usage patterns with machine learning and deep learning, and estimates associated carbon emissions.

## Project objectives

- Collect voltage, current, power, energy, environmental, occupancy, and load-state readings.
- Run controlled, repeatable experiments using an ESP32 and low-voltage loads.
- Store timestamped telemetry and prepare reproducible datasets.
- Explore K-Means, regression, Naive Bayes, ANN, and CNN.
- Estimate carbon emissions from energy consumption using a documented emissions factor.
- Provide a backend API and dashboard for live measurements, trends, and model predictions.

## Architecture

```text
ESP32 + sensors + low-voltage loads
              |
          MQTT / HTTP
              |
      Python receiver / API
              |
       PostgreSQL database
              |
  preprocessing + feature engineering
              |
 K-Means | Regression | Naive Bayes | ANN | CNN
              |
   Energy insights + carbon estimate
              |
        Dashboard / API
```

## Repository layout

- `iot/` — ESP32 firmware and device notes
- `backend/` — API, ingestion, and database code
- `frontend/` — web dashboard
- `ml/` — preprocessing, training, evaluation, and inference
- `data/` — schemas and small sample data; avoid committing large/raw datasets
- `experiments/` — scenario plans and experiment logs
- `docs/` — architecture, wiring, and project documentation

## Getting started

1. Read `docs/architecture.md`.
2. Define the sensor/load wiring in `docs/hardware.md` before powering hardware.
3. Start with data acquisition: ESP32 -> MQTT -> receiver -> CSV/database.
4. Validate timestamps, units, and sensor readings before collecting a large dataset.
5. Keep experiments low-voltage; do not connect homemade circuitry directly to mains electricity.

## Energy and carbon calculations

For a sampling interval, estimate energy from measured power and elapsed time:

`energy_Wh += power_W * elapsed_seconds / 3600`

Estimate associated emissions as:

`carbon_kgCO2e = energy_kWh * grid_emission_factor_kgCO2e_per_kWh`

Document the source, geography, and year of the emissions factor. Treat the output as an estimate, not a direct sensor measurement. Optimization claims should be compared against a defined baseline under comparable experiment conditions.

## Data and model policy

- Record an `experiment_id` and scenario label for each controlled run.
- Keep raw data immutable; create cleaned/feature-engineered data separately.
- Split time-series data chronologically into train, validation, and test sets.
- Do not claim production-grade generalization from a small controlled college-project dataset.
- Do not commit secrets, `.env` files, large datasets, or generated model binaries.

## Status

Early scaffold — implementation will be added incrementally.
