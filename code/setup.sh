#!/bin/bash
# One-time setup on macOS: Homebrew packages, Python virtual environment, models.
# Usage: ./setup.sh
set -e
cd "$(dirname "$0")"

if ! command -v brew > /dev/null; then
    echo "Homebrew is required: https://brew.sh"
    exit 1
fi

brew list python@3.11 > /dev/null 2>&1 || brew install python@3.11
brew list mosquitto > /dev/null 2>&1 || brew install mosquitto

PY=/opt/homebrew/bin/python3.11
[ -x "$PY" ] || PY=$(command -v python3.11)

if [ ! -x .venv/bin/python ]; then
    echo "Creating Python virtual environment..."
    "$PY" -m venv .venv
fi
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt

mkdir -p models data logs results
if [ ! -f models/face_landmarker.task ]; then
    echo "Downloading MediaPipe face model..."
    curl -sSL -o models/face_landmarker.task \
        https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task
fi
if [ ! -f models/eye_cnn.keras ]; then
    echo "The eye-state model is missing: run  .venv/bin/python train_eye_model.py --tag baseline"
    echo "and copy models/eye_cnn_baseline.keras to models/eye_cnn.keras (needs the MRL dataset in data/)."
fi

.venv/bin/python tests/test_logic.py > /dev/null && echo "Unit tests: OK"
echo "Setup finished. Start the system with: ./run_demo.sh"
