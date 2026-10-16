/* DriverGuard dashboard: live data over WebSocket, history over REST. */
"use strict";

const LEVELS = {
  0: { name: "Normal", icon: "i-check", caption: "Driver is alert, all sensors are within limits" },
  1: { name: "Warning", icon: "i-warn", caption: "Local sound and screen warning to the driver" },
  2: { name: "Danger", icon: "i-danger", caption: "Continuous alarm · Telegram notification to the contact person" },
  3: { name: "Emergency", icon: "i-siren", caption: "Emergency message with GPS location sent" },
};
const DRIVER_STATES = {
  ALERT: { name: "Alert", icon: "i-eye", level: 0 },
  EYES_CLOSED: { name: "Eyes closed", icon: "i-eye-off", level: 1 },
  YAWNING: { name: "Yawning", icon: "i-moon-z", level: 1 },
  LOOKING_AWAY: { name: "Looking away", icon: "i-warn", level: 1 },
  FACE_NOT_VISIBLE: { name: "Face not visible", icon: "i-eye-off", level: 1 },
  CALIBRATING: { name: "Calibrating", icon: "i-target", level: -1 },
};
const KEEP_MS = 16 * 60 * 1000;     // buffers keep the largest selectable range
const OFFLINE_MS = 5000;

const S = {
  cfg: null, vid: null, rangeMin: 5, evFilter: 0, view: "chart",
  sensors: [], vision: [], risk: [], events: [], route: [],
  latest: { sensors: null, vision: null, risk: null },
  lastSeen: 0, level: -1, levelSince: null, dirty: true,
  charts: {}, map: null, routeLine: null, marker: null, ws: null, wsRetry: 0,
};

// ------------------------------------------------------------------ helpers
const $ = (sel) => document.querySelector(sel);
const cssVar = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const pad = (n) => String(n).padStart(2, "0");
const hhmmss = (ms) => { const d = new Date(ms); return `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`; };
const when = (ms) => {
  const d = new Date(ms), today = new Date();
  return d.toDateString() === today.toDateString() ? hhmmss(ms)
    : `${d.toLocaleDateString(undefined, { day: "numeric", month: "short" })}, ${hhmmss(ms)}`;
};
const human = (t) => (t || "").toLowerCase().replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase());
const icon = (id, cls = "icon") => `<svg class="${cls}"><use href="#${id}"/></svg>`;
const num = (v, d = 0) => {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  const s = Number(v).toFixed(d);
  return /^-0(\.0+)?$/.test(s) ? s.slice(1) : s;   // no "-0"
};
const gOf = (a) => (a ? Math.sqrt((a.x || 0) ** 2 + (a.y || 0) ** 2 + (a.z || 0) ** 2) : null);
const T = () => S.cfg.thresholds;
async function api(path, opts) {
  const r = await fetch(path, opts);
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText);
  return r.json();
}
function escapeHtml(s) { return String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }

function sensorRow(m) {
  const a = m.accel_g || { x: m.accel_x, y: m.accel_y, z: m.accel_z };
  const g = m.gps || { lat: m.lat, lon: m.lon, speed_kmh: m.speed };
  return { t: m.ts * 1000, hr: m.heart_rate, alc: m.alcohol_mg_l ?? m.alcohol, g: gOf(a), speed: g.speed_kmh,
           lat: g.lat, lon: g.lon, scenario: m.scenario };
}
function visionRow(m) {
  return { t: m.ts * 1000, ear: m.face_found === false ? null : m.ear, perclos: m.perclos, state: m.state,
           pc: m.p_closed, thr: m.ear_threshold };
}
function trim(arr) { const lim = Date.now() - KEEP_MS; let i = 0; while (i < arr.length && arr[i].t < lim) i++; if (i) arr.splice(0, i); }

