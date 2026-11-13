
import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    def __init__(self):
        self.DATABASE_URL = os.getenv("DATABASE_URL")
        if not self.DATABASE_URL:
            raise RuntimeError(
                "DATABASE_URL is missing. Configure it in backend/.env"
            )

        self.MQTT_ENABLED = os.getenv(
            "MQTT_ENABLED", "false"
        ).strip().lower() in {"1", "true", "yes", "on"}


settings = Settings()
