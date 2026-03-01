import asyncio
import json
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
from redis.asyncio import Redis

from app.config import Config


class MQTTToRedisBridge:
    def __init__(self, loop: asyncio.AbstractEventLoop):
        self._loop = loop
        self._queue: asyncio.Queue = asyncio.Queue()
        self._redis = Redis.from_url(Config.REDIS_URI, decode_responses=True)

        self._client = mqtt.Client(client_id=Config.MQTT_CLIENT_ID, clean_session=True)
        if Config.MQTT_USERNAME:
            self._client.username_pw_set(Config.MQTT_USERNAME, Config.MQTT_PASSWORD)

        self._client.on_connect = self._on_connect
        self._client.on_message = self._on_message

    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            client.subscribe(Config.MQTT_TOPIC, qos=0)

    def _on_message(self, client, userdata, msg):
        try:
            payload = json.loads(msg.payload.decode())
        except Exception:
            return

        bus_id = payload.get("bus_id") or self._bus_id_from_topic(msg.topic)
        if not bus_id:
            return

        data = {
            "bus_id": str(bus_id),
            "lat": payload.get("lat"),
            "lng": payload.get("lng"),
            "speed": payload.get("speed"),
            "heading": payload.get("heading"),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        asyncio.run_coroutine_threadsafe(self._queue.put(data), self._loop)

    def _bus_id_from_topic(self, topic: str) -> str | None:
        parts = topic.split("/")
        return parts[1] if len(parts) >= 2 else None

    async def _publisher(self):
        while True:
            data = await self._queue.get()
            await self._redis.publish(Config.REDIS_CHANNEL, json.dumps(data))

    async def start(self):
        self._client.connect_async(Config.MQTT_HOST, Config.MQTT_PORT, keepalive=60)
        self._client.loop_start()
        asyncio.create_task(self._publisher())

    async def stop(self):
        self._client.loop_stop()
        self._client.disconnect()
        await self._redis.aclose()