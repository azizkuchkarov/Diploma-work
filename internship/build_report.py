"""Fills the EPAM internship report template -> internship/Internship_Report_Aziz_Kuchkarov.docx

Run: ../code/.venv/bin/python build_report.py
"""
import copy
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TEMPLATE = HERE / "Internship_Report_Template.docx"
OUT = HERE / "Internship_Report_Aziz_Kuchkarov.docx"

TOPIC = "Intelligent Safety Monitoring System for Drivers using IoT and AI"
STUDENT = "Aziz Kuchkarov Shuxratovich"
BULLET_NUM = "20"          # numbering instance with a bullet in the template
DIARY_ABSTRACT = "14"      # decimal list used in the diary table

FIELDS = {
    "Student name": STUDENT,
    "Year of study": "2025–2026",
    "Current cohort": "2025",
    "Enrolment year": "2025",
    "Mentor": "Roman Nemuchynskyi",
    "Coordinator": "Aleksandr Chivanov, Oleksandra Chernykh",
    "Internship dates": "01.09.2026 – 25.10.2026",
    "Project type": "Individual research and development project (practical part of the master's thesis)",
    "Project team members": f"Individual project — {STUDENT}",
    "Submission date": "25.10.2026",
    "Specialization": "Data Science",
}

# ------------------------------------------------------------------ content
SCOPE = [
    ("p", "The internship was carried out at EPAM Systems as an individual research and development project that forms the practical part of my master's thesis. Its topic is an intelligent safety monitoring system for vehicle drivers that uses artificial intelligence (AI) and the Internet of Things (IoT)."),
    ("p", "Road traffic crashes kill about 1.19 million people every year, and in most crashes the critical reason is the condition or behaviour of the driver: drowsiness, distraction, alcohol or a sudden health problem. Driver monitoring systems on the market are built mainly into new, expensive vehicles, usually detect only one dangerous state and rarely notify anyone outside the car. The internship therefore aimed at a low-cost, universal prototype that combines camera-based AI with IoT sensors and remote notification."),
    ("b", "Aim of the internship"),
    ("p", "To design, implement and evaluate a prototype system that detects dangerous driver states in real time with AI and delivers alerts through IoT technologies."),
    ("b", "Objectives"),
    ("n", ["Analyse the causes of driver-related crashes, existing driver monitoring systems, IoT technologies and AI methods for drowsiness and distraction detection.",
           "Design an edge-computing IoT architecture, select the hardware and define the requirements, message formats, database and risk rules.",
           "Train and evaluate a convolutional neural network (CNN) that classifies the eye state, and build a real-time computer-vision pipeline.",
           "Implement the IoT part: a sensor simulator, MQTT messaging, a risk assessment engine, data logging and Telegram notifications.",
           "Develop a web dashboard for live monitoring.",
           "Evaluate the system experimentally (accuracy, latency, false alarms) and document the results in the thesis, a user manual and a presentation."]),
    ("b", "In scope"),
    ("l", ["Real-time detection of eye closure (microsleep), drowsiness (PERCLOS), yawning, looking away and a missing face from a laptop webcam.",
           "Simulated IoT sensors: heart rate (MAX30102), alcohol (MQ-3), acceleration (MPU-6050) and GPS (NEO-6M), with five test scenarios.",
           "A four-level risk engine (Normal, Warning, Danger, Emergency), local sound alarm, MQTT, SQLite storage and Telegram alerts with the GPS location.",
           "A web dashboard, unit tests, a guided real-time experiment and the full project documentation."]),
    ("b", "Out of scope"),
    ("l", ["Assembly of the physical in-vehicle unit (Raspberry Pi with real sensors) and testing in a moving vehicle — the hardware was designed but replaced by a laptop and a software simulator.",
           "Large-scale user studies with many drivers; the real-time evaluation used one participant.",
           "Commercial deployment, certification and integration with the vehicle's CAN bus."]),
    ("b", "Expected results"),
    ("p", "A working, tested prototype available in a Git repository; an eye-state classifier with an accuracy of at least 90 % on unseen people; real-time processing of at least 15 frames per second with a reaction time below 0.5 s; and the written chapters of the master's thesis with documentation for users."),
]