// ------------------------------------------------------------------ risk card
function renderRisk(r) {
  const card = $("#risk-card");
  const online = Date.now() - S.lastSeen < OFFLINE_MS;
  const level = online && r ? r.level : -1;
  if (level !== S.level) { S.level = level; S.levelSince = Date.now(); }
  card.dataset.level = level;
  document.querySelectorAll(".level-scale span").forEach((s) => s.classList.toggle("on", Number(s.dataset.l) === level));
  if (level < 0) {
    $("#risk-number").textContent = "–";
    $("#risk-name").textContent = S.lastSeen ? "Vehicle unit offline" : "No data";
    $("#risk-caption").textContent = S.lastSeen ? `Last update at ${hhmmss(S.lastSeen)}` : "Waiting for the in-vehicle unit";
    $("#risk-icon use").setAttribute("href", "#i-target");
    $("#risk-reasons").innerHTML = "";
    $("#risk-since").textContent = "";
    if (S.marker) S.marker.setStyle({ fillColor: cssVar("--muted") });
    return;
  }
  const L = LEVELS[level];
  $("#risk-number").textContent = level;
  $("#risk-name").textContent = L.name;
  $("#risk-caption").textContent = L.caption;
  $("#risk-icon use").setAttribute("href", `#${L.icon}`);
  const reasons = (r.reasons || []).slice(0, 4);
  $("#risk-reasons").innerHTML = reasons.length
    ? reasons.map((x) => `<li data-level="${x.level}">${icon(LEVELS[x.level].icon)}<span>${escapeHtml(x.message)}</span><span class="rtype">${escapeHtml(human(x.type))}</span></li>`).join("")
    : `<li class="calm">${icon("i-check")}<span>No active risk factors</span></li>`;
  if (S.marker) S.marker.setStyle({ fillColor: statusColor(level) });
}
function statusColor(level) { return cssVar(["--good", "--warning", "--serious", "--critical"][level] || "--muted"); }

// ------------------------------------------------------------------ driver card
function setMeter(id, value, max, ticks, levelOf, text) {
  const m = $(id);
  m.querySelector(".meter-val").textContent = text;
  const fill = m.querySelector(".fill");
  fill.style.width = `${Math.min(100, Math.max(0, (value / max) * 100))}%`;
  m.dataset.level = levelOf(value);
  m.querySelectorAll(".tick").forEach((tk, i) => { if (ticks[i] !== undefined) tk.style.left = `${(ticks[i] / max) * 100}%`; });
}
function renderDriver(v) {
  const card = $(".driver-card");
  if (!v) return;
  let ds = DRIVER_STATES[v.state] || DRIVER_STATES.ALERT;
  let level = ds.level;
  if (v.state === "EYES_CLOSED" && v.closed_s > T().closed_danger_s) level = 2;
  card.dataset.level = level;
  $("#driver-state").textContent = ds.name;
  $("#driver-icon use").setAttribute("href", `#${ds.icon}`);
  const face = v.face_found ? `face detected · CNN P(closed) ${v.p_closed == null ? "—" : num(v.p_closed, 2)}` : "no face in frame";
  $("#driver-detail").textContent = `${face} · yaw ${num(v.yaw)}° pitch ${num(v.pitch)}°`;
  const calib = $("#calib");
  calib.textContent = v.calibrated ? `Calibrated · EAR thr ${num(v.ear_threshold, 3)}` : "Calibrating…";
  calib.classList.toggle("ok", !!v.calibrated);
  const t = T();
  setMeter("#m-closed", v.closed_s || 0, 4.5, [t.closed_warning_s, t.closed_danger_s],
    (x) => (x > t.closed_danger_s ? 2 : x > t.closed_warning_s ? 1 : 0), `${num(v.closed_s || 0, 1)} s`);
  setMeter("#m-away", v.look_away_s || 0, 5, [t.look_away_s], (x) => (x > t.look_away_s ? 1 : 0), `${num(v.look_away_s || 0, 1)} s`);
  setMeter("#m-perclos", v.perclos ?? 0, 0.45, [t.perclos_warning, t.perclos_danger],
    (x) => (x > t.perclos_danger ? 2 : x > t.perclos_warning ? 1 : 0), v.perclos == null ? "collecting…" : `${num(v.perclos * 100, 1)} %`);
  setMeter("#m-yawns", v.yawns_recent || 0, 5, [t.yawns_warning], (x) => (x >= t.yawns_warning ? 1 : 0), `${v.yawns_recent || 0}`);
}

