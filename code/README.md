# Intelligent Safety Monitoring System for Drivers using IoT and AI

Prototype for the graduation thesis. Runs on a laptop (macOS); the IoT sensors are simulated.

## Components

| File | Layer | Role |
|---|---|---|
| `vehicle_unit.py` | Edge | Camera → MediaPipe landmarks → EAR / MAR / PERCLOS / head pose + CNN → risk engine → local alarm, MQTT |
| `sensor_simulator.py` | Perception | Simulates MAX30102, MQ-3, MPU-6050, NEO-6M; scenarios: normal, fatigue, alcohol, crash, cardiac |
| `server.py` | Application | MQTT → SQLite logger, Telegram notifier for level ≥ 2 |
| `web_server.py` | Application | Dashboard backend (FastAPI): REST API + live WebSocket stream |
| `web/static/` | Application | Dashboard frontend: HTML/CSS/JS, ECharts, Leaflet (vendored, works offline) |
| `train_eye_model.py` | AI | Trains the MobileNetV2 eye-state classifier on the MRL Eye Dataset |
| `dms/` | — | Shared modules: config, vision metrics, tracker, risk engine, MQTT, storage |
| `tests/test_logic.py` | — | Unit tests for metrics, tracker and risk rules |

## Setup (already done on this machine)

```bash
brew install python@3.11 mosquitto
python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

Data: MRL Eye Dataset in `data/mrl_download/mrlEyes_2018_01`, MediaPipe model in `models/face_landmarker.task`.

## Run

```bash
./run_demo.sh
```

This starts the broker, server, simulator and dashboard (http://localhost:8080) and opens the camera window.
Look at the camera with eyes open for the first 5 seconds (calibration). Keys: `q` quit, `c` recalibrate.

Telegram notifications (optional): create a bot with @BotFather, then

```bash
export TELEGRAM_BOT_TOKEN=...   TELEGRAM_CHAT_ID=...
./run_demo.sh
```

Without them, messages are printed to `logs/server.log` (dry run).

Other options: `--no-cnn` (EAR only), `--video file.mp4 [--realtime]`, `--log results/session.csv`.

## Tests and training

```bash
.venv/bin/python tests/test_logic.py
.venv/bin/python train_eye_model.py --tag baseline
```