DIARY = [
    ("01.09 – 06.09", ["Kick-off with the mentor, agree on the topic and scope", "Study the problem of driver-related crashes", "Set up the work environment"],
     ["Kick-off meeting with the mentor; topic, aim and objectives agreed",
      "Collected road-safety statistics (WHO 2023, NHTSA, AAA Foundation)",
      "Reviewed commercial systems: Volvo Driver Alert Control, Mercedes-Benz Attention Assist, Bosch, Subaru DriverFocus, Seeing Machines Guardian; EU regulation 2019/2144",
      "Drafted the introduction of the thesis (relevance, aim, objectives, novelty)"]),
    ("07.09 – 13.09", ["Review AI methods for drowsiness and distraction detection", "Choose a dataset", "Weekly mentor meeting"],
     ["Studied facial landmarks (dlib, MediaPipe), EAR, MAR, PERCLOS, head pose (solvePnP), CNNs and transfer learning (MobileNet)",
      "Compared datasets: MRL Eye, YawDD, NTHU-DDD, UTA-RLDD, State Farm; selected the MRL Eye Dataset",
      "Studied IoT architectures, sensors and protocols (MQTT, HTTP, CoAP)",
      "Wrote Chapter 1 (analysis) of the thesis; discussed it with the mentor"]),
    ("14.09 – 20.09", ["Design the system architecture", "Select the hardware", "Define requirements, data formats and risk rules"],
     ["Defined 10 functional and 8 non-functional requirements",
      "Designed a four-layer edge-computing IoT architecture",
      "Selected the target hardware: Raspberry Pi 5, IR camera, MAX30102, MQ-3, MPU-6050, NEO-6M (≈ 184 USD)",
      "Specified MQTT topics, JSON messages, the SQLite schema and the four risk levels; wrote Chapter 2"]),
    ("21.09 – 27.09", ["Implement the computer-vision pipeline", "Weekly mentor meeting"],
     ["Set up Python 3.11, OpenCV, MediaPipe, TensorFlow and the Mosquitto broker",
      "Integrated MediaPipe Face Landmarker (478 landmarks) and implemented EAR, MAR and head-pose estimation",
      "Implemented the temporal tracker: personal calibration, eye-closure timer, PERCLOS, yawn counter, look-away timer",
      "Wrote the first unit tests"]),
    ("28.09 – 04.10", ["Train and evaluate the eye-state CNN", "Integrate it into the pipeline"],
     ["Downloaded the MRL Eye Dataset (84,898 images, 37 people) and split it by person (25/5/7)",
      "Trained MobileNetV2 with transfer learning: test accuracy 89.2 %, F1 90.6 %, ROC AUC 0.951",
      "Ran a second, more regularised experiment; rejected it based on the validation set",
      "Reduced inference time from 43 ms to 3.1 ms with tf.function; implemented the EAR + CNN fusion rule"]),
    ("05.10 – 11.10", ["Implement the IoT part and the risk engine", "Weekly mentor meeting"],
     ["Implemented the sensor simulator with five scenarios (normal, fatigue, alcohol, cardiac, crash)",
      "Implemented the risk engine: four levels, escalation, level hold and alert cooldown",
      "Implemented the server: SQLite data logger and Telegram notifier; local sound alarm",
      "Tested all scenarios end to end; measured MQTT delivery delay (19–30 ms)"]),
    ("12.10 – 18.10", ["Evaluate the system in real time", "Fix the problems found", "Weekly mentor meeting"],
     ["Developed a guided experiment with voice instructions and an analysis script",
      "Pilot experiment revealed three weaknesses; fixed glitch tolerance, closure with a lowered head and face loss in profile view",
      "Fixed the PERCLOS calculation and the counting of repeated warnings; 17 unit tests pass",
      "Main experiment: 10/10 eye closures detected, alert within 35 ms, 25.6 FPS, no false alarms in normal driving"]),
    ("19.10 – 25.10", ["Build the monitoring dashboard", "Prepare documentation and the final demo"],
     ["Built the DriverGuard web dashboard (FastAPI, WebSocket, ECharts, Leaflet); measured 0.71 ms broker-to-browser delay",
      "Completed Chapter 3 and the conclusion; produced the thesis in Word format",
      "Wrote the user and technical manual; published the project on GitHub",
      "Prepared the defense presentation and this report; final demo session with the mentor"]),
]

