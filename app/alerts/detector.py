import asyncio
from datetime import datetime, timezone
from typing import Dict, Optional

from app.config import Config
from app.websocket.websocket_manager import WebSocketManager


class BusState:
    __slots__ = ("bus_id", "last_lat", "last_lng", "last_speed", "last_heading", "last_seen")

    def __init__(self, bus_id: str):
        self.bus_id = bus_id
        self.last_lat: Optional[float] = None
        self.last_lng: Optional[float] = None
        self.last_speed: Optional[float] = None
        self.last_heading: Optional[float] = None
        self.last_seen: Optional[datetime] = None


class AnomalyDetector:
    def __init__(self, alert_manager: WebSocketManager):
        self.alert_manager = alert_manager
        self.bus_states: Dict[str, BusState] = {}
        self._inactivity_task: Optional[asyncio.Task] = None

    # --- thresholds (from config) ---

    @property
    def max_speed(self) -> float:
        return Config.ALERT_MAX_SPEED

    @property
    def heading_change_threshold(self) -> float:
        return Config.ALERT_HEADING_CHANGE

    @property
    def inactivity_seconds(self) -> float:
        return Config.ALERT_INACTIVITY_SECONDS

    # --- public API ---

    async def start(self):
        self._inactivity_task = asyncio.create_task(self._check_inactivity_loop())

    async def stop(self):
        if self._inactivity_task:
            self._inactivity_task.cancel()

    async def process(self, data: dict):
        bus_id = data.get("bus_id")
        if not bus_id:
            return

        speed = data.get("speed")
        heading = data.get("heading")
        now = datetime.now(timezone.utc)

        state = self.bus_states.get(bus_id)
        if state is None:
            state = BusState(bus_id)
            self.bus_states[bus_id] = state

        # --- overspeed ---
        if speed is not None and speed > self.max_speed:
            await self._emit(bus_id, "overspeed", f"Speed {speed:.1f} km/h exceeds limit {self.max_speed}", data)

        # --- sudden heading change ---
        if heading is not None and state.last_heading is not None:
            diff = abs(heading - state.last_heading)
            if diff > 180:
                diff = 360 - diff
            if diff > self.heading_change_threshold:
                await self._emit(bus_id, "heading_change", f"Heading changed by {diff:.0f}°", data)

        # --- update state ---
        state.last_lat = data.get("lat", state.last_lat)
        state.last_lng = data.get("lng", state.last_lng)
        state.last_speed = speed if speed is not None else state.last_speed
        state.last_heading = heading if heading is not None else state.last_heading
        state.last_seen = now

    # --- internals ---

    async def _check_inactivity_loop(self):
        while True:
            await asyncio.sleep(self.inactivity_seconds / 2)
            now = datetime.now(timezone.utc)
            for bus_id, state in list(self.bus_states.items()):
                if state.last_seen is None:
                    continue
                gap = (now - state.last_seen).total_seconds()
                if gap >= self.inactivity_seconds:
                    await self._emit(bus_id, "inactive", f"No update for {int(gap)}s", {
                        "bus_id": bus_id,
                        "last_lat": state.last_lat,
                        "last_lng": state.last_lng,
                    })
                    # reset so we don't spam the same alert
                    state.last_seen = now

    async def _emit(self, bus_id: str, alert_type: str, message: str, location_data: dict):
        alert = {
            "type": "alert",
            "alert_type": alert_type,
            "bus_id": bus_id,
            "message": message,
            "lat": location_data.get("lat"),
            "lng": location_data.get("lng"),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        # broadcast to bus-specific subscribers and global "all" subscribers
        await self.alert_manager.broadcast(bus_id, alert)
        await self.alert_manager.broadcast("__all__", alert)
