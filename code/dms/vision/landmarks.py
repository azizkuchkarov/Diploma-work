"""MediaPipe Face Landmarker wrapper (Section 2.4, step 2)."""
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions, vision

from ..config import FACE_MODEL_PATH


class FaceLandmarkDetector:
    def __init__(self, model_path=FACE_MODEL_PATH):
        options = vision.FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(model_path)),
            running_mode=vision.RunningMode.VIDEO,
            num_faces=1,
        )
        self._landmarker = vision.FaceLandmarker.create_from_options(options)
        self._last_ts = -1

    def detect(self, rgb: np.ndarray, timestamp_ms: int) -> np.ndarray | None:
        """Return (478, 3) array of landmarks in pixel coordinates, or None if no face."""
        timestamp_ms = max(timestamp_ms, self._last_ts + 1)  # VIDEO mode needs increasing timestamps
        self._last_ts = timestamp_ms
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self._landmarker.detect_for_video(image, timestamp_ms)
        if not result.face_landmarks:
            return None
        h, w = rgb.shape[:2]
        return np.array([(p.x * w, p.y * h, p.z * w) for p in result.face_landmarks[0]], dtype=np.float64)

    def close(self):
        self._landmarker.close()
