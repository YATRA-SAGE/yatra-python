import json

from redis.asyncio import Redis

from app.config import Config
from app.websocket.websocket_manager import WebSocketManager


class RedisSubscriber:
    def __init__(self, websocket_manager: WebSocketManager):
        self.ws_manager = websocket_manager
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

    async def stop(self):
        await self.redis.aclose()