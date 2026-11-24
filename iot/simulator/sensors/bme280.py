"""Virtual BME280 environmental sensor."""


class BME280Sensor:
    """Expose temperature, humidity, and pressure measurements."""

    def read(self, environment_reading: dict) -> dict:
        required_fields = {
            "temperature_c",
            "humidity_pct",
            "pressure_hpa",
        }

        if not required_fields.issubset(environment_reading):
            raise ValueError(
                "Environment reading is missing required BME280 fields"
            )

        return {
            "temperature_c": environment_reading["temperature_c"],
            "humidity_pct": environment_reading["humidity_pct"],
            "pressure_hpa": environment_reading["pressure_hpa"],
        }
