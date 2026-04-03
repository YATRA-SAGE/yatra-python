import json
from typing import Optional

from redis.asyncio import Redis

from app.config import Config
from app.websocket.websocket_manager import WebSocketManager
from app.alerts.detector import AnomalyDetector


class RedisSubscriber:
    def __init__(self, websocket_manager: WebSocketManager, anomaly_detector: Optional[AnomalyDetector] = None):
        self.ws_manager = websocket_manager
        self.anomaly_detector = anomaly_detector
        self.redis = Redis.from_url(Config.REDIS_URI, decode_responses=True)

    async def start(self):
        pubsub = self.redis.pubsub()
        await pubsub.subscribe(Config.REDIS_CHANNEL)

        async for message in pubsub.listen():
            if message["type"] != "message":
                continue

            data = json.loads(message["data"])
            bus_id = data.get("bus_id")
            if bus_id:
                await self.ws_manager.broadcast(bus_id, data)
                if self.anomaly_detector:
                    await self.anomaly_detector.process(data)

    async def stop(self):
        await self.redis.aclose()