import json

from fastapi import WebSocket
from redis.asyncio import Redis

from app.config import Config
from app.db.mongo import db
from app.websocket.websocket_manager import WebSocketManager

_redis = Redis.from_url(Config.REDIS_URI, decode_responses=True)
_collection = db["chat_messages"]


class ChatManager(WebSocketManager):
    def __init__(self):
        super().__init__()

    def _redis_key(self, bus_id: str) -> str:
        return f"chat:{bus_id}"

    async def connect(self, ws: WebSocket, bus_id: str):
        await super().connect(ws, bus_id)

        cached = await _redis.lrange(self._redis_key(bus_id), 0, -1)
        if cached:
            for raw in cached:
                await ws.send_json(json.loads(raw))
        else:
            cursor = _collection.find(
                {"bus_id": bus_id},
                {"_id": 0},
                sort=[("timestamp", 1)],
            ).limit(Config.CHAT_HISTORY_LIMIT)
            async for message in cursor:
                await ws.send_json(message)

    async def broadcast(self, bus_id: str, data: dict):
        key = self._redis_key(bus_id)
        pipe = _redis.pipeline()
        pipe.rpush(key, json.dumps(data))
        pipe.ltrim(key, -Config.CHAT_HISTORY_LIMIT, -1)
        await pipe.execute()

        await _collection.insert_one({**data})

        await super().broadcast(bus_id, data)
