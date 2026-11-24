"""Cumulative energy model for the EnergyFlow virtual ESP32."""

import math
import time


class EnergyAccumulator:
    """Integrate electrical power over actual elapsed time."""

    def __init__(self):
        self.energy_wh = 0.0
        self._last_timestamp = None

    def update(self, power_w: float, now: float | None = None) -> dict:
        """Add energy consumed since the previous update.

        Args:
            power_w: Current simulated power in watts.
            now: Optional monotonic timestamp, useful for deterministic tests.
                 If omitted, the system monotonic clock is used.
        """

        if not isinstance(power_w, (int, float)) or not math.isfinite(power_w):
            raise ValueError("power_w must be a finite number")

        if power_w < 0:
            raise ValueError("power_w cannot be negative")

        timestamp = time.monotonic() if now is None else now

        if not isinstance(timestamp, (int, float)) or not math.isfinite(timestamp):
            raise ValueError("timestamp must be a finite number")

        elapsed_seconds = 0.0

        if self._last_timestamp is not None:
            elapsed_seconds = timestamp - self._last_timestamp

            if elapsed_seconds < 0:
                raise ValueError("timestamp cannot move backwards")

            self.energy_wh += power_w * elapsed_seconds / 3600.0

        self._last_timestamp = timestamp

        return {
            "elapsed_seconds": round(elapsed_seconds, 6),
            "energy_wh": round(self.energy_wh, 9),
            "energy_kwh": round(self.energy_wh / 1000.0, 12),
        }
