"""Central virtual ESP32 controller for EnergyFlow."""

from datetime import datetime, timezone

from iot.simulator.actuators.fan import FanActuator
from iot.simulator.actuators.led import LEDActuator
from iot.simulator.actuators.motor import MotorActuator
from iot.simulator.actuators.heater import HeaterActuator

from iot.simulator.engine.power_model import calculate_power
from iot.simulator.engine.energy_model import EnergyAccumulator
from iot.simulator.engine.environment import EnvironmentModel
from iot.simulator.engine.stochastic import StochasticEngine

from iot.simulator.sensors.ina219 import INA219Sensor
from iot.simulator.sensors.bme280 import BME280Sensor
from iot.simulator.sensors.bmp280 import BMP280Sensor
from iot.simulator.sensors.bh1750 import BH1750Sensor
from iot.simulator.sensors.pir import PIRSensor


class VirtualESP32:
    """Coordinate virtual sensors, actuators, and environmental models."""

    DEVICE_ID = 4
    DATASET_ID = 4
    DATA_SOURCE = "synthetic"

    def __init__(
        self,
        environmental_sensor: str = "BME280",
        voltage_v: float = 12.0,
        ambient_temperature_c: float = 24.5,
        ambient_humidity_pct: float = 45.0,
        pressure_hpa: float = 1013.25,
        ambient_lux: float = 120.0,
        stochastic_seed=None,
    ):
        sensor_name = environmental_sensor.upper()

        if sensor_name not in {"BME280", "BMP280"}:
            raise ValueError(
                "environmental_sensor must be BME280 or BMP280"
            )

        if isinstance(voltage_v, bool) or not isinstance(voltage_v, (int, float)):
            raise TypeError("voltage_v must be numeric")

        if voltage_v <= 0:
            raise ValueError("voltage_v must be greater than zero")

        self.environmental_sensor_name = sensor_name
        self.voltage_v = float(voltage_v)

        # Virtual actuators
        self.fan = FanActuator()
        self.led = LEDActuator()
        self.motor = MotorActuator()
        self.heater = HeaterActuator()

        # Virtual sensors
        self.ina219 = INA219Sensor()
        self.environmental_sensor = (
            BME280Sensor() if sensor_name == "BME280"
            else BMP280Sensor()
        )
        self.bh1750 = BH1750Sensor(ambient_lux=ambient_lux)
        self.pir = PIRSensor()

        # Simulation engines
        self.energy = EnergyAccumulator()
        self.stochastic = StochasticEngine(seed=stochastic_seed)
        self.environment = EnvironmentModel(
            ambient_temperature_c=ambient_temperature_c,
            ambient_humidity_pct=ambient_humidity_pct,
            pressure_hpa=pressure_hpa,
        )

    def set_controls(
        self,
        fan_pwm_pct=None,
        led_level_pct=None,
        motor_state=None,
        heater_power_pct=None,
    ) -> dict:
        """Update only the actuator settings explicitly supplied."""

        if fan_pwm_pct is not None:
            self.fan.set_speed(fan_pwm_pct)

        if led_level_pct is not None:
            self.led.set_brightness(led_level_pct)

        if motor_state is not None:
            self.motor.set_state(motor_state)

        if heater_power_pct is not None:
            self.heater.set_power(heater_power_pct)

        return self.read_actuators()

    def read_actuators(self) -> dict:
        """Return the current state of all virtual actuators."""

        return {
            **self.fan.read(),
            **self.led.read(),
            **self.motor.read(),
            **self.heater.read(),
        }

    def run_scenario_step(
        self,
        scenario_step: dict,
        monotonic_now=None,
    ) -> dict:
        """Apply one scenario profile and generate its telemetry record."""

        required_fields = {
            "scenario",
            "fan_pwm_pct",
            "led_level_pct",
            "motor_state",
            "heater_power_pct",
            "motion_detected",
            "anomaly_active",
        }

        if not isinstance(scenario_step, dict):
            raise TypeError("scenario_step must be a dictionary")

        if not required_fields.issubset(scenario_step):
            raise ValueError("Scenario step is missing required fields")

        if not isinstance(scenario_step["motion_detected"], bool):
            raise TypeError("motion_detected must be a boolean")

        if not isinstance(scenario_step["anomaly_active"], bool):
            raise TypeError("anomaly_active must be a boolean")

        self.set_controls(
            fan_pwm_pct=scenario_step["fan_pwm_pct"],
            led_level_pct=scenario_step["led_level_pct"],
            motor_state=scenario_step["motor_state"],
            heater_power_pct=scenario_step["heater_power_pct"],
        )

        return self.read_telemetry(
            monotonic_now=monotonic_now,
            motion_detected=scenario_step["motion_detected"],
            scenario_metadata=scenario_step,
        )

    def read_telemetry(
        self,
        monotonic_now=None,
        motion_detected: bool = False,
        scenario_metadata: dict | None = None,
    ) -> dict:
        """Generate one backend-compatible synthetic telemetry record."""

        actuator_state = self.read_actuators()

        power_reading = calculate_power(
            voltage_v=self.voltage_v,
            fan_pwm_pct=actuator_state["fan_pwm_pct"],
            led_level_pct=actuator_state["led_level_pct"],
            motor_state=actuator_state["motor_state"],
            heater_power_pct=actuator_state["heater_power_pct"],
        )

        energy_reading = self.energy.update(
            power_w=power_reading["power_w"],
            now=monotonic_now,
        )

        environment_reading = self.environment.update(
            elapsed_seconds=energy_reading["elapsed_seconds"],
            heater_power_pct=actuator_state["heater_power_pct"],
            fan_pwm_pct=actuator_state["fan_pwm_pct"],
        )

        occupancy = self.pir.read(
            motion_detected=motion_detected
        )["occupancy"]

        light_reading = self.bh1750.read(
            led_level_pct=actuator_state["led_level_pct"],
            occupancy=occupancy,
        )

        # Simulate small, correlated sensor measurement variations.
        light_noise = self.stochastic.correlated_noise(
            "light_lux", sigma=2.5, limit=7.0
        )
        light_reading["light_lux"] = round(
            max(0.0, light_reading["light_lux"] + light_noise), 2
        )

        measured_voltage = max(
            0.1,
            power_reading["voltage_v"]
            + self.stochastic.correlated_noise(
                "voltage_v", sigma=0.015, limit=0.04
            ),
        )

        current_noise_limit = max(
            0.004, power_reading["current_a"] * 0.035
        )
        measured_current = max(
            0.0,
            power_reading["current_a"]
            + self.stochastic.correlated_noise(
                "current_a",
                sigma=max(0.002, power_reading["current_a"] * 0.012),
                limit=current_noise_limit,
            ),
        )

        measured_power_reading = {
            "voltage_v": round(measured_voltage, 3),
            "current_a": round(measured_current, 4),
            "power_w": round(measured_voltage * measured_current, 3),
        }

        electrical_reading = self.ina219.read(
            power_reading=measured_power_reading,
            energy_reading=energy_reading,
        )

        measured_environment = dict(environment_reading)

        measured_environment["temperature_c"] = round(
            max(
                -10.0,
                min(
                    80.0,
                    environment_reading["temperature_c"]
                    + self.stochastic.correlated_noise(
                        "temperature_c", sigma=0.08, limit=0.18
                    ),
                ),
            ),
            2,
        )

        measured_environment["humidity_pct"] = round(
            max(
                0.0,
                min(
                    100.0,
                    environment_reading["humidity_pct"]
                    + self.stochastic.correlated_noise(
                        "humidity_pct", sigma=0.25, limit=0.6
                    ),
                ),
            ),
            2,
        )

        measured_environment["pressure_hpa"] = round(
            max(
                1.0,
                environment_reading["pressure_hpa"]
                + self.stochastic.correlated_noise(
                    "pressure_hpa", sigma=0.025, limit=0.08
                ),
            ),
            2,
        )

        environmental_reading = self.environmental_sensor.read(
            measured_environment
        )

        recorded_at = datetime.now(timezone.utc).isoformat()

        # Only fields supported by SensorReadingCreate are placed at
        # the top level. Additional simulation details go into JSONB.
        telemetry = {
            "dataset_id": self.DATASET_ID,
            "device_id": self.DEVICE_ID,
            "recorded_at": recorded_at,
            "data_source": self.DATA_SOURCE,
            **electrical_reading,
            **environmental_reading,
            **light_reading,
            "occupancy": occupancy,
            "fan_pwm_pct": actuator_state["fan_pwm_pct"],
            "led_level_pct": actuator_state["led_level_pct"],
            "motor_state": actuator_state["motor_state"],
            "original_record": {
                "simulator": "EnergyFlow Virtual ESP32",
                "environmental_sensor": self.environmental_sensor_name,
                "scenario": (
                    scenario_metadata.get("scenario", "manual")
                    if scenario_metadata else "manual"
                ),
                "anomaly_active": (
                    scenario_metadata.get("anomaly_active", False)
                    if scenario_metadata else False
                ),
                "scenario_controls": (
                    dict(scenario_metadata)
                    if scenario_metadata else None
                ),
                "actuators": actuator_state,
                "individual_load_power_w": {
                    "fan": power_reading["fan_power_w"],
                    "led": power_reading["led_power_w"],
                    "motor": power_reading["motor_power_w"],
                    "heater": power_reading["heater_power_w"],
                },
                "energy_kwh": energy_reading["energy_kwh"],
                "elapsed_seconds": energy_reading["elapsed_seconds"],
                "ambient_temperature_c": (
                    self.environment.ambient_temperature_c
                ),
                "synthetic": True,
            },
        }

        return telemetry
