from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, status
import jwt

from app.config import Config
from app.websocket.websocket_manager import WebSocketManager

router = APIRouter()
alert_manager = WebSocketManager()


@router.websocket("/ws/alerts/{bus_id}")
async def bus_alerts(websocket: WebSocket, bus_id: str, token: str = Query(...)):
    try:
        jwt.decode(token, Config.JWT_SECRET, algorithms=[Config.JWT_ALGORITHM])
    except jwt.InvalidTokenError:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await alert_manager.connect(websocket, bus_id)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await alert_manager.disconnect(websocket, bus_id)


@router.websocket("/ws/alerts")
async def all_alerts(websocket: WebSocket, token: str = Query(...)):
    try:
        jwt.decode(token, Config.JWT_SECRET, algorithms=[Config.JWT_ALGORITHM])
    except jwt.InvalidTokenError:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await alert_manager.connect(websocket, "__all__")
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await alert_manager.disconnect(websocket, "__all__")
