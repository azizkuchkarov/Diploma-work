"""Analysis of a guided experiment recorded by experiment.py (Section 3.4).

Outputs in the experiment folder:
    summary.md     tables for the thesis
    metrics.json   all numbers
    timeline.png   EAR / CNN / MAR / head yaw with the protocol phases
Usage: python analyze_experiment.py results/experiment_YYYYMMDD_HHMMSS
"""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from dms.config import RiskConfig, VisionConfig
from dms.risk import RiskEngine
from dms.vision.tracker import DriverStateTracker

RC, VC = RiskConfig(), VisionConfig()
TAIL_S = 1.5  # reaction time allowed after the "open your eyes" / "look at the camera" cue
EXPECTED = {  # phase -> (condition, onset column/rule, detection threshold in s)
    "closure_short": ("EYES_CLOSED", "eyes_closed", RC.microsleep_warning_s),
    "closure_long": ("MICROSLEEP", "eyes_closed", RC.microsleep_danger_s),
    "yawn": ("YAWN", "mouth_open", VC.yawn_min_s),
    "distraction": ("DISTRACTION", "away", RC.look_away_warning_s),
}
PHASE_NAMES = {"closure_short": "Eye closure 2.5 s (warning)", "closure_long": "Eye closure 4.5 s (microsleep)",
               "yawn": "Yawning", "distraction": "Looking away 5 s (distraction)"}


def has(reasons, cond):
    return reasons.fillna("").str.split(";").apply(lambda r: cond in r)


def onset_series(w: pd.DataFrame, kind: str) -> pd.Series:
    if kind == "eyes_closed":
        return w["eyes_closed"] == 1
    if kind == "mouth_open":
        return w["mar"].fillna(0) > VC.mar_threshold
    return w["look_away_s"] > 0


def evaluate_trials(df, steps, reason_col="reasons", closed_col="eyes_closed"):
    rows = []
    for s in steps:
        if s["phase"] not in EXPECTED:
            continue
        cond, kind, thr = EXPECTED[s["phase"]]
        w = df[(df.t >= s["start"]) & (df.t <= s["end"] + TAIL_S)]
        w = w.assign(eyes_closed=w[closed_col])
        det = w[has(w[reason_col], cond)]
        active = onset_series(w, kind).astype(int)
        rises = w.t[(active.diff() == 1) | ((active == 1) & (np.arange(len(active)) == 0))]
        det_t = det.t.iloc[0] if len(det) else np.nan
        # Latency is measured from the start of the episode that caused the alert
        # (a short closure followed by re-opening is a separate, earlier episode).
        before = rises[rises <= det_t] if len(det) else rises
        on_t = (before.iloc[-1] if len(det) else before.iloc[0]) if len(before) else np.nan
        behaviour = {"eyes_closed": w.closed_s.max() if "closed_s" in w else np.nan,
                     "mouth_open": onset_series(w, kind).sum() / max(len(w), 1) * (w.t.max() - w.t.min()),
                     "away": w.look_away_s.max()}[kind]
        rows.append({"phase": s["phase"], "trial": s["trial"], "detected": bool(len(det)),
                     "onset_after_cue_s": on_t - s["start"], "latency_from_onset_s": det_t - on_t,
                     "processing_delay_s": det_t - on_t - thr, "behaviour_s": behaviour})
    return pd.DataFrame(rows)


def false_alarms(df, steps, reason_col="reasons", conds=("EYES_CLOSED", "MICROSLEEP", "DISTRACTION",
                                                           "FACE_NOT_VISIBLE")):
    """Alerts raised while the participant was instructed to drive normally."""
    total, minutes, events = 0, 0.0, []
    for s in steps:
        if s["phase"] != "normal" and s["phase"] != "rest":
            continue
        start = s["start"] + (0 if s["phase"] == "normal" else 2.0)   # skip carry-over after a trial
        w = df[(df.t >= start) & (df.t <= s["end"])]
        minutes += (s["end"] - start) / 60
        # During normal driving any alert is false; during rest only instantaneous conditions are counted,
        # because PERCLOS legitimately stays high after the eye-closure trials.
        phase_conds = set(conds) | ({"DROWSINESS", "SEVERE_DROWSINESS", "FREQUENT_YAWNING", "REPEATED_WARNINGS"}
                                    if s["phase"] == "normal" else set())
        for c in sorted(phase_conds):
            active = has(w[reason_col], c).astype(int)
            n = int(((active.diff() == 1) | ((active == 1) & (np.arange(len(active)) == 0))).sum())
            if n:
                events.append({"phase": s["phase"], "start": s["start"], "condition": c, "count": n})
            total += n
    return total, minutes, events


