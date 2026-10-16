"""Temporal analysis of the driver's visual state (Section 2.4, steps 5-6)."""
from collections import deque
from dataclasses import dataclass, field

import numpy as np

from ..config import VisionConfig


@dataclass
class VisualState:
    calibrated: bool = False
    face_found: bool = False
    ear: float = 0.0
    mar: float = 0.0
    yaw: float = 0.0
    pitch: float = 0.0
    p_closed: float | None = None
    ear_threshold: float = 0.0
    eyes_closed: bool = False
    closed_s: float = 0.0
    perclos: float | None = None
    yawning: bool = False
    yawns_recent: int = 0
    look_away_s: float = 0.0
    face_missing_s: float = 0.0
    state: str = "CALIBRATING"

    def to_message(self) -> dict:
        return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in self.__dict__.items()}


@dataclass
class DriverStateTracker:
    cfg: VisionConfig = field(default_factory=VisionConfig)

    def __post_init__(self):
        self._start: float | None = None
        self._cal_ear: list[float] = []
        self._cal_yaw: list[float] = []
        self._cal_pitch: list[float] = []
        self.ear_threshold = self.cfg.ear_threshold_default
        self.yaw0 = 0.0
        self.pitch0 = 0.0
        self.calibrated = False
        self._closed_since: float | None = None
        self._mouth_since: float | None = None
        self._yawn_counted = False
        self._yawn_times: deque[float] = deque()
        self._away_since: float | None = None
        self._missing_since: float | None = None
        self._perclos_hist: deque[tuple[float, bool]] = deque()
        self._last_seen: dict[str, float] = {}

    def _debounced(self, name: str, active: bool, now: float, gap_s: float) -> tuple[float | None, float]:
        """Start time and duration of an episode that survives short interruptions of up to gap_s.

        A single noisy frame (e.g. EAR briefly above the threshold) must not restart a 3-second timer.
        """
        since = getattr(self, f"_{name}_since")
        if active:
            self._last_seen[name] = now
            since = since or now
        elif since is not None and now - self._last_seen.get(name, now) > gap_s:
            since = None
        return since, (now - since if since is not None else 0.0)

    def is_eye_closed(self, ear: float, p_closed: float | None) -> bool:
        """Formula (2.1): fuse EAR threshold with the CNN probability."""
        if ear < self.ear_threshold:
            return True
        return p_closed is not None and p_closed > 0.5 and ear < self.cfg.cnn_ear_margin * self.ear_threshold

    def _finish_calibration(self):
        if self._cal_ear:
            ear0 = float(np.median(self._cal_ear))
            # Formula (2.2)
            self.ear_threshold = max(self.cfg.ear_threshold_min, self.cfg.ear_threshold_ratio * ear0)
            self.yaw0 = float(np.median(self._cal_yaw))
            self.pitch0 = float(np.median(self._cal_pitch))
        self.calibrated = True

    def update(self, now: float, face_found: bool, ear: float = 0.0, mar: float = 0.0,
               yaw: float = 0.0, pitch: float = 0.0, p_closed: float | None = None) -> VisualState:
        cfg = self.cfg
        if self._start is None:
            self._start = now
        st = VisualState(face_found=face_found, ear=ear, mar=mar, p_closed=p_closed)

        if not self.calibrated:
            if face_found:
                self._cal_ear.append(ear)
                self._cal_yaw.append(yaw)
                self._cal_pitch.append(pitch)
            if now - self._start >= cfg.calibration_s:
                self._finish_calibration()
            else:
                st.ear_threshold = self.ear_threshold
                return st

        st.calibrated = True
        st.ear_threshold = self.ear_threshold

        if not face_found:
            self._missing_since = self._missing_since or now
            st.face_missing_s = now - self._missing_since
            self._closed_since = self._mouth_since = None
            st.perclos = self._perclos(now)
            st.yawns_recent = self._recent_yawns(now)
            if self._away_since is not None:
                # The face was lost while the head was turned away (profile view): still looking away
                self._away_since, st.look_away_s = self._debounced("away", True, now, cfg.away_gap_s)
                st.state = "LOOKING_AWAY"
            else:
                st.state = "FACE_NOT_VISIBLE"
            return st
        self._missing_since = None

        st.yaw, st.pitch = yaw - self.yaw0, pitch - self.pitch0
        side_turn = abs(st.yaw) > cfg.yaw_limit_deg
        looking_away = side_turn or abs(st.pitch) > cfg.pitch_limit_deg

        # Eye landmarks are unreliable when the head is turned sideways, so closure is not judged then.
        # A lowered head (nodding off) is NOT excluded: closed eyes with the head down is the most dangerous case.
        raw_closed = (not side_turn) and self.is_eye_closed(ear, p_closed)
        self._closed_since, st.closed_s = self._debounced("closed", raw_closed, now, cfg.closed_gap_s)
        st.eyes_closed = self._closed_since is not None

        # PERCLOS is defined on the per-frame eye state, without bridging of short gaps
        self._perclos_hist.append((now, raw_closed))
        st.perclos = self._perclos(now)

        self._away_since, st.look_away_s = self._debounced("away", looking_away, now, cfg.away_gap_s)

        mouth_open = mar > cfg.mar_threshold
        self._mouth_since, mouth_s = self._debounced("mouth", mouth_open, now, cfg.mouth_gap_s)
        st.yawning = mouth_s >= cfg.yawn_min_s
        if st.yawning and not self._yawn_counted:
            self._yawn_times.append(now)
            self._yawn_counted = True
        if self._mouth_since is None:
            self._yawn_counted = False
        st.yawns_recent = self._recent_yawns(now)

        if st.closed_s > 0:
            st.state = "EYES_CLOSED"
        elif st.look_away_s > 0:
            st.state = "LOOKING_AWAY"
        elif st.yawning:
            st.state = "YAWNING"
        else:
            st.state = "ALERT"
        return st

    def _perclos(self, now: float) -> float | None:
        while self._perclos_hist and now - self._perclos_hist[0][0] > self.cfg.perclos_window_s:
            self._perclos_hist.popleft()
        if not self._perclos_hist or now - self._perclos_hist[0][0] < self.cfg.perclos_min_history_s:
            return None
        return sum(c for _, c in self._perclos_hist) / len(self._perclos_hist)

    def _recent_yawns(self, now: float) -> int:
        while self._yawn_times and now - self._yawn_times[0] > self.cfg.yawn_window_s:
            self._yawn_times.popleft()
        return len(self._yawn_times)