// ------------------------------------------------------------------ vehicle card + tiles
function renderVehicle(m) {
  if (!m) return;
  const r = sensorRow(m);
  $("#speed").textContent = num(r.speed);
  $("#coords").textContent = r.lat != null ? `${num(r.lat, 5)}° N · ${num(r.lon, 5)}° E` : "—";
  $("#scenario-badge").textContent = r.scenario ? `Scenario: ${human(r.scenario)}` : "–";
  document.querySelectorAll("#sim button").forEach((b) => b.classList.toggle("active", b.dataset.s === r.scenario));
}
function setTile(id, value, digits, level, note) {
  const tile = $(id);
  tile.querySelector(".tile-val b").textContent = num(value, digits);
  tile.dataset.level = level;
  if (note !== undefined) tile.querySelector(".tile-note").innerHTML = note;
}
function flag(text) { return `<span class="flag">${text}</span>`; }
function renderTiles() {
  const t = T(), s = S.latest.sensors ? sensorRow(S.latest.sensors) : null, v = S.latest.vision;
  if (v) {
    const thr = v.ear_threshold || t.ear_default;
    const closed = v.face_found && v.ear < thr;
    setTile("#t-ear", v.face_found ? v.ear : null, 3, closed ? 1 : 0, closed ? flag("below threshold") : `threshold ${num(thr, 3)}`);
    const pc = v.perclos;
    setTile("#t-perclos", pc == null ? null : pc * 100, 1, pc > t.perclos_danger ? 2 : pc > t.perclos_warning ? 1 : 0,
      pc > t.perclos_danger ? flag("severe drowsiness") : pc > t.perclos_warning ? flag("drowsiness") : pc == null ? "collecting 30 s…" : "warning &gt; 15 %");
  }
  if (s) {
    const hrLvl = s.hr < t.hr_critical_low || s.hr > t.hr_critical_high ? 3 : s.hr < t.hr_low || s.hr > t.hr_high ? 1 : 0;
    setTile("#t-hr", s.hr, 0, hrLvl, hrLvl === 3 ? flag("critical") : hrLvl ? flag("abnormal") : `normal ${t.hr_low}–${t.hr_high}`);
    setTile("#t-alc", s.alc, 2, s.alc > t.alcohol ? 2 : 0, s.alc > t.alcohol ? flag("above limit") : `limit ${t.alcohol}`);
    setTile("#t-speed", s.speed, 0, 0);
    const recentMaxG = Math.max(0, ...S.sensors.filter((x) => x.t > Date.now() - 30000).map((x) => x.g || 0));
    setTile("#t-g", s.g, 2, recentMaxG > t.crash_g ? 3 : 0, recentMaxG > t.crash_g ? flag(`impact ${num(recentMaxG, 1)} g`) : `crash &gt; ${t.crash_g} g`);
  }
  spark("#t-ear", S.vision, "ear"); spark("#t-perclos", S.vision, "perclos");
  spark("#t-hr", S.sensors, "hr"); spark("#t-alc", S.sensors, "alc");
  spark("#t-speed", S.sensors, "speed"); spark("#t-g", S.sensors, "g");
}
function spark(id, arr, key) {
  const svg = $(`${id} .spark`), since = Date.now() - 90000;
  const pts = arr.filter((r) => r.t >= since && r[key] != null);
  if (pts.length < 2) { svg.innerHTML = ""; return; }
  const vals = pts.map((p) => p[key]);
  let lo = Math.min(...vals), hi = Math.max(...vals);
  if (hi - lo < 1e-6) { lo -= 1; hi += 1; }
  const x = (t) => ((t - since) / 90000) * 100, y = (v) => 30 - ((v - lo) / (hi - lo)) * 26 - 2;
  const line = pts.map((p, i) => `${i ? "L" : "M"}${x(p.t).toFixed(2)},${y(p[key]).toFixed(2)}`).join("");
  svg.setAttribute("viewBox", "0 0 100 30");
  svg.innerHTML = `<path class="area" d="${line}L${x(pts.at(-1).t).toFixed(2)},30L${x(pts[0].t).toFixed(2)},30Z"/>` +
                  `<path class="line" vector-effect="non-scaling-stroke" d="${line}"/>`;
}

