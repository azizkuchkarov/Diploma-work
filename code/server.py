"""Application layer: data logger + Telegram notification service (Section 2.2).

Subscribes to dms/+/... topics, stores everything in SQLite and sends Telegram messages
for alerts of level >= 2 (Danger, Emergency). Without TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID
the notifier runs in dry-run mode and only prints the messages.

Usage: TELEGRAM_BOT_TOKEN=... TELEGRAM_CHAT_ID=... python server.py
"""
import json
import logging
import queue
import threading
import time

import requests

from dms import config
from dms.mqtt import MqttBus
from dms.risk import DANGER, LEVEL_NAMES
from dms.storage import Database

log = logging.getLogger("server")


class DataLogger:
    def __init__(self, db: Database):
        self.db = db

    def on_sensors(self, _topic, m):
        g, a = m.get("gps") or {}, m.get("accel_g") or {}
        self.db.execute(
            "INSERT INTO sensor_readings (ts, vehicle_id, heart_rate, alcohol, accel_x, accel_y, accel_z,"
            " lat, lon, speed, scenario) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (m.get("ts"), m.get("vehicle_id"), m.get("heart_rate"), m.get("alcohol_mg_l"), a.get("x"), a.get("y"),
             a.get("z"), g.get("lat"), g.get("lon"), g.get("speed_kmh"), m.get("scenario")))

    def on_vision(self, _topic, m):
        self.db.execute(
            "INSERT INTO vision_readings (ts, vehicle_id, ear, mar, perclos, yaw, pitch, p_closed, state)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            (m.get("ts"), m.get("vehicle_id"), m.get("ear"), m.get("mar"), m.get("perclos"), m.get("yaw"),
             m.get("pitch"), m.get("p_closed"), m.get("state")))

    def on_risk(self, _topic, m):
        self.db.execute("INSERT INTO risk_changes (ts, vehicle_id, level, reasons) VALUES (?,?,?,?)",
                        (m.get("ts"), m.get("vehicle_id"), m.get("level"), json.dumps(m.get("reasons", []))))

    def on_alert(self, _topic, m) -> int:
        g = m.get("gps") or {}
        return self.db.execute(
            "INSERT INTO events (ts, vehicle_id, level, type, message, lat, lon) VALUES (?,?,?,?,?,?,?)",
            (m.get("ts"), m.get("vehicle_id"), m.get("level"), m.get("type"), m.get("message"),
             g.get("lat"), g.get("lon")))


class TelegramNotifier:
    """Sends alerts to a contact person through the Telegram Bot API, in a background thread."""

    def __init__(self, db: Database, token: str, chat_id: str):
        self.db, self.token, self.chat_id = db, token, chat_id
        self.q: queue.Queue = queue.Queue()
        threading.Thread(target=self._worker, daemon=True).start()
        log.info("Telegram notifier: %s", "enabled" if self.enabled else "DRY RUN (no token)")

    @property
    def enabled(self):
        return bool(self.token and self.chat_id)

    @staticmethod
    def format(m: dict) -> str:
        icon = "🚨" if m["level"] >= 3 else "⚠️"
        when = time.strftime("%H:%M:%S", time.localtime(m["ts"]))
        text = (f"{icon} {LEVEL_NAMES[m['level']].upper()} — vehicle {m['vehicle_id']}\n"
                f"{m['type'].replace('_', ' ').title()}: {m['message']}\nTime: {when}")
        g = m.get("gps")
        if g and g.get("lat") is not None:
            text += f"\nLocation: https://maps.google.com/?q={g['lat']},{g['lon']}"
        return text

    def submit(self, event_id: int, m: dict):
        self.q.put((event_id, m))

    def _worker(self):
        while True:
            event_id, m = self.q.get()
            text = self.format(m)
            t0 = time.time()
            if not self.enabled:
                print("\n[DRY RUN Telegram]\n" + text + "\n", flush=True)
                continue
            try:
                r = requests.post(f"https://api.telegram.org/bot{self.token}/sendMessage",
                                  json={"chat_id": self.chat_id, "text": text}, timeout=10)
                r.raise_for_status()
                self.db.execute("UPDATE events SET notified = 1 WHERE id = ?", (event_id,))
                log.info("Telegram sent in %.0f ms (alert age %.2f s)", (time.time() - t0) * 1000,
                         time.time() - m["ts"])
            except requests.RequestException as e:
                log.error("Telegram send failed: %s", e)


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    db = Database()
    logger = DataLogger(db)
    notifier = TelegramNotifier(db, config.TELEGRAM_BOT_TOKEN, config.TELEGRAM_CHAT_ID)

    def on_alert(topic, m):
        event_id = logger.on_alert(topic, m)
        log.warning("ALERT L%s %s: %s", m.get("level"), m.get("type"), m.get("message"))
        if m.get("level", 0) >= DANGER:
            notifier.submit(event_id, m)

    bus = MqttBus("dms-server")
    bus.subscribe("dms/+/sensors", logger.on_sensors, qos=0)
    bus.subscribe("dms/+/vision", logger.on_vision, qos=0)
    bus.subscribe("dms/+/risk", logger.on_risk, qos=1)
    bus.subscribe("dms/+/alerts", on_alert, qos=2)
    bus.subscribe("dms/+/status", lambda t, p: log.info("%s -> %s", t, p), qos=1)
    bus.connect()
    log.info("Server running, database: %s", config.DB_PATH)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        bus.close()


if __name__ == "__main__":
    main()
