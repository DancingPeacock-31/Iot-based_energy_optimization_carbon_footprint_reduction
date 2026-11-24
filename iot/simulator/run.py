"""Continuous runner for the EnergyFlow virtual ESP32."""

import argparse
import time

from iot.simulator.virtual_esp32 import VirtualESP32
from iot.simulator.scenarios.manager import ScenarioManager
from iot.simulator.mqtt.publisher import MqttTelemetryPublisher


def parse_args():
    parser = argparse.ArgumentParser(
        description="Run the EnergyFlow virtual ESP32 simulator."
    )

    parser.add_argument(
        "--scenario",
        choices=["normal", "variable_loads", "anomaly"],
        default="normal",
        help="Operating scenario (default: normal).",
    )

    parser.add_argument(
        "--interval",
        type=float,
        default=5.0,
        help="Telemetry interval in seconds (default: 5).",
    )

    parser.add_argument(
        "--sensor",
        choices=["BME280", "BMP280"],
        default="BME280",
        help="Environmental sensor model (default: BME280).",
    )

    parser.add_argument(
        "--mqtt",
        action="store_true",
        help="Publish telemetry to the configured MQTT broker.",
    )

    return parser.parse_args()


def main():
    args = parse_args()

    if args.interval <= 0:
        raise SystemExit("ERROR: interval must be greater than zero.")

    device = VirtualESP32(
        environmental_sensor=args.sensor,
    )

    scenario = ScenarioManager(args.scenario)
    publisher = MqttTelemetryPublisher() if args.mqtt else None

    if publisher is not None:
        publisher.connect()

    print("=" * 65)
    print("ENERGYFLOW VIRTUAL ESP32")
    print("=" * 65)
    print(f"Device ID:       {device.DEVICE_ID}")
    print(f"Dataset ID:      {device.DATASET_ID}")
    print(f"Data source:     {device.DATA_SOURCE}")
    print(f"Scenario:        {args.scenario}")
    print(f"Environmental:   {args.sensor}")
    print(f"Interval:        {args.interval} seconds")
    print(
        f"MQTT:            {'Enabled' if args.mqtt else 'Disabled'}"
    )
    print("PostgreSQL:      Managed by backend subscriber" if args.mqtt
          else "PostgreSQL:      Disabled")
    print("Press Ctrl+C to stop.")
    print("=" * 65)

    step = 0
    next_run = time.monotonic()

    try:
        while True:
            current_time = time.monotonic()

            if current_time < next_run:
                time.sleep(next_run - current_time)

            scenario_step = scenario.next_step()

            reading = device.run_scenario_step(
                scenario_step,
                monotonic_now=time.monotonic(),
            )

            step += 1
            metadata = reading["original_record"]
            loads = metadata["individual_load_power_w"]

            print(
                f"\nSTEP {step} | {reading['recorded_at']}"
            )
            print(
                f"Scenario: {metadata['scenario']} | "
                f"Anomaly: {metadata['anomaly_active']}"
            )
            print(
                f"Voltage: {reading['voltage_v']:.2f} V | "
                f"Current: {reading['current_a']:.4f} A | "
                f"Power: {reading['power_w']:.2f} W"
            )
            print(
                f"Energy: {reading['energy_wh']:.9f} Wh | "
                f"Temperature: {reading['temperature_c']:.2f} C"
            )
            print(
                f"Humidity: {reading.get('humidity_pct', 'N/A')} | "
                f"Pressure: {reading['pressure_hpa']:.2f} hPa | "
                f"Light: {reading['light_lux']:.2f} lux"
            )
            print(
                f"Occupancy: {reading['occupancy']} | "
                f"Fan: {reading['fan_pwm_pct']:.1f}% | "
                f"LED: {reading['led_level_pct']:.1f}% | "
                f"Motor: {reading['motor_state']}"
            )
            print(
                f"Heater: {metadata['actuators']['heater_power_pct']:.1f}%"
            )
            print(
                "Load power (W): "
                f"Fan={loads['fan']:.2f}, "
                f"LED={loads['led']:.2f}, "
                f"Motor={loads['motor']:.2f}, "
                f"Heater={loads['heater']:.2f}"
            )

            if publisher is not None:
                message_id = publisher.publish(reading)
                print(f"MQTT publish acknowledged | message ID: {message_id}")

            next_run += args.interval

            # If execution falls behind, avoid rapid catch-up publishing.
            if next_run < time.monotonic():
                next_run = time.monotonic() + args.interval

    except KeyboardInterrupt:
        print("\n\nSimulator stopped by user.")
        print(f"Total telemetry records generated: {step}")

        if publisher is None:
            print("No MQTT messages or database records were written.")
        else:
            print("MQTT messages were published; database insertion is handled by the backend.")
    finally:
        if publisher is not None:
            publisher.disconnect()


if __name__ == "__main__":
    main()
