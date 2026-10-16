# DriverGuard — User and Technical Manual

**Intelligent Safety Monitoring System for Drivers using IoT and AI**
Graduation thesis prototype · Version 1.0 · October 2026

---

## Contents

1. [Overview](#1-overview)
2. [System architecture](#2-system-architecture)
3. [Technology stack](#3-technology-stack)
4. [Installation](#4-installation)
5. [Running the system](#5-running-the-system)
6. [Using the web dashboard](#6-using-the-web-dashboard)
7. [How detection works](#7-how-detection-works)
8. [Data storage: databases, messages and datasets](#8-data-storage-databases-messages-and-datasets)
9. [Configuration](#9-configuration)
10. [REST API and WebSocket](#10-rest-api-and-websocket)
11. [Sensor simulator](#11-sensor-simulator)
12. [Model training and experiments](#12-model-training-and-experiments)
13. [Testing](#13-testing)
14. [Project structure](#14-project-structure)
15. [Troubleshooting](#15-troubleshooting)
16. [Deployment on real hardware](#16-deployment-on-real-hardware)
17. [Glossary](#17-glossary)

---

## 1. Overview

DriverGuard monitors the condition of a vehicle driver in real time and reacts before a dangerous situation turns into an accident.

**What it detects**

| Source | Dangerous state |
|---|---|
| Camera + AI | Prolonged eye closure (microsleep), drowsiness (PERCLOS), frequent yawning, looking away from the road, face not visible |
| Heart-rate sensor | Abnormal or critical heart rate |
| Alcohol sensor | Alcohol vapour above the limit |
| Accelerometer | Crash (impact above 4 g) |
| GPS | Location of the vehicle for emergency messages |

**How it reacts** — four risk levels:

| Level | Name | Response |
|---|---|---|
| 0 | Normal | Monitoring continues |
| 1 | Warning | Short sound signal and on-screen warning to the driver |
| 2 | Danger | Continuous alarm + Telegram notification to a contact person |
| 3 | Emergency | Telegram message with the GPS location of the vehicle |

**Prototype vs. real vehicle.** In this prototype the laptop replaces the in-vehicle computer (Raspberry Pi), the laptop webcam replaces the in-vehicle camera, and a **software sensor simulator** replaces the physical IoT sensors. All parts communicate only through MQTT messages, so the simulator can be replaced by real sensors without changing anything else.

---

## 2. System architecture

The system follows a layered IoT architecture with **edge computing**: the video is processed inside the vehicle, and only numbers and events are sent to the server.

```mermaid
flowchart LR
    subgraph Vehicle["In-vehicle unit (edge)"]
        CAM[Camera] --> VIS[Vision module<br/>MediaPipe + CNN]
        SENS[IoT sensors /<br/>sensor simulator] -->|MQTT| RISK
        VIS --> RISK[Risk engine<br/>levels 0-3]
        RISK --> ALARM[Local alarm<br/>sound + screen]
    end
    RISK -->|MQTT| BROKER[(MQTT broker<br/>Mosquitto)]
    VIS -->|MQTT| BROKER
    SENS -->|MQTT| BROKER
    BROKER --> SERVER[server.py<br/>logger + notifier]
    SERVER --> DB[(SQLite<br/>dms.sqlite3)]
    SERVER -->|level ≥ 2| TG[Telegram Bot API]
    BROKER --> WEB[web_server.py<br/>FastAPI]
    DB --> WEB
    WEB -->|WebSocket + REST| UI[DriverGuard dashboard<br/>browser]
```

**Components (processes)**

| Program | Layer | What it does |
|---|---|---|
| `vehicle_unit.py` | Edge | Reads the camera, detects the driver's state, combines it with sensor data, decides the risk level, plays the local alarm, publishes everything to MQTT |
| `sensor_simulator.py` | Perception | Generates heart rate, alcohol, acceleration and GPS data (1 message per second) |
| Mosquitto | Network | MQTT broker: delivers messages between all components |
| `server.py` | Application | Stores all MQTT messages in the SQLite database, sends Telegram notifications for levels 2–3 |
| `web_server.py` | Application | Web dashboard backend: live WebSocket stream, REST API, serves the web page |
| Browser | Users | DriverGuard dashboard at http://localhost:8080 |

**Data flow of one frame** (≈ 13 ms on an Apple M1 Pro):

1. Capture a 640×480 frame from the camera.
2. MediaPipe Face Landmarker finds 478 facial landmarks.
3. Compute EAR (eye opening), MAR (mouth opening), head yaw/pitch.
4. Crop both eyes → CNN gives the probability that the eyes are closed.
5. Fusion rule decides "eyes closed / open" for this frame.
6. Temporal analysis: closure duration, PERCLOS, yawns, look-away duration.
7. Risk engine combines this with the latest sensor message → risk level.
8. New alert → local alarm + MQTT `alerts` message → server → Telegram.

---

## 3. Technology stack

| Area | Technology | Version | Purpose |
|---|---|---|---|
| Language | Python | 3.11 | All back-end code |
| Computer vision | OpenCV | 5.0 | Camera, image processing, head pose (solvePnP) |
| Face landmarks | MediaPipe Face Landmarker | 1.1 | 478 3-D facial landmarks |
| Deep learning | TensorFlow / Keras | 2.21 | MobileNetV2 eye-state classifier |
| Messaging | MQTT — Eclipse Mosquitto broker, paho-mqtt client | 2.x | Communication between components |
| Database | SQLite (WAL mode) | 3 | Storage of readings, risk history and events |
| Web backend | FastAPI + Uvicorn | 0.143 / 0.54 | REST API, WebSocket, static files |
| Web frontend | HTML, CSS, JavaScript; Apache ECharts; Leaflet + OpenStreetMap | 5.5 / 1.9 | Dashboard, charts, map |
| Notifications | Telegram Bot API | — | Messages to the contact person |
| Data science | NumPy, pandas, scikit-learn, Matplotlib | — | Metrics, analysis, figures |
| Documents | pandoc, python-docx | — | Building the thesis Word document |

All web libraries are stored inside the project (`code/web/static/vendor`), so the dashboard works **without Internet**; only the map tiles need a connection.

---

## 4. Installation

**Requirements:** macOS (Apple Silicon or Intel), [Homebrew](https://brew.sh), a webcam, about 3 GB of free disk space.

```bash
git clone https://github.com/azizkuchkarov/Diploma-work.git
cd Diploma-work/code
./setup.sh
```

`setup.sh` does the following:

1. Installs Python 3.11 and the Mosquitto MQTT broker with Homebrew (if missing).
2. Creates a Python virtual environment in `code/.venv` and installs all packages from `requirements.txt`.
3. Downloads the MediaPipe face model to `code/models/face_landmarker.task`.
4. Checks that the trained eye-state model `code/models/eye_cnn.keras` exists.
5. Runs the unit tests — the last lines must be `Unit tests: OK` and `Setup finished`.

On Linux the same steps work if Python 3.11 and Mosquitto are installed with the system package manager.

---

## 5. Running the system

### 5.1. Full demo (recommended)

```bash
cd "Diploma-work/code"        # or: cd ~/"Diplom Work/code"
./run_demo.sh
```

This starts, in order: the MQTT broker (if it is not running), `server.py`, `sensor_simulator.py`, `web_server.py`, and finally `vehicle_unit.py` with the camera window. The dashboard opens automatically at **http://localhost:8080**.

1. Allow camera access if macOS asks (System Settings → Privacy & Security → Camera → Terminal).
2. The first start after installation takes about 30 s (TensorFlow is loading).
3. **Calibration:** during the first 5 seconds look at the camera with your eyes open. The system measures your personal eye opening and head position.
4. Use the system — see section 6.

**Keys in the camera window:** `q` — quit the camera unit (the dashboard keeps running), `c` — recalibrate.
**Stop everything:** press `Ctrl+C` in the terminal.

### 5.2. Other ways to run

| Goal | Command (inside `code/`) |
|---|---|
| Dashboard only, no camera | `.venv/bin/python web_server.py` |
| Camera without the CNN (EAR only) | `./run_demo.sh --no-cnn` |
| Process a video file instead of the camera | `./run_demo.sh --video file.mp4 --realtime` |
| Save per-frame measurements to CSV | `./run_demo.sh --log results/session.csv` |
| Camera unit without MQTT (stand-alone) | `.venv/bin/python vehicle_unit.py --no-mqtt` |
| Another camera | `./run_demo.sh --camera 1` |
| Simulator starting in a scenario | `.venv/bin/python sensor_simulator.py --scenario fatigue` |

### 5.3. Telegram notifications (optional)

1. In Telegram, open **@BotFather**, send `/newbot` and copy the **bot token**.
2. Send any message to your new bot, then open `https://api.telegram.org/bot<TOKEN>/getUpdates` and copy `chat.id`.
3. Start the system with both values:

```bash
TELEGRAM_BOT_TOKEN=<token> TELEGRAM_CHAT_ID=<chat id> ./run_demo.sh
```

Without these variables the notifier runs in **dry-run mode**: the messages are written to `code/logs/server.log` instead of being sent. Never commit the token to Git.

### 5.4. Ports

| Port | Service |
|---|---|
| 1883 | MQTT broker (Mosquitto) |
| 8080 | Web dashboard (`web_server.py`) |

---

## 6. Using the web dashboard

Open **http://localhost:8080**. The page updates live; there is no need to reload it.

| Area | What it shows | How to read it |
|---|---|---|
| **Top bar** | Vehicle selector, *Vehicle online/offline*, *Live* connection, clock, theme switch | *Vehicle offline* = no data from the camera unit for 5 s |
| **Risk level** | Current level 0–3 with icon and name, system response, active risk factors, time in this level | Green/yellow/orange/red; levels 2–3 pulse |
| **Driver state** | Alert / Eyes closed / Yawning / Looking away / Face not visible; calibration status; 4 meters | Tick marks on the meters are the warning/danger thresholds |
| **Vehicle** | Speed, coordinates, current simulator scenario, number of alerts in 24 h by level, notifications sent | — |
| **Indicator tiles** | EAR, PERCLOS, heart rate, alcohol, speed, acceleration, each with a 90-second sparkline | A coloured border and a dot with text mark a value beyond its limit |
| **Live telemetry** | Five time-aligned charts for 1, 5 or 15 minutes | Dashed lines = thresholds of the risk engine; hover to see exact values on all charts at once; the table icon switches to a table view |
| **Sensor simulator** | Buttons: Normal, Fatigue, Alcohol, Heart, Crash | Switches the simulated IoT sensors (see section 11) |
| **Location** | Route and current position on OpenStreetMap | Marker colour = risk level; *Follow* keeps the vehicle centred |
| **Events** | Alert history with level, message, coordinates and *Telegram sent* | Filter: All / Danger+ / Emergency |
| **Pop-ups** | Appear on every new alert | Disappear after 7–12 s |

**Demo script for a presentation (≈ 2 minutes):**

1. Start `./run_demo.sh`, look at the camera for 5 s → *Calibrated*, level 0.
2. Close your eyes for 2 s → level 1 *Warning*, beep.
3. Close your eyes for 4 s → level 2 *Danger*, continuous alarm, event with "Telegram".
4. Turn your head to the side for 4 s → *Distraction*.
5. Click **Alcohol** → after a few seconds level 2 *Alcohol*, then level 3 *No reaction*.
6. Click **Crash** → level 3 *Emergency*, red marker on the map, pop-up.
7. Click **Normal** to return to normal driving.

---

## 7. How detection works

### 7.1. Visual indicators

| Indicator | Formula / method | Meaning |
|---|---|---|
| **EAR** — Eye Aspect Ratio | (‖p2−p6‖ + ‖p3−p5‖) / (2‖p1−p4‖), averaged over both eyes | ≈ 0.25–0.35 open, < 0.1 closed |
| **MAR** — Mouth Aspect Ratio | mouth height / mouth width | > 0.6 for ≥ 1.5 s = yawn |
| **PERCLOS** | share of closed-eye frames in the last 60 s (reported after 30 s of history) | > 15 % drowsy, > 30 % severely drowsy |
| **Head pose** | OpenCV `solvePnP` with a generic 3-D face model | yaw > 30° or pitch > 20° = looking away |
| **CNN** | MobileNetV2 (α = 0.35, 96×96 input) on eye crops | probability that the eyes are closed |

**Calibration (first 5 s):** the personal threshold is `EAR_threshold = max(0.15, 0.7 × median EAR)`; the median head angles become the "looking at the road" position.

**Fusion rule:** eyes are closed in a frame if `EAR < threshold`, **or** if `CNN probability > 0.5` **and** `EAR < 1.2 × threshold`.

**Robustness rules:** a closure episode is not interrupted by open-eye glitches shorter than 0.2 s (0.3 s for looking away and mouth opening); eye closure is not judged when the head is turned sideways, but *is* judged when the head drops forward; if the face disappears while the head is turned away, the look-away episode continues.

### 7.2. Risk rules

| Level | Any of these conditions |
|---|---|
| 1 Warning | eyes closed > 1.5 s · PERCLOS > 15 % · ≥ 3 yawns in 5 min · looking away > 3 s · heart rate < 50 or > 120 bpm |
| 2 Danger | eyes closed > 3 s · PERCLOS > 30 % · face not visible > 5 s while moving (> 5 km/h) · alcohol > 0.15 mg/L · 3 warning episodes within 10 min |
| 3 Emergency | acceleration > 4 g (crash, held for 30 s) · heart rate < 40 or > 150 bpm · Danger lasting > 10 s without reaction |

* A level is held for 5 s after its conditions disappear.
* An alert of the same type is not repeated within 60 s.
* Telegram is used for alerts of level 2 and 3.

---

## 8. Data storage: databases, messages and datasets

The system uses **one database** — **SQLite** — plus MQTT messages in transit, an in-memory cache in the web server, and file-based datasets and models.

| Store | Technology | Location | Written by | Read by | Lifetime |
|---|---|---|---|---|---|
| Operational database | **SQLite 3**, WAL mode | `code/data/dms.sqlite3` | `server.py` | `web_server.py`, analysis | Permanent (grows; see 8.1.4) |
| Messages in transit | MQTT (Mosquitto) | broker memory | all components | all components | Not stored (except retained `status`) |
| Live state cache | Python dictionary | `web_server.py` memory | `web_server.py` | dashboard | Until the web server stops |
| Training dataset | MRL Eye Dataset (PNG files) | `code/data/mrl_download/` | downloaded once | `train_eye_model.py` | Permanent, not in Git |
| AI models | `.keras`, `.task` files | `code/models/` | training / `setup.sh` | `vehicle_unit.py` | Permanent |
| Experiment results | CSV, JSON, PNG | `code/results/` | experiment and training scripts | analysis, thesis figures | Permanent |
| Browser settings | `localStorage` | user's browser | dashboard | dashboard | Theme and last vehicle only |

### 8.1. SQLite database `dms.sqlite3`

**Why SQLite:** a single file, no server to install, enough for one or a few vehicles, and supported by Python out of the box. **WAL** (write-ahead logging) mode lets the logger write and the dashboard read at the same time. For a large fleet the same tables can be moved to **PostgreSQL** without changing the design.

The file is created automatically by `server.py` on first start. You will also see `dms.sqlite3-wal` and `dms.sqlite3-shm` next to it — these are normal WAL working files. The path can be changed with the `DMS_DB` environment variable.

#### 8.1.1. Tables

**`sensor_readings`** — one row per sensor message (1 per second)

| Column | Type | Unit / meaning |
|---|---|---|
| `id` | INTEGER, primary key | auto-increment |
| `ts` | REAL | Unix time, seconds |
| `vehicle_id` | TEXT | e.g. `car-01` |
| `heart_rate` | REAL | beats per minute |
| `alcohol` | REAL | mg/L (alcohol vapour) |
| `accel_x`, `accel_y`, `accel_z` | REAL | acceleration, g |
| `lat`, `lon` | REAL | GPS coordinates, degrees |
| `speed` | REAL | km/h |
| `scenario` | TEXT | simulator scenario (only for simulated data) |

**`vision_readings`** — visual indicators from the camera unit (2 per second)

| Column | Type | Unit / meaning |
|---|---|---|
| `id`, `ts`, `vehicle_id` | | as above |
| `ear` | REAL | Eye Aspect Ratio |
| `mar` | REAL | Mouth Aspect Ratio |
| `perclos` | REAL | 0–1 (NULL during the first 30 s) |
| `yaw`, `pitch` | REAL | head angles relative to calibration, degrees |
| `p_closed` | REAL | CNN probability of closed eyes, 0–1 |
| `state` | TEXT | `ALERT`, `EYES_CLOSED`, `YAWNING`, `LOOKING_AWAY`, `FACE_NOT_VISIBLE`, `CALIBRATING` |

**`risk_changes`** — risk level history (on every change and every 2 s)

| Column | Type | Unit / meaning |
|---|---|---|
| `id`, `ts`, `vehicle_id` | | as above |
| `level` | INTEGER | 0 Normal, 1 Warning, 2 Danger, 3 Emergency |
| `reasons` | TEXT (JSON) | list of `{level, type, message}` |

**`events`** — alerts

| Column | Type | Unit / meaning |
|---|---|---|
| `id`, `ts`, `vehicle_id` | | as above |
| `level` | INTEGER | 1–3 |
| `type` | TEXT | `EYES_CLOSED`, `MICROSLEEP`, `DROWSINESS`, `SEVERE_DROWSINESS`, `FREQUENT_YAWNING`, `DISTRACTION`, `FACE_NOT_VISIBLE`, `ABNORMAL_HEART_RATE`, `CRITICAL_HEART_RATE`, `ALCOHOL`, `CRASH`, `REPEATED_WARNINGS`, `NO_REACTION` |
| `message` | TEXT | human-readable text, e.g. "Eyes closed for 3.4 s" |
| `lat`, `lon` | REAL | location at the moment of the alert |
| `notified` | INTEGER | 1 = Telegram message delivered |

**Indexes:** `ix_sensor_ts`, `ix_vision_ts`, `ix_risk_ts`, `ix_events_ts` on `(vehicle_id, ts)` — they keep time-range queries of the dashboard fast.

#### 8.1.2. Entity relationship

```mermaid
erDiagram
    VEHICLE ||--o{ SENSOR_READINGS : "1 Hz"
    VEHICLE ||--o{ VISION_READINGS : "2 Hz"
    VEHICLE ||--o{ RISK_CHANGES : "on change / 2 s"
    VEHICLE ||--o{ EVENTS : "on alert"
    VEHICLE { text vehicle_id }
    SENSOR_READINGS { real ts real heart_rate real alcohol real accel_x real accel_y real accel_z real lat real lon real speed text scenario }
    VISION_READINGS { real ts real ear real mar real perclos real yaw real pitch real p_closed text state }
    RISK_CHANGES { real ts int level text reasons }
    EVENTS { real ts int level text type text message real lat real lon int notified }
```

There is no separate `vehicles` table: a vehicle is identified by the `vehicle_id` text in every row.

#### 8.1.3. Useful queries

Open the database:

```bash
sqlite3 code/data/dms.sqlite3
```

```sql
-- Last 10 alerts, newest first, with local time
SELECT datetime(ts, 'unixepoch', 'localtime') AS time, level, type, message, notified
FROM events ORDER BY ts DESC LIMIT 10;

-- Number of alerts by type for the last 24 hours
SELECT type, COUNT(*) FROM events
WHERE ts > strftime('%s','now') - 86400 GROUP BY type ORDER BY 2 DESC;

-- Average heart rate per minute for car-01
SELECT strftime('%H:%M', ts, 'unixepoch', 'localtime') AS minute, ROUND(AVG(heart_rate), 1)
FROM sensor_readings WHERE vehicle_id = 'car-01' GROUP BY minute ORDER BY minute DESC LIMIT 15;

-- Share of time in each risk level
SELECT level, COUNT(*) * 100.0 / (SELECT COUNT(*) FROM risk_changes) AS percent
FROM risk_changes GROUP BY level;
```

The data can also be read from Python with pandas: `pd.read_sql_query("SELECT * FROM events", sqlite3.connect("data/dms.sqlite3"))`.

#### 8.1.4. Size, backup and cleanup

* Approximate growth for one vehicle: 7,200 vision rows, 3,600 sensor rows and about 1,800 risk rows per hour of driving (≈ 140 bytes per row), i.e. **≈ 2 MB per hour**.
* **Backup:** stop `server.py` and copy `dms.sqlite3` (or use `sqlite3 dms.sqlite3 ".backup backup.sqlite3"` while running).
* **Clear all data:** stop all components and delete `dms.sqlite3*`; the file is recreated on the next start.
* **Delete old data only:**

```sql
DELETE FROM vision_readings WHERE ts < strftime('%s','now') - 7*86400;
DELETE FROM sensor_readings WHERE ts < strftime('%s','now') - 7*86400;
VACUUM;
```

### 8.2. MQTT topics and messages

| Topic | Publisher | Frequency | QoS | Content |
|---|---|---|---|---|
| `dms/{vehicle}/sensors` | sensor simulator / sensors | 1 Hz | 0 | heart rate, alcohol, acceleration, GPS |
| `dms/{vehicle}/vision` | camera unit | 2 Hz | 0 | EAR, MAR, PERCLOS, head angles, state |
| `dms/{vehicle}/risk` | camera unit | on change + every 2 s | 1 | level and reasons |
| `dms/{vehicle}/alerts` | camera unit | on alert | 2 | level, type, message, GPS |
| `dms/{vehicle}/status` | camera unit (+ Last Will) | on connect / disconnect | 1, retained | `online` / `offline` |
| `dms/{vehicle}/sim/control` | dashboard | on button click | 1 | `{"scenario": "crash"}` |

Example `sensors` message:

```json
{"ts": 1760515200.25, "vehicle_id": "car-01", "scenario": "normal",
 "heart_rate": 74, "alcohol_mg_l": 0.02,
 "accel_g": {"x": 0.03, "y": -0.01, "z": 1.0},
 "gps": {"lat": 41.3111, "lon": 69.2797, "speed_kmh": 62.4}}
```

Example `alerts` message:

```json
{"ts": 1760515230.8, "vehicle_id": "car-01", "level": 2, "type": "MICROSLEEP",
 "message": "Eyes closed for 3.4 s", "gps": {"lat": 41.3125, "lon": 69.2814, "speed_kmh": 58.0}}
```

Watch the live traffic from a terminal:

```bash
mosquitto_sub -t 'dms/#' -v
```

### 8.3. Datasets

| Dataset | Used for | Size | Where | Licence / note |
|---|---|---|---|---|
| **MRL Eye Dataset** (2018) | Training and testing the eye-state CNN | 84,898 infrared eye images of 37 people; ≈ 340 MB | `code/data/mrl_download/mrlEyes_2018_01/` (not in Git) | Free for research; download: `https://mrl.cs.vsb.cz/data/eyedataset/mrlEyes_2018_01.zip` |
| Own experiment recordings | Evaluation of the real-time system | ≈ 6,800 frames per session (numbers only, **no video**) | `code/results/experiment_*/frames.csv` | Recorded with `experiment.py` |

File names of the MRL dataset encode the labels: `s0001_00001_0_0_0_0_0_01.png` = subject, image id, gender, glasses, **eye state (0 closed / 1 open)**, reflections, lighting, sensor. The split is done by person: 25 people for training, 5 for validation, 7 for testing.

### 8.4. AI models

| File | What it is | Size | Source |
|---|---|---|---|
| `code/models/eye_cnn.keras` | MobileNetV2 eye-state classifier (used by the system) | 4.7 MB | trained by `train_eye_model.py` |
| `code/models/face_landmarker.task` | MediaPipe face landmark model | 3.7 MB | downloaded by `setup.sh` |
| `eye_cnn_baseline.keras`, `eye_cnn_improved.keras` | Training experiments (optional, not in Git) | 4.5 MB each | training |

**Eye-state CNN results** (test set of 7 unseen people, 7,926 images): accuracy 89.2 %, F1 (closed) 90.6 %, ROC AUC 0.951, inference 3.1 ms for two eyes.

---

## 9. Configuration

### 9.1. Environment variables

| Variable | Default | Meaning |
|---|---|---|
| `DMS_VEHICLE_ID` | `car-01` | Vehicle identifier used in topics and the database |
| `DMS_MQTT_HOST` | `localhost` | MQTT broker address |
| `DMS_MQTT_PORT` | `1883` | MQTT broker port |
| `DMS_DB` | `code/data/dms.sqlite3` | Database file |
| `TELEGRAM_BOT_TOKEN` | empty | Telegram bot token (empty = dry run) |
| `TELEGRAM_CHAT_ID` | empty | Telegram chat that receives alerts |

### 9.2. Thresholds (`code/dms/config.py`)

All thresholds are in one file. After changing them, restart the system — the dashboard reads them automatically from `/api/config`.

| Parameter | Default | Meaning |
|---|---|---|
| `calibration_s` | 5 s | Calibration time |
| `ear_threshold_ratio` | 0.7 | Personal EAR threshold = 0.7 × open-eye EAR |
| `mar_threshold`, `yawn_min_s` | 0.6, 1.5 s | Yawn detection |
| `perclos_window_s` | 60 s | PERCLOS window |
| `yaw_limit_deg`, `pitch_limit_deg` | 30°, 20° | Looking away |
| `microsleep_warning_s`, `microsleep_danger_s` | 1.5 s, 3 s | Eye closure levels |
| `perclos_warning`, `perclos_danger` | 0.15, 0.30 | Drowsiness levels |
| `hr_warning_low/high` | 50 / 120 bpm | Abnormal heart rate |
| `hr_emergency_low/high` | 40 / 150 bpm | Critical heart rate |
| `alcohol_threshold_mg_l` | 0.15 mg/L | Alcohol limit (set according to national law and sensor calibration) |
| `crash_threshold_g` | 4 g | Crash detection |
| `alert_cooldown_s` | 60 s | Minimum time between alerts of the same type |

---

## 10. REST API and WebSocket

Base URL: `http://localhost:8080`

| Method and path | Returns |
|---|---|
| `GET /api/health` | `{"ok": true, "mqtt": true, "clients": 1}` |
| `GET /api/config` | Thresholds and level names |
| `GET /api/vehicles` | List of vehicle ids |
| `GET /api/state/{vehicle}` | Latest sensors, vision, risk and status messages |
| `GET /api/history/{vehicle}?minutes=5` | Sensor, vision and risk history (max 60 min) and route |
| `GET /api/events/{vehicle}?limit=100` | Alerts, newest first |
| `GET /api/stats/{vehicle}?hours=24` | Alerts by level and type, notifications sent |
| `POST /api/simulator/{vehicle}` | Body `{"scenario": "crash"}` — switches the simulator |
| `WS /ws` | Live stream: `{"kind": "sensors" \| "vision" \| "risk" \| "alerts" \| "status", "vehicle_id": "...", "data": {...}}` |

Examples:

```bash
curl http://localhost:8080/api/events/car-01?limit=5
curl -X POST http://localhost:8080/api/simulator/car-01 -H 'Content-Type: application/json' -d '{"scenario":"alcohol"}'
```

Interactive API documentation is generated automatically by FastAPI at **http://localhost:8080/docs**.

Measured delay from the MQTT broker to the browser: mean 0.71 ms, 95th percentile 0.91 ms (local computer).

---

## 11. Sensor simulator

`sensor_simulator.py` replaces the MAX30102 (heart rate), MQ-3 (alcohol), MPU-6050 (accelerometer) and NEO-6M (GPS). The vehicle drives a loop through central Tashkent at 50–70 km/h with random noise and occasional hard braking (≈ −0.5 g, which must **not** be detected as a crash).

| Scenario | What happens | Expected reaction |
|---|---|---|
| `normal` | Heart rate ≈ 72 bpm, alcohol ≈ 0.02 mg/L, ≈ 1 g | No alerts |
| `fatigue` | Heart rate slowly falls to 56 bpm | Supports visual drowsiness detection |
| `alcohol` | Alcohol rises to 0.35 mg/L | Level 2 *Alcohol* after ≈ 6 s, level 3 *No reaction* 10 s later |
| `cardiac` | Heart rate rises to 170 bpm | Level 1, then level 3 *Critical heart rate* |
| `crash` | ≈ 6–7 g impact after 3 s, speed drops to 0 | Level 3 *Crash* |

Switch scenarios with the dashboard buttons, the REST API, or MQTT:

```bash
mosquitto_pub -t dms/car-01/sim/control -m '{"scenario": "crash"}'
```

---

## 12. Model training and experiments

### 12.1. Re-training the eye-state CNN

1. Download the MRL Eye Dataset (≈ 340 MB):

```bash
cd code && mkdir -p data/mrl_download && cd data/mrl_download
curl -L -o mrl.zip https://mrl.cs.vsb.cz/data/eyedataset/mrlEyes_2018_01.zip && unzip -q mrl.zip && rm mrl.zip && cd ../..
```

2. Train (≈ 6 minutes on an M1 Pro CPU):

```bash
.venv/bin/python train_eye_model.py --tag baseline
cp models/eye_cnn_baseline.keras models/eye_cnn.keras
```

Results are written to `results/<tag>/`: `training_history.png`, `confusion_matrix.png`, `mrl_samples.png`, `eye_model_metrics.json`, `dataset_split.json`.

### 12.2. Guided real-time experiment

```bash
.venv/bin/python experiment.py           # ≈ 5 minutes, voice instructions
.venv/bin/python analyze_experiment.py results/experiment_YYYYMMDD_HHMMSS
```

The experiment asks you to close your eyes (short and long), yawn and turn your head, while recording every frame. The analysis produces `summary.md` (detection rates, delays, false alarms, comparison of EAR / CNN / fusion rules), `metrics.json`, `trials.csv` and `timeline.png`.

### 12.3. Thesis figures and document

```bash
.venv/bin/python make_figures.py                       # diagrams into thesis/figures
cd ../thesis && ../code/.venv/bin/python build_docx.py   # thesis/Diploma_Thesis.docx (needs pandoc)
```

---

## 13. Testing

```bash
cd code && .venv/bin/python tests/test_logic.py
```

17 unit tests check the EAR and MAR formulas, calibration, closure timing and PERCLOS, the fusion rule, glitch tolerance, closure with a lowered head, loss of the face during a head turn, yawn counting, every risk level, braking vs. crash, level hold, alert cooldown, and both escalation rules. Expected output: 17 lines starting with `OK`.

---

## 14. Project structure

```
Diplom Work/
├── README.md                 Short guide (Uzbek)
├── docs/USER_MANUAL.md       This manual
├── code/
│   ├── vehicle_unit.py       In-vehicle unit (camera → AI → risk → alarm, MQTT)
│   ├── sensor_simulator.py   IoT sensor simulator
│   ├── server.py             Data logger (SQLite) + Telegram notifier
│   ├── web_server.py         Dashboard backend (FastAPI, WebSocket, REST)
│   ├── web/static/           Dashboard frontend (index.html, styles.css, app.js, vendor/)
│   ├── dms/                  Shared package
│   │   ├── config.py         Paths, MQTT settings, all thresholds
│   │   ├── mqtt.py           MQTT client wrapper (JSON, Last Will)
│   │   ├── storage.py        SQLite schema and access
│   │   ├── risk.py           Risk engine (levels, escalation, cooldown)
│   │   ├── local_alert.py    Sound alarm
│   │   └── vision/           landmarks.py, metrics.py, eye_classifier.py, pipeline.py, tracker.py
│   ├── train_eye_model.py    CNN training and evaluation
│   ├── experiment.py         Guided experiment
│   ├── analyze_experiment.py Experiment analysis
│   ├── make_figures.py       Thesis diagrams
│   ├── tests/test_logic.py   Unit tests
│   ├── models/               eye_cnn.keras, face_landmarker.task
│   ├── data/                 dms.sqlite3, mrl_download/ (not in Git)
│   ├── results/              Training and experiment results
│   ├── logs/                 Logs of the running components
│   ├── setup.sh, run_demo.sh, requirements.txt
└── thesis/                   Thesis text (*.md), figures/, Diploma_Thesis.docx, build_docx.py
```

---

## 15. Troubleshooting

| Problem | Cause | Solution |
|---|---|---|
| Camera window does not open, "No frames from the camera" | Camera permission | System Settings → Privacy & Security → Camera → enable Terminal, restart Terminal |
| Dashboard shows *Vehicle offline* | Camera unit not running or still loading | Wait ≈ 30 s after start; check `code/logs/` |
| Dashboard shows *Broker offline* | Mosquitto not running | `/opt/homebrew/opt/mosquitto/sbin/mosquitto -d` |
| Page does not open | Web server not running / port busy | `curl localhost:8080/api/health`; `lsof -i :8080` |
| Alerts never come although eyes are closed | Bad calibration | Press `c` in the camera window and look straight at the camera for 5 s |
| Many *Distraction* alerts | Camera is not in front of the driver | Place the camera so that you face it; recalibrate |
| PERCLOS shows "collecting" | Less than 30 s of data | Wait |
| No Telegram messages | Token/chat id not set or wrong | Check `code/logs/server.log` for "DRY RUN" or errors |
| Map is grey | No Internet for map tiles | Everything else works offline |
| `Unit tests` fail after changes | Logic changed | Run `tests/test_logic.py` and read the failing test name |

**Log files** (`code/logs/`): `server.log`, `simulator.log`, `web.log`.

---

## 16. Deployment on real hardware

The design target is a **Raspberry Pi 5** (≈ 184 USD for the full set):

| Prototype | Real vehicle |
|---|---|
| Laptop | Raspberry Pi 5 (4 GB) |
| Webcam | Camera Module 3 NoIR + IR LEDs (works at night) |
| `sensor_simulator.py` | MAX30102 (I²C 0x57), MPU-6050 (I²C 0x68), MQ-3 via ADS1115 (I²C 0x48), NEO-6M GPS (UART) |
| macOS sound | Active buzzer on GPIO 18 through an NPN transistor |
| Wi-Fi | 4G USB modem or phone hotspot |
| Server on the same laptop | Server / VPS with Mosquitto, `server.py`, `web_server.py` |

Steps: write a sensor module that reads the real sensors and publishes to `dms/{vehicle}/sensors` in the same JSON format; set `DMS_MQTT_HOST` on the vehicle to the server address; secure the broker with a username/password and TLS before using it over the Internet.

---

## 17. Glossary

| Term | Meaning |
|---|---|
| **EAR** | Eye Aspect Ratio — vertical eye opening divided by eye width |
| **MAR** | Mouth Aspect Ratio — mouth height divided by width |
| **PERCLOS** | PERcentage of eyelid CLOSure — share of time with closed eyes |
| **Microsleep** | Short sleep episode of 1–10 s, often with closed eyes |
| **CNN** | Convolutional Neural Network |
| **MobileNetV2** | Lightweight CNN architecture for mobile devices |
| **MediaPipe** | Google library for real-time face and body landmarks |
| **MQTT** | Lightweight publish/subscribe messaging protocol for IoT |
| **QoS** | MQTT delivery guarantee: 0 at most once, 1 at least once, 2 exactly once |
| **Last Will** | MQTT message published by the broker if a client disconnects unexpectedly |
| **Edge computing** | Processing data on the device instead of in the cloud |
| **WAL** | Write-Ahead Logging — SQLite mode allowing simultaneous reading and writing |
| **WebSocket** | Persistent browser connection for live data |
| **REST API** | HTTP interface for requesting data |