PROJECT_DESCRIPTION = [
    ("p", "DriverGuard is a prototype of an intelligent driver safety monitoring system. A camera directed at the driver is analysed by AI in real time, and the results are combined with data from IoT sensors. Depending on the detected situation, the system chooses one of four risk levels and reacts accordingly."),
    ("t", ["Level", "Name", "Example conditions", "Response"], [
        ["0", "Normal", "no dangerous signs", "monitoring continues"],
        ["1", "Warning", "eyes closed > 1.5 s, PERCLOS > 15 %, looking away > 3 s, abnormal heart rate", "short sound signal and on-screen warning"],
        ["2", "Danger", "eyes closed > 3 s, PERCLOS > 30 %, alcohol above the limit, repeated warnings", "continuous alarm and Telegram notification to a contact"],
        ["3", "Emergency", "crash (> 4 g), critical heart rate, danger without reaction for 10 s", "Telegram message with the GPS location"]], "Table 1. Risk levels of the system"),
    ("p", "The system follows an edge-computing IoT architecture (Figure 1). Video is processed directly in the in-vehicle unit, so it never leaves the vehicle; only numbers and events are published to the server through the lightweight MQTT protocol (about 4.4 MB per hour of driving). In the prototype a laptop replaces the Raspberry Pi and a software simulator replaces the physical sensors, using exactly the same message format."),
    ("img", ROOT / "thesis/figures/fig2_1_architecture.png", 16.0, "Figure 1. Architecture of the DriverGuard system"),
    ("p", "The AI part consists of three layers. The MediaPipe Face Landmarker neural network finds 478 landmarks on the face. From them, geometric indicators are calculated: the Eye Aspect Ratio (EAR), the Mouth Aspect Ratio (MAR), PERCLOS (share of time with closed eyes in 60 s) and the head pose. A MobileNetV2 convolutional neural network, trained in this project with transfer learning, classifies each eye as open or closed. A fusion rule combines the CNN with an individually calibrated EAR threshold, and a rule-based risk engine turns the indicators and sensor data into a risk level. One frame is processed in about 13 ms."),
    ("p", "The server stores all data in an SQLite database and sends Telegram notifications for levels 2 and 3. The DriverGuard web dashboard (Figure 2) shows the risk level, the driver state, key indicators, synchronised telemetry charts, the route on a map and the event history, updated live through a WebSocket."),
    ("img", ROOT / "presentation/assets/dashboard.png", 16.0, "Figure 2. DriverGuard dashboard during a simulated crash"),
    ("b", "Key results"),
    ("t", ["Indicator", "Result"], [
        ["Eye-state CNN, test set of 7 unseen people (7,926 images)", "accuracy 89.2 %, F1 90.6 %, ROC AUC 0.951"],
        ["CNN size and inference time", "411 k parameters, 4.7 MB, 3.1 ms for two eyes"],
        ["Eye-closure trials detected in real time", "10 of 10"],
        ["Alert delay after the threshold", "≤ 35 ms (within one video frame)"],
        ["Processing speed on a laptop", "25.6 frames per second, 13.1 ms per frame"],
        ["False alarms in one minute of normal driving (17 blinks)", "0 (after the fixes)"],
        ["MQTT delivery / broker-to-browser delay", "19–30 ms / 0.71 ms"],
        ["Hardware cost of the target in-vehicle unit", "≈ 184 USD"]], "Table 2. Main results of the project"),
]

ROLE = [
    ("p", "The project was individual, so I was responsible for all of its parts — from research and design to implementation, testing and documentation. The technical mentor, Roman Nemuchynskyi, reviewed the progress at weekly meetings, gave feedback on design decisions and evaluated the result at the final demo session."),
    ("t", ["Role", "Responsibilities"], [
        ["Researcher", "literature and market review, choice of methods and dataset, formulation of requirements and thresholds"],
        ["System architect", "edge IoT architecture, hardware selection, MQTT topics, message formats, database schema, risk rules"],
        ["Machine-learning engineer", "data preparation and person-wise split, CNN training with transfer learning, evaluation, inference optimisation"],
        ["Computer-vision developer", "real-time pipeline with MediaPipe, EAR/MAR/PERCLOS/head pose, calibration, fusion rule, temporal analysis"],
        ["Backend / IoT developer", "sensor simulator, risk engine, MQTT client, SQLite logger, Telegram notifier, FastAPI backend"],
        ["Frontend developer", "DriverGuard web dashboard: layout, live charts, map, events, light/dark theme"],
        ["QA engineer", "17 unit tests, end-to-end scenario tests, a guided real-time experiment and its analysis"],
        ["Technical writer", "thesis chapters, user and technical manual, presentation, this report"]], "Table 3. Roles and responsibilities"),
    ("b", "Collaboration with the mentor"),
    ("l", ["Weekly technical meetings: progress report, demonstration of intermediate results and discussion of the next steps.",
           "Agreement on the scope at the beginning of the internship and on the evaluation methodology before the experiments.",
           "Final demo session in the last week, where the complete system was demonstrated live."]),
]

