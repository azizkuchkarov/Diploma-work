"""Builds the defence presentation on the ITPU template:
presentation/DriverGuard_Defense_ITPU.pptx

Input: base.pptx = the ITPU template with the selected slides in the final order (see ORDER in the
README of this folder). The script only fills text, tables, pictures and the chart, and adds speaker
notes, keeping the template's design.

    ../code/.venv/bin/python build_itpu_deck.py base.pptx
"""
import copy
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).resolve().parent
FIG = HERE.parent / "thesis" / "figures"
OUT = HERE / "DriverGuard_Defense_ITPU.pptx"
ACCENT = RGBColor(0x39, 0xC2, 0xD7)
DARK = RGBColor(0x22, 0x22, 0x22)
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


# ------------------------------------------------------------------ helpers
def shape(slide, name):
    for sh in slide.shapes:
        if sh.name == name:
            return sh
    raise KeyError(name)


def set_runs(paragraph, texts):
    """Keeps the formatting of the paragraph's runs, replaces their text (extra runs are removed)."""
    runs = paragraph.runs
    for r, t in zip(runs, texts):
        r.text = t
    for r in runs[len(texts):]:
        r._r.getparent().remove(r._r)


def set_text(sh, text):
    tf = sh.text_frame
    p0 = tf.paragraphs[0]
    for p in tf.paragraphs[1:]:
        p._p.getparent().remove(p._p)
    if not p0.runs:
        p0.add_run()
    set_runs(p0, [text])


def set_lines(sh, lines):
    """One paragraph per line, formatted like the first template paragraph."""
    tf = sh.text_frame
    proto = copy.deepcopy(tf.paragraphs[0]._p)
    for p in list(tf.paragraphs):
        p._p.getparent().remove(p._p)
    body = tf._txBody
    for line in lines:
        el = copy.deepcopy(proto)
        body.append(el)
    for p, line in zip(tf.paragraphs, lines):
        if isinstance(line, tuple):
            set_runs(p, list(line))
        else:
            set_runs(p, [line])


def bullets(sh, items, size=None, height=None):
    """Template 'Label: description' bullet list."""
    set_lines(sh, [(f"{label}:", f" {text}") for label, text in items])
    if size:
        for p in sh.text_frame.paragraphs:
            for r in p.runs:
                r.font.size = Pt(size)
    if height:
        sh.height = Inches(height)


def fill_table(sh, rows, widths=None, size=None):
    """rows[0] = header. Adds or removes body rows by copying the last template row."""
    tbl = sh.table
    trs = tbl._tbl.tr_lst
    proto = copy.deepcopy(trs[-1])
    while len(tbl._tbl.tr_lst) > len(rows):
        tbl._tbl.remove(tbl._tbl.tr_lst[-1])
    while len(tbl._tbl.tr_lst) < len(rows):
        tbl._tbl.append(copy.deepcopy(proto))
    for i, row in enumerate(rows):
        for j, text in enumerate(row):
            cell = tbl.cell(i, j)
            p = cell.text_frame.paragraphs[0]
            for extra in cell.text_frame.paragraphs[1:]:
                extra._p.getparent().remove(extra._p)
            if not p.runs:
                p.add_run()
            set_runs(p, [text])
            if size:
                p.runs[0].font.size = Pt(size)
    if widths:
        for col, w in zip(tbl.columns, widths):
            col.width = Inches(w)
        sh.width = Inches(sum(widths))


