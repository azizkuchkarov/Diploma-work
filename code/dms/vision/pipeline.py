"""Per-frame feature extraction shared by the vehicle unit and the experiment (Section 2.4, steps 1-4)."""
from dataclasses import dataclass

import cv2
import numpy as np

from . import metrics as M


@dataclass
class FrameFeatures:
    pts: np.ndarray
    ear: float
    mar: float
    yaw: float      # raw head angles, before calibration offsets
    pitch: float
    p_closed: float | None


def extract_features(detector, classifier, frame_bgr: np.ndarray, timestamp_ms: int) -> FrameFeatures | None:
    """Landmarks -> EAR, MAR, head pose and CNN eye-closure probability; None if no face."""
    h, w = frame_bgr.shape[:2]
    pts = detector.detect(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB), timestamp_ms)
    if pts is None:
        return None
    ear = (M.eye_aspect_ratio(pts, M.LEFT_EYE) + M.eye_aspect_ratio(pts, M.RIGHT_EYE)) / 2
    mar = M.mouth_aspect_ratio(pts)
    yaw, pitch, _ = M.head_pose(pts, w, h)
    p_closed = None
    if classifier is not None:
        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
        p_closed = classifier.predict_closed([M.eye_crop(gray, pts, M.LEFT_EYE_CONTOUR),
                                              M.eye_crop(gray, pts, M.RIGHT_EYE_CONTOUR)])
    return FrameFeatures(pts, ear, mar, yaw, pitch, p_closed)
