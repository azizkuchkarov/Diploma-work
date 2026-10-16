"""In-vehicle unit (edge layer): vision module + risk assessment + local alert (Section 2.2).

Usage:
    python vehicle_unit.py                 # laptop webcam
    python vehicle_unit.py --video file.mp4
    python vehicle_unit.py --log results/session.csv

Keys in the video window: q - quit, c - recalibrate.
"""
import argparse
import csv
import logging
import threading
import time

import cv2
import numpy as np

from dms import config
from dms.local_alert import LocalAlarm
from dms.mqtt import MqttBus
from dms.risk import LEVEL_NAMES, RiskEngine
from dms.vision import metrics as M
from dms.vision.landmarks import FaceLandmarkDetector
from dms.vision.pipeline import extract_features
from dms.vision.tracker import DriverStateTracker

log = logging.getLogger("vehicle")
LEVEL_COLORS = {0: (60, 170, 60), 1: (0, 200, 255), 2: (0, 90, 255), 3: (40, 40, 220)}


class SensorCache:
    """Latest sensor message received over MQTT from the sensor module."""

    def __init__(self, stale_s: float):
        self.stale_s = stale_s
        self._data, self._ts = None, 0.0
        self._lock = threading.Lock()

    def on_message(self, _topic, payload):
        if isinstance(payload, dict):
            with self._lock:
                self._data, self._ts = payload, time.time()

    def get(self):
        with self._lock:
            return self._data if time.time() - self._ts <= self.stale_s else None


