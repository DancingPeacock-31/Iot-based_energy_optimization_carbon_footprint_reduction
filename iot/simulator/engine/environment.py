"""Environmental simulation for the EnergyFlow virtual ESP32."""

import math


class EnvironmentModel:
    """Simulate temperature and humidity responses to virtual loads."""

    def __init__(
        self,
        ambient_temperature_c: float = 24.5,
        ambient_humidity_pct: float = 45.0,
        pressure_hpa: float = 1013.25,
    ):
        self._validate_finite("ambient_temperature_c", ambient_temperature_c)
        self._validate_percentage("ambient_humidity_pct", ambient_humidity_pct)
        self._validate_finite("pressure_hpa", pressure_hpa)

        if pressure_hpa <= 0:
            raise ValueError("pressure_hpa must be greater than zero")

        self.ambient_temperature_c = ambient_temperature_c
        self.ambient_humidity_pct = ambient_humidity_pct
        self.temperature_c = ambient_temperature_c
        self.humidity_pct = ambient_humidity_pct
        self.pressure_hpa = pressure_hpa

    @staticmethod
    def _validate_finite(name: str, value: float) -> None:
        if not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"{name} must be a finite number")

    @staticmethod
    def _validate_percentage(name: str, value: float) -> None:
        EnvironmentModel._validate_finite(name, value)

        if not 0.0 <= value <= 100.0:
            raise ValueError(f"{name} must be between 0 and 100")

    def update(
        self,
        elapsed_seconds: float,
        heater_power_pct: float = 0.0,
        fan_pwm_pct: float = 0.0,
    ) -> dict:
        """Advance the environment simulation by the supplied time."""

        self._validate_finite("elapsed_seconds", elapsed_seconds)
        self._validate_percentage("heater_power_pct", heater_power_pct)
        self._validate_percentage("fan_pwm_pct", fan_pwm_pct)

        if elapsed_seconds < 0:
            raise ValueError("elapsed_seconds cannot be negative")

        temperature_difference = (
            self.temperature_c - self.ambient_temperature_c
        )

        heater_input = 0.02 * (heater_power_pct / 100.0)
        cooling_coefficient = (
            0.002 + 0.008 * (fan_pwm_pct / 100.0)
        )

        temperature_change = (
            heater_input - cooling_coefficient * temperature_difference
        ) * elapsed_seconds

        self.temperature_c += temperature_change
        self.temperature_c = max(-10.0, min(80.0, self.temperature_c))

        humidity_recovery = (
            (self.ambient_humidity_pct - self.humidity_pct)
            * elapsed_seconds / 900.0
        )
        heating_effect = (
            max(self.temperature_c - self.ambient_temperature_c, 0.0)
            * 0.0005
            * elapsed_seconds
        )

        self.humidity_pct += humidity_recovery - heating_effect
        self.humidity_pct = max(20.0, min(80.0, self.humidity_pct))

        return {
            "temperature_c": round(self.temperature_c, 2),
            "humidity_pct": round(self.humidity_pct, 2),
            "pressure_hpa": round(self.pressure_hpa, 2),
        }