class CnnOnlyTracker(DriverStateTracker):
    def is_eye_closed(self, ear, p_closed):
        return p_closed is not None and p_closed > 0.5


class EarOnlyTracker(DriverStateTracker):
    def is_eye_closed(self, ear, p_closed):
        return ear < self.ear_threshold


def replay(df, tracker_cls):
    """Re-run tracker + risk engine offline on the recorded features with another eye-closure rule."""
    tr, eng = tracker_cls(), RiskEngine()
    reasons, closed, closed_s = [], [], []
    for r in df.itertuples():
        if r.face:
            st = tr.update(r.t, True, r.ear, r.mar, r.yaw_raw, r.pitch_raw,
                           None if pd.isna(r.p_closed) else r.p_closed)
        else:
            st = tr.update(r.t, False)
        res = eng.update(r.t, st.to_message(), None)
        reasons.append(";".join([t for _, t, _ in res.reasons] + (["YAWN"] if st.yawning else [])))
        closed.append(int(st.eyes_closed))
        closed_s.append(st.closed_s)
    return df.assign(r_reasons=reasons, r_closed=closed, closed_s=closed_s)


def blink_stats(df, steps):
    s = next(x for x in steps if x["phase"] == "normal")
    w = df[(df.t >= s["start"]) & (df.t <= s["end"])]
    c = w.eyes_closed.to_numpy()
    starts = np.flatnonzero(np.diff(np.r_[0, c]) == 1)
    ends = np.flatnonzero(np.diff(np.r_[c, 0]) == -1)
    dur = w.t.to_numpy()[ends] - w.t.to_numpy()[starts] + 1 / 30 if len(starts) else np.array([])
    mins = (s["end"] - s["start"]) / 60
    return {"blinks": int(len(starts)), "blinks_per_min": len(starts) / mins if mins else 0,
            "mean_blink_ms": float(dur.mean() * 1000) if len(dur) else None}


