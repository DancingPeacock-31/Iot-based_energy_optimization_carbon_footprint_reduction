"""Virtual resistive heating element actuator."""


class HeaterActuator:
    """Control virtual heater power."""

    def __init__(self):
        self.power_pct = 0.0

    def set_power(self, power_pct: float) -> dict:
        if isinstance(power_pct, bool) or not isinstance(power_pct, (int, float)):
            raise TypeError("Heater power must be numeric")

        if not 0.0 <= power_pct <= 100.0:
            raise ValueError("Heater power must be between 0 and 100")

        self.power_pct = float(power_pct)

        return self.read()

    def read(self) -> dict:
        return {
            "heater_power_pct": round(self.power_pct, 2),
            "heater_on": self.power_pct > 0,
        }
