"""Bounded stochastic processes for realistic virtual sensor behaviour."""

import math
import random


class StochasticEngine:
    """Generate correlated measurement noise and irregular events."""

    def __init__(self, seed=None):
        self._rng = random.Random(seed)
        self._noise_state = {}

    def correlated_noise(
        self,
        name: str,
        sigma: float,
        limit: float,
        persistence: float = 0.85,
    ) -> float:
        """Generate smooth, bounded noise using an AR(1) process."""

        if not isinstance(name, str) or not name:
            raise ValueError("Noise name must be a non-empty string")

        for field, value in (
            ("sigma", sigma),
            ("limit", limit),
            ("persistence", persistence),
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
            ):
                raise ValueError(f"{field} must be a finite number")

        if sigma < 0:
            raise ValueError("sigma cannot be negative")

        if limit <= 0:
            raise ValueError("limit must be greater than zero")

        if not 0 <= persistence < 1:
            raise ValueError("persistence must be in [0, 1)")

        previous = self._noise_state.get(name, 0.0)

        innovation_scale = sigma * math.sqrt(
            1.0 - persistence ** 2
        )

        current = (
            persistence * previous
            + self._rng.gauss(0.0, innovation_scale)
        )

        current = max(-limit, min(limit, current))
        self._noise_state[name] = current

        return current

    def chance(self, probability: float) -> bool:
        """Return True with the supplied probability."""

        if (
            isinstance(probability, bool)
            or not isinstance(probability, (int, float))
            or not math.isfinite(probability)
        ):
            raise ValueError("probability must be a finite number")

        if not 0.0 <= probability <= 1.0:
            raise ValueError("probability must be between 0 and 1")

        return self._rng.random() < probability

    def uniform(self, minimum: float, maximum: float) -> float:
        """Generate a random value within an inclusive numeric range."""

        if (
            isinstance(minimum, bool)
            or isinstance(maximum, bool)
            or not isinstance(minimum, (int, float))
            or not isinstance(maximum, (int, float))
            or not math.isfinite(minimum)
            or not math.isfinite(maximum)
        ):
            raise ValueError("Range boundaries must be finite numbers")

        if minimum > maximum:
            raise ValueError("minimum cannot exceed maximum")

        return self._rng.uniform(minimum, maximum)

    def integer(self, minimum: int, maximum: int) -> int:
        """Generate a random integer within the supplied range."""

        if (
            isinstance(minimum, bool)
            or isinstance(maximum, bool)
            or not isinstance(minimum, int)
            or not isinstance(maximum, int)
        ):
            raise TypeError("Integer range boundaries must be integers")

        if minimum > maximum:
            raise ValueError("minimum cannot exceed maximum")

        return self._rng.randint(minimum, maximum)
