"""Guided experiment for evaluating the vision module (Section 3.4).

The script gives voice and on-screen instructions (close eyes, yawn, look away, ...),
records every frame with the protocol phase as ground truth, and saves:
    results/experiment_<time>/frames.csv     per-frame measurements and detected conditions
    results/experiment_<time>/protocol.json  start/end time of every instruction
Then run: python analyze_experiment.py results/experiment_<time>

Duration about 5 minutes. Sit in front of the camera as a driver would, at a normal distance.
Usage: python experiment.py [--short] [--video file.mp4]
"""
import argparse
import csv
import json
import platform
import subprocess
import time
from dataclasses import dataclass

import cv2

from dms.config import RESULTS_DIR, EYE_MODEL_PATH
from dms.risk import RiskEngine
from dms.vision.landmarks import FaceLandmarkDetector
from dms.vision.pipeline import extract_features
from dms.vision.tracker import DriverStateTracker


SETUP_YAW, SETUP_PITCH = 12.0, 20.0   # degrees: the face must be frontal before calibration starts


@dataclass
class Step:
    phase: str
    trial: int
    text: str
    speech: str
    duration: float
    expected: str | None = None  # condition type the system should detect


def build_protocol(short: bool) -> list[Step]:
    n_closure, n_yawn, n_away, normal_s = (2, 2, 2, 20) if short else (5, 3, 6, 60)
    rest = lambda: Step("rest", 0, "Open your eyes, look at the camera", "Open your eyes and look at the camera", 6)
    look = lambda: Step("rest", 0, "Look at the camera", "Look at the camera", 6)
    steps = [
        Step("setup", 0, "Face the camera directly", "Sit straight and face the camera directly.", float("inf")),
        Step("calibration", 0, "Look at the camera with eyes open", "Calibration. Keep looking at the camera. In the tests, keep your eyes closed until you hear the signal.", 8),
        Step("normal", 0, "Look at the camera, blink naturally", "Normal driving. Look at the camera and blink "
             "naturally for one minute." if not short else "Normal driving.", normal_s),
    ]
    for i in range(1, n_closure + 1):
        steps += [Step("closure_short", i, "CLOSE YOUR EYES until the signal",
                       "Close your eyes", 2.5, "EYES_CLOSED"), rest()]
    for i in range(1, n_closure + 1):
        steps += [Step("closure_long", i, "CLOSE YOUR EYES until the signal",
                       "Close your eyes", 4.5, "MICROSLEEP"), rest()]
    for i in range(1, n_yawn + 1):
        steps += [Step("yawn", i, "YAWN: open your mouth WIDE for 3 seconds",
                       "Yawn widely", 5, "YAWN"), look()]
    for i in range(1, n_away + 1):
        side = "left" if i % 2 else "right"
        steps += [Step("distraction", i, f"TURN YOUR HEAD {side.upper()}, look at the side wall",
                       f"Turn your head {side}", 5, "DISTRACTION"), look()]
    steps.append(Step("end", 0, "Finished. Thank you!", "Experiment finished. Thank you.", 2))
    return steps


