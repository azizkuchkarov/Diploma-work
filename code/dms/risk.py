"""Risk assessment module: fuses visual state and IoT sensor data (Section 2.5, Table 2.3)."""
import math
from collections import deque
from dataclasses import dataclass, field

from .config import RiskConfig

NORMAL, WARNING, DANGER, EMERGENCY = 0, 1, 2, 3
LEVEL_NAMES = {NORMAL: "Normal", WARNING: "Warning", DANGER: "Danger", EMERGENCY: "Emergency"}


@dataclass
class Alert:
    ts: float
    level: int
    type: str
    message: str

    def to_message(self, vehicle_id: str, gps: dict | None) -> dict:
        return {"ts": self.ts, "vehicle_id": vehicle_id, "level": self.level, "type": self.type,
                "message": self.message, "gps": gps}


@dataclass
class RiskResult:
    level: int
    reasons: list[tuple[int, str, str]]   # (level, type, message)
    new_alerts: list[Alert]
    changed: bool


def accel_magnitude(sensors: dict) -> float:
    a = sensors.get("accel_g") or {}
    return math.sqrt(sum(float(a.get(k, 0.0)) ** 2 for k in ("x", "y", "z")))


@dataclass
class RiskEngine:
    cfg: RiskConfig = field(default_factory=RiskConfig)

    def __post_init__(self):
        self.level = NORMAL
        self._last_true: dict[int, float] = {}
        self._active_types: set[str] = set()
        self._last_sent: dict[str, float] = {}
        self._warning_times: deque[float] = deque()
        self._danger_since: float | None = None
        self._crash_until = 0.0

    def _conditions(self, now: float, vision: dict | None, sensors: dict | None) -> list[tuple[int, str, str]]:
        c, out = self.cfg, []
        if vision and vision.get("calibrated"):
            closed = vision.get("closed_s", 0.0)
            if closed > c.microsleep_danger_s:
                out.append((DANGER, "MICROSLEEP", f"Eyes closed for {closed:.1f} s"))
            elif closed > c.microsleep_warning_s:
                out.append((WARNING, "EYES_CLOSED", f"Eyes closed for {closed:.1f} s"))
            perclos = vision.get("perclos")
            if perclos is not None:
                if perclos > c.perclos_danger:
                    out.append((DANGER, "SEVERE_DROWSINESS", f"PERCLOS {perclos:.0%}"))
                elif perclos > c.perclos_warning:
                    out.append((WARNING, "DROWSINESS", f"PERCLOS {perclos:.0%}"))
            if vision.get("yawns_recent", 0) >= c.yawns_warning:
                out.append((WARNING, "FREQUENT_YAWNING", f"{vision['yawns_recent']} yawns in 5 min"))
            away = vision.get("look_away_s", 0.0)
            if away > c.look_away_warning_s:
                out.append((WARNING, "DISTRACTION", f"Not looking at the road for {away:.1f} s"))
            missing = vision.get("face_missing_s", 0.0)
            speed = (sensors or {}).get("gps", {}).get("speed_kmh", 0.0) if sensors else 0.0
            if missing > c.face_missing_danger_s and speed > c.moving_speed_kmh:
                out.append((DANGER, "FACE_NOT_VISIBLE", f"Face not visible for {missing:.1f} s while moving"))

        if sensors:
            hr = sensors.get("heart_rate")
            if hr is not None:
                if hr < c.hr_emergency_low or hr > c.hr_emergency_high:
                    out.append((EMERGENCY, "CRITICAL_HEART_RATE", f"Heart rate {hr:.0f} bpm"))
                elif hr < c.hr_warning_low or hr > c.hr_warning_high:
                    out.append((WARNING, "ABNORMAL_HEART_RATE", f"Heart rate {hr:.0f} bpm"))
            alcohol = sensors.get("alcohol_mg_l")
            if alcohol is not None and alcohol > c.alcohol_threshold_mg_l:
                out.append((DANGER, "ALCOHOL", f"Alcohol detected: {alcohol:.2f} mg/L"))
            g = accel_magnitude(sensors)
            if g > c.crash_threshold_g:
                self._crash_until = now + c.crash_latch_s
                self._crash_g = g
        if now < self._crash_until:
            out.append((EMERGENCY, "CRASH", f"Crash detected: {getattr(self, '_crash_g', 0):.1f} g impact"))

        # Escalations
        raw = max((lvl for lvl, _, _ in out), default=NORMAL)
        if raw >= WARNING and now - self._last_true.get(WARNING, -1e9) > c.level_hold_s:
            # A new warning episode; flicker of a condition around its threshold stays one episode
            self._warning_times.append(now)
        while self._warning_times and now - self._warning_times[0] > c.repeated_window_s:
            self._warning_times.popleft()
        if len(self._warning_times) >= c.repeated_warnings and raw == WARNING:
            out.append((DANGER, "REPEATED_WARNINGS",
                        f"{len(self._warning_times)} warnings in {c.repeated_window_s / 60:.0f} min"))
        if raw >= DANGER:
            self._danger_since = self._danger_since or now
            if now - self._danger_since > c.no_reaction_s and raw < EMERGENCY:
                out.append((EMERGENCY, "NO_REACTION",
                            f"Dangerous state for {now - self._danger_since:.0f} s without reaction"))
        else:
            self._danger_since = None
        return out

    def update(self, now: float, vision: dict | None, sensors: dict | None) -> RiskResult:
        conds = self._conditions(now, vision, sensors)
        for lvl, _, _ in conds:
            for l in range(WARNING, lvl + 1):
                self._last_true[l] = now
        # Level is held for level_hold_s after its conditions disappear
        level = max((l for l, t in self._last_true.items() if now - t <= self.cfg.level_hold_s), default=NORMAL)
        changed = level != self.level
        self.level = level

        new_alerts = []
        current_types = {t for _, t, _ in conds}
        for lvl, typ, msg in conds:
            rising = typ not in self._active_types
            cooled = now - self._last_sent.get(typ, -1e9) >= self.cfg.alert_cooldown_s
            if rising and cooled:
                self._last_sent[typ] = now
                new_alerts.append(Alert(now, lvl, typ, msg))
        self._active_types = current_types
        return RiskResult(level, sorted(conds, reverse=True), new_alerts, changed)
