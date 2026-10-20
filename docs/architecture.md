# System architecture

## Data path

1. ESP32 samples sensors and records load-control states.
2. Firmware adds a timestamp, device ID, experiment ID, and scenario.
3. Telemetry is sent through MQTT (or HTTP during early prototyping).
4. A Python receiver validates messages and stores raw readings.
5. A preprocessing pipeline creates windowed features.
6. Models are trained and evaluated offline; the API serves approved model versions.
7. The dashboard displays telemetry, trends, energy estimates, and carbon estimates.

## Initial milestones

1. Confirm sensor readings locally on the ESP32.
2. Publish one valid JSON telemetry message.
3. Receive and save messages to CSV or PostgreSQL.
4. Run a controlled experiment and verify data quality.
5. Build preprocessing and baseline models.
6. Add energy/carbon calculations, API endpoints, and dashboard.

## Carbon estimate caveat

Carbon footprint is estimated from energy use and an explicit grid-emissions factor. Record the factor's source, geography, year, and units. Do not treat the estimate as a direct sensor reading. Any claimed reduction must be compared with a clearly defined baseline.
