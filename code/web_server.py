"""Monitoring web application (application layer, Section 3.3).

FastAPI backend that
  * subscribes to all MQTT topics of the fleet and pushes every message to the browsers over a WebSocket,
  * serves history, events and statistics from the SQLite database,
  * lets the operator switch the sensor simulator scenario,
  * serves the single-page frontend from web/static.

Usage: .venv/bin/python web_server.py   ->  http://localhost:8080
"""
import asyncio
import json
import logging
import sqlite3
import time
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from dms import config
from dms.config import RiskConfig, VisionConfig
from dms.mqtt import MqttBus
from dms.risk import LEVEL_NAMES
from dms.storage import connect_readonly

log = logging.getLogger("web")
STATIC = Path(__file__).resolve().parent / "web" / "static"
PORT = 8080
SCENARIOS = ("normal", "fatigue", "alcohol", "cardiac", "crash")
KINDS = ("sensors", "vision", "risk", "alerts", "status")


class Hub:
    """Keeps the latest state of every vehicle and fans MQTT messages out to WebSocket clients."""

    def __init__(self):
        self.clients: set[asyncio.Queue] = set()
        self.latest: dict[str, dict] = {}
        self.loop: asyncio.AbstractEventLoop | None = None

    def on_mqtt(self, topic: str, payload):
        parts = topic.split("/")
        if len(parts) != 3 or parts[2] not in KINDS:
            return
        vid, kind = parts[1], parts[2]
        state = self.latest.setdefault(vid, {})
        state[kind] = payload
        state[f"{kind}_received"] = time.time()
        msg = json.dumps({"kind": kind, "vehicle_id": vid, "data": payload})
        if self.loop:
            self.loop.call_soon_threadsafe(self._broadcast, msg)

    def _broadcast(self, msg: str):
        for q in list(self.clients):
            if q.qsize() < 500:          # a slow client must not grow memory without bound
                q.put_nowait(msg)


hub = Hub()
bus = MqttBus("dms-web")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    hub.loop = asyncio.get_running_loop()
    bus.subscribe("dms/+/+", hub.on_mqtt, qos=1)
    try:
        bus.connect()
    except OSError as e:
        log.error("MQTT broker is not reachable (%s); live data disabled", e)
    yield
    bus.close()


app = FastAPI(title="Driver Safety Monitoring", lifespan=lifespan)


def query(sql: str, params=()) -> list[dict]:
    if not config.DB_PATH.exists():
        return []
    conn = connect_readonly()
    conn.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]
    except sqlite3.OperationalError:
        return []
    finally:
        conn.close()


@app.get("/api/config")
def get_config():
    """Thresholds used by the system, so the UI draws the same limits as the risk engine."""
    v, r = VisionConfig(), RiskConfig()
    return {
        "levels": LEVEL_NAMES, "scenarios": SCENARIOS, "default_vehicle": config.VEHICLE_ID,
        "thresholds": {
            "ear_default": v.ear_threshold_default, "mar": v.mar_threshold,
            "perclos_warning": r.perclos_warning, "perclos_danger": r.perclos_danger,
            "closed_warning_s": r.microsleep_warning_s, "closed_danger_s": r.microsleep_danger_s,
            "look_away_s": r.look_away_warning_s, "yawns_warning": r.yawns_warning,
            "hr_low": r.hr_warning_low, "hr_high": r.hr_warning_high,
            "hr_critical_low": r.hr_emergency_low, "hr_critical_high": r.hr_emergency_high,
            "alcohol": r.alcohol_threshold_mg_l, "crash_g": r.crash_threshold_g,
        },
    }


@app.get("/api/vehicles")
def vehicles():
    ids = {r["vehicle_id"] for r in query("SELECT DISTINCT vehicle_id FROM sensor_readings "
                                          "UNION SELECT DISTINCT vehicle_id FROM risk_changes")}
    ids |= set(hub.latest)
    ids.add(config.VEHICLE_ID)
    return sorted(i for i in ids if i)


@app.get("/api/state/{vid}")
def state(vid: str):
    s = dict(hub.latest.get(vid, {}))
    s["server_time"] = time.time()
    return s


@app.get("/api/history/{vid}")
def history(vid: str, minutes: float = 5):
    since = time.time() - min(max(minutes, 0.5), 60) * 60
    sensors = query("SELECT ts, heart_rate, alcohol, accel_x, accel_y, accel_z, lat, lon, speed, scenario "
                    "FROM sensor_readings WHERE vehicle_id=? AND ts>=? ORDER BY ts", (vid, since))
    vision = query("SELECT ts, ear, mar, perclos, yaw, pitch, p_closed, state "
                   "FROM vision_readings WHERE vehicle_id=? AND ts>=? ORDER BY ts", (vid, since))
    risk = query("SELECT ts, level FROM risk_changes WHERE vehicle_id=? AND ts>=? ORDER BY ts", (vid, since))
    route = query("SELECT lat, lon FROM sensor_readings WHERE vehicle_id=? AND lat IS NOT NULL "
                  "ORDER BY ts DESC LIMIT 600", (vid,))[::-1]
    return {"sensors": sensors, "vision": vision, "risk": risk, "route": route}


@app.get("/api/events/{vid}")
def events(vid: str, limit: int = 100):
    return query("SELECT id, ts, level, type, message, lat, lon, notified FROM events "
                 "WHERE vehicle_id=? ORDER BY ts DESC LIMIT ?", (vid, min(limit, 500)))


@app.get("/api/stats/{vid}")
def stats(vid: str, hours: float = 24):
    since = time.time() - hours * 3600
    by_level = {r["level"]: r["n"] for r in query(
        "SELECT level, COUNT(*) AS n FROM events WHERE vehicle_id=? AND ts>=? GROUP BY level", (vid, since))}
    by_type = query("SELECT type, COUNT(*) AS n FROM events WHERE vehicle_id=? AND ts>=? "
                    "GROUP BY type ORDER BY n DESC LIMIT 6", (vid, since))
    notified = query("SELECT COUNT(*) AS n FROM events WHERE vehicle_id=? AND ts>=? AND notified=1", (vid, since))
    span = query("SELECT MIN(ts) AS first, MAX(ts) AS last, COUNT(*) AS n FROM sensor_readings "
                 "WHERE vehicle_id=? AND ts>=?", (vid, since))
    return {"by_level": {str(k): by_level.get(k, 0) for k in range(4)}, "by_type": by_type,
            "notified": notified[0]["n"] if notified else 0, "span": span[0] if span else {}}


class ScenarioRequest(BaseModel):
    scenario: str


@app.post("/api/simulator/{vid}")
def set_scenario(vid: str, req: ScenarioRequest):
    if req.scenario not in SCENARIOS:
        raise HTTPException(400, f"unknown scenario {req.scenario}")
    if not bus.client.is_connected():
        raise HTTPException(503, "MQTT broker is not connected")
    bus.publish(config.topic("sim/control", vid), {"scenario": req.scenario}, qos=1)
    return {"ok": True, "scenario": req.scenario}


@app.get("/api/health")
def health():
    return {"ok": True, "mqtt": bus.client.is_connected(), "clients": len(hub.clients)}


@app.websocket("/ws")
async def ws(socket: WebSocket):
    await socket.accept()
    q: asyncio.Queue = asyncio.Queue()
    hub.clients.add(q)
    try:
        await socket.send_text(json.dumps({"kind": "hello", "mqtt": bus.client.is_connected()}))
        while True:
            await socket.send_text(await q.get())
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        hub.clients.discard(q)


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-cache"})


app.mount("/static", StaticFiles(directory=STATIC), name="static")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="warning")