// ------------------------------------------------------------------ charts
const CHARTS = [
  { id: "c-ear", src: "vision", key: "ear", min: 0, max: 0.45, digits: 3,
    lines: () => [{ v: (S.latest.vision && S.latest.vision.ear_threshold) || T().ear_default, label: "threshold", c: "--text-2" }] },
  { id: "c-perclos", src: "vision", key: "perclos", scale: 100, min: 0, max: 50, digits: 1,
    lines: () => [{ v: T().perclos_warning * 100, label: "warning", c: "--warning" }, { v: T().perclos_danger * 100, label: "danger", c: "--serious" }] },
  { id: "c-hr", src: "sensors", key: "hr", min: 30, max: 180, digits: 0,
    lines: () => [{ v: T().hr_low, label: "low", c: "--warning" }, { v: T().hr_high, label: "high", c: "--warning" }] },
  { id: "c-alc", src: "sensors", key: "alc", min: 0, max: 0.4, digits: 2,
    lines: () => [{ v: T().alcohol, label: "limit", c: "--serious" }] },
  { id: "c-g", src: "sensors", key: "g", min: 0, max: 8, digits: 2,
    lines: () => [{ v: T().crash_g, label: "crash", c: "--critical" }] },
];

function buildCharts() {
  const ink = cssVar("--text-2"), muted = cssVar("--muted"), grid = cssVar("--grid"), axis = cssVar("--axis");
  const series = cssVar("--series"), surface = cssVar("--surface"), text = cssVar("--text");
  for (const c of CHARTS) {
    if (S.charts[c.id]) S.charts[c.id].dispose();
    const ch = echarts.init(document.getElementById(c.id), null, { renderer: "canvas" });
    ch.group = "telemetry";
    ch.setOption({
      animation: false,
      grid: { left: 46, right: 70, top: 10, bottom: 22 },
      tooltip: {
        trigger: "axis", backgroundColor: surface, borderColor: axis, textStyle: { color: text, fontSize: 12 },
        axisPointer: { type: "line", lineStyle: { color: muted, width: 1 } },
        valueFormatter: (v) => (v == null ? "—" : Number(v).toFixed(c.digits)),
      },
      xAxis: { type: "time", axisLine: { lineStyle: { color: axis } }, axisTick: { show: false },
               axisLabel: { color: muted, fontSize: 10, hideOverlap: true, formatter: (v) => hhmmss(v) }, splitLine: { show: false } },
      yAxis: { type: "value", min: c.min, max: c.max, splitNumber: 3, axisLabel: { color: muted, fontSize: 10 },
               splitLine: { lineStyle: { color: grid } } },
      series: [{
        name: c.id === "c-perclos" ? "PERCLOS" : c.id.replace("c-", "").toUpperCase(), type: "line", showSymbol: false,
        connectNulls: false, lineStyle: { width: 2, color: series }, itemStyle: { color: series },
        areaStyle: { color: { type: "linear", x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: cssVar("--series-soft") }, { offset: 1, color: "transparent" }] } },
        data: [], markLine: { symbol: "none", silent: true, data: [] },
      }],
    });
    S.charts[c.id] = ch;
  }
  echarts.connect("telemetry");
  S.dirty = true;
  updateCharts();
}