TOOLS = [
    ("p", "Only free and open-source tools were used, so the system can be reproduced without licence costs."),
    ("t", ["Area", "Tools and technologies", "Purpose"], [
        ["Programming", "Python 3.11, JavaScript, Bash", "all components"],
        ["Computer vision", "OpenCV 5.0, MediaPipe Face Landmarker 1.1", "camera, landmarks, head pose"],
        ["Machine learning", "TensorFlow / Keras 2.21, MobileNetV2, scikit-learn, NumPy, pandas", "CNN training, evaluation, data analysis"],
        ["IoT and messaging", "MQTT, Eclipse Mosquitto, paho-mqtt", "communication between components"],
        ["Data storage", "SQLite (WAL mode)", "readings, risk history, events"],
        ["Web", "FastAPI, Uvicorn, WebSocket, HTML/CSS, Apache ECharts, Leaflet + OpenStreetMap", "backend API and live dashboard"],
        ["Notifications", "Telegram Bot API", "alerts with GPS location"],
        ["Visualisation", "Matplotlib", "figures, training curves, experiment timelines"],
        ["Engineering practice", "Git, GitHub, unit tests, Homebrew, virtual environments", "versioning, testing, reproducible setup"],
        ["Documentation", "Markdown, pandoc, python-docx, pptxgenjs, LibreOffice", "thesis, manual, presentation"],
        ["Datasets", "MRL Eye Dataset (84,898 images)", "training and testing of the CNN"]], "Table 4. Tools and technologies"),
]

OUTCOMES = [
    ("p", "Table 5 compares the outcomes planned at the beginning of the internship with the outcomes actually achieved."),
    ("t", ["Planned outcome", "Actual outcome", "Status"], [
        ["Working prototype with AI and IoT", "Complete prototype: vision module, simulator, risk engine, server, Telegram, dashboard", "Achieved"],
        ["CNN accuracy ≥ 90 % on unseen people", "89.2 % (F1 90.6 %); 10/10 eye closures detected in real time with the fusion rule", "Partly achieved"],
        ["≥ 15 frames per second, reaction ≤ 0.5 s", "25.6 FPS; alert within 35 ms after the threshold", "Achieved"],
        ["Low false-alarm rate", "No false alarms in normal driving after the fixes", "Achieved"],
        ["Testing on real hardware in a vehicle", "Hardware designed; prototype on a laptop with simulated sensors", "Not achieved (future work)"],
        ["Thesis chapters and documentation", "Thesis, user manual, presentation, GitHub repository", "Achieved"]], "Table 5. Planned and actual outcomes"),
]

LEARNINGS = [
    ("l", ["How to turn a research question into a working system: requirements, architecture, implementation, testing and documentation.",
           "Practical transfer learning: a small MobileNetV2 trained in six minutes on a laptop CPU can reach 89 % accuracy on unseen people.",
           "The importance of a correct evaluation design: splitting the data by person and choosing the model only by the validation set, so that the test result is honest.",
           "Combining a learned model with simple, explainable rules (EAR, PERCLOS, risk levels) gives a more reliable and understandable system than either approach alone.",
           "Real-time engineering: measuring latency, compiling the model graph, and keeping heavy processing at the edge.",
           "IoT design with publish/subscribe messaging: loosely coupled components that can be replaced (simulator → real sensors) without changes elsewhere.",
           "A real-time experiment finds problems that unit tests and offline metrics do not show."]),
]

