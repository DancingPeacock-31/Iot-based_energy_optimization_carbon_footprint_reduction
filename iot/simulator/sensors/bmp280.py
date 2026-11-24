"""Virtual BMP280 temperature and pressure sensor."""


class BMP280Sensor:
    """Expose temperature and atmospheric pressure measurements."""

    def read(self, environment_reading: dict) -> dict:
        required_fields = {
            "temperature_c",
            "pressure_hpa",
        }

        if not required_fields.issubset(environment_reading):
            raise ValueError(
                "Environment reading is missing required BMP280 fields"
            )

        return {
            "temperature_c": environment_reading["temperature_c"],
            "pressure_hpa": environment_reading["pressure_hpa"],
        }
