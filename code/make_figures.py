"""Draws the diagrams of the thesis (Figures 1.1, 2.1, 2.2, 2.3) into ../thesis/figures/.

Usage: python make_figures.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Ellipse, FancyArrowPatch, FancyBboxPatch, Polygon

OUT = Path(__file__).resolve().parent.parent / "thesis" / "figures"
EXPERIMENT = Path(__file__).resolve().parent / "results" / "experiment_20261015_160638"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})

C_LAYER = "#f4f6f8"
C_EDGE = "#e3eefb"
C_SENS = "#e8f5e9"
C_APP = "#fff3e0"
C_NET = "#f3e5f5"
C_USER = "#fce4ec"
INK = "#263238"


def box(ax, x, y, w, h, text, fc="#ffffff", ec=INK, fs=8.5, bold=False, lw=1.0, round_=0.08, ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={round_}",
                                fc=fc, ec=ec, lw=lw, ls=ls))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=INK,
            fontweight="bold" if bold else "normal", linespacing=1.25)
    return (x, y, w, h)


def arrow(ax, p, q, text=None, both=False, color=INK, rad=0.0, fs=7.5, lw=1.1, toff=(0, 0.08), ls="-"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="<|-|>" if both else "-|>", mutation_scale=9, lw=lw,
                                 color=color, connectionstyle=f"arc3,rad={rad}", shrinkA=1, shrinkB=1, ls=ls))
    if text:
        ax.text((p[0] + q[0]) / 2 + toff[0], (p[1] + q[1]) / 2 + toff[1], text, ha="center", va="bottom",
                fontsize=fs, color=color)


def layer(ax, x, y, w, h, title, fc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.15", fc=fc, ec="#90a4ae",
                                lw=1.0, ls=(0, (4, 3))))
    ax.text(x + w / 2, y + h - 0.12, title, ha="center", va="top", fontsize=9.5, fontweight="bold", color=INK)


def right(b):
    return (b[0] + b[2], b[1] + b[3] / 2)


def left(b):
    return (b[0], b[1] + b[3] / 2)


def top(b):
    return (b[0] + b[2] / 2, b[1] + b[3])


def bottom(b):
    return (b[0] + b[2] / 2, b[1])


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", OUT / name)


# ---------------------------------------------------------------- Figure 2.1
def architecture():
    fig, ax = plt.subplots(figsize=(11.5, 6.8))
    ax.set_xlim(0, 17.4); ax.set_ylim(0, 10.2); ax.axis("off")

    layer(ax, 0.1, 0.3, 3.0, 9.6, "1. Perception layer\n(in the vehicle)", C_SENS)
    sensors = {}
    items = [("cam", "Camera\n(IR, facing the driver)"), ("hr", "MAX30102\nheart rate, SpO₂"),
             ("alc", "MQ-3\nalcohol vapour"), ("acc", "MPU-6050\naccelerometer / gyro"),
             ("gps", "NEO-6M\nGPS receiver"), ("buz", "Buzzer, LED\n(actuator)")]
    for i, (k, t) in enumerate(items):
        sensors[k] = box(ax, 0.35, 7.6 - i * 1.4, 2.5, 1.0, t)

    layer(ax, 3.5, 0.3, 4.1, 9.6, "2. Edge layer\n(in-vehicle unit, Raspberry Pi)", C_EDGE)
    vis = box(ax, 3.7, 6.35, 3.7, 2.4, "Vision module\n\nMediaPipe face landmarks\nEAR · MAR · PERCLOS\nhead pose\n"
              "CNN eye-state classifier")
    sen = box(ax, 3.7, 3.35, 1.7, 1.9, "Sensor\nmodule\n\n1 Hz reading,\nthreshold\nevents", fs=8)
    risk = box(ax, 5.7, 3.35, 1.7, 1.9, "Risk\nassessment\nmodule\n\nlevels 0–3\n(Table 2.3)", fc="#fffde7", fs=8)
    loc = box(ax, 3.7, 0.75, 3.7, 1.25, "Local alert module\nsound · screen warning")

    layer(ax, 8.0, 0.3, 2.5, 9.6, "3. Network\nlayer", C_NET)
    net = box(ax, 8.15, 3.0, 2.2, 3.8, "MQTT\nover 4G / Wi-Fi\n\nTopics:\ndms/{id}/sensors\ndms/{id}/vision\n"
              "dms/{id}/risk\ndms/{id}/alerts\ndms/{id}/status", fs=7.8)

    layer(ax, 10.9, 0.3, 4.0, 9.6, "4. Application layer\n(server)", C_APP)
    brk = box(ax, 11.1, 7.2, 3.6, 1.2, "MQTT broker\n(Eclipse Mosquitto)", fc="#ffffff", fs=8.5)
    lg = box(ax, 11.1, 5.2, 1.7, 1.1, "Data logger", fs=8)
    db = box(ax, 11.1, 3.35, 1.7, 1.1, "SQLite\ndatabase", fs=8)
    ntf = box(ax, 13.0, 4.6, 1.7, 1.7, "Notification\nservice\n(Telegram\nBot API)", fs=8)
    dsh = box(ax, 11.1, 0.75, 1.7, 1.75, "Monitoring\ndashboard\n(FastAPI +\nweb app)", fs=8)

    layer(ax, 15.3, 0.3, 2.0, 9.6, "5. Users", C_USER)
    drv = box(ax, 15.45, 6.9, 1.7, 1.6, "Driver\n\n(local sound\nand screen\nwarning)", fs=8)
    eme = box(ax, 15.45, 4.65, 1.7, 1.6, "Emergency\ncontact\n\n(level 3 +\nGPS link)", fs=8)
    rel = box(ax, 15.45, 0.75, 1.7, 2.6, "Relatives /\nfleet\ndispatcher\n\n(Telegram,\nweb browser)", fs=8)

    arrow(ax, right(sensors["cam"]), (3.7, 7.7), "video", toff=(-0.05, 0.08))
    for k, y in (("hr", 5.05), ("alc", 4.6), ("acc", 4.15), ("gps", 3.7)):
        arrow(ax, right(sensors[k]), (3.7, y), lw=0.9)
    ax.text(3.3, 6.75, "I²C / UART", fontsize=7, ha="center", va="center", rotation=90, color="#546e7a")
    arrow(ax, (6.55, 6.35), top(risk), "visual\nstate", toff=(0.45, -0.35), fs=7)
    arrow(ax, right(sen), left(risk))
    arrow(ax, bottom(risk), (6.55, 2.0))
    arrow(ax, left(loc), right(sensors["buz"]), "sound", toff=(0, 0.04))
    arrow(ax, (7.4, 7.55), (8.15, 6.3), lw=0.9)
    arrow(ax, (7.4, 4.3), (8.15, 4.3), lw=0.9)
    ax.text(7.8, 2.45, "publish\nQoS 0–2", ha="center", fontsize=7, color="#546e7a")
    arrow(ax, (10.35, 5.6), (11.1, 7.5), both=True)
    arrow(ax, (11.95, 7.2), top(lg))
    arrow(ax, bottom(lg), top(db))
    arrow(ax, bottom(db), top(dsh))
    arrow(ax, (13.85, 7.2), top(ntf))
    arrow(ax, right(ntf), left(eme), "level 3", toff=(0, 0.05), fs=7)
    arrow(ax, (14.7, 4.85), (15.45, 2.8), "level ≥ 2", toff=(0.1, 0.05), fs=7)
    arrow(ax, right(dsh), (15.45, 1.6), "web", toff=(0, 0.05), fs=7)
    ax.text(5.55, 0.45, "works without network", ha="center", fontsize=7, color="#c62828")
    save(fig, "fig2_1_architecture.png")


# ---------------------------------------------------------------- Figure 2.2
def wiring():
    fig, ax = plt.subplots(figsize=(10, 6.4))
    ax.set_xlim(0, 15); ax.set_ylim(0, 9.6); ax.axis("off")
    pi = box(ax, 5.6, 1.4, 3.8, 6.8, "", fc="#e8f5e9", lw=1.6)
    ax.text(7.5, 7.75, "Raspberry Pi 5", ha="center", fontsize=11, fontweight="bold", color=INK)
    pins = [("3.3V  (pin 1)", 7.0), ("5V  (pin 2)", 6.55), ("GPIO 2 / SDA  (pin 3)", 6.1),
            ("GPIO 3 / SCL  (pin 5)", 5.65), ("GND  (pin 6)", 5.2), ("GPIO 14 / TXD  (pin 8)", 4.75),
            ("GPIO 15 / RXD  (pin 10)", 4.3), ("GPIO 18  (pin 12)", 3.85)]
    for name, y in pins:
        ax.plot([5.6, 5.8], [y, y], color=INK, lw=1)
        ax.text(5.9, y, name, va="center", fontsize=8, family="DejaVu Sans Mono")
    box(ax, 6.2, 1.7, 2.6, 0.9, "CSI camera port", fc="#ffffff", fs=8)
    box(ax, 6.2, 2.75, 2.6, 0.6, "USB: 4G modem", fc="#ffffff", fs=8)

    mods = [
        (0.2, 7.3, "MAX30102\nheart rate / SpO₂\nI²C addr 0x57"),
        (0.2, 5.65, "MPU-6050\naccelerometer / gyro\nI²C addr 0x68"),
        (0.2, 4.0, "ADS1115 ADC\nI²C addr 0x48"),
        (0.2, 0.3, "NEO-6M GPS\nUART 9600 baud"),
    ]
    for x, y, t in mods:
        box(ax, x, y, 3.0, 1.3, t, fs=8)
    mq = box(ax, 0.2, 2.15, 3.0, 1.15, "MQ-3 alcohol sensor\nanalog output AO", fs=8)
    arrow(ax, top(mq), (1.7, 4.0))
    ax.text(1.85, 3.55, "AO → A0", fontsize=7.5, va="center")

    # I2C bus
    sda_y, scl_y = 6.1, 5.65
    ax.plot([4.2, 5.6], [sda_y, sda_y], color="#1565c0", lw=1.8)
    ax.plot([4.5, 5.6], [scl_y, scl_y], color="#ef6c00", lw=1.8)
    ax.plot([4.2, 4.2], [4.65, 7.95], color="#1565c0", lw=1.8)
    ax.plot([4.5, 4.5], [4.45, 7.75], color="#ef6c00", lw=1.8)
    for y in (7.95, 6.6, 4.65):
        ax.plot([3.2, 4.2], [y, y], color="#1565c0", lw=1.8)
    for y in (7.75, 6.35, 4.45):
        ax.plot([3.2, 4.5], [y - 0.0, y], color="#ef6c00", lw=1.8)
    ax.text(3.45, 8.35, "I²C bus:  SDA", color="#1565c0", fontsize=8, fontweight="bold")
    ax.text(4.65, 8.05, "SCL", color="#ef6c00", fontsize=8, fontweight="bold")
    # UART
    ax.plot([3.2, 5.0, 5.0, 5.6], [1.2, 1.2, 4.3, 4.3], color="#6a1b9a", lw=1.8)
    ax.plot([3.2, 4.8, 4.8, 5.6], [0.75, 0.75, 4.75, 4.75], color="#2e7d32", lw=1.8)
    ax.text(3.3, 1.3, "GPS TX → RXD", fontsize=7.5, color="#6a1b9a")
    ax.text(3.3, 0.4, "GPS RX ← TXD", fontsize=7.5, color="#2e7d32")
    # junction dots: where wires are connected (not just crossing)
    for x, y, c in [(4.2, 7.95, "#1565c0"), (4.2, 6.6, "#1565c0"), (4.2, 6.1, "#1565c0"), (4.5, 7.75, "#ef6c00"),
                    (4.5, 6.35, "#ef6c00"), (4.5, 5.65, "#ef6c00")]:
        ax.plot(x, y, "o", color=c, ms=4.5)
    ax.text(2.2, 8.85, "All sensor modules: VCC → 3.3 V, GND → GND", fontsize=8, color="#546e7a", ha="center")

    # Buzzer driver
    tr = box(ax, 10.8, 3.35, 2.4, 1.0, "NPN transistor\n(2N2222) + 1 kΩ", fs=8)
    bz = box(ax, 10.8, 5.0, 2.4, 1.0, "Active buzzer 5 V\n+ LED", fs=8)
    ax.plot([9.4, 10.8], [3.85, 3.85], color="#c62828", lw=1.8)
    ax.text(9.55, 3.95, "GPIO 18", fontsize=7.5, color="#c62828")
    ax.plot([12.0, 12.0], [4.35, 5.0], color=INK, lw=1.2)
    ax.text(12.4, 6.35, "+5 V", fontsize=8)
    ax.plot([12.0, 12.0], [6.0, 6.3], color=INK, lw=1)
    ax.text(12.0, 2.95, "GND", fontsize=8, ha="center")
    ax.plot([12.0, 12.0], [3.1, 3.35], color=INK, lw=1)
    cam = box(ax, 10.8, 0.9, 2.4, 1.2, "Camera Module 3\nNoIR + IR LEDs", fs=8)
    ax.plot([8.8, 10.8], [2.15, 1.5], color="#455a64", lw=3)
    ax.text(9.6, 2.0, "ribbon", fontsize=7, color="#455a64")
    pw = box(ax, 10.8, 7.0, 2.4, 1.1, "12 V → 5 V / 5 A\ncar power converter", fs=8)
    ax.plot([10.8, 9.4], [7.55, 6.55], color="#b71c1c", lw=1.8)
    ax.text(9.7, 7.25, "5 V", fontsize=7.5, color="#b71c1c")
    save(fig, "fig2_2_wiring.png")


# ---------------------------------------------------------------- Figure 2.3
def flowchart():
    fig, ax = plt.subplots(figsize=(8.4, 12))
    ax.set_xlim(0, 10.8); ax.set_ylim(-0.9, 14.2); ax.axis("off")
    W, H, X = 5.0, 0.72, 2.4
    cx = X + W / 2

    def proc(y, t, fc="#ffffff", h=H):
        return box(ax, X, y, W, h, t, fc=fc, fs=8.5)

    def decision(y, t):
        cy = y + 0.5
        ax.add_patch(Polygon([(cx, cy + 0.62), (cx + 2.0, cy), (cx, cy - 0.62), (cx - 2.0, cy)],
                             closed=True, fc="#fffde7", ec=INK, lw=1.0))
        ax.text(cx, cy, t, ha="center", va="center", fontsize=8.5)
        return (cx - 2.0, cy - 0.62, 4.0, 1.24)

    start = box(ax, X + 1.0, 13.3, W - 2.0, 0.6, "Start", fc="#e0e0e0", round_=0.3)
    s1 = proc(12.25, "1. Capture frame from camera (640×480)")
    s2 = proc(11.2, "2. MediaPipe Face Landmarker → 478 landmarks")
    d1 = decision(9.75, "Face found?")
    s3 = proc(8.45, "3. EAR (1.1), MAR (1.2), head pose (solvePnP)")
    s4 = proc(7.4, "4. Crop eyes → CNN → P(closed)")
    d2 = decision(5.95, "Calibrated?")
    s5 = proc(4.6, "5. Fusion rule (2.1): eyes closed?")
    s6 = proc(3.3, "6. Temporal analysis: closure time,\nPERCLOS, yawns, look-away time", h=0.95)
    s7 = proc(1.85, "7. Risk assessment (Table 2.3) with latest\nIoT sensor data; publish state (MQTT)",
              fc="#fffde7", h=0.95)
    d3 = decision(0.05, "New alert?")

    miss = box(ax, 7.75, 9.7, 2.3, 1.35, "Face-missing timer;\nlook-away continues\nif the head was\nturned away", fs=7.5)
    cal = box(ax, 7.75, 5.95, 2.3, 1.25, "Collect EAR, yaw,\npitch; after 5 s:\nthreshold (2.2)", fs=7.5)
    alarm = box(ax, 7.75, -0.15, 2.3, 1.6, "Local alarm;\npublish alert\n(MQTT, QoS 2);\nTelegram if\nlevel ≥ 2", fs=7.5,
                fc="#ffebee")

    arrow(ax, bottom(start), top(s1))
    arrow(ax, bottom(s1), top(s2))
    arrow(ax, bottom(s2), (cx, d1[1] + d1[3]))
    arrow(ax, (cx, d1[1]), top(s3), "yes", toff=(0.3, -0.25))
    arrow(ax, (cx + 2.0, d1[1] + d1[3] / 2), left(miss), "no", toff=(0, 0.03))
    arrow(ax, bottom(s3), top(s4))
    arrow(ax, bottom(s4), (cx, d2[1] + d2[3]))
    arrow(ax, (cx, d2[1]), top(s5), "yes", toff=(0.3, -0.25))
    arrow(ax, (cx + 2.0, d2[1] + d2[3] / 2), left(cal), "no", toff=(0, 0.03))
    arrow(ax, bottom(s5), top(s6))
    arrow(ax, bottom(s6), top(s7))
    arrow(ax, bottom(s7), (cx, d3[1] + d3[3]))
    arrow(ax, (cx + 2.0, d3[1] + d3[3] / 2), left(alarm), "yes", toff=(0, 0.03))

    # face missing -> temporal analysis (route along the right margin)
    ax.plot([10.05, 10.45, 10.45], [10.375, 10.375, 4.05], color=INK, lw=1.1)
    ax.plot([10.45, 7.2], [4.05, 4.05], color=INK, lw=0)
    arrow(ax, (10.45, 4.05), (X + W, 4.05))
    # calibration -> risk assessment
    ax.plot([8.9, 8.9], [5.95, 2.6], color=INK, lw=1.1)
    arrow(ax, (8.9, 2.6), (X + W, 2.6))
    # loop back: "no" branch and after the alarm
    ax.plot([cx - 2.0, 0.5, 0.5], [d3[1] + d3[3] / 2, d3[1] + d3[3] / 2, 12.61], color=INK, lw=1.1)
    ax.text(1.5, 0.75, "no", fontsize=7.5)
    ax.plot([8.9, 8.9, 0.5, 0.5], [-0.15, -0.6, -0.6, 0.67], color=INK, lw=1.1)
    arrow(ax, (0.5, 12.61), (X, 12.61))
    ax.text(0.3, 7.0, "next frame", rotation=90, fontsize=8, ha="center", va="center", color="#546e7a")
    save(fig, "fig2_3_flowchart.png")


# ---------------------------------------------------------------- Figure 1.1
def ear_figure():
    fig = plt.figure(figsize=(10, 3.6))
    gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 2.2], wspace=0.45)
    for i, (opening, title) in enumerate([(0.55, "Open eye: EAR ≈ 0.30"), (0.08, "Closed eye: EAR ≈ 0.05")]):
        ax = fig.add_subplot(gs[0, i]); ax.set_xlim(-1.3, 1.3); ax.set_ylim(-1, 1); ax.axis("off"); ax.set_aspect("equal")
        t = np.linspace(0, np.pi, 50)
        ax.fill_between(np.cos(t), opening * np.sin(t), -opening * np.sin(t), color="#eceff1")
        ax.plot(np.cos(t), opening * np.sin(t), color=INK, lw=1.4); ax.plot(np.cos(t), -opening * np.sin(t), color=INK, lw=1.4)
        if opening > 0.3:
            ax.add_patch(Ellipse((0, 0), 0.7, 0.7 * min(1, opening * 1.6), color="#5d4037"))
        pts = {"p₁": (-1, 0), "p₄": (1, 0), "p₂": (-0.5, opening * np.sin(np.arccos(-0.5))),
               "p₃": (0.5, opening * np.sin(np.arccos(0.5))), "p₆": (-0.5, -opening * np.sin(np.arccos(-0.5))),
               "p₅": (0.5, -opening * np.sin(np.arccos(0.5)))}
        for name, (x, y) in pts.items():
            ax.plot(x, y, "o", color="#d32f2f", ms=5)
            dy = 0.17 if name in ("p₂", "p₃") else -0.2 if name in ("p₅", "p₆") else 0
            dx = -0.22 if name == "p₁" else 0.22 if name == "p₄" else 0
            ax.text(x + dx, y + dy, name, ha="center", va="center", fontsize=9)
        ax.plot([-0.5, -0.5], [pts["p₂"][1], pts["p₆"][1]], "--", color="#1565c0", lw=1)
        ax.plot([0.5, 0.5], [pts["p₃"][1], pts["p₅"][1]], "--", color="#1565c0", lw=1)
        ax.plot([-1, 1], [0, 0], ":", color="#ef6c00", lw=1)
        ax.set_title(title, fontsize=9)
    ax = fig.add_subplot(gs[0, 2])
    try:
        df = pd.read_csv(EXPERIMENT / "frames.csv")
        w = df[(df.t >= 108) & (df.t <= 126) & (df.face == 1)]
        thr = float(pd.read_json(EXPERIMENT / "protocol.json", typ="series")["ear_threshold"])
        ax.plot(w.t - w.t.min(), w.ear, color="#1565c0", lw=1)
        ax.axhline(thr, color="#d32f2f", ls="--", lw=1)
        ax.text(0.2, thr + 0.012, f"individual threshold {thr:.3f}", color="#d32f2f", fontsize=8)
        ax.set_xlabel("Time, s"); ax.set_ylabel("EAR"); ax.grid(alpha=0.3)
        ax.set_ylim(0.03, 0.33)
        for x, y, t in [(2.3, 0.085, "eye closure"), (6.1, 0.30, "blinks"), (11.6, 0.085, "eye closure"),
                        (17.3, 0.30, "blink")]:
            ax.text(x, y, t, ha="center", fontsize=7.5, color="#37474f")
        ax.set_title("EAR measured in the experiment: blinks and eye closures", fontsize=9)
    except FileNotFoundError:
        ax.axis("off")
    save(fig, "fig1_1_ear.png")


# ---------------------------------------------------------------- Database ER diagram (manual)
def er_diagram():
    tables = [
        ("sensor_readings", "1 row per second", ["id  INTEGER PK", "ts  REAL (Unix s)", "vehicle_id  TEXT", "heart_rate  REAL (bpm)",
                                                 "alcohol  REAL (mg/L)", "accel_x/y/z  REAL (g)", "lat, lon  REAL (deg)",
                                                 "speed  REAL (km/h)", "scenario  TEXT"]),
        ("vision_readings", "2 rows per second", ["id  INTEGER PK", "ts  REAL (Unix s)", "vehicle_id  TEXT", "ear  REAL",
                                                  "mar  REAL", "perclos  REAL (0-1)", "yaw, pitch  REAL (deg)",
                                                  "p_closed  REAL (0-1)", "state  TEXT"]),
        ("risk_changes", "on change / every 2 s", ["id  INTEGER PK", "ts  REAL (Unix s)", "vehicle_id  TEXT",
                                                   "level  INTEGER (0-3)", "reasons  TEXT (JSON)"]),
        ("events", "on every alert", ["id  INTEGER PK", "ts  REAL (Unix s)", "vehicle_id  TEXT", "level  INTEGER (1-3)",
                                      "type  TEXT", "message  TEXT", "lat, lon  REAL (deg)", "notified  INTEGER (0/1)"]),
    ]
    fig, ax = plt.subplots(figsize=(11, 6.2))
    ax.set_xlim(0, 16.5); ax.set_ylim(0, 9.8); ax.axis("off")
    veh = box(ax, 6.75, 4.0, 3.0, 1.3, "vehicle_id\n(e.g. car-01)", fc="#fffde7", fs=9)
    ax.text(8.25, 5.55, "Vehicle", ha="center", fontsize=9.5, fontweight="bold", color=INK)
    pos = [(0.2, 4.9), (11.4, 4.9), (0.2, 0.2), (11.4, 0.2)]
    for (name, rate, cols), (x, y) in zip(tables, pos):
        h = 0.42 * len(cols) + 0.75
        ax.add_patch(FancyBboxPatch((x, y), 4.9, h, boxstyle="round,pad=0,rounding_size=0.08", fc="#ffffff", ec=INK, lw=1.1))
        ax.add_patch(FancyBboxPatch((x, y + h - 0.6), 4.9, 0.6, boxstyle="round,pad=0,rounding_size=0.08", fc=C_EDGE, ec=INK, lw=1.1))
        ax.text(x + 0.2, y + h - 0.3, name, va="center", fontsize=9.5, fontweight="bold", color=INK, family="DejaVu Sans Mono")
        ax.text(x + 4.7, y + h - 0.3, rate, va="center", ha="right", fontsize=7.5, color="#546e7a")
        for i, c in enumerate(cols):
            ax.text(x + 0.25, y + h - 0.95 - i * 0.42, c, va="center", fontsize=8, color=INK, family="DejaVu Sans Mono")
        cx = x + 4.9 if x < 5 else x
        arrow(ax, (cx, y + h / 2), ((6.75 if x < 5 else 9.75), 4.65), lw=1.0)
    ax.text(8.25, 3.4, "1 vehicle → many rows in each table\nindexes on (vehicle_id, ts)", ha="center", fontsize=8, color="#546e7a")
    out = OUT.parent.parent / "docs" / "figures"
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / "er_diagram.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", out / "er_diagram.png")


if __name__ == "__main__":
    ear_figure()
    architecture()
    wiring()
    flowchart()
    er_diagram()
