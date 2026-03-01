import json
from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.chat.manager import ChatManager

router = APIRouter()
chat_manager = ChatManager()


@router.websocket("/ws/chat/{bus_id}")
async def bus_chat(websocket: WebSocket, bus_id: str):
    await chat_manager.connect(websocket, bus_id)
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                body = json.loads(raw)
            except Exception:
                continue

            sender = body.get("sender", "anonymous")
            text = body.get("text", "").strip()
            if not text:
                continue

            message = {
                "bus_id": bus_id,
                "sender": sender,
                "text": text,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            await chat_manager.broadcast(bus_id, message)
    except WebSocketDisconnect:
        await chat_manager.disconnect(websocket, bus_id)
