"""Geometric indicators from MediaPipe face landmarks (Section 1.4, 2.4)."""
import cv2
import numpy as np

# MediaPipe face mesh indices, order p1..p6 as in formula (1.1)
LEFT_EYE = [362, 385, 387, 263, 373, 380]
RIGHT_EYE = [33, 160, 158, 133, 153, 144]
# Full eye contours, used to crop eye images for the CNN
LEFT_EYE_CONTOUR = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398]
RIGHT_EYE_CONTOUR = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
MOUTH = [13, 14, 78, 308]  # top, bottom, left, right (inner lips)
POSE_POINTS = [1, 152, 33, 263, 61, 291]  # nose tip, chin, eye corners, mouth corners

# Generic 3D face model (mm) matching POSE_POINTS, used by solvePnP
FACE_MODEL_3D = np.array([
    (0.0, 0.0, 0.0),
    (0.0, -330.0, -65.0),
    (-225.0, 170.0, -135.0),
    (225.0, 170.0, -135.0),
    (-150.0, -150.0, -125.0),
    (150.0, -150.0, -125.0),
], dtype=np.float64)


def _dist(a, b) -> float:
    return float(np.linalg.norm(a - b))


def eye_aspect_ratio(pts: np.ndarray, idx: list[int]) -> float:
    """Formula (1.1): EAR = (|p2-p6| + |p3-p5|) / (2|p1-p4|)."""
    p1, p2, p3, p4, p5, p6 = (pts[i] for i in idx)
    width = _dist(p1, p4)
    if width < 1e-6:
        return 0.0
    return (_dist(p2, p6) + _dist(p3, p5)) / (2.0 * width)


def mouth_aspect_ratio(pts: np.ndarray) -> float:
    """Formula (1.2): MAR = |top-bottom| / |left-right|."""
    top, bottom, left, right = (pts[i] for i in MOUTH)
    width = _dist(left, right)
    if width < 1e-6:
        return 0.0
    return _dist(top, bottom) / width


def head_pose(pts: np.ndarray, frame_w: int, frame_h: int) -> tuple[float, float, float]:
    """Return (yaw, pitch, roll) in degrees using solvePnP with an approximate camera matrix."""
    image_points = np.array([pts[i, :2] for i in POSE_POINTS], dtype=np.float64)
    focal = float(frame_w)
    camera = np.array([[focal, 0, frame_w / 2], [0, focal, frame_h / 2], [0, 0, 1]], dtype=np.float64)
    ok, rvec, _ = cv2.solvePnP(FACE_MODEL_3D, image_points, camera, np.zeros((4, 1)),
                               flags=cv2.SOLVEPNP_ITERATIVE)
    if not ok:
        return 0.0, 0.0, 0.0
    rot, _ = cv2.Rodrigues(rvec)
    angles = cv2.RQDecomp3x3(rot)[0]
    pitch, yaw, roll = (float(a) for a in angles)
    # RQ decomposition may return pitch near +-180 for this model orientation
    if pitch > 90:
        pitch -= 180
    elif pitch < -90:
        pitch += 180
    return yaw, pitch, roll


def eye_crop(gray: np.ndarray, pts: np.ndarray, contour: list[int], margin: float = 0.35) -> np.ndarray | None:
    """Square grayscale crop around an eye contour, or None if outside the frame."""
    xy = pts[contour, :2]
    x0, y0 = xy.min(axis=0)
    x1, y1 = xy.max(axis=0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    side = max(x1 - x0, y1 - y0) * (1 + 2 * margin)
    h, w = gray.shape[:2]
    xa, ya = int(max(cx - side / 2, 0)), int(max(cy - side / 2, 0))
    xb, yb = int(min(cx + side / 2, w)), int(min(cy + side / 2, h))
    if xb - xa < 8 or yb - ya < 8:
        return None
    return gray[ya:yb, xa:xb]