function updateCharts() {
  if (S.view !== "chart") return;
  const now = Date.now(), from = now - S.rangeMin * 60000;
  for (const c of CHARTS) {
    const arr = S[c.src];
    const data = [];
    for (const r of arr) if (r.t >= from) data.push([r.t, r[c.key] == null ? null : r[c.key] * (c.scale || 1)]);
    const marks = c.lines().map((l) => ({
      yAxis: l.v, lineStyle: { color: cssVar(l.c), type: "dashed", width: 1.5 },
      label: { formatter: `${l.label} ${Number(l.v).toFixed(c.digits)}`, color: cssVar("--text-2"), fontSize: 10, position: "end" },
    }));
    S.charts[c.id].setOption({ xAxis: { min: from, max: now }, series: [{ data, markLine: { data: marks } }] });
  }
}

function renderTable() {
  const rows = [];
  const vis = S.vision;
  let vi = vis.length - 1;
  for (let i = S.sensors.length - 1; i >= 0 && rows.length < 60; i--) {
    const s = S.sensors[i];
    while (vi > 0 && vis[vi].t > s.t) vi--;
    const v = vis[vi] && Math.abs(vis[vi].t - s.t) < 2000 ? vis[vi] : null;
    rows.push(`<tr><td>${hhmmss(s.t)}</td><td>${v ? num(v.ear, 3) : "—"}</td><td>${v && v.perclos != null ? num(v.perclos * 100, 1) + " %" : "—"}</td>` +
      `<td>${v ? escapeHtml(human(v.state)) : "—"}</td><td>${num(s.hr)}</td><td>${num(s.alc, 2)}</td><td>${num(s.speed)}</td><td>${num(s.g, 2)}</td></tr>`);
  }
  $("#table-view tbody").innerHTML = rows.join("") || `<tr><td colspan="8" class="empty">No data yet</td></tr>`;
}

// ------------------------------------------------------------------ map
function initMap() {
  S.map = L.map("map", { zoomControl: true, attributionControl: true }).setView([41.3111, 69.2797], 13);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "© OpenStreetMap" }).addTo(S.map);
  S.routeLine = L.polyline([], { color: cssVar("--series"), weight: 4, opacity: 0.85 }).addTo(S.map);
  S.marker = L.circleMarker([41.3111, 69.2797], { radius: 9, color: "#ffffff", weight: 3, fillColor: cssVar("--muted"), fillOpacity: 1 }).addTo(S.map);
}
function updateMap(lat, lon) {
  if (!S.map || lat == null) return;
  S.route.push([lat, lon]);
  if (S.route.length > 600) S.route.shift();
  S.routeLine.setLatLngs(S.route);
  S.marker.setLatLng([lat, lon]);
  if ($("#follow").checked) S.map.panTo([lat, lon], { animate: true, duration: 0.5 });
}

// ------------------------------------------------------------------ events
function eventItem(e, isNew) {
  const L = LEVELS[e.level] || LEVELS[1];
  const sent = e.notified ? `<span class="ev-sent">${icon("i-send")}Telegram sent</span>` : "";
  const where = e.lat != null ? `<span>${num(e.lat, 4)}, ${num(e.lon, 4)}</span>` : "";
  return `<li data-level="${e.level}" class="${isNew ? "new" : ""}">${icon(L.icon, "ev-icon")}` +
    `<span class="ev-title">${escapeHtml(human(e.type))}</span><span class="ev-time">${when(e.ts * 1000)}</span>` +
    `<div class="ev-msg"><span class="ev-level">${L.name}</span><span>${escapeHtml(e.message)}</span>${where}${sent}</div></li>`;
}
function renderEvents(newId) {
  const list = S.events.filter((e) => e.level >= S.evFilter);
  $("#events").innerHTML = list.length ? list.slice(0, 80).map((e) => eventItem(e, e._key === newId)).join("")
    : `<li class="empty" style="display:block;border:0;background:none">No events</li>`;
}
async function loadEvents() { S.events = await api(`/api/events/${encodeURIComponent(S.vid)}?limit=150`); renderEvents(); }
async function loadStats() {
  const st = await api(`/api/stats/${encodeURIComponent(S.vid)}?hours=24`);
  for (const l of [1, 2, 3]) $(`#sum-${l}`).textContent = st.by_level[l] || 0;
  $("#sum-sent").textContent = st.notified;
}