def replace_picture_half(slide, image, title, text_lines):
    """'Case Study-1/2 Picture' slide: our figure on the white right half (fitted, not cropped)."""
    ph = shape(slide, "Picture Placeholder 6")
    ph._element.getparent().remove(ph._element)
    from PIL import Image
    w_px, h_px = Image.open(image).size
    box_x, box_y, box_w, box_h = Inches(6.9), Inches(0.9), Inches(6.0), Inches(5.9)
    scale = min(box_w / w_px, box_h / h_px)
    w, h = int(w_px * scale), int(h_px * scale)
    slide.shapes.add_picture(str(image), box_x + (box_w - w) // 2, box_y + (box_h - h) // 2, w, h)
    set_text(shape(slide, "Title 1"), title)
    tb = shape(slide, "TextBox 7")
    set_lines(tb, text_lines)
    tb.top = Inches(1.3); tb.height = Inches(5.0); tb.width = Inches(5.9)
    for p in tb.text_frame.paragraphs:
        p.space_after = Pt(10)
        for r in p.runs:
            r.font.size = Pt(16)


def wide_picture(slide, title_layout, image, title, text_lines):
    """Large figure on a white 'Title' slide: picture left (8.4 in), short explanation right."""
    rel = next(r for r in slide.part.rels.values() if r.reltype.endswith("/slideLayout"))
    rel._target = title_layout.part
    ph = shape(slide, "Picture Placeholder 6")
    ph._element.getparent().remove(ph._element)
    t = shape(slide, "Title 1")
    set_text(t, title)
    t.left, t.top, t.width, t.height = Inches(0.5), Inches(0.36), Inches(12.33), Inches(0.5)
    from PIL import Image
    w_px, h_px = Image.open(image).size
    box_x, box_y, box_w, box_h = Inches(0.5), Inches(1.1), Inches(8.4), Inches(5.6)
    scale = min(box_w / w_px, box_h / h_px)
    w, h = int(w_px * scale), int(h_px * scale)
    slide.shapes.add_picture(str(image), box_x, box_y + (box_h - h) // 2, w, h)
    tb = shape(slide, "TextBox 7")
    set_lines(tb, text_lines)
    tb.left, tb.top, tb.width, tb.height = Inches(9.2), Inches(1.4), Inches(3.7), Inches(5.0)
    for p in tb.text_frame.paragraphs:
        p.space_after = Pt(12)
        for r in p.runs:
            r.font.size = Pt(15)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


# ------------------------------------------------------------------ content
def build(base):
    prs = Presentation(base)
    S = list(prs.slides)
    assert len(S) == 23, len(S)

    # 1 Title
    t = shape(S[0], "Заголовок 7")
    set_text(t, "Intelligent Safety Monitoring System for Drivers Using IoT and AI")
    t.top = Inches(1.7); t.height = Inches(3.2)
    for r in t.text_frame.paragraphs[0].runs:
        r.font.size = Pt(48)
    set_text(shape(S[0], "Text Placeholder 2"),
             "Aziz Kuchkarov  ·  Supervisor: Yevheniia Yakovenko, PhD  ·  December 2026")
    notes(S[0], "Good afternoon. My name is Aziz Kuchkarov. The topic of my master's thesis is an intelligent "
                "safety monitoring system for drivers that uses IoT and AI.")

    # 2 Contents
    sections = ["Methodological apparatus", "Field analysis and literature review", "Project realization",
                "Results and conclusions", "Demonstration of the prototype"]
    for name, text in zip(["Text Placeholder 31", "Text Placeholder 29", "Text Placeholder 27",
                           "Text Placeholder 17", "Text Placeholder 10"], sections):
        for sh in S[1].shapes:
            if sh.name == name and sh.is_placeholder:
                set_text(sh, text)
    notes(S[1], "The talk has five parts: the methodological apparatus, the analysis of the field, the "
                "realization of the system, the results, and a short live demonstration.")

    # 3 Divider
    notes(S[2], "First, the problem, the hypothesis and the research questions.")

    # 4 Problem statement
    set_text(shape(S[3], "Title 1"), "Problem statement")
    bullets(shape(S[3], "TextBox 3"), [
        ("Human factor", "1.19 million road deaths per year; drowsiness contributes to about 9.5% of all crashes "
                         "(WHO, 2023; Owens et al., 2018)."),
        ("Expensive and closed", "driver monitoring is built only into new premium vehicles; fleet systems "
                                 "require a subscription."),
        ("Single-purpose", "most systems detect one state and only warn the driver; relatives and "
                           "dispatchers are not notified."),
        ("Research gap", "recent works improve one classifier on image datasets; integrating camera AI, IoT "
                         "sensors and a graded reaction on low-cost edge hardware is rarely studied."),
    ], size=18, height=5.2)
    notes(S[3], "A driver who falls asleep for two seconds at 90 km/h travels 50 metres without control. "
                "Existing systems are expensive, detect one state and do not notify anyone. Research focuses on "
                "accuracy of single components, not on an integrated low-cost system.")

    # 5 Hypothesis
    set_text(shape(S[4], "Title 1"), "Project hypothesis")
    hyp = shape(S[4], "Title 1", ) if False else [sh for sh in S[4].shapes if sh.name == "Title 1"][1]
    set_lines(hyp, ["Fusing individually calibrated facial indicators (EAR) with a lightweight CNN, and "
                    "combining them with inexpensive IoT sensor data in a multi-level risk model processed at "
                    "the edge, makes it possible to detect dangerous driver states in real time on commodity "
                    "hardware, without false alarms during normal driving, while transmitting only a small "
                    "volume of event data instead of video."])
    hyp.top = Inches(2.2); hyp.width = Inches(11.8); hyp.height = Inches(3.2)
    for r in hyp.text_frame.paragraphs[0].runs:
        r.font.size = Pt(24)
    notes(S[4], "The hypothesis has three measurable parts: real time, no false alarms, and a small volume of "
                "transmitted data.")

    # 6 Research objectives
    set_text(shape(S[5], "Title 1"), "Research objectives and questions")
    bullets(shape(S[5], "TextBox 3"), [
        ("Aim", "an affordable system that detects drowsiness and distraction with AI and delivers alerts "
                "through IoT."),
        ("RQ1 – Classifier", "does a light CNN trained on other people recognise the eye state of a new "
                             "person reliably enough?"),
        ("RQ2 – Real time", "are eye closure, yawning and looking away detected within the required time and "
                            "without false alarms?"),
        ("RQ3 – IoT", "does the edge architecture with MQTT give the correct graded reaction with low delay "
                      "and traffic?"),
    ], size=18, height=5.2)
    notes(S[5], "Each research question tests one part of the hypothesis and has its own acceptance "
                "criterion.")

    # 7 Research approach (table)
    set_text(shape(S[6], "Title 1"), "Research approach")
    fill_table(shape(S[6], "Table 5"), [
        ("Method", "How it is used"),
        ("Design science (Wieringa, 2014)", "Problem investigation → artefact design → empirical validation"),
        ("Offline experiment (RQ1)", "MobileNetV2 CNN on the MRL Eye Dataset, split by subject (unseen people)"),
        ("Guided real-time experiment (RQ2)", "Fixed 41-step protocol with known ground truth; replay of rules"),
        ("Scenario testing (RQ3)", "Sensor simulator: alcohol, crash, heart problem, hard braking"),
        ("Metrics", "Accuracy, F1, ROC AUC, detection rate, reaction time, FPS, traffic"),
    ], widths=[4.2, 7.0], size=15)
    shape(S[6], "Table 5").left = Inches(1.06)
    notes(S[6], "The work follows the design science methodology. Each research question is answered with a "
                "separate empirical method.")

    # 8 Academic novelty
    set_text(shape(S[7], "Title 1"), "Academic novelty")
    bullets(shape(S[7], "TextBox 3"), [
        ("Proposed", "an edge-based architecture that combines camera AI with heart rate, alcohol, "
                     "acceleration and GPS sensors in one decision module."),
        ("Improved", "eye-closure detection: calibrated EAR threshold + light CNN fusion, robust to noisy "
                     "frames and face loss."),
        ("Further developed", "a four-level alert scheme, from a local warning to a Telegram message with GPS "
                              "coordinates."),
        ("Developed", "a repeatable evaluation method: guided protocol with ground truth and offline replay."),
    ], size=18, height=5.2)
    notes(S[7], "The novelty is the integration and the graded reaction, not a single higher accuracy number.")

    # 9 Practical impact (three pictures)
    s = S[8]
    set_text(shape(s, "Title 1"), "Practical and production impact")
    cols = [("Private drivers", "Any vehicle, ≈ 184 USD",
             "Local warning without network; relatives get a message with location."),
            ("Taxi and logistics fleets", "Fleet dashboard",
             "Live risk level, event history and fatigue statistics for dispatchers."),
            ("Public transport", "Passenger safety",
             "Long shifts monitored; emergency message with GPS after a crash.")]
    names = [("Text Placeholder 3", "Text Placeholder 19", "Text Placeholder 18"),
             ("Text Placeholder 21", None, "Text Placeholder 24"),
             ("Text Placeholder 25", None, "Text Placeholder 28")]
    info = [sh for sh in s.shapes if sh.name == "Text Placeholder 19"]
    info.sort(key=lambda x: x.left)
    for (n, inf, det), (a, b, c), ish in zip(names, cols, info):
        set_text(shape(s, n), a)
        set_text(ish, b)
        set_text(shape(s, det), c)
    notes(s, "The system can be installed in any vehicle. Users are private drivers, fleets and public "
             "transport operators. For a fleet of 20 vehicles it pays for itself if it prevents one accident in "
             "two years.")

    # 10 Divider
    set_text(shape(S[9], "Title 3"), "Field analysis and literature review")
    notes(S[9], "Next, existing solutions and recent research.")

    # 11 Competitors
    set_text(shape(S[10], "Title 1"), "Competitor solutions")
    fill_table(shape(S[10], "Table 5"), [
        ("Solution", "Approach and limitation"),
        ("Volvo Driver Alert Control", "Lane position from a forward camera; built-in, detects late"),
        ("Mercedes-Benz Attention Assist", "Steering behaviour profile; built-in, drowsiness only"),
        ("Subaru DriverFocus", "Infrared driver camera; built-in, new vehicles only"),
        ("Seeing Machines Guardian", "Aftermarket camera for fleets; expensive, monitoring subscription"),
        ("Proposed system", "Camera AI + IoT sensors, graded alerts, any vehicle, ≈ 184 USD"),
    ], widths=[4.0, 7.4], size=15)
    shape(S[10], "Table 5").left = Inches(0.96)
    notes(S[10], "Commercial systems are either built in or expensive. The proposed system is aftermarket, "
                 "low-cost and detects several states.")

    # 12 Literature review
    set_text(shape(S[11], "Title 1"), "Literature review (2020–2024)")
    fill_table(shape(S[11], "Table 2"), [
        ("Aspect", "Finding", "Authors"),
        ("Reviews of the field", "Hybrid systems most promising but complex; lack of real-world evaluation",
         "Albadawi et al., 2022; Abd El-Nabi et al., 2024; Kamboj et al., 2024"),
        ("Eye-state CNNs", "High accuracy on images (≈ 97.5% on MRL); eye state only, no IoT",
         "Jahan et al., 2023; Florez et al., 2023; Hashemi et al., 2020"),
        ("Landmark-based detection", "MediaPipe landmarks with blink and yawn analysis",
         "Safarov et al., 2023"),
        ("Distraction", "Framework of manual, visual and cognitive distraction", "Kashevnik et al., 2021"),
        ("IoT messaging", "MQTT is the standard for constrained telemetry", "Mishra & Kertész, 2020"),
    ], widths=[2.6, 5.0, 4.0], size=13)
    shape(S[11], "Table 2").left = Inches(0.86)
    notes(S[11], "Accuracy values in the literature depend on how data is split. My test uses people who were "
                 "not in the training data, which is stricter.")

    # 13 Divider
    notes(S[12], "Now the design and implementation of the system.")

    # 14 Architecture picture
    wide_picture(S[13], S[3].slide_layout, FIG / "fig2_1_architecture.png", "System architecture", [
        "Four layers following the IoT model and edge computing.",
        "Perception: camera, heart rate, alcohol, accelerometer, GPS.",
        "Edge unit: vision, sensor, risk and local alert modules.",
        "Network: MQTT over 4G — only events and numbers, never video.",
        "Application: broker, database, Telegram notifications, dashboard.",
    ])
    notes(S[13], "Video is processed in the vehicle. This gives fast reaction, works without network and protects "
                 "privacy. Only about 4.4 MB per hour are transmitted.")

    # 15 Components (three pictures)
    s = S[14]
    set_text(shape(s, "Title 1"), "Project components")
    comps = [("In-vehicle edge unit", "Python, MediaPipe, TensorFlow",
              "478 landmarks, EAR, PERCLOS, MAR, head pose; MobileNetV2 CNN 3.1 ms; risk engine."),
             ("Communication", "MQTT (Mosquitto), JSON",
              "Topics for sensors, vision, risk and alerts; QoS 2 for alerts; Last Will status."),
             ("Server and dashboard", "FastAPI, SQLite, ECharts",
              "Database, Telegram alerts with GPS link, live web dashboard over WebSocket.")]
    info = sorted([sh for sh in s.shapes if sh.name == "Text Placeholder 19"], key=lambda x: x.left)
    for (n, _, det), (a, b, c), ish in zip(names, comps, info):
        set_text(shape(s, n), a); set_text(ish, b); set_text(shape(s, det), c)
    notes(s, "The prototype has about 2,000 lines of Python and 17 unit tests. Sensors are simulated with the "
             "same message format, so real hardware can replace the simulator without changes.")

    # 16 Dashboard picture
    replace_picture_half(S[15], FIG / "fig3_2_dashboard.png", "Prototype: monitoring dashboard", [
        "Real-time risk level: Normal, Warning, Danger, Emergency.",
        "Driver state, sensor tiles and live telemetry with thresholds.",
        "Vehicle location on the map and event history.",
        "Emergency: Telegram message with GPS link to a contact person.",
    ])
    notes(S[15], "This screenshot shows the crash scenario: level 3 Emergency and a message with the location.")

    # 17 Divider
    notes(S[16], "Now the results.")

    # 18 Key results (four numbers)
    s = S[17]
    set_text(shape(s, "Title 1"), "Key results")
    stats = [("89.2%", "CNN accuracy on unseen people (F1 90.6%, ROC AUC 0.951)."),
             ("10 / 10", "Eye-closure trials detected, alert within 35 ms after the threshold."),
             ("25.6 FPS", "13.1 ms per frame, 1.7 times above the requirement."),
             ("19–30 ms", "MQTT delivery delay; about 4.4 MB per hour instead of video.")]
    heads = ["Text Placeholder 5", "Text Placeholder 8", "Text Placeholder 11", "Text Placeholder 14"]
    dets = ["Text Placeholder 6", "Text Placeholder 9", "Text Placeholder 12", "Text Placeholder 15"]
    for h, d, (a, b) in zip(heads, dets, stats):
        hs = shape(s, h); set_text(hs, a)
        hs.height = Inches(0.9)
        for r in hs.text_frame.paragraphs[0].runs:
            r.font.size = Pt(36); r.font.color.rgb = ACCENT; r.font.bold = True
        ds = shape(s, d); set_text(ds, b); ds.top = Inches(3.0)
        for r in ds.text_frame.paragraphs[0].runs:
            r.font.size = Pt(16)
    notes(s, "The CNN is 0.8 points below the 90% target alone, but together with the calibrated EAR all "
             "closures were detected. No false alarms remained during normal driving.")

    # 19 Chart: detection rate per test
    s = S[18]
    set_text(shape(s, "Title 1"), "Real-time experiment: detection rate")
    for sh in list(s.shapes):
        if sh.name in ("TextBox 2", "Group 3"):
            sh._element.getparent().remove(sh._element)
    data = CategoryChartData()
    data.categories = ["Eye closure 2.5 s", "Microsleep 4.5 s", "Yawning", "Looking away*"]
    data.add_series("Detection rate, %", (100, 100, 67, 83))
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(1.2), Inches(1.2), Inches(10.9), Inches(5.0), data)
    ch = gf.chart
    ch.has_legend = False
    ch.has_title = True
    ch.chart_title.text_frame.text = "Detected trials, % (main experiment, 25.6 FPS)"
    ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(16)
    plot = ch.plots[0]
    plot.gap_width = 80
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format = '0"%"'; dl.number_format_is_linked = False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size = Pt(16); dl.font.bold = True
    ser = plot.series[0]
    ser.format.fill.solid(); ser.format.fill.fore_color.rgb = ACCENT
    va = ch.value_axis
    va.maximum_scale = 110; va.minimum_scale = 0; va.has_major_gridlines = False
    va.visible = False
    ch.category_axis.tick_labels.font.size = Pt(16)
    ch.category_axis.format.line.color.rgb = RGBColor(0xBF, 0xBF, 0xBF)
    tb = s.shapes.add_textbox(Inches(1.2), Inches(6.3), Inches(10.9), Inches(0.5))
    tb.text_frame.text = ("* 3 of 6 during the experiment, 5 of 6 after correcting the look-away timer; all misses "
                          "were actions shorter than the threshold.")
    for r in tb.text_frame.paragraphs[0].runs:
        r.font.size = Pt(12); r.font.color.rgb = RGBColor(0x59, 0x59, 0x59)
    notes(s, "All ten eye-closure trials were detected. Yawning and looking away were missed only when the "
             "participant performed the action for less than the threshold time.")

    # 20 Experiment timeline picture
    wide_picture(S[19], S[3].slide_layout, FIG / "fig3_6_experiment_timeline.png", "Guided real-time experiment", [
        "41-step protocol, 266 s, 6,807 frames, known ground truth.",
        "EAR with the individual threshold (0.194), CNN probability, MAR and head yaw.",
        "17 natural blinks in normal driving: no false alarms.",
        "Errors found by the analysis were corrected and covered by unit tests.",
    ])
    notes(S[19], "Every frame was recorded with the active instruction, so the decision rules can be replayed "
                 "and compared on the same data.")

    # 21 Limitations / further work
    s = S[20]
    set_text(shape(s, "Title 1"), "Limitations and further work")
    set_text(shape(s, "Text Placeholder 10"), "Limitations")
    set_text(shape(s, "Text Placeholder 12"), "Further work")
    lim = shape(s, "Text Placeholder 8"); fw = shape(s, "Text Placeholder 11")
    set_lines(lim, ["One participant, simulated dangerous states.",
                    "Simulated IoT sensors.",
                    "Measured on a laptop, not yet on Raspberry Pi 5.",
                    "Uniform daylight, no eyeglasses."])
    set_lines(fw, ["Raspberry Pi 5 benchmark: FPS, latency, quantised models.",
                   "Real sensors and an infrared camera in a moving vehicle.",
                   "Night, cabin lighting, eyeglasses and sunglasses.",
                   "Group of drivers; natural drowsiness (UTA-RLDD)."])
    for sh in (lim, fw):
        sh.top = Inches(2.6); sh.height = Inches(3.6); sh.width = Inches(5.6)
        for p in sh.text_frame.paragraphs:
            p.space_after = Pt(8)
            for r in p.runs:
                r.font.size = Pt(16)
    notes(s, "These limitations also follow the supervisor's comments: the accuracy–latency trade-off on the "
             "edge device and the influence of lighting and eyeglasses.")

    # 22 Conclusions
    set_text(shape(S[21], "Title 1"), "Conclusions")
    bullets(shape(S[21], "TextBox 3"), [
        ("Hypothesis confirmed", "all three research questions answered positively under the experiment "
                                 "conditions."),
        ("Integrated system", "camera AI, IoT sensors, MQTT, dashboard and Telegram alerts work end to end."),
        ("Real time", "10/10 eye closures detected at 25.6 FPS, no false alarms in normal driving."),
        ("Affordable", "≈ 184 USD per vehicle; a 20-vehicle fleet pays back after one prevented accident in "
                       "two years."),
    ], size=18, height=5.2)
    notes(S[21], "The aim of the work has been achieved and all objectives have been fulfilled.")

    # 23 Closing
    set_text(shape(S[22], "Title 6"), "Thank you for your attention")
    tb = shape(S[22], "TextBox 4")
    set_lines(tb, ["Next: live demonstration of the prototype (5 min).",
                   "Aziz Kuchkarov · IT Park University · Software Engineering, Data Engineering and AI"])
    tb.height = Inches(2.5)
    notes(S[22], "Thank you. I am ready to show the prototype and answer your questions.")

    prs.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else HERE / "base.pptx")
