"""Electrical power model for the EnergyFlow virtual ESP32.

All default load ratings are illustrative simulation assumptions,
not measured specifications of the physical hardware.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class LoadRatings:
    fan_w: float = 3.0
    led_w: float = 1.2
    motor_w: float = 2.4
    heater_w: float = 18.0


def _validate_percentage(name: str, value: float) -> None:
    if not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be numeric")

    if not 0.0 <= value <= 100.0:
        raise ValueError(f"{name} must be between 0 and 100")


def calculate_power(
    voltage_v: float = 12.0,
    fan_pwm_pct: float = 0.0,
    led_level_pct: float = 0.0,
    motor_state: bool = False,
    heater_power_pct: float = 0.0,
    ratings: LoadRatings = LoadRatings(),
) -> dict:
    """Calculate individual load power and combined electrical values."""

    if voltage_v <= 0:
        raise ValueError("voltage_v must be greater than zero")

    _validate_percentage("fan_pwm_pct", fan_pwm_pct)
    _validate_percentage("led_level_pct", led_level_pct)
    _validate_percentage("heater_power_pct", heater_power_pct)

    if not isinstance(motor_state, bool):
        raise TypeError("motor_state must be a boolean")

    fan_power = ratings.fan_w * fan_pwm_pct / 100.0
    led_power = ratings.led_w * led_level_pct / 100.0
    motor_power = ratings.motor_w if motor_state else 0.0
    heater_power = ratings.heater_w * heater_power_pct / 100.0

    total_power = (
        fan_power
        + led_power
        + motor_power
        + heater_power
    )

    total_current = total_power / voltage_v

    return {
        "voltage_v": round(voltage_v, 3),
        "fan_power_w": round(fan_power, 3),
        "led_power_w": round(led_power, 3),
        "motor_power_w": round(motor_power, 3),
        "heater_power_w": round(heater_power, 3),
        "power_w": round(total_power, 3),
        "current_a": round(total_current, 4),
    }
