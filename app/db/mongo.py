from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ASCENDING

from app.config import Config

client = AsyncIOMotorClient(Config.MONGO_URI)
db = client[Config.MONGO_DB]


async def create_indexes():
    await db["chat_messages"].create_index(
        [("bus_id", ASCENDING), ("timestamp", ASCENDING)]
    )
