"""Virtual LED actuator."""


class LEDActuator:
    """Control virtual LED brightness."""

    def __init__(self):
        self.level_pct = 0.0

    def set_brightness(self, level_pct: float) -> dict:
        if isinstance(level_pct, bool) or not isinstance(level_pct, (int, float)):
            raise TypeError("LED brightness must be numeric")

        if not 0.0 <= level_pct <= 100.0:
            raise ValueError("LED brightness must be between 0 and 100")

        self.level_pct = float(level_pct)

        return self.read()

    def read(self) -> dict:
        return {
            "led_level_pct": round(self.level_pct, 2),
            "led_on": self.level_pct > 0,
        }
