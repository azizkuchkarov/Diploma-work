"""Unit tests for geometric indicators, temporal tracker and risk engine.

Run: python -m pytest tests -q   (or: python tests/test_logic.py)
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dms.risk import DANGER, EMERGENCY, NORMAL, WARNING, RiskEngine  # noqa: E402
from dms.vision import metrics as M  # noqa: E402
from dms.vision.tracker import DriverStateTracker  # noqa: E402


def make_eye(pts, idx, width, height):
    p1, p2, p3, p4, p5, p6 = idx
    pts[p1] = (0, 0, 0); pts[p4] = (width, 0, 0)
    pts[p2] = (width / 3, -height / 2, 0); pts[p6] = (width / 3, height / 2, 0)
    pts[p3] = (2 * width / 3, -height / 2, 0); pts[p5] = (2 * width / 3, height / 2, 0)


def test_ear_open_and_closed():
    pts = np.zeros((478, 3))
    make_eye(pts, M.LEFT_EYE, 30, 9)
    assert abs(M.eye_aspect_ratio(pts, M.LEFT_EYE) - 0.3) < 1e-9
    make_eye(pts, M.LEFT_EYE, 30, 1.5)
    assert abs(M.eye_aspect_ratio(pts, M.LEFT_EYE) - 0.05) < 1e-9


def test_mar():
    pts = np.zeros((478, 3))
    top, bottom, left, right = M.MOUTH
    pts[left], pts[right] = (0, 0, 0), (50, 0, 0)
    pts[top], pts[bottom] = (25, -20, 0), (25, 20, 0)
    assert abs(M.mouth_aspect_ratio(pts) - 0.8) < 1e-9


def feed(tracker, t0, t1, fps=30, **kw):
    st, t = None, t0
    while t < t1:
        st = tracker.update(t, True, **kw)
        t += 1 / fps
    return st, t


def test_calibration_sets_individual_threshold():
    tr = DriverStateTracker()
    st, _ = feed(tr, 0, 5.1, ear=0.30, mar=0.1)
    assert st.calibrated
    assert abs(tr.ear_threshold - 0.21) < 1e-6   # 0.7 * 0.30


def test_microsleep_duration_and_perclos():
    tr = DriverStateTracker()
    _, t = feed(tr, 0, 5.1, ear=0.30)
    _, t = feed(tr, t, t + 30, ear=0.30)
    st, t = feed(tr, t, t + 3.5, ear=0.08)
    assert st.state == "EYES_CLOSED" and st.closed_s > 3.0
    assert st.perclos is not None and 0.05 < st.perclos < 0.15


def test_single_open_frame_does_not_restart_closure():
    tr = DriverStateTracker()
    _, t = feed(tr, 0, 5.1, ear=0.30)
    _, t = feed(tr, t, t + 2.0, ear=0.08)
    tr.update(t, True, ear=0.30)               # one noisy frame (33 ms) above the threshold
    st, _ = feed(tr, t + 1 / 30, t + 1.5, ear=0.08)
    assert st.closed_s > 3.0


def test_real_reopening_ends_closure():
    tr = DriverStateTracker()
    _, t = feed(tr, 0, 5.1, ear=0.30)
    _, t = feed(tr, t, t + 2.0, ear=0.08)
    _, t = feed(tr, t, t + 0.5, ear=0.30)      # eyes open for 0.5 s
    st, _ = feed(tr, t, t + 1.0, ear=0.08)
    assert st.closed_s < 1.1


def test_closed_eyes_with_head_down_count_as_closure():
    tr = DriverStateTracker()
    _, t = feed(tr, 0, 5.1, ear=0.30, pitch=0.0)
    st, _ = feed(tr, t, t + 3.5, ear=0.08, pitch=-35.0)   # nodding off
    assert st.closed_s > 3.0 and st.state == "EYES_CLOSED"
    tr2 = DriverStateTracker()
    _, t = feed(tr2, 0, 5.1, ear=0.30, yaw=0.0)
    st, _ = feed(tr2, t, t + 3.5, ear=0.08, yaw=50.0)     # turned sideways: landmarks unreliable
    assert st.closed_s == 0.0 and st.state == "LOOKING_AWAY"


def test_face_lost_during_head_turn_continues_look_away():
    tr = DriverStateTracker()
    _, t = feed(tr, 0, 5.1, ear=0.30, yaw=0.0)
    _, t = feed(tr, t, t + 1.0, ear=0.30, yaw=50.0)        # turning away
    st, t = None, t
    while t < 13.0:                                        # profile view: face not detected
        st = tr.update(t, False)
        t += 1 / 30
    assert st.state == "LOOKING_AWAY" and st.look_away_s > 3.0
    tr2 = DriverStateTracker()
    _, t = feed(tr2, 0, 5.1, ear=0.30, yaw=0.0)
    st = tr2.update(t, False)                              # face lost while looking forward
    assert st.state == "FACE_NOT_VISIBLE" and st.look_away_s == 0.0


def test_cnn_fusion_rule():
    tr = DriverStateTracker()
    tr.ear_threshold = 0.2
    assert tr.is_eye_closed(0.19, None)
    assert not tr.is_eye_closed(0.23, None)
    assert tr.is_eye_closed(0.23, 0.9)          # CNN closed, EAR within 1.2 * threshold
    assert not tr.is_eye_closed(0.30, 0.9)      # CNN says closed but EAR clearly open


def test_yawn_counting():
    tr = DriverStateTracker()
    _, t = feed(tr, 0, 5.1, ear=0.3, mar=0.1)
    for _ in range(3):
        _, t = feed(tr, t, t + 2.0, ear=0.3, mar=0.8)
        _, t = feed(tr, t, t + 3.0, ear=0.3, mar=0.1)
    st, _ = feed(tr, t, t + 0.1, ear=0.3, mar=0.1)
    assert st.yawns_recent == 3


def vis(**kw):
    base = {"calibrated": True, "closed_s": 0.0, "perclos": 0.05, "yawns_recent": 0,
            "look_away_s": 0.0, "face_missing_s": 0.0}
    base.update(kw)
    return base


SENS = {"heart_rate": 72, "alcohol_mg_l": 0.02, "accel_g": {"x": 0, "y": 0, "z": 1},
        "gps": {"lat": 41.3, "lon": 69.2, "speed_kmh": 60}}


def test_risk_levels():
    e = RiskEngine()
    assert e.update(0, vis(), SENS).level == NORMAL
    r = e.update(1, vis(closed_s=2.0), SENS)
    assert r.level == WARNING and r.new_alerts[0].type == "EYES_CLOSED"
    r = e.update(2, vis(closed_s=3.5), SENS)
    assert r.level == DANGER and r.new_alerts[0].type == "MICROSLEEP"


def test_crash_is_emergency_and_braking_is_not():
    e = RiskEngine()
    braking = dict(SENS, accel_g={"x": -0.9, "y": 0.1, "z": 1.0})
    assert e.update(0, vis(), braking).level == NORMAL
    crash = dict(SENS, accel_g={"x": -5.8, "y": 2.1, "z": 1.6})
    r = e.update(1, vis(), crash)
    assert r.level == EMERGENCY and r.new_alerts[0].type == "CRASH"
    assert e.update(10, vis(), SENS).level == EMERGENCY   # latched


def test_alcohol_and_heart_rate():
    e = RiskEngine()
    assert e.update(0, vis(), dict(SENS, alcohol_mg_l=0.3)).level == DANGER
    e = RiskEngine()
    assert e.update(0, vis(), dict(SENS, heart_rate=130)).level == WARNING
    assert e.update(1, vis(), dict(SENS, heart_rate=160)).level == EMERGENCY


def test_level_hold_and_cooldown():
    e = RiskEngine()
    e.update(0, vis(closed_s=2.0), SENS)
    assert e.update(3, vis(), SENS).level == WARNING      # held for 5 s
    assert e.update(6, vis(), SENS).level == NORMAL
    r = e.update(7, vis(closed_s=2.0), SENS)
    assert r.level == WARNING and not r.new_alerts         # cooldown 60 s
    e.update(8, vis(), SENS)
    assert e.update(70, vis(closed_s=2.0), SENS).new_alerts


def test_no_reaction_escalation():
    e = RiskEngine()
    t = 0.0
    while t < 12:
        r = e.update(t, vis(closed_s=3.5 + t), SENS)
        t += 0.5
    assert r.level == EMERGENCY and any(typ == "NO_REACTION" for _, typ, _ in r.reasons)


def test_repeated_warnings_escalate_on_third_episode():
    e = RiskEngine()
    t = 0.0
    for _ in range(2):
        e.update(t, vis(look_away_s=4), SENS)
        t += 1
        e.update(t, vis(), SENS)
        t += 10
    r = e.update(t, vis(look_away_s=4), SENS)
    assert r.level == DANGER and any(typ == "REPEATED_WARNINGS" for _, typ, _ in r.reasons)


def test_flicker_around_threshold_is_one_warning_episode():
    e = RiskEngine()
    t = 0.0
    for i in range(60):                       # PERCLOS oscillating around 15 % for 30 s
        r = e.update(t, vis(perclos=0.16 if i % 2 else 0.14), SENS)
        t += 0.5
    assert r.level == WARNING and not any(typ == "REPEATED_WARNINGS" for _, typ, _ in r.reasons)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("OK", name)
