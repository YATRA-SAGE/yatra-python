import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.mqtt.bridge import MQTTToRedisBridge
from app.db.redis import RedisSubscriber
from app.db.mongo import create_indexes
from app.bus.route import router as bus_router, ws_manager
from app.chat.route import router as chat_router
from app.alerts.route import router as alerts_router, alert_manager
from app.alerts.detector import AnomalyDetector


import utils.transport
import utils.session
@asynccontextmanager
async def lifespan(app: FastAPI):
    loop = asyncio.get_running_loop()

    await create_indexes()

    detector = AnomalyDetector(alert_manager=alert_manager)
    mqtt_bridge = MQTTToRedisBridge(loop=loop)
    redis_sub = RedisSubscriber(websocket_manager=ws_manager, anomaly_detector=detector)

    await detector.start()
    redis_task = asyncio.create_task(redis_sub.start())
    await mqtt_bridge.start()

    try:
        yield
    finally:
        redis_task.cancel()
        await detector.stop()
        await mqtt_bridge.stop()
        await redis_sub.stop()


app = FastAPI(lifespan=lifespan)

app.include_router(bus_router)
app.include_router(chat_router)
app.include_router(alerts_router)


@app.get("/health")
async def health_check():
    return {"message": "Healthy"}