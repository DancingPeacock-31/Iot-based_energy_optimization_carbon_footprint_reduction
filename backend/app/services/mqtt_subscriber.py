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

MQTT_TOPIC = os.getenv(
    "MQTT_TOPIC",
    "energyflow/esp32-01/telemetry",
)
DEVICE_ID = int(os.getenv("MQTT_DEVICE_ID", "2"))


def save_reading(payload: dict) -> int:
    """Validate and save one MQTT message to the existing table."""

    data = dict(payload)

    # Accept either timestamp or recorded_at from the ESP32.
    if "recorded_at" not in data and "timestamp" in data:
        data["recorded_at"] = data.pop("timestamp")

    # If the ESP32 does not provide a timestamp, use UTC now.
    if not data.get("recorded_at"):
        data["recorded_at"] = datetime.now(timezone.utc)

    # The database device ID is numeric, not the MQTT client ID.
    data["device_id"] = DEVICE_ID
    data["data_source"] = "iot"

    # Preserve the original ESP32 message for debugging/auditing.
    data["original_record"] = payload

    # Validate against the backend's existing schema.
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

    logger.info("Connected to MQTT broker at %s:%s", MQTT_HOST, MQTT_PORT)
    client.subscribe(MQTT_TOPIC, qos=1)
    logger.info("Subscribed to %s", MQTT_TOPIC)


def on_message(client, userdata, message):
    try:
        payload = json.loads(message.payload.decode("utf-8"))

        if not isinstance(payload, dict):
            raise ValueError("Telemetry payload must be a JSON object")

        reading_id = save_reading(payload)
        logger.info(
            "Saved telemetry: reading_id=%s device_id=%s topic=%s",
            reading_id,
            DEVICE_ID,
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

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="energyflow-backend-subscriber",
        protocol=mqtt.MQTTv311,
    )

    client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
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
