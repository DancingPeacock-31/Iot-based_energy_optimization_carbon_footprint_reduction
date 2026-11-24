"""Virtual INA219 electrical monitoring sensor."""


class INA219Sensor:
    """Expose voltage, current, power, and cumulative energy readings."""

    def read(self, power_reading: dict, energy_reading: dict) -> dict:
        required_power_fields = {
            "voltage_v",
            "current_a",
            "power_w",
        }
        required_energy_fields = {
            "energy_wh",
        }

        if not required_power_fields.issubset(power_reading):
            raise ValueError("Power reading is missing required fields")

        if not required_energy_fields.issubset(energy_reading):
            raise ValueError("Energy reading is missing required fields")

        return {
            "voltage_v": power_reading["voltage_v"],
            "current_a": power_reading["current_a"],
            "power_w": power_reading["power_w"],
            "energy_wh": energy_reading["energy_wh"],
        }