def place_window(name: str, width: int = 640):
    """Put the video window at the top centre of the screen, right under a laptop camera."""
    screen_w = 1440
    try:
        out = subprocess.run(["osascript", "-e", 'tell application "Finder" to get bounds of window of desktop'],
                             capture_output=True, text=True, timeout=3).stdout
        screen_w = int(out.split(",")[2])
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        pass
    cv2.namedWindow(name)
    cv2.moveWindow(name, max(0, (screen_w - width) // 2), 0)


def speak(text: str, open_cue: bool = False):
    if platform.system() != "Darwin":
        return
    cmd = f"afplay /System/Library/Sounds/Glass.aiff; say {json.dumps(text)}" if open_cue else f"say {json.dumps(text)}"
    subprocess.Popen(["/bin/sh", "-c", cmd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def draw_setup(frame, f, good_s):
    h, w = frame.shape[:2]
    cv2.rectangle(frame, (0, 0), (w, 70), (40, 40, 40), -1)
    cv2.putText(frame, "Sit straight and face the camera directly", (12, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.75,
                (255, 255, 255), 2)
    if f is None:
        msg, color = "No face detected", (0, 0, 255)
    else:
        ok = abs(f.yaw) < SETUP_YAW and abs(f.pitch) < SETUP_PITCH
        msg = f"yaw {f.yaw:+.0f}  pitch {f.pitch:+.0f}  " + (f"OK, hold still {2 - good_s:.1f} s" if ok else
               ("turn " + ("right" if f.yaw < 0 else "left") if abs(f.yaw) >= SETUP_YAW else "level your head"))
        color = (0, 220, 0) if ok else (0, 140, 255)
    cv2.putText(frame, msg, (12, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2)


def draw(frame, step: Step, remaining: float, idx: int, total: int, st, reasons):
    h, w = frame.shape[:2]
    cv2.rectangle(frame, (0, 0), (w, 70), (40, 40, 40), -1)
    cv2.putText(frame, step.text, (12, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)
    cv2.putText(frame, f"{remaining:4.1f} s   step {idx + 1}/{total}", (12, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                (180, 220, 255), 1)
    info = f"state {st.state}  EAR {st.ear:.3f}  MAR {st.mar:.2f}  closed {st.closed_s:.1f}s  away {st.look_away_s:.1f}s"
    cv2.putText(frame, info, (12, h - 40), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
    cv2.putText(frame, " ".join(reasons), (12, h - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 140, 255), 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--short", action="store_true", help="shortened protocol for a quick check")
    ap.add_argument("--video", help="replay a video file instead of the camera (for testing)")
    ap.add_argument("--camera", type=int, default=0)
    ap.add_argument("--no-display", action="store_true")
    args = ap.parse_args()

    out = RESULTS_DIR / time.strftime("experiment_%Y%m%d_%H%M%S")
    out.mkdir(parents=True)
    detector = FaceLandmarkDetector()
    classifier = None
    if EYE_MODEL_PATH.exists():
        from dms.vision.eye_classifier import EyeStateClassifier
        classifier = EyeStateClassifier()
    tracker, engine = DriverStateTracker(), RiskEngine()
    protocol = build_protocol(args.short)

    cap = cv2.VideoCapture(args.video if args.video else args.camera)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    video_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0

    f_csv = open(out / "frames.csv", "w", newline="")
    writer = csv.writer(f_csv)
    writer.writerow(["t", "phase", "trial", "face", "ear", "mar", "yaw_raw", "pitch_raw", "p_closed", "eyes_closed",
                     "closed_s", "perclos", "yawning", "look_away_s", "state", "level", "reasons", "proc_ms"])
    log_steps, idx, step_start, frame_idx, failed_since, good_since = [], 0, None, 0, None, None
    if not args.no_display:
        place_window("DMS experiment")
    t0_clock = time.time()
    print(f"Saving to {out}")
    try:
        while idx < len(protocol):
            ok, frame = cap.read()
            if not ok:
                if args.video:
                    break
                failed_since = failed_since or time.time()
                if time.time() - failed_since > 10:
                    raise SystemExit("No frames from the camera. Check camera permission for the terminal app.")
                continue
            failed_since = None
            now = (t0_clock + frame_idx / video_fps if args.video else time.time()) - t0_clock
            frame_idx += 1
            if not args.video:
                frame = cv2.flip(frame, 1)

            step = protocol[idx]
            if step_start is None:
                step_start = now
                if not args.video:
                    speak(step.speech, open_cue=(step.phase == "rest" and protocol[idx - 1].phase.startswith("closure")))
                log_steps.append({**step.__dict__, "start": round(now, 3)})
            if now - step_start >= step.duration:
                log_steps[-1]["end"] = round(now, 3)
                idx, step_start = idx + 1, None
                continue

            tp = time.perf_counter()
            f = extract_features(detector, classifier, frame, int(now * 1000))
            if step.phase == "setup":
                frontal = f is not None and abs(f.yaw) < SETUP_YAW and abs(f.pitch) < SETUP_PITCH
                good_since = (good_since or now) if frontal else None
                if args.video or (good_since is not None and now - good_since >= 2.0):
                    log_steps[-1]["end"] = round(now, 3)
                    idx, step_start = idx + 1, None
                    tracker, engine = DriverStateTracker(), RiskEngine()   # calibration starts now
                if not args.no_display:
                    draw_setup(frame, f, 0 if good_since is None else now - good_since)
                    cv2.imshow("DMS experiment", frame)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        break
                continue
            st = (tracker.update(now, True, f.ear, f.mar, f.yaw, f.pitch, f.p_closed) if f
                  else tracker.update(now, False))
            risk = engine.update(now, st.to_message(), None)
            proc_ms = (time.perf_counter() - tp) * 1000
            reasons = [t for _, t, _ in risk.reasons]
            if st.yawning:
                reasons.append("YAWN")
            writer.writerow([round(now, 3), step.phase, step.trial, int(f is not None),
                             round(f.ear, 4) if f else "", round(f.mar, 4) if f else "",
                             round(f.yaw, 2) if f else "", round(f.pitch, 2) if f else "",
                             "" if not f or f.p_closed is None else round(f.p_closed, 4),
                             int(st.eyes_closed), round(st.closed_s, 3),
                             "" if st.perclos is None else round(st.perclos, 4), int(st.yawning),
                             round(st.look_away_s, 3), st.state, risk.level, ";".join(reasons), round(proc_ms, 2)])
            if not args.no_display:
                draw(frame, step, step.duration - (now - step_start), idx, len(protocol), st, reasons)
                cv2.imshow("DMS experiment", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
    finally:
        if log_steps and "end" not in log_steps[-1]:
            log_steps[-1]["end"] = round(now, 3)
        f_csv.close()
        (out / "protocol.json").write_text(json.dumps({
            "cnn": classifier is not None, "ear_threshold": tracker.ear_threshold,
            "yaw0": tracker.yaw0, "pitch0": tracker.pitch0, "steps": log_steps}, indent=1))
        cap.release()
        cv2.destroyAllWindows()
        detector.close()
    print(f"Done. Analyse with:\n  .venv/bin/python analyze_experiment.py {out.relative_to(RESULTS_DIR.parent)}")


if __name__ == "__main__":
    main()