CHALLENGES = [
    ("p", "The most important difficulties of the internship and how they were solved are summarised in Table 6."),
    ("t", ["Challenge", "Cause", "Solution"], [
        ["Validation accuracy 96 % but test accuracy 89 %", "Strong differences between people (eye shape, glasses, reflections)", "Split by person; a fusion rule with an individually calibrated EAR threshold instead of relying on the CNN alone"],
        ["A more regularised model performed worse", "Stronger augmentation and label smoothing did not suit the data", "Compared both by the validation set only and kept the baseline model"],
        ["CNN inference took 43 ms per frame", "Eager execution of the Keras model for each small batch", "Compiled the model into a graph with tf.function: 3.1 ms (14× faster)"],
        ["Many false 'distraction' alerts in the pilot experiment", "Calibration done while the head was turned 31° away from the camera", "Added a setup step that waits until the face is frontal before calibration"],
        ["Long eye closures sometimes missed", "One noisy frame restarted the timer; a lowered head cancelled the closure", "Bridging of gaps up to 0.2 s; closure judged when the head drops forward"],
        ["Head turns to the right not detected", "MediaPipe loses the face in profile view, which stopped the look-away timer", "The look-away episode continues when the face is lost during a head turn"],
        ["False drowsiness warning during normal driving", "Gap bridging inflated PERCLOS from 9.9 % to 16.5 %; flicker counted as several warnings", "PERCLOS from per-frame state; warning episodes counted with a 5 s hold"],
        ["Dashboard not suitable for professional use", "Streamlit redraws the whole page and limits the design", "New dashboard with FastAPI, WebSocket, ECharts and Leaflet"]], "Table 6. Challenges and their solutions"),
]

NOT_AS_PLANNED = [
    ("p", "Some results differ from what was planned, and it is important to state this openly:"),
    ("l", ["The CNN reached 89.2 % accuracy instead of the planned 90 %. In real time this did not cause missed detections, because the CNN works together with the calibrated EAR threshold, but the classifier alone is slightly below the target. Next time I would fine-tune it on images from the target camera and evaluate it with person-wise cross-validation.",
           "The physical hardware was not assembled, so the sensors were simulated and the system was not tested in a moving vehicle. With more time I would build the Raspberry Pi unit first and collect data in real driving conditions.",
           "The real-time experiment had one participant, indoors and in daylight. A larger group, night conditions with an infrared camera, and drivers with glasses are needed for reliable conclusions.",
           "Two of the algorithm fixes were evaluated by replaying the recording on which they were found; an independent experiment should confirm them."]),
]

GROWTH = [
    ("b", "Technical skills"),
    ("p", "During the internship I deepened my skills in deep learning (transfer learning, evaluation, model optimisation), computer vision, IoT messaging, backend development with FastAPI and real-time web interfaces. I also learned to design experiments and to analyse their results critically."),
    ("b", "Professional practices"),
    ("p", "Working with weekly mentor meetings taught me to plan in short iterations, to report progress with concrete results and to accept feedback. Keeping the project in Git, writing unit tests for every bug that was found, and documenting decisions made the work reproducible and easier to explain."),
    ("b", "Next steps"),
    ("p", "The results of the internship form the practical part of my master's thesis. The next steps are to build the Raspberry Pi in-vehicle unit with real sensors and an infrared camera, to test it with more drivers in real driving, and to improve the eye-state model on data from the target camera."),
]

ARTIFACTS = [
    ("p", "The following documents and artifacts were produced during the internship. The source code and documentation are available in the project repository: github.com/azizkuchkarov/Diploma-work."),
    ("t", ["Artifact", "Description", "Location"], [
        ["Source code", "Vision module, sensor simulator, risk engine, server, web dashboard, training and experiment scripts", "repository, code/"],
        ["Trained model", "MobileNetV2 eye-state classifier (eye_cnn.keras, 4.7 MB)", "repository, code/models/"],
        ["Unit tests", "17 automated tests of the algorithms", "repository, code/tests/"],
        ["Experiment results", "Training curves, confusion matrix, experiment timelines and metrics", "repository, code/results/"],
        ["Master's thesis", "Introduction, three chapters, conclusion, references (Word and Markdown)", "repository, thesis/"],
        ["User and technical manual", "Installation, usage, database, API, configuration, troubleshooting", "repository, docs/"],
        ["Defense presentation", "10 slides with speaker notes", "presentation/DriverGuard_Defense.pptx"],
        ["Internship report", "This document", "submitted on the Learn platform"]], "Table 7. Submitted documents and artifacts"),
]


