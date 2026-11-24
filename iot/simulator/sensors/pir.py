"""Virtual PIR motion and occupancy sensor."""


class PIRSensor:
    """Simulate passive infrared motion detection."""

    def __init__(self):
        self.occupancy = False

    def read(self, motion_detected: bool = False) -> dict:
        if not isinstance(motion_detected, bool):
            raise TypeError("motion_detected must be a boolean")

        self.occupancy = motion_detected

        return {
            "occupancy": self.occupancy,
            "motion_detected": motion_detected,
        }
