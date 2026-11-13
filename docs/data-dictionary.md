# Telemetry data dictionary

## Overview

The `sensor_readings` table stores sensor telemetry and energy measurements
received through the REST API or MQTT ingestion pipeline.

The database uses numeric identifiers for devices, datasets, and experiments.
The recorded timestamp is stored in `recorded_at`.

The original incoming telemetry payload can be preserved in `original_record`
for traceability.

## Sensor readings

| Field | Meaning | Example |
|---|---|---|
| `reading_id` | Unique sensor reading identifier | `19742` |
| `dataset_id` | Optional associated dataset identifier | `2` |
| `device_id` | Optional associated device identifier | `2` |
| `experiment_id` | Optional associated experiment identifier | `1` |
| `recorded_at` | Timestamp of the measurement, including timezone when supplied | `2026-11-13T10:17:57+05:30` |
| `data_source` | Origin category of the reading | `iot` |
| `voltage_v` | Electrical voltage in volts | `5.02` |
| `current_a` | Electrical current in amperes | `0.68` |
| `power_w` | Electrical power in watts | `115.0` |
| `energy_wh` | Energy consumption in watt-hours | `15.5` |
| `temperature_c` | Temperature in degrees Celsius | `24.5` |
| `humidity_pct` | Relative humidity percentage | `45.0` |
| `pressure_hpa` | Atmospheric pressure in hectopascals | `1013.25` |
| `light_lux` | Ambient illuminance in lux | `380.0` |
| `occupancy` | Occupancy state | `true` |
| `fan_pwm_pct` | Fan pulse-width modulation command percentage | `60.0` |
| `led_level_pct` | LED output level percentage | `50.0` |
| `motor_state` | Motor operating state | `false` |
| `original_record` | Original telemetry payload or associated JSON data | JSON object |
| `created_at` | Timestamp when the database record was created | Database-generated timestamp |

## Data source values

The `data_source` field accepts these values:

| Value | Meaning |
|---|---|
| `iot` | Telemetry originating from an IoT device |
| `synthetic` | Artificially generated or test data |
| `public` | Data originating from a public dataset |

## Validation rules

The API and database enforce the applicable data constraints:

- `dataset_id`, `device_id`, and `experiment_id`, when supplied, must
  reference existing records.
- `recorded_at` is required when creating a sensor reading.
- `data_source` must be `iot`, `synthetic`, or `public`.
- `voltage_v`, `current_a`, `power_w`, and `energy_wh` must be nonnegative
  when supplied.
- `light_lux` must be nonnegative when supplied.
- `humidity_pct` must be between 0 and 100.
- `fan_pwm_pct` and `led_level_pct` must be between 0 and 100.
- `temperature_c` and `pressure_hpa` are optional measurement fields.
- `occupancy` and `motor_state` represent boolean states.

Optional measurements may be absent when a device does not provide the
corresponding sensor value.

## Data preservation and processing

- Preserve the original telemetry payload in `original_record` when
  available.
- Keep timestamps and measurement units consistent across data sources.
- Do not silently replace missing sensor values with zero.
- Perform preprocessing and feature engineering separately from raw
  telemetry storage.
- Document any derived features and transformations used by machine
  learning experiments.

## Related database entities

| Table | Purpose |
|---|---|
| `datasets` | Dataset metadata and source information |
| `devices` | Registered IoT and other measurement devices |
| `experiments` | Controlled experiment metadata |
| `sensor_readings` | Raw sensor and energy telemetry |
| `model_runs` | Model execution and evaluation metadata |
| `predictions` | Model-generated predictions |
| `carbon_factors` | Electricity emissions factors |
| `anomaly_results` | Detected telemetry anomalies |
| `carbon_emissions` | Calculated carbon emissions |
| `optimization_recommendations` | Energy optimization recommendations |