# ------------------------------------------------------------------ helpers
def set_text(par, text):
    """Replace the text of a paragraph, keeping the formatting of its first run and removing highlight."""
    runs = par.runs
    for r in runs[1:]:
        r._r.getparent().remove(r._r)
    r = runs[0]
    r.text = text
    hl = r._r.find(qn("w:rPr") + "/" + qn("w:highlight"))
    if hl is not None:
        hl.getparent().remove(hl)


class Writer:
    """Creates paragraphs and tables and places them before an anchor element."""

    def __init__(self, doc):
        self.doc = doc
        self.anchor = None

    def _place(self, el):
        self.anchor.addprevious(el)

    def heading(self, text, level, page_break=False):
        p = self.doc.add_paragraph(text, style=f"Heading {level}")
        if page_break:
            p.paragraph_format.page_break_before = True
        self._place(p._p)
        return p

    def para(self, text, bold_label=None):
        p = self.doc.add_paragraph()
        if bold_label:
            p.add_run(bold_label).bold = True
        p.add_run(text)
        self._place(p._p)

    def bold(self, text):
        p = self.doc.add_paragraph()
        p.add_run(text).bold = True
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(6)
        self._place(p._p)

    def bullets(self, items, num_id=BULLET_NUM):
        for it in items:
            p = self.doc.add_paragraph(it, style="List Paragraph")
            numpr = p._p.get_or_add_pPr().get_or_add_numPr()
            numpr.get_or_add_ilvl().val = 0
            numpr.get_or_add_numId().val = int(num_id)
            p.paragraph_format.first_line_indent = Cm(-0.63)
            p.paragraph_format.left_indent = Cm(1.27)
            p.paragraph_format.space_after = Pt(4)
            self._place(p._p)

    def numbered(self, items):
        num_id = new_num(self.doc, DIARY_ABSTRACT)
        self.bullets(items, num_id)

    def image(self, path, width_cm, caption):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(str(path), width=Cm(width_cm))
        self._place(p._p)
        c = self.doc.add_paragraph(caption, style="Caption")
        c.paragraph_format.first_line_indent = Cm(0)
        self._place(c._p)

    def table(self, header, rows, caption):
        cap = self.doc.add_paragraph(caption)
        cap.paragraph_format.first_line_indent = Cm(0)
        cap.paragraph_format.keep_with_next = True
        cap.paragraph_format.space_before = Pt(6)
        cap.runs[0].bold = True
        cap.runs[0].font.size = Pt(12)
        self._place(cap._p)
        t = self.doc.add_table(rows=1 + len(rows), cols=len(header))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        style_table(t)
        for j, h in enumerate(header):
            cell_text(t.cell(0, j), h, bold=True, shade=True)
        for i, row in enumerate(rows, start=1):
            for j, v in enumerate(row):
                cell_text(t.cell(i, j), v)
        repeat_header(t)
        self._place(t._tbl)
        spacer = self.doc.add_paragraph()
        spacer.paragraph_format.space_after = Pt(2)
        self._place(spacer._p)

    def blocks(self, blocks):
        for b in blocks:
            kind = b[0]
            if kind == "p":
                self.para(b[1])
            elif kind == "b":
                self.bold(b[1])
            elif kind == "l":
                self.bullets(b[1])
            elif kind == "n":
                self.numbered(b[1])
            elif kind == "t":
                self.table(*b[1:])
            elif kind == "img":
                self.image(*b[1:])


def new_num(doc, abstract_id):
    """A new numbering instance that restarts at 1."""
    numbering = doc.part.numbering_part.element
    ids = [int(n.get(qn("w:numId"))) for n in numbering.findall(qn("w:num"))]
    nid = max(ids) + 1
    num = OxmlElement("w:num"); num.set(qn("w:numId"), str(nid))
    a = OxmlElement("w:abstractNumId"); a.set(qn("w:val"), abstract_id); num.append(a)
    ov = OxmlElement("w:lvlOverride"); ov.set(qn("w:ilvl"), "0")
    st = OxmlElement("w:startOverride"); st.set(qn("w:val"), "1"); ov.append(st); num.append(ov)
    nums = numbering.findall(qn("w:num"))
    nums[-1].addnext(num)                      # schema order: all w:num after the abstractNums, before cleanup ids
    return str(nid)


