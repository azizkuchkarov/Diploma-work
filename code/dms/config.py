"""Central configuration of the Driver Monitoring System (DMS).

All thresholds correspond to Section 2.4 and Table 2.3 of the thesis.
"""
import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
DATA_DIR = ROOT / "data"
RESULTS_DIR = ROOT / "results"
DB_PATH = Path(os.getenv("DMS_DB", DATA_DIR / "dms.sqlite3"))

FACE_MODEL_PATH = MODELS_DIR / "face_landmarker.task"
EYE_MODEL_PATH = MODELS_DIR / "eye_cnn.keras"

VEHICLE_ID = os.getenv("DMS_VEHICLE_ID", "car-01")
MQTT_HOST = os.getenv("DMS_MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("DMS_MQTT_PORT", "1883"))

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")


def topic(kind: str, vehicle_id: str = VEHICLE_ID) -> str:
    """MQTT topic per Table 2.4, e.g. dms/car-01/sensors."""
    return f"dms/{vehicle_id}/{kind}"


@dataclass
class VisionConfig:
    eye_input_size: int = 96
    calibration_s: float = 5.0
    ear_threshold_default: float = 0.21
    ear_threshold_min: float = 0.15
    ear_threshold_ratio: float = 0.7      # formula (2.2)
    cnn_ear_margin: float = 1.2           # formula (2.1)
    mar_threshold: float = 0.6
    yawn_min_s: float = 1.5
    yawn_window_s: float = 300.0
    perclos_window_s: float = 60.0
    perclos_min_history_s: float = 30.0
    yaw_limit_deg: float = 30.0
    pitch_limit_deg: float = 20.0
    closed_gap_s: float = 0.2    # eye closure survives open-eye glitches up to this length
    away_gap_s: float = 0.3
    mouth_gap_s: float = 0.3


@dataclass
class RiskConfig:
    microsleep_warning_s: float = 1.5
    microsleep_danger_s: float = 3.0
    perclos_warning: float = 0.15
    perclos_danger: float = 0.30
    yawns_warning: int = 3
    look_away_warning_s: float = 3.0
    face_missing_danger_s: float = 5.0
    moving_speed_kmh: float = 5.0
    hr_warning_low: float = 50
    hr_warning_high: float = 120
    hr_emergency_low: float = 40
    hr_emergency_high: float = 150
    alcohol_threshold_mg_l: float = 0.15   # configurable per national law / sensor calibration
    crash_threshold_g: float = 4.0
    crash_latch_s: float = 30.0
    repeated_warnings: int = 3
    repeated_window_s: float = 600.0
    no_reaction_s: float = 10.0
    level_hold_s: float = 5.0
    alert_cooldown_s: float = 60.0
    sensor_stale_s: float = 5.0
