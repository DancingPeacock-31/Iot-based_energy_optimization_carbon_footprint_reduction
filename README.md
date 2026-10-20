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

## Required IoT Hardware and Components

### 1. Main Controller
- ESP32 Development Board — sensor data collection, load control, and Wi-Fi communication.

### 2. Energy Monitoring
- INA219 Voltage and Current Sensor — measures DC voltage and current within its rated range.
- Regulated 5V/12V DC Power Supply — powers the prototype and compatible loads.

### 3. Environmental and Occupancy Sensors
- BME280 — temperature and humidity measurement.
- BH1750 — ambient light measurement in lux.
- PIR Motion Sensor — motion-based occupancy indication.

### 4. Low-Voltage Experimental Loads
- DC Fan — controllable electrical load.
- LED Module or LED Strip — lighting load.
- Small DC Motor — additional experimental load.

### 5. Load Control and Circuit Components
- Logic-Level MOSFET Driver Modules — control compatible DC loads.
- Flyback Diodes — protection for inductive loads where required.
- Breadboard, jumper wires, resistors, and connectors.

### 6. Optional Data Logging and Display
- MicroSD Card Module and microSD Card — local data backup.
- I2C OLED Display — local readings and device status.

### 7. Assembly and Testing Accessories
- USB Cable for ESP32 programming.
- Multimeter for voltage and continuity checks.
- Suitable enclosure or mounting base.
- Compatible power connectors and wiring.

### 8. Software and Communication
- Arduino IDE or PlatformIO — ESP32 firmware development.
- MQTT — IoT telemetry communication.
- Python and FastAPI — backend and prediction APIs.
- PostgreSQL — sensor data and experiment storage.
- Scikit-learn — K-Means, regression, and Naive Bayes.
- PyTorch or TensorFlow — ANN and CNN experiments.
- React or another frontend framework — monitoring dashboard.

### Hardware Safety Notes
- The prototype is designed for low-voltage DC operation; do not connect homemade circuitry directly to mains electricity.
- Verify voltage, current, sensor compatibility, and driver ratings before connecting components.
- Select a power sensor suitable for the actual load current.
- Never drive a motor directly from an ESP32 GPIO pin.
- Optional components and final ratings will depend on the selected circuit design.

