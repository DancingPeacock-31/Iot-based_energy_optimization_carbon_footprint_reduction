"""Virtual BH1750 ambient light sensor."""


class BH1750Sensor:
    """Simulate illumination measurements in lux."""

    def __init__(self, ambient_lux: float = 120.0):
        self._validate_lux(ambient_lux)
        self.ambient_lux = float(ambient_lux)

    @staticmethod
    def _validate_lux(value: float) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError("Light values must be numeric")

        if not 0 <= value <= 65535:
            raise ValueError("Light value must be between 0 and 65535 lux")

    def read(
        self,
        led_level_pct: float = 0.0,
        occupancy: bool = False,
    ) -> dict:
        if isinstance(led_level_pct, bool):
            raise TypeError("led_level_pct must be numeric")

        self._validate_lux(led_level_pct)

        if led_level_pct > 100:
            raise ValueError("led_level_pct must be between 0 and 100")

        if not isinstance(occupancy, bool):
            raise TypeError("occupancy must be a boolean")

        occupancy_adjustment = 30.0 if occupancy else 0.0
        led_contribution = 300.0 * led_level_pct / 100.0

        measured_lux = (
            self.ambient_lux
            + occupancy_adjustment
            + led_contribution
        )

        measured_lux = min(65535.0, max(0.0, measured_lux))

        return {"light_lux": round(measured_lux, 2)}
