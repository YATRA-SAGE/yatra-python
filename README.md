# Yatra Python Backend

FastAPI backend for the YATRA platform, handling **live bus tracking**, **bus chatrooms**, and **anomaly detection/alerts** via WebSockets. Authentication is handled by the Node server — this service only verifies JWTs using a shared secret.

---

## Features

- **Live Bus Tracking** — Devices publish GPS data over MQTT. The server bridges it to Redis pub/sub and streams it to frontend clients over WebSocket in real time.
- **Bus Chatrooms** — Per-bus WebSocket chatrooms backed by Redis (recent cache) and MongoDB (persistent archive).
- **Anomaly Detection & Alerts** — Real-time detection of overspeed, sudden heading changes, and bus inactivity. Alerts are pushed to frontend clients over a dedicated WebSocket.
- **JWT Verification** — All WebSocket endpoints require a valid JWT (issued by the Node server) passed as a query parameter.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Framework | FastAPI |
| Realtime | WebSockets |
| Device Transport | MQTT (paho-mqtt) |
| Cache / Pub-Sub | Redis |
| Database | MongoDB (Motor) |
| Auth | JWT verification (PyJWT) |

---

## Project Structure

```
app/
├── main.py                  # App entrypoint, lifespan startup/shutdown
├── config.py                # Env-based configuration
├── auth/
│   └── middleware.py         # JWT verification dependency
├── mqtt/
│   └── bridge.py            # MQTT subscriber → Redis publisher
├── db/
│   ├── redis.py             # Redis pub/sub subscriber → WebSocket broadcast
│   └── mongo.py             # Motor client + index setup
├── websocket/
│   └── websocket_manager.py # Base WebSocket connection manager
├── bus/
│   └── route.py             # Live location WebSocket endpoint
├── chat/
│   ├── manager.py           # ChatManager (inherits WebSocketManager)
│   └── route.py             # Chat WebSocket endpoint
└── alerts/
    ├── detector.py           # Anomaly detection engine
    └── route.py              # Alert WebSocket endpoints
```

---

## WebSocket Endpoints

All WebSocket endpoints require a JWT token as a query parameter: `?token=<jwt>`

| Endpoint | Description |
|---|---|
| `ws://.../ws/live/{bus_id}?token=` | Live GPS location stream for a bus |
| `ws://.../ws/chat/{bus_id}?token=` | Chat room for riders on a bus |
| `ws://.../ws/alerts/{bus_id}?token=` | Alerts for a specific bus |
| `ws://.../ws/alerts?token=` | Alerts for all buses |

### Live Location
Frontend connects by `bus_id` and receives JSON updates as the device publishes to MQTT:
```json
{
  "bus_id": "BUS_12",
  "lat": 12.9716,
  "lng": 77.5946,
  "speed": 34,
  "heading": 120,
  "timestamp": "2026-03-01T15:20:12Z"
}
```

### Chat
Client sends:
```json
{ "sender": "Alice", "text": "Where is the bus?" }
```
Server broadcasts to all clients in the room:
```json
{
  "bus_id": "BUS_12",
  "sender": "Alice",
  "text": "Where is the bus?",
  "timestamp": "2026-03-01T15:20:12Z"
}
```
New joiners receive the last 50 messages on connect (served from Redis, fallback to MongoDB).

### Alerts
Anomaly alerts are pushed in real time:
```json
{
  "type": "alert",
  "alert_type": "overspeed",
  "bus_id": "BUS_12",
  "message": "Speed 95.3 km/h exceeds limit 80",
  "lat": 12.9716,
  "lng": 77.5946,
  "timestamp": "2026-03-01T15:20:12Z"
}
```

| Alert Type | Trigger | Default Threshold |
|---|---|---|
| `overspeed` | Speed exceeds limit | 80 km/h |
| `heading_change` | Sudden direction change | 90° |
| `inactive` | No location update received | 120s |

---

## MQTT Topic Convention

Devices publish to:
```
devices/{bus_id}/location
```
The bridge subscribes to `devices/+/location` (wildcard) and routes by `bus_id`.

---

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure environment
Copy the example and fill in your values:
```bash
cp .env.example .env
```

See [.env.example](.env.example) for all available variables. The `JWT_SECRET` must match your Node server.

### 3. Run
```bash
uvicorn app.main:app --reload
```

---

## Health Check

```
GET /health
→ { "message": "Healthy" }
```
