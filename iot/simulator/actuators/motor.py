"""Virtual DC motor actuator."""


class MotorActuator:
    """Control a virtual DC motor using ON/OFF states."""

    def __init__(self):
        self.motor_on = False

    def set_state(self, enabled: bool) -> dict:
        if not isinstance(enabled, bool):
            raise TypeError("Motor state must be a boolean")

        self.motor_on = enabled

        return self.read()

    def read(self) -> dict:
        return {
            "motor_state": self.motor_on,
        }
