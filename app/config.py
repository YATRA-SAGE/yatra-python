import os
from dotenv import load_dotenv

load_dotenv(override=True)

class Config:
    REDIS_URI = os.getenv("REDIS_URI", "redis://localhost:6379/0")
    REDIS_CHANNEL = os.getenv("REDIS_CHANNEL", "bus_live")

    MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
    MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
    MQTT_USERNAME = os.getenv("MQTT_USERNAME")
    MQTT_PASSWORD = os.getenv("MQTT_PASSWORD")
    MQTT_TOPIC = os.getenv("MQTT_TOPIC", "devices/+/location")
    MQTT_CLIENT_ID = os.getenv("MQTT_CLIENT_ID", "yatra-fastapi-bridge")

    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    MONGO_DB = os.getenv("MONGO_DB", "yatra")
    CHAT_HISTORY_LIMIT = int(os.getenv("CHAT_HISTORY_LIMIT", "50"))

    JWT_SECRET = os.getenv("JWT_SECRET", "")
    JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

    ALERT_MAX_SPEED = float(os.getenv("ALERT_MAX_SPEED", "80"))
    ALERT_HEADING_CHANGE = float(os.getenv("ALERT_HEADING_CHANGE", "90"))
    ALERT_INACTIVITY_SECONDS = float(os.getenv("ALERT_INACTIVITY_SECONDS", "120"))