// ------------------------------------------------------------------ toasts
function toast(level, title, message, ms) {
  const L = LEVELS[level] || LEVELS[1];
  const el = document.createElement("div");
  el.className = "toast"; el.dataset.level = level; el.setAttribute("role", "alert");
  el.innerHTML = `${icon(L.icon)}<b>${escapeHtml(title)}</b><span>${escapeHtml(message)}</span>`;
  $("#toasts").prepend(el);
  while ($("#toasts").children.length > 4) $("#toasts").lastChild.remove();
  setTimeout(() => { el.classList.add("out"); setTimeout(() => el.remove(), 350); }, ms || (level >= 2 ? 12000 : 7000));
}

// ------------------------------------------------------------------ live connection
function setLink(ok, text) {
  const p = $("#link-status");
  p.className = `pill ${ok ? "pill-good" : "pill-bad"}`;
  p.lastElementChild.textContent = text;
}
function connect() {
  const ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws`);
  S.ws = ws;
  ws.onopen = () => { S.wsRetry = 0; };
  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    if (m.kind === "hello") { setLink(m.mqtt, m.mqtt ? "Live" : "Broker offline"); return; }
    if (m.vehicle_id !== S.vid) return;
    onLive(m.kind, m.data);
  };
  ws.onclose = () => {
    setLink(false, "Reconnecting");
    S.wsRetry = Math.min(S.wsRetry + 1, 6);
    setTimeout(connect, 500 * 2 ** S.wsRetry);
  };
}
function onLive(kind, d) {
  if (kind === "sensors") {
    const r = sensorRow(d);
    S.sensors.push(r); trim(S.sensors);
    S.latest.sensors = d;
    renderVehicle(d); updateMap(r.lat, r.lon);
  } else if (kind === "vision") {
    S.vision.push(visionRow(d)); trim(S.vision);
    S.latest.vision = d; S.lastSeen = Date.now();
    renderDriver(d);
  } else if (kind === "risk") {
    S.latest.risk = d; S.lastSeen = Date.now();
    S.risk.push({ t: d.ts * 1000, level: d.level });
    renderRisk(d);
  } else if (kind === "alerts") {
    const e = { ...d, _key: `${d.ts}-${d.type}`, notified: 0 };
    S.events.unshift(e);
    renderEvents(e._key);
    if (d.level >= 1) toast(d.level, `${LEVELS[d.level].name} · ${human(d.type)}`, d.message);
    const sum = $(`#sum-${d.level}`); if (sum) sum.textContent = Number(sum.textContent) + 1;
    if (d.level >= 2) setTimeout(() => { loadEvents(); loadStats(); }, 3000);   // pick up the Telegram delivery status
  } else if (kind === "status") {
    if (d === "offline") { S.lastSeen = 0; renderRisk(null); }
  }
  S.dirty = true;
}

// ------------------------------------------------------------------ vehicle loading
async function loadVehicle(vid) {
  S.vid = vid;
  try { localStorage.setItem("dms-vehicle", vid); } catch (e) {}
  const [h, st] = await Promise.all([api(`/api/history/${encodeURIComponent(vid)}?minutes=16`), api(`/api/state/${encodeURIComponent(vid)}`)]);
  S.sensors = h.sensors.map(sensorRow);
  S.vision = h.vision.map((r) => ({ t: r.ts * 1000, ear: r.ear, perclos: r.perclos, state: r.state, pc: r.p_closed }));
  S.risk = h.risk.map((r) => ({ t: r.ts * 1000, level: r.level }));
  S.route = h.route.map((r) => [r.lat, r.lon]);
  if (S.routeLine) { S.routeLine.setLatLngs(S.route); if (S.route.length) S.map.setView(S.route.at(-1), 14); }
  S.latest = { sensors: st.sensors || null, vision: st.vision || null, risk: st.risk || null };
  const fresh = (k) => st[`${k}_received`] && st.server_time - st[`${k}_received`] < OFFLINE_MS / 1000;
  S.lastSeen = fresh("risk") || fresh("vision") ? Date.now() : 0;
  renderRisk(st.risk); renderDriver(st.vision); renderVehicle(st.sensors);
  if (st.sensors) { const r = sensorRow(st.sensors); if (S.marker && r.lat != null) S.marker.setLatLng([r.lat, r.lon]); }
  await Promise.all([loadEvents(), loadStats()]);
  S.dirty = true;
}

