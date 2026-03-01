from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.websocket.websocket_manager import WebSocketManager

router = APIRouter()
ws_manager = WebSocketManager()


@router.websocket("/ws/live/{bus_id}")
async def live_location(websocket: WebSocket, bus_id: str):
    await ws_manager.connect(websocket, bus_id)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket, bus_id)
        
