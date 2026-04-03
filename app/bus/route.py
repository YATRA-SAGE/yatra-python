from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, status
import jwt

from app.config import Config
from app.websocket.websocket_manager import WebSocketManager

router = APIRouter()
ws_manager = WebSocketManager()


@router.websocket("/ws/live/{bus_id}")
async def live_location(websocket: WebSocket, bus_id: str, token: str = Query(...)):
    try:
        jwt.decode(token, Config.JWT_SECRET, algorithms=[Config.JWT_ALGORITHM])
    except jwt.InvalidTokenError:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await ws_manager.connect(websocket, bus_id)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket, bus_id)
        