def draw_overlay(frame, pts, st, risk, fps, p_closed):
    h, w = frame.shape[:2]
    color = LEVEL_COLORS[risk.level]
    if pts is not None:
        for idx in (M.LEFT_EYE_CONTOUR, M.RIGHT_EYE_CONTOUR):
            cv2.polylines(frame, [pts[idx, :2].astype(np.int32)], True, (255, 255, 0), 1)
        for i in M.MOUTH:
            cv2.circle(frame, tuple(pts[i, :2].astype(int)), 2, (255, 0, 255), -1)
    cv2.rectangle(frame, (0, 0), (w, 34), color, -1)
    cv2.putText(frame, f"Level {risk.level}: {LEVEL_NAMES[risk.level]}  |  {st.state}", (10, 24),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    perclos = "--" if st.perclos is None else f"{st.perclos:.0%}"
    pc = "--" if p_closed is None else f"{p_closed:.2f}"
    lines = [f"EAR {st.ear:.3f} (thr {st.ear_threshold:.3f})  CNN P(closed) {pc}",
             f"MAR {st.mar:.2f}  yawns(5min) {st.yawns_recent}  PERCLOS {perclos}",
             f"yaw {st.yaw:+.0f}  pitch {st.pitch:+.0f}  closed {st.closed_s:.1f}s  away {st.look_away_s:.1f}s",
             f"FPS {fps:.1f}"]
    if not st.calibrated:
        lines.insert(0, "CALIBRATING: look at the road with eyes open")
    for i, text in enumerate(lines):
        cv2.putText(frame, text, (10, 58 + 22 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 1)
    for i, (lvl, _, msg) in enumerate(risk.reasons[:4]):
        cv2.putText(frame, msg, (10, h - 15 - 24 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.65, LEVEL_COLORS[lvl], 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--camera", type=int, default=0)
    ap.add_argument("--video", help="process a video file instead of the camera")
    ap.add_argument("--realtime", action="store_true", help="play a video file at its real speed")
    ap.add_argument("--no-cnn", action="store_true", help="use EAR only, without the CNN classifier")
    ap.add_argument("--no-mqtt", action="store_true")
    ap.add_argument("--no-display", action="store_true")
    ap.add_argument("--log", help="CSV file for per-frame measurements")
    ap.add_argument("--vehicle-id", default=config.VEHICLE_ID)
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")

    vid = args.vehicle_id
    detector = FaceLandmarkDetector()
    classifier = None
    if not args.no_cnn and config.EYE_MODEL_PATH.exists():
        from dms.vision.eye_classifier import EyeStateClassifier
        classifier = EyeStateClassifier()
        log.info("CNN eye classifier loaded")
    else:
        log.info("Running without CNN (EAR only)")
    tracker = DriverStateTracker()
    engine = RiskEngine()
    alarm = LocalAlarm()
    sensors = SensorCache(engine.cfg.sensor_stale_s)

    bus = None
    if not args.no_mqtt:
        bus = MqttBus(f"vehicle-{vid}", will_topic=config.topic("status", vid))
        bus.subscribe(config.topic("sensors", vid), sensors.on_message, qos=0)
        bus.connect()
        bus.publish(config.topic("status", vid), "online", qos=1, retain=True)

    cap = cv2.VideoCapture(args.video if args.video else args.camera)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    video_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    if not cap.isOpened():
        raise SystemExit("Cannot open camera/video. On macOS allow camera access for the Terminal app.")

    writer, log_file = None, None
    if args.log:
        log_file = open(args.log, "w", newline="")
        writer = csv.writer(log_file)
        writer.writerow(["t", "proc_ms", "fps", "face", "ear", "mar", "p_closed", "eyes_closed",
                         "perclos", "yaw", "pitch", "state", "level"])

    t_start, frame_idx = time.time(), 0
    last_vision_pub = last_risk_pub = 0.0
    fps, fps_t, fps_n = 0.0, time.time(), 0
    failed_since = None
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                if args.video:
                    break
                # A webcam may return empty frames while it warms up or while macOS asks for permission
                failed_since = failed_since or time.time()
                if time.time() - failed_since > 10:
                    log.error("No frames from the camera for 10 s. Allow camera access for your terminal app in "
                              "System Settings > Privacy & Security > Camera, then restart.")
                    break
                time.sleep(0.1)
                continue
            failed_since = None
            t0 = time.perf_counter()
            # For video files use the video clock so that durations are correct
            now = t_start + frame_idx / video_fps if args.video else time.time()
            frame_idx += 1
            if not args.video:
                frame = cv2.flip(frame, 1)
            f = extract_features(detector, classifier, frame, int((now - t_start) * 1000))
            pts = f.pts if f else None
            p_closed = f.p_closed if f else None
            st = (tracker.update(now, True, f.ear, f.mar, f.yaw, f.pitch, f.p_closed) if f
                  else tracker.update(now, False))

            vision_msg = st.to_message()
            sensor_msg = sensors.get()
            risk = engine.update(now, vision_msg, sensor_msg)
            gps = (sensor_msg or {}).get("gps")
            for alert in risk.new_alerts:
                log.warning("ALERT L%d %s: %s", alert.level, alert.type, alert.message)
                alarm.on_new_alert(alert.level)
                if bus:
                    bus.publish(config.topic("alerts", vid), alert.to_message(vid, gps), qos=2)
            alarm.tick(risk.level)

            if bus and (risk.changed or now - last_risk_pub >= 2.0):
                bus.publish(config.topic("risk", vid), {
                    "ts": now, "vehicle_id": vid, "level": risk.level,
                    "reasons": [{"level": l, "type": t, "message": m} for l, t, m in risk.reasons]}, qos=1)
                last_risk_pub = now
            if bus and now - last_vision_pub >= 0.5:
                bus.publish(config.topic("vision", vid), {"ts": now, "vehicle_id": vid, **vision_msg}, qos=0)
                last_vision_pub = now

            proc_ms = (time.perf_counter() - t0) * 1000
            if args.video and args.realtime:
                time.sleep(max(0.0, now - time.time()))
            fps_n += 1
            if time.time() - fps_t >= 1.0:
                fps, fps_t, fps_n = fps_n / (time.time() - fps_t), time.time(), 0
            if writer:
                writer.writerow([round(now - t_start, 3), round(proc_ms, 2), round(fps, 1), int(st.face_found),
                                 round(st.ear, 4), round(st.mar, 4), "" if p_closed is None else round(p_closed, 4),
                                 int(st.eyes_closed), "" if st.perclos is None else round(st.perclos, 4),
                                 round(st.yaw, 1), round(st.pitch, 1), st.state, risk.level])

            if not args.no_display:
                draw_overlay(frame, pts, st, risk, fps, p_closed)
                cv2.imshow("Driver Monitoring System", frame)
                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    break
                if key == ord("c"):
                    tracker = DriverStateTracker()
    finally:
        cap.release()
        cv2.destroyAllWindows()
        detector.close()
        if log_file:
            log_file.close()
        if bus:
            bus.publish(config.topic("status", vid), "offline", qos=1, retain=True)
            time.sleep(0.2)
            bus.close()


if __name__ == "__main__":
    main()