// ------------------------------------------------------------------ UI wiring
function effectiveDark() {
  const t = document.documentElement.dataset.theme;
  return t ? t === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
}
function wire() {
  $("#vehicle").addEventListener("change", (e) => loadVehicle(e.target.value));
  $("#theme-toggle").addEventListener("click", () => {
    const next = effectiveDark() ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("dms-theme", next); } catch (e) {}
    buildCharts();
    if (S.routeLine) S.routeLine.setStyle({ color: cssVar("--series") });
    renderRisk(S.latest.risk);
  });
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { if (!document.documentElement.dataset.theme) buildCharts(); });
  $("#range").addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    S.rangeMin = Number(b.dataset.min);
    document.querySelectorAll("#range button").forEach((x) => x.classList.toggle("active", x === b));
    updateCharts();
  });
  $("#view-toggle").addEventListener("click", () => {
    S.view = S.view === "chart" ? "table" : "chart";
    $("#charts").hidden = S.view !== "chart";
    $("#table-view").hidden = S.view !== "table";
    $("#view-toggle").classList.toggle("active", S.view === "table");
    $("#view-toggle use").setAttribute("href", S.view === "table" ? "#i-chart" : "#i-table");
    $("#view-toggle").title = S.view === "table" ? "Show as charts" : "Show as table";
    if (S.view === "chart") { Object.values(S.charts).forEach((c) => c.resize()); updateCharts(); } else renderTable();
  });
  $("#ev-filter").addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    S.evFilter = Number(b.dataset.min);
    document.querySelectorAll("#ev-filter button").forEach((x) => x.classList.toggle("active", x === b));
    renderEvents();
  });
  $("#sim").addEventListener("click", async (e) => {
    const b = e.target.closest("button"); if (!b) return;
    try {
      await api(`/api/simulator/${encodeURIComponent(S.vid)}`, { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ scenario: b.dataset.s }) });
      document.querySelectorAll("#sim button").forEach((x) => x.classList.toggle("active", x === b));
    } catch (err) { toast(1, "Simulator", err.message, 5000); }
  });
  window.addEventListener("resize", () => Object.values(S.charts).forEach((c) => c.resize()));
}

async function main() {
  wire();
  S.cfg = await api("/api/config");
  const vehicles = await api("/api/vehicles");
  let saved = null; try { saved = localStorage.getItem("dms-vehicle"); } catch (e) {}
  const vid = vehicles.includes(saved) ? saved : vehicles.includes(S.cfg.default_vehicle) ? S.cfg.default_vehicle : vehicles[0];
  $("#vehicle").innerHTML = vehicles.map((v) => `<option ${v === vid ? "selected" : ""}>${escapeHtml(v)}</option>`).join("");
  initMap();
  buildCharts();
  await loadVehicle(vid);
  connect();
  setInterval(() => {
    $("#clock").textContent = hhmmss(Date.now());
    const online = Date.now() - S.lastSeen < OFFLINE_MS;
    const vs = $("#vehicle-status");
    vs.className = `pill ${online ? "pill-good" : "pill-muted"}`;
    vs.lastElementChild.textContent = online ? "Vehicle online" : S.lastSeen ? "Vehicle offline" : "No vehicle data";
    if (!online && S.level !== -1) renderRisk(null);
    $("#risk-since").textContent = S.level >= 0 && S.levelSince ? `for ${Math.round((Date.now() - S.levelSince) / 1000)} s` : "";
    if (S.dirty) { renderTiles(); if (S.view === "table") renderTable(); S.dirty = false; }
    updateCharts();
  }, 1000);
}
main().catch((e) => { console.error(e); toast(3, "Dashboard error", e.message, 20000); });
