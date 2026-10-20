# Telemetry data dictionary

Suggested initial fields; adjust as hardware is finalized.

| Field | Meaning | Example |
|---|---|---|
| `timestamp` | ISO 8601 timestamp | `2026-10-20T12:30:00+05:30` |
| `device_id` | Device identifier | `NODE01` |
| `experiment_id` | Controlled run identifier | `EXP001` |
| `scenario` | Scenario label | `fan_medium_occupancy` |
| `temperature_c` | Temperature in Celsius | `29.8` |
| `humidity_pct` | Relative humidity percent | `52.0` |
| `light_lux` | Ambient illuminance | `380` |
| `occupancy` | PIR-derived state, 0/1 | `1` |
| `voltage_v` | Measured voltage in volts | `5.02` |
| `current_a` | Measured current in amperes | `0.68` |
| `power_w` | Measured/calculated power in watts | `3.41` |
| `energy_wh` | Accumulated energy in watt-hours | `0.42` |
| `fan_pwm_pct` | Fan command, if applicable | `60` |
| `led_level_pct` | LED command, if applicable | `50` |
| `motor_state` | Motor state, 0/1 | `0` |

Use explicit units in field names where practical. Preserve raw readings and document derived values.
