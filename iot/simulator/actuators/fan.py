"""Virtual cooling fan actuator."""


class FanActuator:
    """Control virtual fan speed using a PWM percentage."""

    def __init__(self):
        self.pwm_pct = 0.0

    def set_speed(self, pwm_pct: float) -> dict:
        if isinstance(pwm_pct, bool) or not isinstance(pwm_pct, (int, float)):
            raise TypeError("Fan PWM must be numeric")

        if not 0.0 <= pwm_pct <= 100.0:
            raise ValueError("Fan PWM must be between 0 and 100")

        self.pwm_pct = float(pwm_pct)

        return self.read()

    def read(self) -> dict:
        return {
            "fan_pwm_pct": round(self.pwm_pct, 2),
            "fan_on": self.pwm_pct > 0,
        }