def plot_timeline(df, steps, proto, out: Path):
    fig, axes = plt.subplots(4, 1, figsize=(14, 9), sharex=True)
    colors = {"normal": "#d9f2d9", "closure_short": "#ffe0b3", "closure_long": "#ffc2b3", "yawn": "#d6e4ff",
              "distraction": "#ead6ff", "calibration": "#eeeeee"}
    for ax in axes:
        for s in steps:
            if s["phase"] in colors:
                ax.axvspan(s["start"], s["end"], color=colors[s["phase"]], lw=0)
        ax.grid(alpha=0.3)
    f = df[df.face == 1]
    axes[0].plot(f.t, f.ear, lw=0.8, label="EAR")
    axes[0].axhline(proto["ear_threshold"], color="r", ls="--", lw=1, label="Individual threshold")
    axes[0].set_ylabel("EAR"); axes[0].legend(loc="upper right")
    axes[1].plot(f.t, f.p_closed, lw=0.8, color="#9467bd")
    axes[1].axhline(0.5, color="r", ls="--", lw=1)
    axes[1].set_ylabel("CNN P(closed)")
    axes[2].plot(f.t, f.mar, lw=0.8, color="#8c564b")
    axes[2].axhline(VC.mar_threshold, color="r", ls="--", lw=1)
    axes[2].set_ylabel("MAR")
    axes[3].plot(f.t, f.yaw_raw - proto["yaw0"], lw=0.8, color="#2ca02c")
    axes[3].axhline(VC.yaw_limit_deg, color="r", ls="--", lw=1)
    axes[3].axhline(-VC.yaw_limit_deg, color="r", ls="--", lw=1)
    axes[3].set_ylabel("Yaw, deg"); axes[3].set_xlabel("Time, s")
    lvl_t = df.t[df.level >= 1]
    axes[0].scatter(lvl_t, np.full(len(lvl_t), 0.02), s=2, color="r", label="Alert active")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in colors.values()]
    fig.legend(handles, ["Normal", "Closure 2.5 s", "Closure 4.5 s", "Yawn", "Look away", "Calibration"],
               loc="upper center", ncol=6, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(out, dpi=200)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    folder = Path(ap.parse_args().folder)
    df = pd.read_csv(folder / "frames.csv")
    proto = json.loads((folder / "protocol.json").read_text())
    steps = [s for s in proto["steps"] if "end" in s]

    trials = evaluate_trials(df, steps)
    trials.to_csv(folder / "trials.csv", index=False)
    per_phase = trials.groupby("phase").agg(
        trials=("detected", "size"), detected=("detected", "sum"),
        latency_mean=("latency_from_onset_s", "mean"), latency_std=("latency_from_onset_s", "std"),
        delay_mean=("processing_delay_s", "mean"), behaviour_mean=("behaviour_s", "mean")).reindex(
        [p for p in EXPECTED if p in set(trials.phase)])
    fa, fa_min, fa_events = false_alarms(df, steps)

    # Ablation: eye-closure rule
    ablation = {}
    for name, cls in [("EAR only", EarOnlyTracker), ("CNN only", CnnOnlyTracker), ("EAR + CNN (2.1)", DriverStateTracker)]:
        if name != "EAR only" and not proto["cnn"]:
            continue
        r = replay(df, cls)
        t = evaluate_trials(r, steps, "r_reasons", "r_closed")
        t = t[t.phase.str.startswith("closure")]
        n_fa, mins, _ = false_alarms(r, steps, "r_reasons", ("EYES_CLOSED", "MICROSLEEP"))
        ablation[name] = {"closure_trials": len(t), "detected": int(t.detected.sum()),
                          "detection_rate": float(t.detected.mean()) if len(t) else None,
                          "false_alarms": n_fa, "false_alarms_per_min": n_fa / mins if mins else None}

    f = df[df.face == 1]
    duration = df.t.max() - df.t.min()
    perf = {"frames": len(df), "duration_s": round(duration, 1), "fps": round(len(df) / duration, 1),
            "proc_ms_mean": round(df.proc_ms.mean(), 2), "proc_ms_median": round(df.proc_ms.median(), 2),
            "proc_ms_p95": round(df.proc_ms.quantile(0.95), 2), "face_detected_ratio": round(len(f) / len(df), 4)}
    blinks = blink_stats(df, steps)
    metrics = {"performance": perf, "per_phase": json.loads(per_phase.reset_index().to_json(orient="records")),
               "false_alarms": {"count": fa, "minutes": round(fa_min, 2),
                                "per_min": round(fa / fa_min, 3) if fa_min else None, "events": fa_events},
               "ablation": ablation, "blinks": blinks, "ear_threshold": proto["ear_threshold"]}
    (folder / "metrics.json").write_text(json.dumps(metrics, indent=1, default=float))
    plot_timeline(df, steps, proto, folder / "timeline.png")

    lines = ["## Detection results", "",
             "| Test | Trials | Detected | Detection rate | Time from onset to alert, s | Processing delay, s |",
             "|---|---|---|---|---|---|"]
    for ph, r in per_phase.iterrows():
        lines.append(f"| {PHASE_NAMES[ph]} | {int(r.trials)} | {int(r.detected)} | {r.detected / r.trials:.0%} | "
                     f"{r.latency_mean:.2f} ± {0 if pd.isna(r.latency_std) else r.latency_std:.2f} | "
                     f"{r.delay_mean:.2f} |")
    lines += ["", f"False alarms during normal driving and rest: {fa} in {fa_min:.1f} min "
              f"({fa / fa_min if fa_min else 0:.2f} per min)", "",
              "## Eye-closure rule comparison", "", "| Rule | Closure trials detected | False alarms |", "|---|---|---|"]
    for name, a in ablation.items():
        lines.append(f"| {name} | {a['detected']}/{a['closure_trials']} ({a['detection_rate']:.0%}) | {a['false_alarms']} |")
    lines += ["", "## Performance", "", "| Metric | Value |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in perf.items()]
    lines += ["", f"Blinks during normal driving: {blinks['blinks']} ({blinks['blinks_per_min']:.1f}/min), "
              f"mean duration {blinks['mean_blink_ms'] or 0:.0f} ms. Individual EAR threshold: "
              f"{proto['ear_threshold']:.3f}"]
    (folder / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
