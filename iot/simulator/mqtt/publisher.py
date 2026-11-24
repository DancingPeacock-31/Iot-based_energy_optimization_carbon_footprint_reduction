"""MQTT publisher for the EnergyFlow virtual ESP32 simulator."""

import json
import logging
import threading
from pathlib import Path

import paho.mqtt.client as mqtt
from dotenv import load_dotenv
import os


PROJECT_ROOT = Path(__file__).resolve().parents[3]
BACKEND_ENV = PROJECT_ROOT / "backend" / ".env"

load_dotenv(BACKEND_ENV)

logger = logging.getLogger("energyflow.simulator.mqtt")


class MqttTelemetryPublisher:
    """Publish virtual ESP32 telemetry to the MQTT broker."""

    def __init__(self):
        self.host = os.getenv("MQTT_HOST", "127.0.0.1")
        self.port = int(os.getenv("MQTT_PORT", "1883"))
        self.username = os.getenv("MQTT_USERNAME", "energyflow")
        self.password = os.getenv("MQTT_PASSWORD")
        self.tls_enabled = os.getenv("MQTT_TLS", "false").strip().lower() in {"1", "true", "yes", "on"}

        self.topic = os.getenv(
            "MQTT_SIMULATOR_TOPIC",
            "energyflow/simulator-01/telemetry",
        )

        self.client = None
        self.connected = threading.Event()

    def connect(self, timeout=10):
        """Connect to the configured broker and await connection."""

        if self.client is not None:
            if self.connected.is_set():
                return
            raise RuntimeError("MQTT publisher is already initialized.")

        if not self.password:
            raise RuntimeError(
                "MQTT_PASSWORD is missing from backend/.env"
            )

        client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id="energyflow-virtual-esp32-publisher",
            protocol=mqtt.MQTTv311,
        )

        client.username_pw_set(self.username, self.password)
        if self.tls_enabled:
            client.tls_set()
        client.on_connect = self._on_connect
        client.on_disconnect = self._on_disconnect

        self.client = client
        self.connected.clear()

        try:
            client.connect(self.host, self.port, keepalive=60)
            client.loop_start()

            if not self.connected.wait(timeout):
                raise TimeoutError(
                    "Timed out waiting for MQTT broker connection."
                )

            logger.info(
                "Virtual ESP32 connected to MQTT broker at %s:%s",
                self.host,
                self.port,
            )
            logger.info("Publishing simulator telemetry to %s", self.topic)

        except Exception:
            try:
                client.disconnect()
            finally:
                client.loop_stop()
                self.client = None
                self.connected.clear()
            raise

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            logger.error("Simulator MQTT connection failed: %s", reason_code)
            return

        self.connected.set()

    def _on_disconnect(
        self, client, userdata, disconnect_flags, reason_code, properties
    ):
        self.connected.clear()

        if reason_code.is_failure:
            logger.warning(
                "Simulator MQTT connection lost: %s",
                reason_code,
            )

    def publish(self, telemetry):
        """Publish one telemetry dictionary and await broker acknowledgement."""

        if self.client is None or not self.connected.is_set():
            raise RuntimeError("Simulator MQTT publisher is not connected.")

        message = json.dumps(
            telemetry,
            separators=(",", ":"),
            allow_nan=False,
        )

        result = self.client.publish(
            self.topic,
            payload=message,
            qos=1,
            retain=False,
        )

        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            raise RuntimeError(
                f"MQTT publish failed with result code {result.rc}"
            )

        result.wait_for_publish(timeout=10)

        if not result.is_published():
            raise TimeoutError(
                "MQTT broker did not acknowledge the telemetry message."
            )

        return result.mid

    def disconnect(self):
        """Disconnect cleanly and stop the MQTT network loop."""

        client = self.client

        if client is None:
            return

        self.client = None
        self.connected.clear()

        try:
            client.disconnect()
        finally:
            client.loop_stop()

        logger.info("Virtual ESP32 MQTT publisher disconnected")
