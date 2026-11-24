import json
import logging
import os
import sys
import threading
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
from pydantic import ValidationError

# Make the existing backend modules importable when this file
# is launched directly from the project directory.
BACKEND_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..")
)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.core.database import SessionLocal
from app.models import SensorReading
from app.schemas import SensorReadingCreate


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger("energyflow.mqtt")

MQTT_HOST = os.getenv("MQTT_HOST", "127.0.0.1")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "energyflow")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD")
MQTT_TLS = os.getenv("MQTT_TLS", "false").strip().lower() in {"1", "true", "yes", "on"}

# Existing physical ESP32 topic and device configuration.
MQTT_TOPIC = os.getenv(
    "MQTT_TOPIC",
    "energyflow/esp32-01/telemetry",
)
DEVICE_ID = int(os.getenv("MQTT_DEVICE_ID", "2"))

# Dedicated virtual simulator route.
MQTT_SIMULATOR_TOPIC = os.getenv(
    "MQTT_SIMULATOR_TOPIC",
    "energyflow/simulator-01/telemetry",
)
SIMULATOR_DEVICE_ID = 4
SIMULATOR_DATASET_ID = 4


def prepare_reading_data(payload: dict, topic: str) -> dict:
    """Normalize a message according to its trusted MQTT topic."""

    if not isinstance(payload, dict):
        raise ValueError("Telemetry payload must be a JSON object")

    data = dict(payload)

    if topic == MQTT_TOPIC:
        # Preserve existing physical ESP32 behavior.
        data["device_id"] = DEVICE_ID
        data["data_source"] = "iot"
        data["original_record"] = payload

    elif topic == MQTT_SIMULATOR_TOPIC:
        # Do not trust payload identity fields for simulator routing.
        data["device_id"] = SIMULATOR_DEVICE_ID
        data["dataset_id"] = SIMULATOR_DATASET_ID
        data["data_source"] = "synthetic"

        # Preserve the simulator's own structured metadata.
        original_record = payload.get("original_record")
        if not isinstance(original_record, dict):
            raise ValueError(
                "Simulator telemetry must contain an original_record object"
            )
        data["original_record"] = original_record

    else:
        raise ValueError(f"Unrecognized MQTT topic: {topic}")

    # Accept either timestamp or recorded_at.
    if "recorded_at" not in data and "timestamp" in data:
        data["recorded_at"] = data.pop("timestamp")

    if not data.get("recorded_at"):
        data["recorded_at"] = datetime.now(timezone.utc)

    return data


def save_reading(payload: dict, topic: str) -> int:
    """Validate and save one routed MQTT message."""

    data = prepare_reading_data(payload, topic)

    validated = SensorReadingCreate.model_validate(data)
    values = validated.model_dump(exclude_none=True)

    db = SessionLocal()
    try:
        table = SensorReading.__table__
        result = db.execute(
            table.insert()
            .values(**values)
            .returning(table.c.reading_id)
        )
        reading_id = result.scalar_one()
        db.commit()
        return reading_id
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code.is_failure:
        logger.error("MQTT connection failed: %s", reason_code)
        return

    if MQTT_TOPIC == MQTT_SIMULATOR_TOPIC:
        logger.error(
            "Physical and simulator MQTT topics must be different."
        )
        return

    logger.info("Connected to MQTT broker at %s:%s", MQTT_HOST, MQTT_PORT)

    client.subscribe([
        (MQTT_TOPIC, 1),
        (MQTT_SIMULATOR_TOPIC, 1),
    ])

    logger.info("Subscribed to physical topic: %s", MQTT_TOPIC)
    logger.info("Subscribed to simulator topic: %s", MQTT_SIMULATOR_TOPIC)


def on_message(client, userdata, message):
    try:
        payload = json.loads(message.payload.decode("utf-8"))

        if not isinstance(payload, dict):
            raise ValueError("Telemetry payload must be a JSON object")

        reading_id = save_reading(payload, message.topic)

        routed_device_id = (
            SIMULATOR_DEVICE_ID
            if message.topic == MQTT_SIMULATOR_TOPIC
            else DEVICE_ID
        )

        logger.info(
            "Saved telemetry: reading_id=%s device_id=%s topic=%s",
            reading_id,
            routed_device_id,
            message.topic,
        )

    except (UnicodeDecodeError, json.JSONDecodeError, ValueError, ValidationError):
        logger.exception("Rejected invalid MQTT telemetry message")
    except Exception:
        logger.exception("Could not save MQTT telemetry message")


_client = None


def start_mqtt_subscriber():
    """Connect to MQTT and start its background network loop."""

    global _client

    if _client is not None:
        logger.info("MQTT subscriber is already running")
        return

    if not MQTT_PASSWORD:
        raise RuntimeError(
            "MQTT_PASSWORD is missing. Configure it in backend/.env"
        )

    if MQTT_TOPIC == MQTT_SIMULATOR_TOPIC:
        raise RuntimeError(
            "Physical and simulator MQTT topics must be different."
        )

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="energyflow-backend-subscriber",
        protocol=mqtt.MQTTv311,
    )

    client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    if MQTT_TLS:
        client.tls_set()
    client.on_connect = on_connect
    client.on_message = on_message

    logger.info("Connecting to MQTT broker %s:%s", MQTT_HOST, MQTT_PORT)

    try:
        client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
        client.loop_start()
        _client = client
        logger.info("MQTT subscriber background loop started")

    except Exception:
        logger.exception("Could not start MQTT subscriber")
        try:
            client.disconnect()
        except Exception:
            pass
        raise


def stop_mqtt_subscriber():
    """Disconnect MQTT and stop its background network loop."""

    global _client

    client = _client
    if client is None:
        logger.info("MQTT subscriber is not running")
        return

    _client = None

    try:
        client.disconnect()
    finally:
        client.loop_stop()

    logger.info("MQTT subscriber stopped")


def main():
    start_mqtt_subscriber()

    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        logger.info("MQTT subscriber interrupted")
    finally:
        stop_mqtt_subscriber()


if __name__ == "__main__":
    main()
