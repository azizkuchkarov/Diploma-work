"""SQLite storage (Table 2.5)."""
import sqlite3
import threading
from pathlib import Path

from .config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS sensor_readings (
    id INTEGER PRIMARY KEY, ts REAL, vehicle_id TEXT, heart_rate REAL, alcohol REAL,
    accel_x REAL, accel_y REAL, accel_z REAL, lat REAL, lon REAL, speed REAL, scenario TEXT);
CREATE TABLE IF NOT EXISTS vision_readings (
    id INTEGER PRIMARY KEY, ts REAL, vehicle_id TEXT, ear REAL, mar REAL, perclos REAL,
    yaw REAL, pitch REAL, p_closed REAL, state TEXT);
CREATE TABLE IF NOT EXISTS risk_changes (
    id INTEGER PRIMARY KEY, ts REAL, vehicle_id TEXT, level INTEGER, reasons TEXT);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY, ts REAL, vehicle_id TEXT, level INTEGER, type TEXT, message TEXT,
    lat REAL, lon REAL, notified INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS ix_sensor_ts ON sensor_readings(vehicle_id, ts);
CREATE INDEX IF NOT EXISTS ix_vision_ts ON vision_readings(vehicle_id, ts);
CREATE INDEX IF NOT EXISTS ix_risk_ts ON risk_changes(vehicle_id, ts);
CREATE INDEX IF NOT EXISTS ix_events_ts ON events(vehicle_id, ts);
"""


class Database:
    def __init__(self, path: Path = DB_PATH):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.executescript(SCHEMA)
        self.lock = threading.Lock()

    def execute(self, sql: str, params=()) -> int:
        with self.lock:
            cur = self.conn.execute(sql, params)
            self.conn.commit()
            return cur.lastrowid


def connect_readonly(path: Path = DB_PATH) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True, check_same_thread=False)
