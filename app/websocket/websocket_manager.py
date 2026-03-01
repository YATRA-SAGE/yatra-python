from typing import Set, Dict
from fastapi import WebSocket
from collections import defaultdict

class WebSocketManager:
    def __init__(self):
        self.connections: Dict[str, Set[WebSocket]] = defaultdict(set)

    async def connect(self, ws: WebSocket, bus_id: str):
        await ws.accept()
        self.connections[bus_id].add(ws)

    async def disconnect(self, ws: WebSocket, bus_id: str):
        if bus_id in self.connections:
            self.connections[bus_id].discard(ws)
            if not self.connections[bus_id]:
                del self.connections[bus_id]
    
    async def broadcast(self, bus_id: str, data: dict):
        dead = []

        for ws in self.connections.get(bus_id, []):
            try:
                await ws.send_json(data)
            except:
                dead.append(ws)
            
        # Cleanup
        for ws in dead:
            self.connections[bus_id].discard(ws)

