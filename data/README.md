# Data directory

- `raw/`: original telemetry exports (not committed by default)
- `processed/`: cleaned/windowed datasets (not committed by default)
- `sample/`: tiny examples suitable for documentation/tests
- `schemas/`: data contracts and schema definitions

Do not commit private data or large/raw datasets. Document how data can be regenerated.

## Real IoT telemetry collection

- Schema contract: `schemas/real_telemetry_schema.json`.
- Raw hardware readings belong in `raw/`; keep synthetic examples in `sample/`.
- The ESP32 should record elapsed seconds since startup rather than require an RTC.
- Use the schema's 13 column names consistently in the ESP32 CSV output.
- Represent unavailable or invalid sensor measurements as empty fields, not zero.
- Record INA219 voltage, current, and power using the sensor's documented units.
- Accumulate energy in Wh using measured power and the actual sampling interval.
- Validate raw files before preprocessing or ML training.
- Preserve original raw files; write cleaned data and model evaluation outputs to separate files under `processed/`.
- Synthetic-data metrics must not be reported as real-hardware model performance.
- Device restarts must be identifiable because elapsed time resets after reboot.
- Keep each real-telemetry CSV to one continuous device session; start a new file after a reboot.
- Handle `millis()` rollover during collection or export before validating elapsed-time ordering.

## Synthetic telemetry limitations

- `sample/synthetic_telemetry_elapsed.csv` contains 500 synthetic rows across two devices, with 250 rows per device.
- Each device has unique elapsed-time values spaced at 600-second (10-minute) intervals.
- The combined file interleaves the two devices. For chronological evaluation, split each device's timeline separately; do not treat the combined row order as one device's timeline.
- The meanings of `idle`, `active`, and `active_fan` have not been fully verified against `fan_on` and `led_on`. Preserve the original labels until their intended definitions are established.
- The synthetic energy-generation method has not been independently validated against measured power and actual sampling intervals.
- Treat model scores from synthetic data as experimental results, not evidence of real-hardware performance.
- Preserve original synthetic files. Write any future corrected or derived datasets to new filenames rather than overwriting the originals.
- Numerical inspection found that `energy_wh` matches `power_w * 300 / 3600` within 0.00006 Wh for 439 of 500 rows, while per-device timestamps are spaced 600 seconds apart. This suggests a possible sampling-interval mismatch; the original generation method is unverified. Do not silently correct or overwrite the source data.