def style_table(t):
    """Full width, thin grey borders, cell padding — children kept in CT_TblPr schema order."""
    pr = t._tbl.tblPr
    w = pr.find(qn("w:tblW"))
    if w is None:
        w = OxmlElement("w:tblW"); pr.insert(1, w)
    w.set(qn("w:type"), "pct"); w.set(qn("w:w"), "5000")
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4"); e.set(qn("w:color"), "808080")
        borders.append(e)
    mar = OxmlElement("w:tblCellMar")
    for side, v in (("top", 30), ("left", 90), ("bottom", 30), ("right", 90)):
        e = OxmlElement(f"w:{side}"); e.set(qn("w:w"), str(v)); e.set(qn("w:type"), "dxa"); mar.append(e)
    look = pr.find(qn("w:tblLook"))
    if look is not None:
        look.addprevious(borders); look.addprevious(mar)
    else:
        pr.append(borders); pr.append(mar)


def repeat_header(t):
    trpr = t.rows[0]._tr.get_or_add_trPr()
    h = OxmlElement("w:tblHeader"); h.set(qn("w:val"), "true"); trpr.append(h)


def cell_text(cell, text, bold=False, shade=False):
    p = cell.paragraphs[0]
    p.style = "Table"
    p.add_run(text).bold = bold
    if shade:
        shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "E7E6E6")
        cell._tc.get_or_add_tcPr().append(shd)


def fill_value(doc, label, value):
    for t in doc.tables[:3]:
        for row in t.rows:
            if row.cells[0].text.strip() == label:
                cell = row.cells[1]
                p = cell.paragraphs[0]
                for r in list(p.runs):
                    r._r.getparent().remove(r._r)
                p.add_run(value)
                return True
    raise KeyError(label)


def add_update_fields(settings):
    """w:updateFields must precede these elements in CT_Settings."""
    upd = OxmlElement("w:updateFields"); upd.set(qn("w:val"), "true")
    after = ("hdrShapeDefaults", "footnotePr", "endnotePr", "compat", "docVars", "rsids", "mathPr", "attachedSchema",
             "themeFontLang", "clrSchemeMapping", "doNotIncludeSubdocsInStats", "doNotAutoCompressPictures",
             "forceUpgrade", "captions", "readModeInkLockDown", "smartTagType", "schemaLibrary", "shapeDefaults",
             "doNotEmbedSmartTags", "decimalSymbol", "listSeparator")
    for child in settings:
        if child.tag.split("}")[1] in after:
            child.addprevious(upd)
            return
    settings.append(upd)


