// Builds presentation/DriverGuard_Defense.pptx  —  run: node build_deck.js
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa6");

const ROOT = path.resolve(__dirname, "..");
const FIG = (p) => path.join(ROOT, p);
const OUT = path.join(__dirname, "DriverGuard_Defense.pptx");
const SKILL = process.env.PPTX_SKILL_DIR;

const THEME = {
  name: "DriverGuard",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "0F172A", lt1: "FFFFFF", dk2: "334155", lt2: "F1F5F9",
    accent1: "F59E0B", accent2: "0EA5A4", accent3: "0CA30C", accent4: "FAB219",
    accent5: "EC835A", accent6: "D03B3B", hlink: "0EA5A4", folHlink: "0B7C7B",
  },
};
const HEX = { navy: "0F172A", slate: "334155", muted: "64748B", line: "E2E8F0", tint: "F1F5F9",
              amber: "F59E0B", teal: "0EA5A4", white: "FFFFFF", good: "0CA30C", warning: "FAB219",
              serious: "EC835A", critical: "D03B3B", navy2: "1E293B" };

async function icon(Comp, color, size = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: `#${color}`, size: String(size) }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

async function main() {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  pres.title = "Intelligent Safety Monitoring System for Drivers using IoT and AI";
  pres.subject = "Master's thesis defense";
  const C = pres.SchemeColor;

  // ---------------------------------------------------------------- layouts
  pres.defineSlideMaster({
    title: "Dark", background: { color: HEX.navy },
    objects: [],
  });
  pres.defineSlideMaster({
    title: "Content", background: { color: HEX.white },
    margin: [0.4, 0.5, 0.45, 0.5],
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9.0, h: 0.62, fontSize: 26, bold: true,
                                  color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
      { text: { text: "DriverGuard  ·  Intelligent driver safety monitoring", options: { x: 0.5, y: 5.2, w: 6, h: 0.25,
                fontSize: 9, color: HEX.muted, margin: 0 } } },
    ],
    slideNumber: { x: 9.1, y: 5.2, w: 0.4, h: 0.25, fontSize: 9, color: HEX.muted, align: "right" },
  });

  const I = {};
  const want = {
    shield: [fa.FaShieldHalved, HEX.amber], skull: [fa.FaRoad, HEX.amber], user: [fa.FaUserCheck, HEX.amber],
    bed: [fa.FaBed, HEX.amber], eye: [fa.FaEye, HEX.white], heart: [fa.FaHeartPulse, HEX.white],
    glass: [fa.FaWineGlass, HEX.white], crash: [fa.FaCarBurst, HEX.white], gps: [fa.FaLocationDot, HEX.white],
    brain: [fa.FaBrain, HEX.white], chip: [fa.FaMicrochip, HEX.white], wave: [fa.FaTowerBroadcast, HEX.white],
    chart: [fa.FaChartLine, HEX.white], lock: [fa.FaLock, HEX.white], bolt: [fa.FaBolt, HEX.white],
    face: [fa.FaFaceSmile, HEX.white], ruler: [fa.FaRulerCombined, HEX.white], merge: [fa.FaCodeMerge, HEX.white],
    search: [fa.FaMagnifyingGlass, HEX.white], sitemap: [fa.FaSitemap, HEX.white], flask: [fa.FaFlask, HEX.white],
    target: [fa.FaBullseye, HEX.amber], mobile: [fa.FaMobileScreen, HEX.white], bell: [fa.FaBell, HEX.white],
    map: [fa.FaMapLocationDot, HEX.white], db: [fa.FaDatabase, HEX.white], warn: [fa.FaTriangleExclamation, HEX.amber],
    check: [fa.FaCircleCheck, HEX.white], coins: [fa.FaCoins, HEX.white], arrow: [fa.FaArrowRight, HEX.muted],
    plug: [fa.FaMicrochip, HEX.amber], camera: [fa.FaCamera, HEX.white],
  };
  for (const [k, [comp, col]] of Object.entries(want)) I[k] = await icon(comp, col);

  // icon in a rounded tile — the deck's visual motif
  function tile(slide, key, x, y, s = 0.5, fill = HEX.navy) {
    slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: s, h: s, rectRadius: 0.12, fill: { color: fill }, line: { color: fill } });
    const p = s * 0.26;
    slide.addImage({ data: I[key], x: x + p, y: y + p, w: s - 2 * p, h: s - 2 * p });
  }
  const T = (slide, text, opts) => slide.addText(text, { isTextBox: true, margin: 0, fontFace: THEME.bodyFontFace, ...opts });

  // ================================================================ 1. Title
  pres.addSection({ title: "Introduction" });
  let s = pres.addSlide({ masterName: "Dark", sectionTitle: "Introduction" });
  T(s, "MASTER'S THESIS  ·  DATA SCIENCE", { x: 0.6, y: 0.75, w: 5.4, h: 0.3, fontSize: 11, bold: true, color: HEX.amber, charSpacing: 2 });
  T(s, "Intelligent Safety Monitoring System for Drivers using IoT and AI", { x: 0.6, y: 1.15, w: 5.1, h: 1.75,
    fontSize: 30, bold: true, color: HEX.white, fontFace: THEME.headFontFace, valign: "top" });
  T(s, "DriverGuard — real-time detection of drowsiness, distraction, alcohol and crashes", { x: 0.6, y: 3.0, w: 5.0, h: 0.6,
    fontSize: 14, color: "CBD5E1", valign: "top" });
  T(s, [{ text: "Student: ", options: { color: "94A3B8" } }, { text: "Aziz Kuchkarov Shuxratovich", options: { color: HEX.white, breakLine: true } },
        { text: "Supervisor: ", options: { color: "94A3B8" } }, { text: "[Academic degree, full name]", options: { color: HEX.white, breakLine: true } },
        { text: "IT Park University (ITPU)  ·  Tashkent 2026", options: { color: "94A3B8" } }],
    { x: 0.6, y: 4.05, w: 5.0, h: 0.95, fontSize: 11, valign: "top", paraSpaceAfter: 3 });
  s.addImage({ path: FIG("presentation/assets/dashboard.png"), x: 5.95, y: 0.95, w: 3.75, h: 3.75 * 1000 / 1600,
               rounding: false, shadow: { type: "outer", blur: 12, offset: 4, angle: 90, color: "000000", opacity: 0.45 } });
  T(s, "Live monitoring dashboard of the prototype", { x: 5.95, y: 3.4, w: 3.75, h: 0.3, fontSize: 9, color: "94A3B8", italic: true });
  s.addNotes("Good morning. My thesis is an intelligent safety monitoring system for drivers that combines artificial intelligence and the Internet of Things. The prototype, called DriverGuard, watches the driver through a camera, reads IoT sensors, decides the risk level in real time, warns the driver and notifies relatives with the GPS location in an emergency.");

  // ================================================================ 2. Problem
  s = pres.addSlide({ masterName: "Content", sectionTitle: "Introduction" });
  s.addText("The driver is the weakest link in road safety", { placeholder: "title" });
  const stats = [
    ["1.19 M", "people die on the world's roads every year", "WHO, Global Status Report on Road Safety 2023"],
    ["94 %", "of crashes have a driver-related critical reason", "NHTSA, Crash Causation Survey, 2015"],
    ["9.5 %", "of all crashes involve a drowsy driver", "AAA Foundation, naturalistic driving study, 2018"],
  ];
  stats.forEach(([n, label, src], i) => {
    const x = 0.5 + i * 3.08;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.2, w: 2.85, h: 2.15, rectRadius: 0.1, fill: { color: HEX.tint }, line: { color: HEX.tint } });
    T(s, n, { x: x + 0.25, y: 1.4, w: 2.4, h: 0.85, fontSize: 44, bold: true, color: i === 2 ? HEX.critical : HEX.navy, fontFace: THEME.headFontFace });
    T(s, label, { x: x + 0.25, y: 2.27, w: 2.4, h: 0.6, fontSize: 14, color: HEX.slate, valign: "top" });
    T(s, src, { x: x + 0.25, y: 2.95, w: 2.45, h: 0.3, fontSize: 9, color: HEX.muted, italic: true });
  });
  tile(s, "warn", 0.5, 3.75, 0.55, HEX.navy);
  T(s, [{ text: "Gap: ", options: { bold: true, color: HEX.navy } },
        { text: "existing driver monitoring is built only into new, expensive cars, usually detects one state, and rarely informs anyone outside the vehicle.", options: { color: HEX.slate } }],
    { x: 1.25, y: 3.72, w: 8.25, h: 0.62, fontSize: 14, valign: "middle" });
  T(s, "A low-cost system for any vehicle that combines camera AI with IoT sensors and remote alerts is needed.",
    { x: 1.25, y: 4.42, w: 8.25, h: 0.45, fontSize: 14, bold: true, color: HEX.navy, valign: "middle" });
  s.addNotes("Road crashes kill about 1.19 million people a year. In about 94 percent of crashes the critical reason is the driver, and drowsiness alone is involved in almost one in ten. Existing systems are built into expensive new cars, usually detect only one state and rarely notify anyone outside the car. That is the gap my work addresses.");

  // ================================================================ 3. Aim & objectives
  s = pres.addSlide({ masterName: "Content", sectionTitle: "Introduction" });
  s.addText("Aim and objectives", { placeholder: "title" });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y: 1.2, w: 3.6, h: 3.7, rectRadius: 0.12, fill: { color: HEX.navy }, line: { color: HEX.navy } });
  s.addImage({ data: I.target, x: 0.8, y: 1.5, w: 0.5, h: 0.5 });
  T(s, "AIM", { x: 0.8, y: 2.2, w: 3.0, h: 0.3, fontSize: 12, bold: true, color: HEX.amber, charSpacing: 2 });
  T(s, "Design and build a system that detects dangerous driver states in real time with AI and delivers alerts through IoT technologies.",
    { x: 0.8, y: 2.55, w: 3.05, h: 1.25, fontSize: 16, color: HEX.white, valign: "top" });
  T(s, [{ text: "Object: ", options: { bold: true, color: HEX.amber } },
        { text: "monitoring of the driver's state", options: { color: "CBD5E1", breakLine: true } },
        { text: "Subject: ", options: { bold: true, color: HEX.amber } },
        { text: "AI and IoT methods for detecting dangerous states", options: { color: "CBD5E1" } }],
    { x: 0.8, y: 3.95, w: 3.05, h: 0.8, fontSize: 12, valign: "top", paraSpaceAfter: 4 });
  const objectives = [
    ["search", "Analyse", "causes of driver-related crashes and existing monitoring systems"],
    ["sitemap", "Design", "an IoT architecture with edge AI, MQTT messaging and four risk levels"],
    ["brain", "Build", "an eye-state CNN, the real-time vision pipeline, sensor simulator and dashboard"],
    ["flask", "Evaluate", "accuracy, speed and false alarms in a guided real-time experiment"],
  ];
  objectives.forEach(([ic, verb, txt], i) => {
    const y = 1.2 + i * 0.95;
    tile(s, ic, 4.5, y + 0.05, 0.6, HEX.teal);
    T(s, verb, { x: 5.3, y, w: 4.2, h: 0.32, fontSize: 16, bold: true, color: HEX.navy });
    T(s, txt, { x: 5.3, y: y + 0.32, w: 4.2, h: 0.5, fontSize: 13, color: HEX.slate, valign: "top" });
  });
  s.addNotes("The aim was to design and build a system that detects dangerous driver states in real time with AI and delivers alerts through IoT. The four objectives were: analyse the problem and existing systems, design the architecture, build the AI model and prototype, and evaluate it experimentally.");

  // ================================================================ 4. Solution
  pres.addSection({ title: "Solution" });
  s = pres.addSlide({ masterName: "Content", sectionTitle: "Solution" });
  s.addText("Camera AI and IoT sensors feed one risk decision", { placeholder: "title" });
  T(s, "WHAT IT SENSES", { x: 0.5, y: 1.1, w: 4, h: 0.3, fontSize: 11, bold: true, color: HEX.muted, charSpacing: 2 });
  const inputs = [
    ["eye", "Camera + AI", "eye closure, drowsiness, yawning, looking away"],
    ["heart", "MAX30102", "heart rate"],
    ["glass", "MQ-3", "alcohol vapour"],
    ["crash", "MPU-6050", "crash > 4 g"],
    ["gps", "NEO-6M GPS", "location for emergency messages"],
  ];
  inputs.forEach(([ic, name, what], i) => {
    const y = 1.48 + i * 0.7;
    tile(s, ic, 0.5, y, 0.52, HEX.navy);
    T(s, name, { x: 1.2, y: y - 0.02, w: 3.3, h: 0.28, fontSize: 14, bold: true, color: HEX.navy });
    T(s, what, { x: 1.2, y: y + 0.26, w: 3.3, h: 0.26, fontSize: 12, color: HEX.slate });
  });
  T(s, "HOW IT REACTS", { x: 5.2, y: 1.1, w: 4, h: 0.3, fontSize: 11, bold: true, color: HEX.muted, charSpacing: 2 });
  const levels = [
    [HEX.good, "0", "Normal", "monitoring continues"],
    [HEX.warning, "1", "Warning", "beep and on-screen warning to the driver"],
    [HEX.serious, "2", "Danger", "continuous alarm + Telegram to a contact"],
    [HEX.critical, "3", "Emergency", "Telegram with the GPS location"],
  ];
  levels.forEach(([col, n, name, what], i) => {
    const y = 1.48 + i * 0.86;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 5.2, y, w: 4.3, h: 0.72, rectRadius: 0.1, fill: { color: HEX.tint }, line: { color: HEX.tint } });
    s.addShape(pres.shapes.OVAL, { x: 5.35, y: y + 0.13, w: 0.46, h: 0.46, fill: { color: col }, line: { color: col } });
    T(s, n, { x: 5.35, y: y + 0.13, w: 0.46, h: 0.46, fontSize: 16, bold: true, color: HEX.white, align: "center", valign: "middle" });
    T(s, name, { x: 6.0, y: y + 0.08, w: 3.4, h: 0.3, fontSize: 15, bold: true, color: HEX.navy });
    T(s, what, { x: 6.0, y: y + 0.38, w: 3.4, h: 0.28, fontSize: 12, color: HEX.slate });
  });
  s.addNotes("The system combines five sources: the camera with AI, and four IoT sensors for heart rate, alcohol, acceleration and location. All of them feed one risk engine, which chooses one of four levels. Each level has its own response: from a short beep for the driver up to an emergency Telegram message with GPS coordinates.");

  // ================================================================ 5. Architecture
  s = pres.addSlide({ masterName: "Content", sectionTitle: "Solution" });
  s.addText("Edge-computing IoT architecture", { placeholder: "title" });
  s.addImage({ path: FIG("thesis/figures/fig2_1_architecture.png"), x: 0.5, y: 1.15, w: 6.15, h: 6.15 * 1630 / 2733 });
  const arch = [
    ["lock", "Video stays in the car", "only numbers and events are sent — privacy by design"],
    ["wave", "MQTT messaging", "lightweight publish/subscribe; alerts with guaranteed delivery (QoS 2)"],
    ["bolt", "4.4 MB per hour", "about 50× less traffic than streaming video"],
  ];
  arch.forEach(([ic, h, txt], i) => {
    const y = 1.2 + i * 1.22;
    tile(s, ic, 6.95, y, 0.5, HEX.teal);
    T(s, h, { x: 7.6, y: y - 0.02, w: 1.95, h: 0.32, fontSize: 14, bold: true, color: HEX.navy });
    T(s, txt, { x: 7.6, y: y + 0.32, w: 1.95, h: 0.8, fontSize: 11.5, color: HEX.slate, valign: "top" });
  });
  s.addNotes("The architecture has five layers: sensors, the in-vehicle edge unit, the MQTT network, the server and the users. The key decision is edge computing: video is processed inside the car, so it never leaves the vehicle. Only numbers and events are published through MQTT, which is about 4.4 megabytes per hour. The prototype runs on a laptop with a sensor simulator; the target hardware is a Raspberry Pi 5.");

  // ================================================================ 6. AI pipeline
  pres.addSection({ title: "Artificial intelligence" });
  s = pres.addSlide({ masterName: "Content", sectionTitle: "Artificial intelligence" });
  s.addText("Three AI layers decide on each frame in 13 ms", { placeholder: "title" });
  const steps = [
    ["face", "1  Face landmarks", "MediaPipe Face Landmarker — pretrained neural network", "478 points per face"],
    ["ruler", "2  Geometry", "EAR, MAR, PERCLOS, head pose (OpenCV solvePnP)", "eye & mouth opening"],
    ["brain", "3  Eye-state CNN", "MobileNetV2, transfer learning — trained in this work", "P(eyes closed)"],
    ["merge", "4  Fusion + rules", "personal calibration, risk engine with 4 levels", "decision & alert"],
  ];
  steps.forEach(([ic, h, txt, out], i) => {
    const x = 0.5 + i * 2.31;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.2, w: 2.05, h: 2.45, rectRadius: 0.1, fill: { color: i === 2 ? HEX.navy : HEX.tint }, line: { color: i === 2 ? HEX.navy : HEX.tint } });
    tile(s, ic, x + 0.2, 1.38, 0.5, i === 2 ? HEX.amber : HEX.navy);
    T(s, h, { x: x + 0.2, y: 2.0, w: 1.75, h: 0.32, fontSize: 14, bold: true, color: i === 2 ? HEX.white : HEX.navy });
    T(s, txt, { x: x + 0.2, y: 2.34, w: 1.75, h: 0.82, fontSize: 11.5, color: i === 2 ? "CBD5E1" : HEX.slate, valign: "top" });
    T(s, out, { x: x + 0.2, y: 3.2, w: 1.75, h: 0.3, fontSize: 11, bold: true, color: i === 2 ? HEX.amber : HEX.teal });
    if (i < 3) s.addImage({ data: I.arrow, x: x + 2.095, y: 2.32, w: 0.17, h: 0.17 });
  });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y: 3.95, w: 9.0, h: 1.0, rectRadius: 0.1, fill: { color: "FFF7E6" }, line: { color: "FDE3B0" } });
  T(s, [{ text: "Fusion rule:  ", options: { bold: true, color: HEX.navy } },
        { text: "eyes closed  =  EAR < T   OR   (CNN > 0.5  AND  EAR < 1.2·T)", options: { color: HEX.navy, fontFace: "Courier New", breakLine: true } },
        { text: "T = 0.7 × the driver's own open-eye EAR, measured in a 5-second calibration — the threshold adapts to every person.", options: { color: HEX.slate } }],
    { x: 0.75, y: 4.02, w: 8.6, h: 0.86, fontSize: 13, valign: "middle", paraSpaceAfter: 4 });
  s.addNotes("The AI works in three layers. First, Google's MediaPipe neural network finds 478 landmarks on the face. Second, from these points we compute geometric indicators: the eye aspect ratio, the mouth aspect ratio, PERCLOS and head pose. Third, a MobileNetV2 convolutional network that I trained classifies each eye as open or closed. A fusion rule combines the CNN with a personal threshold from a 5-second calibration, so if one method makes a mistake the other corrects it. No generative AI or language models are used.");

  // ================================================================ 7. CNN results
  s = pres.addSlide({ masterName: "Content", sectionTitle: "Artificial intelligence" });
  s.addText("Eye-state CNN generalises to people it has never seen", { placeholder: "title" });
  const cnn = [["89.2 %", "accuracy"], ["90.6 %", "F1-score (closed)"], ["0.951", "ROC AUC"], ["3.1 ms", "inference, two eyes"]];
  cnn.forEach(([n, l], i) => {
    const x = 0.5 + (i % 2) * 2.55, y = 1.2 + Math.floor(i / 2) * 1.45;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 2.35, h: 1.25, rectRadius: 0.1, fill: { color: HEX.tint }, line: { color: HEX.tint } });
    T(s, n, { x: x + 0.22, y: y + 0.15, w: 2.0, h: 0.65, fontSize: 32, bold: true, color: HEX.navy });
    T(s, l, { x: x + 0.22, y: y + 0.8, w: 2.0, h: 0.3, fontSize: 13, color: HEX.slate });
  });
  T(s, [{ text: "MRL Eye Dataset: ", options: { bold: true, color: HEX.navy } },
        { text: "84,898 infrared images of 37 people, split by person 25 / 5 / 7 — the test people were never seen in training. Model: 411 k parameters, 4.7 MB, trained in 6 min on a laptop CPU.", options: { color: HEX.slate } }],
    { x: 0.5, y: 4.15, w: 4.95, h: 0.85, fontSize: 12, valign: "top" });
  s.addImage({ path: FIG("thesis/figures/fig3_5_confusion_matrix.png"), x: 5.85, y: 1.12, w: 3.55, h: 3.55 * 800 / 900 });
  T(s, "Confusion matrix on the test set (7,926 images)", { x: 5.85, y: 4.35, w: 3.6, h: 0.3, fontSize: 10, color: HEX.muted, italic: true, align: "center" });
  s.addNotes("The eye-state CNN was trained on the MRL Eye Dataset with almost 85 thousand images of 37 people. I split the data by person, so the seven test people were never seen during training — the hardest kind of test. The model reached 89 percent accuracy, an F1-score of 90.6 percent and an AUC of 0.95, and it needs only 3 milliseconds per pair of eyes. It is small enough for a Raspberry Pi.");

  // ================================================================ 8. Real-time experiment
  pres.addSection({ title: "Results" });
  s = pres.addSlide({ masterName: "Content", sectionTitle: "Results" });
  s.addText("Real-time experiment: every eye closure detected", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [
    { name: "Pilot run", labels: ["Eye closure 2.5 s", "Eye closure 4.5 s", "Yawning", "Looking away"], values: [100, 40, 0, 67] },
    { name: "Final system", labels: ["Eye closure 2.5 s", "Eye closure 4.5 s", "Yawning", "Looking away"], values: [100, 100, 67, 83] },
  ], {
    x: 0.4, y: 1.1, w: 5.6, h: 3.75, barDir: "col", barGrouping: "clustered", barGapWidthPct: 60,
    chartColors: ["CBD5E1", HEX.teal], showLegend: true, legendPos: "t", legendFontSize: 11, legendColor: HEX.slate, legendFontFace: "+mn-lt",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 10, dataLabelColor: HEX.slate, dataLabelFontFace: "+mn-lt",
    dataLabelFormatCode: '0"%"',
    valAxisMaxVal: 110, valAxisMinVal: 0, valAxisMajorUnit: 25, valAxisHidden: true, valGridLine: { style: "none" },
    catAxisLabelColor: HEX.slate, catAxisLabelFontSize: 11, catAxisLabelFontFace: "+mn-lt", catGridLine: { style: "none" },
    catAxisLineShow: true, catAxisLineColor: "CBD5E1",
    showTitle: true, title: "Detection rate per test, %", titleFontSize: 12, titleColor: HEX.navy, titleFontFace: "+mn-lt",
  });
  const rt = [["10 / 10", "eye-closure trials detected"], ["≤ 35 ms", "alert after the threshold — one frame"],
              ["25.6 FPS", "13 ms per frame on a laptop"], ["0", "false alarms in normal driving (17 blinks)"]];
  rt.forEach(([n, l], i) => {
    const y = 1.15 + i * 0.93;
    T(s, n, { x: 6.35, y, w: 3.15, h: 0.5, fontSize: 26, bold: true, color: i === 0 ? HEX.teal : HEX.navy });
    T(s, l, { x: 6.35, y: y + 0.48, w: 3.15, h: 0.32, fontSize: 12, color: HEX.slate });
  });
  T(s, "Final: main experiment, 19 guided trials; looking away after fixing face loss in profile view. Missed trials: action shorter than the threshold.",
    { x: 0.5, y: 4.88, w: 9.0, h: 0.28, fontSize: 9, color: HEX.muted, italic: true });
  s.addNotes("I evaluated the system in a guided experiment with voice instructions. A pilot run revealed three weaknesses — for example, the look-away timer stopped when the face turned into profile — and I fixed them. In the final system all ten eye closures were detected, the alert came within one video frame after the threshold, the system ran at 25 frames per second, and there were no false alarms during a minute of normal driving with 17 natural blinks. The remaining misses were trials where the action was shorter than the threshold. The limitation is one participant indoors; tests in a real vehicle are future work.");

  // ================================================================ 9. Dashboard
  s = pres.addSlide({ masterName: "Content", sectionTitle: "Results" });
  s.addText("DriverGuard dashboard: the whole picture live", { placeholder: "title" });
  s.addImage({ path: FIG("presentation/assets/dashboard.png"), x: 0.5, y: 1.1, w: 5.9, h: 5.9 * 1000 / 1600,
               shadow: { type: "outer", blur: 8, offset: 2, angle: 90, color: "000000", opacity: 0.25 } });
  const dash = [
    ["bolt", "Live via WebSocket", "under 1 ms from broker to browser"],
    ["bell", "Risk level and alerts", "pop-ups, events, Telegram status"],
    ["chart", "Synchronised telemetry", "EAR, PERCLOS, pulse, alcohol"],
    ["map", "Route on the map", "marker coloured by risk level"],
    ["mobile", "Any screen", "phone layout, light and dark theme"],
  ];
  dash.forEach(([ic, h, txt], i) => {
    const y = 1.12 + i * 0.75;
    tile(s, ic, 6.75, y, 0.46, HEX.navy);
    T(s, h, { x: 7.35, y: y - 0.03, w: 2.2, h: 0.28, fontSize: 13, bold: true, color: HEX.navy });
    T(s, txt, { x: 7.35, y: y + 0.24, w: 2.2, h: 0.28, fontSize: 11, color: HEX.slate });
  });
  T(s, "Built with FastAPI, ECharts and Leaflet; works offline except map tiles.", { x: 0.5, y: 4.88, w: 9.0, h: 0.28, fontSize: 9, color: HEX.muted, italic: true });
  s.addNotes("This is the monitoring dashboard for a dispatcher or a relative. It receives data live over a WebSocket in under a millisecond. It shows the risk level and its reasons, the driver state, six key indicators, synchronised telemetry charts with the thresholds, the route on a map and the event history. Here it shows an emergency after a simulated crash. It also works on a phone. I can show it live after the presentation.");

  // ================================================================ 10. Conclusion
  pres.addSection({ title: "Conclusion" });
  s = pres.addSlide({ masterName: "Dark", sectionTitle: "Conclusion" });
  T(s, "Conclusion", { x: 0.6, y: 0.45, w: 8.8, h: 0.6, fontSize: 30, bold: true, color: HEX.white, fontFace: THEME.headFontFace });
  const res = [
    ["check", "Working prototype", "edge AI + IoT + alerts + dashboard"],
    ["brain", "89.2 % CNN accuracy", "on people never seen in training"],
    ["bolt", "Real time", "25.6 FPS, alert within one frame"],
    ["coins", "≈ 184 USD", "per vehicle, open-source software"],
  ];
  res.forEach(([ic, h, txt], i) => {
    const x = 0.6 + i * 2.25;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.35, w: 2.05, h: 1.75, rectRadius: 0.1, fill: { color: HEX.navy2 }, line: { color: "334155" } });
    tile(s, ic, x + 0.2, 1.55, 0.5, HEX.teal);
    T(s, h, { x: x + 0.2, y: 2.2, w: 1.7, h: 0.35, fontSize: 14, bold: true, color: HEX.white });
    T(s, txt, { x: x + 0.2, y: 2.55, w: 1.7, h: 0.5, fontSize: 11, color: "CBD5E1", valign: "top" });
  });
  T(s, [{ text: "Next steps:  ", options: { bold: true, color: HEX.amber } },
        { text: "Raspberry Pi with real sensors and an infrared camera · tests in a moving vehicle with more drivers · mobile app for relatives", options: { color: "CBD5E1" } }],
    { x: 0.6, y: 3.4, w: 8.8, h: 0.6, fontSize: 13, valign: "top" });
  T(s, "Thank you!  Questions are welcome.", { x: 0.6, y: 4.3, w: 6.5, h: 0.5, fontSize: 22, bold: true, color: HEX.white });
  T(s, "github.com/azizkuchkarov/Diploma-work", { x: 0.6, y: 4.8, w: 6.5, h: 0.3, fontSize: 11, color: HEX.teal });
  s.addNotes("To conclude: I built a working prototype that combines edge AI, IoT sensors, multi-level alerts and a live dashboard. The CNN reaches 89 percent accuracy on unseen people, the system runs in real time and raises an alert within one frame, and the hardware costs about 184 dollars per vehicle with fully open-source software. The next steps are a Raspberry Pi version with real sensors and tests in a moving vehicle. Thank you for your attention, I am happy to answer your questions.");

  await pres.writeFile({ fileName: OUT });
  if (SKILL) {
    const { applyTheme } = require(path.join(SKILL, "scripts/apply_theme.js"));
    await applyTheme(OUT, THEME);
  }
  console.log("saved", OUT);
}

main().catch((e) => { console.error(e); process.exit(1); });
