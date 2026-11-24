"""Stochastic operating scenarios for the EnergyFlow virtual ESP32."""

from iot.simulator.engine.stochastic import StochasticEngine


class ScenarioManager:
    """Generate irregular, realistic actuator and occupancy profiles."""

    VALID_SCENARIOS = {
        "normal",
        "variable_loads",
        "anomaly",
    }

    def __init__(self, scenario: str = "normal", seed=None):
        if not isinstance(scenario, str):
            raise TypeError("scenario must be a string")

        scenario = scenario.lower()

        if scenario not in self.VALID_SCENARIOS:
            raise ValueError(
                f"Unsupported scenario: {scenario}. "
                f"Choose from {sorted(self.VALID_SCENARIOS)}"
            )

        self.scenario = scenario
        self.random = StochasticEngine(seed=seed)

        self.step = 0
        self.occupied = False
        self.motor_on = False
        self.motor_cycle_steps_remaining = 0

        self.steps_until_change = 0
        self.anomaly_active = False
        self.anomaly_steps_remaining = 0
        self.normal_steps_remaining = self.random.integer(8, 25)

        self.controls = {
            "fan_pwm_pct": 0.0,
            "led_level_pct": 10.0,
            "motor_state": False,
            "heater_power_pct": 15.0,
            "motion_detected": False,
        }

        # Actual actuator outputs move gradually toward scenario targets.
        self.output_controls = dict(self.controls)

    def _update_normal_motor(self):
        """Run realistic motor cycles while the simulated area is occupied."""

        if not self.occupied:
            self.motor_on = False
            self.motor_cycle_steps_remaining = 0

        elif self.motor_cycle_steps_remaining <= 0:
            self.motor_on = not self.motor_on

            if self.motor_on:
                self.motor_cycle_steps_remaining = self.random.integer(4, 8)
            else:
                self.motor_cycle_steps_remaining = self.random.integer(3, 6)

        if self.occupied:
            self.motor_cycle_steps_remaining -= 1

    def _normal_profile(self):
        """Generate a normal profile with irregular occupancy periods."""

        if self.steps_until_change <= 0:
            self.occupied = (
                not self.occupied
                if self.random.chance(0.85)
                else self.occupied
            )

            self.steps_until_change = self.random.integer(3, 12)

            if self.occupied:
                fan = self.random.uniform(25, 55)
                led = self.random.uniform(45, 75)
                heater = self.random.uniform(0, 5)
            else:
                fan = self.random.uniform(0, 12)
                led = self.random.uniform(3, 20)
                heater = self.random.uniform(10, 30)

            self.controls = {
                "fan_pwm_pct": round(fan, 1),
                "led_level_pct": round(led, 1),
                "motor_state": self.motor_on,
                "heater_power_pct": round(heater, 1),
                "motion_detected": self.occupied,
            }

        self._update_normal_motor()
        self.controls["motor_state"] = self.motor_on

        self.steps_until_change -= 1
        return dict(self.controls)

    def _variable_load_profile(self):
        """Change load levels at irregular intervals."""

        if self.steps_until_change <= 0:
            self.steps_until_change = self.random.integer(2, 6)

            self.occupied = self.random.chance(0.65)
            self.motor_on = self.random.chance(0.40)

            fan = self.random.uniform(0, 100)
            led = self.random.uniform(0, 100)
            heater = self.random.uniform(0, 65)

            # Avoid operating the heater at high power continuously.
            if heater > 45 and fan < 25:
                fan = self.random.uniform(25, 60)

            self.controls = {
                "fan_pwm_pct": round(fan, 1),
                "led_level_pct": round(led, 1),
                "motor_state": self.motor_on,
                "heater_power_pct": round(heater, 1),
                "motion_detected": self.occupied,
            }

        self.steps_until_change -= 1
        return dict(self.controls)

    def _anomaly_profile(self):
        """Generate occasional high-load events and recovery periods."""

        if self.anomaly_active:
            self.anomaly_steps_remaining -= 1

            if self.anomaly_steps_remaining <= 0:
                self.anomaly_active = False
                self.normal_steps_remaining = self.random.integer(8, 25)

        else:
            self.normal_steps_remaining -= 1

            if (
                self.normal_steps_remaining <= 0
                and self.random.chance(0.65)
            ):
                self.anomaly_active = True
                self.anomaly_steps_remaining = self.random.integer(2, 5)

            elif self.normal_steps_remaining <= 0:
                self.normal_steps_remaining = self.random.integer(5, 15)

        if self.anomaly_active:
            return {
                "fan_pwm_pct": 100.0,
                "led_level_pct": self.random.uniform(85, 100),
                "motor_state": True,
                "heater_power_pct": self.random.uniform(80, 100),
                "motion_detected": self.random.chance(0.85),
            }

        return {
            "fan_pwm_pct": self.random.uniform(10, 35),
            "led_level_pct": self.random.uniform(5, 30),
            "motor_state": self.random.chance(0.08),
            "heater_power_pct": self.random.uniform(0, 15),
            "motion_detected": self.random.chance(0.20),
        }

    def _move_toward(self, current, target, max_change):
        """Move an actuator output toward its target by a bounded amount."""

        difference = target - current

        if abs(difference) <= max_change:
            return round(float(target), 1)

        direction = 1.0 if difference > 0 else -1.0
        return round(current + direction * max_change, 1)

    def _smooth_controls(self, targets):
        """Apply gradual transitions to continuously controlled actuators."""

        current = self.output_controls

        updated = {
            "fan_pwm_pct": self._move_toward(
                current["fan_pwm_pct"],
                targets["fan_pwm_pct"],
                max_change=15.0,
            ),
            "led_level_pct": self._move_toward(
                current["led_level_pct"],
                targets["led_level_pct"],
                max_change=20.0,
            ),
            "heater_power_pct": self._move_toward(
                current["heater_power_pct"],
                targets["heater_power_pct"],
                max_change=10.0,
            ),
            # The motor is a binary actuator, not a continuously variable load.
            "motor_state": bool(targets["motor_state"]),
            "motion_detected": bool(targets["motion_detected"]),
        }

        self.output_controls = updated
        return dict(updated)

    def next_step(self) -> dict:
        """Return the next scenario profile with gradual actuator transitions."""

        if self.scenario == "normal":
            targets = self._normal_profile()

        elif self.scenario == "variable_loads":
            targets = self._variable_load_profile()

        else:
            targets = self._anomaly_profile()

        controls = self._smooth_controls(targets)

        self.step += 1

        return {
            "scenario": self.scenario,
            **controls,
            "anomaly_active": self.anomaly_active,
        }