# ------------------------------------------------------------------ main
def main():
    doc = Document(TEMPLATE)
    body = doc.element.body

    # title page
    for p in doc.paragraphs[:25]:
        if "(Internship Topic)" in p.text:
            set_text(p, TOPIC)
        elif "(Student" in p.text:
            set_text(p, STUDENT)
        elif "(your Specialization)" in p.text:
            set_text(p, "MASTER OF DATA SCIENCE")
    for k, v in FIELDS.items():
        fill_value(doc, k, v)

    # paragraph that ends the TOC field and holds the stray "1. SCOPE / 2. DIARY" text
    p45 = next(p for p in doc.paragraphs if p.text.strip().startswith("1. SCOPE OF INTERNSHIP") and p.style.name == "Normal")
    for r in p45._p.findall(qn("w:r")):
        if r.find(qn("w:t")) is not None or r.find(qn("w:br")) is not None:
            p45._p.remove(r)
    for bm in p45._p.findall(qn("w:bookmarkStart")) + p45._p.findall(qn("w:bookmarkEnd")):
        p45._p.remove(bm)

    diary = doc.tables[3]
    w = Writer(doc)

    # 1. Scope (own portrait section, arabic page numbers start here) + 2. Diary heading before the landscape table
    w.anchor = diary._tbl
    # close the front matter (student details + contents) as its own section with roman page numbers,
    # so that the report body starts on a new page numbered 1
    front = doc.add_paragraph()
    roman = copy.deepcopy(body.xpath(".//w:pPr/w:sectPr")[0])
    front._p.get_or_add_pPr().append(roman)
    w._place(front._p)
    w.heading("1. SCOPE OF INTERNSHIP", 1)
    w.blocks(SCOPE)
    sect_holder = doc.add_paragraph()
    last_sect = body.findall(qn("w:sectPr"))[-1]              # portrait section properties
    sp = copy.deepcopy(last_sect)
    landscape_sect = next(sp_ for sp_ in body.xpath(".//w:pPr/w:sectPr")      # the diary section, carries the arabic footer
                          if sp_.find(qn("w:pgSz")).get(qn("w:orient")) == "landscape")
    for fr in landscape_sect.findall(qn("w:footerReference")):
        sp.insert(0, copy.deepcopy(fr))
    pg = OxmlElement("w:pgNumType"); pg.set(qn("w:fmt"), "decimal"); pg.set(qn("w:start"), "1")
    old_pg = sp.find(qn("w:pgNumType"))
    if old_pg is not None:
        sp.remove(old_pg)
    cols = sp.find(qn("w:cols"))
    (cols.addprevious if cols is not None else sp.append)(pg)   # schema order: ... pgMar, pgNumType, cols ...
    sect_holder._p.get_or_add_pPr().append(sp)
    w._place(sect_holder._p)
    w.heading("2. INTERNSHIP DIARY", 1)

    # diary table
    for i, (dates, planned, done) in enumerate(DIARY, start=1):
        row = diary.rows[i]
        c_dates, c_plan, c_done = row.cells[1], row.cells[2], row.cells[3]
        c_dates.paragraphs[0].style = "Table"
        c_dates.paragraphs[0].add_run(dates)
        p0 = c_plan.paragraphs[0]; p0.style = "Table"
        for k, item in enumerate(planned):
            p = p0 if k == 0 else c_plan.add_paragraph(style="Table")
            p.add_run("– " + item)
        nid = new_num(doc, DIARY_ABSTRACT)
        template_p = c_done.paragraphs[0]
        for k, item in enumerate(done):
            if k == 0:
                p = template_p
            else:
                new = copy.deepcopy(template_p._p)
                for r in new.findall(qn("w:r")):
                    new.remove(r)
                c_done._tc.append(new)
                p = c_done.paragraphs[-1]
            p._p.pPr.numPr.numId.val = int(nid)
            p.add_run(item)
    repeat_header(diary)

    # 3. Summary
    # the headings themselves, not the table-of-contents entries with the same text
    heads = [p for p in doc.paragraphs if p.style.name == "Heading 1"]
    h4 = next(p for p in heads if p.text.strip().startswith("4. CONCLUSIONS"))
    h5 = next(p for p in heads if p.text.strip().startswith("5. SUBMITTED"))
    w.anchor = h4._p
    w.heading("3.1. Project description", 2); w.blocks(PROJECT_DESCRIPTION)
    w.heading("3.2. Internee role and responsibilities", 2); w.blocks(ROLE)
    w.heading("3.3. Tools and technologies", 2); w.blocks(TOOLS)
    w.heading("3.4. Planned and actual outcomes", 2); w.blocks(OUTCOMES)

    # 4. Conclusions
    h4.paragraph_format.page_break_before = True
    w.anchor = h5._p
    w.heading("4.1. General considerations", 2)
    w.para("The internship achieved its main aim: a complete, tested prototype of an intelligent driver safety monitoring system was built and evaluated, and the results were documented in the master's thesis. The sections below summarise what I learned, which difficulties appeared and how they were solved, and what did not go as planned.")
    w.heading("4.1.1. Key learnings", 3); w.blocks(LEARNINGS)
    w.heading("4.1.2. Challenges and their solutions", 3); w.blocks(CHALLENGES)
    w.heading("4.1.3. What did not go as planned", 3); w.blocks(NOT_AS_PLANNED)
    w.heading("4.2. Personal implications and professional growth", 2); w.blocks(GROWTH)

    # 5. Artifacts
    h5.paragraph_format.page_break_before = True
    w.anchor = body.findall(qn("w:sectPr"))[-1]
    w.blocks(ARTIFACTS)

    # refresh the table of contents when Word opens the document
    add_update_fields(doc.settings.element)
    doc.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
