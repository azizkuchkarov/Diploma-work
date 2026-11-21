"""Renders the code listings used in the thesis text as screenshot-like images (regulation 4.5.1:
program code in the text is given as a screenshot and formatted as a figure).

    ../code/.venv/bin/python make_code_figures.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "figures"
FONT = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 30)
PAD, LINE = 36, 42
BG, FG, BORDER, TITLE_BG = (247, 247, 247), (30, 30, 30), (200, 200, 200), (230, 230, 230)

LISTINGS = {
    "code_sensor_message.png": ("sensor message (JSON)", '''{
  "ts": 1760515200.25,
  "vehicle_id": "car-01",
  "heart_rate": 74,
  "alcohol_mg_l": 0.02,
  "accel_g": {"x": 0.03, "y": -0.01, "z": 1.00},
  "gps": {"lat": 41.3111, "lon": 69.2797, "speed_kmh": 62.4}
}'''),
    "code_alert_message.png": ("alert message (JSON)", '''{
  "ts": 1760515230.80,
  "vehicle_id": "car-01",
  "level": 2,
  "type": "MICROSLEEP",
  "message": "Eyes closed for 3.4 s",
  "gps": {"lat": 41.3125, "lon": 69.2814}
}'''),
    "code_ear.png": ("dms/vision/metrics.py", '''def eye_aspect_ratio(pts, idx):
    p1, p2, p3, p4, p5, p6 = (pts[i] for i in idx)
    width = np.linalg.norm(p1 - p4)
    return (np.linalg.norm(p2 - p6) + np.linalg.norm(p3 - p5)) / (2.0 * width)'''),
    "code_fusion.png": ("dms/vision/tracker.py", '''def is_eye_closed(self, ear, p_closed):
    if ear < self.ear_threshold:
        return True
    return p_closed is not None and p_closed > 0.5 \\
        and ear < self.cfg.cnn_ear_margin * self.ear_threshold'''),
    "code_telegram.png": ("Telegram message", '''EMERGENCY - vehicle car-01
Crash: Crash detected: 6.9 g impact
Time: 12:08:04
Location: https://maps.google.com/?q=41.313252,69.267467'''),
}


def render(name, title, code):
    lines = code.split("\n")
    width = max(FONT.getlength(l) for l in lines + [title]) + 2 * PAD
    height = len(lines) * LINE + 2 * PAD + LINE + 10
    img = Image.new("RGB", (int(width), int(height)), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width - 1, LINE + 10], fill=TITLE_BG)
    d.text((PAD, 8), title, font=FONT, fill=(90, 90, 90))
    for i, line in enumerate(lines):
        d.text((PAD, LINE + 10 + PAD + i * LINE), line, font=FONT, fill=FG)
    d.rectangle([0, 0, width - 1, height - 1], outline=BORDER, width=2)
    img.save(OUT / name, dpi=(300, 300))
    print("saved", OUT / name)


if __name__ == "__main__":
    for name, (title, code) in LISTINGS.items():
        render(name, title, code)
