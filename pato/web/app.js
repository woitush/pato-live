"use strict";
const $ = (id) => document.getElementById(id);
const SVG = "http://www.w3.org/2000/svg";
// The server writes the players' names into attributes of the root element.
const names = { p1: "Gracz 1", p2: "Gracz 2" };
for (const id of Object.keys(names)) {
  const given = document.documentElement.dataset[id];
  if (given) names[id] = given;
  document.querySelector('#who option[value="' + id + '"]').textContent = names[id];
}
const phases = {
  PRELAUNCH: "Na wyrzutni",
  FLYING: "W locie",
  ORBITING: "Na orbicie",
  LANDED: "Na powierzchni",
  SPLASHED: "Na wodzie",
  SUB_ORBITAL: "Lot suborbitalny",
  ESCAPING: "Trajektoria ucieczki",
  DOCKED: "Zadokowany",
};
// Which quarter of the press illustration stands for a flight phase.
const scenes = {
  PRELAUNCH: "launch",
  FLYING: "launch",
  SUB_ORBITAL: "launch",
  ORBITING: "orbit",
  ESCAPING: "orbit",
  DOCKED: "orbit",
  LANDED: "landing",
  SPLASHED: "splashdown",
};
const airborne = new Set(["FLYING", "SUB_ORBITAL", "ORBITING", "ESCAPING"]);
// The server works the flight phase out of the telemetry. This is what the panel calls it.
const stages = {
  idle: "Brak aktywnej telemetrii",
  pad: "Na wyrzutni",
  ascent: "Wznoszenie",
  coast: "Lot balistyczny",
  insertion: "Wejście na orbitę",
  orbit: "Na orbicie",
  landing: "Lądowanie",
  touchdown: "Wylądował",
  surface: "Na powierzchni",
};
// Short lines about things that really happened, as the telemetry showed them.
const calls = {
  liftoff: () => "Start",
  stage: (n) => "Aktywacja stopnia " + n.stage,
  separation: () => "Oddzielenie stopnia",
  orbit: () => "Orbita osiągnięta",
  deorbit: () => "Zejście z orbity",
  approach: () => "Początek podejścia",
  contact: () => "Kontakt z powierzchnią",
  splash: () => "Wodowanie",
  soi: (n) => "Strefa wpływu: " + (n.body || "nowe ciało"),
};
const kinds = {
  launch: "Start",
  landing: "Lądowanie",
  splashdown: "Wodowanie",
  orbit: "Wejście na orbitę",
  staging: "Oddzielenie stopnia",
};
const brief = {
  launch: "Start",
  landing: "Lądowanie",
  splashdown: "Wodowanie",
  orbit: "Orbita",
  staging: "Oddzielenie stopnia",
};
const medals = {
  launch: "Pierwszy start",
  orbit: "Pierwsza orbita",
  landing: "Pierwsze lądowanie",
  splashdown: "Pierwsze wodowanie",
};
const labels = { online: "Online", stale: "Nieaktualne", offline: "Offline" };
const title = {
  live: "Sytuacja lotnicza",
  missions: "Misje agencji",
  history: "Kronika lotów",
  news: "Gazeta",
};
const EMOJI = ["👏", "😂", "💀", "🫡"];
const ICONS = {
  launch:
    '<path d="M12 1.500c3.300 2.800 5 6.500 5 10.800V16H7v-3.700C7 8 8.700 4.300 12 1.500Z"/><path d="M7 12.500 3.800 18H7ZM17 12.500l3.200 5.500H17ZM9.800 17.500h4.400L12 22.500Z"/><circle class="hole" cx="12" cy="9" r="1.900"/>',
  orbit:
    '<circle cx="12" cy="12" r="4.600"/><ellipse class="line" cx="12" cy="12" rx="10.300" ry="4.300" transform="rotate(-28 12 12)"/><circle cx="20.600" cy="7.400" r="2"/>',
  landing:
    '<path d="M8.300 3.500h7.400L18.500 11h-13Z"/><path class="line" d="M7.500 11 4.500 19.500M16.500 11l3 8.500M2 20h5M17 20h5M12 11v3.500"/><path d="M9.500 14h5v2.500h-5Z"/>',
  splashdown:
    '<path d="M5.300 13.500a6.700 6.700 0 0 1 13.400 0Z"/><path class="line" d="M1.500 17.500q2.600-2.500 5.200 0t5.300 0 5.200 0 5.300 0M4 21.500q2.600-2.500 5.300 0t5.200 0 5.300 0"/>',
  staging:
    '<path d="M12 1.500c2.600 2.200 4 5 4 8.300V11H8V9.800c0-3.300 1.400-6.100 4-8.300Z"/><path d="M8.500 14.500h7V21l-3.500-2.200L8.500 21Z"/><path class="line" d="M4.500 12.800h3M16.500 12.800h3"/>',
};
const SEAL =
  '<circle class="s-line" cx="60" cy="60" r="56"/><circle class="s-line thin" cx="60" cy="60" r="52"/><circle class="s-line thin" cx="60" cy="60" r="35"/><text class="s-text"><textPath href="#sealring" textLength="274" lengthAdjust="spacing">PATO SPACE AGENCY ★ BIURO PRASOWE ★</textPath></text><use href="#duck" x="37" y="35" width="46" height="46"/>';
const voices = {
  official: {
    tagline: "Biuletyn uroczysty Biura Prasowego",
    satire: "Satyra · felieton urzędowy",
    kicker: {
      launch: "Komunikat uroczysty w sprawie startu",
      orbit: "Komunikat uroczysty w sprawie orbity",
      landing: "Komunikat uroczysty w sprawie lądowania",
      splashdown: "Komunikat uroczysty w sprawie wodowania",
    },
    foot: "Z wyrazami uroczystego szacunku, Biuro Prasowe PATO",
  },
  times: {
    tagline: "Pierwsi na miejscu. Czasem przed zdarzeniem.",
    satire: "Satyra",
    kicker: {
      launch: "Zniknął z wyrzutni!",
      orbit: "Krąży nad nami!",
      landing: "Stoi i milczy!",
      splashdown: "Afera ręcznikowa!",
    },
    foot: "Redakcja czuwa. Ręcznik w pogotowiu.",
  },
};
// Windows 10 has no glyph for the salute. The classic "o7" stands in for it.
const glyph = (() => {
  const g = document.createElement("canvas").getContext("2d", {
    willReadFrequently: true,
  });
  g.font = "20px sans-serif";
  g.textBaseline = "top";
  const ink = (text) => {
    g.clearRect(0, 0, 32, 32);
    g.fillText(text, 2, 2);
    return g.getImageData(0, 0, 32, 32).data.join("");
  };
  const blank = ink(String.fromCodePoint(0x1fffe));
  return (emoji) => (emoji === "🫡" && ink(emoji) === blank ? "o7" : emoji);
})();
const packet = window.PATO_FIXTURE;
// The demo file stores each player's trace once. A frame only says which part it shows.
for (const frame of packet?.frames || [])
  for (const [id, row] of Object.entries(frame.live.players))
    row.trace = packet.series[id].slice(...row.trace);
const css = getComputedStyle(document.documentElement);
const tint = (id) => css.getPropertyValue("--" + id).trim() || "#f6eedb";
let followed = "p1",
  tab = "live",
  nowData = null,
  archive = null,
  feed = [],
  stream = null,
  lastReceive = 0;
let page = 0,
  replay = [],
  replayEvent = null,
  playTimer = null,
  lastEvent = null,
  historyRequest = 0,
  connected = false,
  lastNotify = 0,
  tick = 0;
const seen = new Map(),
  mine = {},
  spreads = new Map(),
  ui = {},
  map = { marks: {} };
const utc = { timeZone: "UTC", hour12: false };
const fmt = (x, unit = "") =>
  Number.isFinite(x)
    ? Math.round(x).toLocaleString("pl-PL") + (unit ? " " + unit : "")
    : "—";
const when = (x) =>
  x ? new Date(x).toLocaleString("pl-PL", utc) + " UTC" : "—";
const clock = (x) => (x ? new Date(x).toLocaleTimeString("pl-PL", utc) : "—");
const day = (x, weekday) =>
  new Date(x).toLocaleDateString("pl-PL", {
    timeZone: "UTC",
    day: "numeric",
    month: "long",
    year: "numeric",
    ...(weekday ? { weekday: "long" } : {}),
  });
const degrees = (x, plus, minus) =>
  Math.abs(x).toFixed(1).replace(".", ",") + "° " + (x >= 0 ? plus : minus);
function met(s) {
  if (!Number.isFinite(s)) return "—";
  s = Math.max(0, Math.floor(s));
  const two = (n) => String(n).padStart(2, "0"),
    d = Math.floor(s / 86400);
  return (
    "T+ " +
    (d ? d + " d " : "") +
    two(Math.floor((s % 86400) / 3600)) +
    ":" +
    two(Math.floor((s % 3600) / 60)) +
    ":" +
    two(s % 60)
  );
}
const nf = (x, digits = 0) =>
  x.toLocaleString("pl-PL", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
// A reading is a number and its unit, kept apart so the unit can be set smaller.
function dist(m) {
  if (!Number.isFinite(m)) return { value: "—", unit: "" };
  const a = Math.abs(m);
  if (a < 10) return { value: nf(m, 1), unit: "m" };
  if (a < 10000) return { value: nf(Math.round(m)), unit: "m" };
  if (a < 1e7) return { value: nf(m / 1000, 1), unit: "km" };
  return { value: nf(m / 1e6, 2), unit: "Mm" };
}
function velo(v) {
  if (!Number.isFinite(v)) return { value: "—", unit: "" };
  // A value that rounds to nothing is shown without a minus sign.
  if (Math.abs(v) < 0.05) v = 0;
  return {
    value: Math.abs(v) < 100 ? nf(v, 1) : nf(Math.round(v)),
    unit: "m/s",
  };
}
const words = (o) => o.value + (o.unit ? " " + o.unit : "");
function span(s) {
  if (!Number.isFinite(s) || s < 0) return "—";
  s = Math.round(s);
  const two = (n) => String(n).padStart(2, "0");
  if (s < 60) return s + " s";
  if (s < 3600) return Math.floor(s / 60) + " min " + two(s % 60) + " s";
  return Math.floor(s / 3600) + " h " + two(Math.floor((s % 3600) / 60)) + " min";
}
// Vertical speed always says in words which way the vessel is going.
function vertical(vs) {
  if (!Number.isFinite(vs)) return { label: "Prędkość pionowa", value: "—", unit: "" };
  return {
    label: Math.abs(vs) < 0.05 ? "Prędkość pionowa" : vs > 0 ? "Wznosi się" : "Opada",
    ...velo(Math.abs(vs)),
  };
}
function trend(rate) {
  if (!Number.isFinite(rate) || Math.abs(rate) < 1) return "";
  const a = Math.abs(rate),
    pace = a < 1000 ? nf(Math.round(a)) + " m/s" : nf(a / 1000, 1) + " km/s";
  return (rate > 0 ? "▲ rośnie " : "▼ maleje ") + pace;
}
function el(tag, txt, cls) {
  const node = document.createElement(tag);
  if (txt != null) node.textContent = txt;
  if (cls) node.className = cls;
  return node;
}
function put(node, txt) {
  if (node.textContent !== txt) node.textContent = txt;
}
function btn(text, fn, cls) {
  const b = el("button", text, cls);
  b.type = "button";
  b.onclick = fn;
  return b;
}
function draw(tag, attrs, parent) {
  const node = document.createElementNS(SVG, tag);
  for (const key in attrs) node.setAttribute(key, attrs[key]);
  if (parent) parent.append(node);
  return node;
}
function icon(kind) {
  const node = draw("svg", { viewBox: "0 0 24 24", "aria-hidden": "true" });
  node.classList.add("ico");
  node.innerHTML = ICONS[kind] || "";
  return node;
}
function badge(kind) {
  const node = el("span", null, "tl-node");
  node.append(icon(kind));
  return node;
}
// The demo carries the drawing inline. One blob serves every frame that shows it.
const art = (() => {
  if (!packet?.illustration) return "/assets/press/kerbin.jpg";
  const raw = atob(packet.illustration.split(",")[1]),
    bytes = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
  return URL.createObjectURL(new Blob([bytes], { type: "image/jpeg" }));
})();
function crop(kind, alt, lazy) {
  const frame = el("div", null, "press-crop art-" + kind),
    picture = el("img");
  if (lazy) picture.loading = "lazy";
  picture.alt = alt;
  picture.src = art;
  frame.append(picture);
  return frame;
}
function changed(name, value) {
  const key = typeof value === "string" ? value : JSON.stringify(value);
  if (seen.get(name) === key) return false;
  seen.set(name, key);
  return true;
}
// Replaces a list while keeping keyboard focus on the same control.
function list(id, nodes, message) {
  const host = $(id),
    active = document.activeElement,
    focus = host.contains(active) && active.dataset.fk;
  host.replaceChildren(
    ...(nodes.length ? nodes : [el("p", message, "subtle")]),
  );
  if (focus)
    for (const b of host.querySelectorAll("[data-fk]"))
      if (b.dataset.fk === focus) {
        b.focus({ preventScroll: true });
        break;
      }
}
function notice(msg, tone = "warn") {
  $("notice").textContent = msg;
  $("notice").className = tone;
  $("notice").hidden = !msg;
}
function switchTab(id) {
  tab = id;
  for (const key of Object.keys(title)) $(key).hidden = key !== id;
  for (const b of document.querySelectorAll(".tabs button")) {
    if (b.dataset.tab === id) b.setAttribute("aria-current", "page");
    else b.removeAttribute("aria-current");
  }
  document.body.dataset.tab = id;
  $("title").textContent = title[id];
  page = 0;
  scrollTo(0, 0);
  paint();
  loadHistory();
  if (id === "missions") loadMission();
}
for (const b of document.querySelectorAll(".tabs button"))
  b.onclick = () => switchTab(b.dataset.tab);
$("tohistory").onclick = () => switchTab("history");

/* ---------- wykresy ---------- */
function graph(canvas, rows, opt = {}) {
  const {
    pick = (r) => r.alt_m,
    show = (v) => words(dist(v)),
    selected = null,
    who = followed,
    none = "Brak pomiarów wysokości",
  } = opt;
  const box = canvas.getBoundingClientRect();
  if (!box.width) return;
  const ratio = window.devicePixelRatio || 1,
    w = Math.round(box.width),
    h = Math.round(box.height);
  if (canvas.width !== Math.round(w * ratio)) canvas.width = w * ratio;
  if (canvas.height !== Math.round(h * ratio)) canvas.height = h * ratio;
  const g = canvas.getContext("2d");
  g.setTransform(ratio, 0, 0, ratio, 0, 0);
  g.clearRect(0, 0, w, h);
  const color = tint(who),
    values = rows.map((r, i) => pick(r, i, rows)),
    valid = values.filter(Number.isFinite),
    top = 22,
    base = h - 5;
  g.font = '600 12px Bahnschrift, "Segoe UI", sans-serif';
  g.fillStyle = "#a8b5c6";
  g.strokeStyle = "rgba(246,238,219,.28)";
  g.lineWidth = 1;
  g.beginPath();
  g.moveTo(0, base + 0.5);
  g.lineTo(w, base + 0.5);
  g.stroke();
  if (!valid.length) {
    g.fillText(none, 4, 14);
    return;
  }
  const min = Math.min(...valid),
    max = Math.max(...valid);
  const x = (i) => 6 + ((w - 12) * i) / Math.max(1, rows.length - 1);
  const y = (v) => base - ((base - top) * (v - min)) / Math.max(1, max - min);
  g.fillText("maks. " + show(max), 4, 13);
  g.textAlign = "right";
  g.fillText("min. " + show(min), w - 4, 13);
  g.textAlign = "left";
  // Missing samples break the line instead of being bridged.
  const runs = [];
  let run = null;
  values.forEach((v, i) => {
    if (!Number.isFinite(v)) return (run = null);
    if (!run) runs.push((run = []));
    run.push([x(i), y(v)]);
  });
  const shade = g.createLinearGradient(0, top, 0, base);
  shade.addColorStop(0, color + "66");
  shade.addColorStop(1, color + "05");
  for (const points of runs) {
    g.beginPath();
    points.forEach(([px, py], i) => (i ? g.lineTo(px, py) : g.moveTo(px, py)));
    g.strokeStyle = color;
    g.lineWidth = 2.5;
    g.lineJoin = "round";
    g.stroke();
    g.lineTo(points[points.length - 1][0], base);
    g.lineTo(points[0][0], base);
    g.closePath();
    g.fillStyle = shade;
    g.fill();
  }
  let mark = selected;
  if (mark === null)
    for (let i = values.length - 1; i >= 0 && mark === null; i--)
      if (Number.isFinite(values[i])) mark = i;
  if (mark !== null && Number.isFinite(values[mark])) {
    if (selected !== null) {
      g.strokeStyle = "rgba(246,238,219,.55)";
      g.lineWidth = 1;
      g.setLineDash([3, 3]);
      g.beginPath();
      g.moveTo(x(mark), top - 4);
      g.lineTo(x(mark), base);
      g.stroke();
      g.setLineDash([]);
    }
    g.fillStyle = "#f6eedb";
    g.strokeStyle = color;
    g.lineWidth = 2.5;
    g.beginPath();
    g.arc(x(mark), y(values[mark]), 4.5, 0, Math.PI * 2);
    g.fill();
    g.stroke();
  }
}

/* ---------- Live ---------- */
const radius = (alt) =>
  Math.min(156, 62 + 24 * Math.log10(1 + Math.max(0, alt) / 1000));
function buildMap() {
  const root = $("globe"),
    shade = draw("radialGradient", { id: "planetshade", cx: 0.34, cy: 0.3, r: 0.9 }, draw("defs", {}, root));
  draw("stop", { offset: 0, "stop-color": "#fff", "stop-opacity": 0.28 }, shade);
  draw("stop", { offset: 0.55, "stop-color": "#fff", "stop-opacity": 0 }, shade);
  draw("stop", { offset: 1, "stop-color": "#000", "stop-opacity": 0.38 }, shade);
  draw("circle", { cx: 170, cy: 170, r: 164, class: "m-rim" }, root);
  for (let a = 0; a < 360; a += 15) {
    const c = Math.cos((a * Math.PI) / 180),
      s = Math.sin((a * Math.PI) / 180),
      r = a % 90 ? 159 : 153;
    draw("line", { x1: 170 + r * c, y1: 170 - r * s, x2: 170 + 164 * c, y2: 170 - 164 * s, class: "m-tick" }, root);
  }
  for (const km of [10, 100, 1000]) {
    const r = radius(km * 1000);
    draw("circle", { cx: 170, cy: 170, r, class: "m-scale" }, root);
    draw("text", { x: 170 - r * 0.707, y: 170 + r * 0.707 + 4, class: "m-scaletext" }, root).textContent = fmt(km) + " km";
  }
  for (const [text, x, y] of [["0°", 142, 174], ["180°", 30, 174], ["90° E", 170, 34], ["90° W", 170, 314]])
    draw("text", { x, y, class: "m-compass" }, root).textContent = text;
  map.planet = draw("circle", { cx: 170, cy: 170, r: 62, class: "planet" }, root);
  draw("circle", { cx: 170, cy: 170, r: 62, fill: "url(#planetshade)" }, root);
  map.name = draw("text", { x: 170, y: 176, class: "m-name" }, root);
  for (const id of Object.keys(names)) {
    const g = draw("g", { class: "m-mark " + id }, root),
      ring = draw("circle", { cx: 170, cy: 170, r: 0, class: "m-orbit" }, g),
      stem = draw("line", { class: "m-stem" }, g),
      dot = draw("g", {}, g);
    draw("circle", { r: 16, class: "m-halo" }, dot);
    draw("circle", { r: 11, class: "m-dot" }, dot);
    draw("text", { y: 4.5, class: "m-letter" }, dot).textContent = Array.from(names[id])[0];
    map.marks[id] = { g, ring, stem, dot, note: draw("text", { class: "m-note" }, g) };
  }
}
function slot(host) {
  const box = el("div", null, "reading"),
    name = el("span"),
    value = el("b"),
    text = document.createTextNode(""),
    unit = el("small"),
    sub = el("i");
  value.append(text, unit);
  box.append(name, value, sub);
  host.append(box);
  return { box, name, text, unit, sub };
}
function show(slot, r) {
  slot.box.hidden = !r;
  if (!r) return;
  put(slot.name, r.label);
  put(slot.text, r.value);
  put(slot.unit, r.unit ? " " + r.unit : "");
  put(slot.sub, r.sub || "");
  slot.box.classList.toggle("lead", !!r.lead);
  slot.box.classList.toggle("words", !r.unit && r.value.length > 6);
  slot.box.dataset.scale = r.scale || "";
  slot.box.style.setProperty(
    "--fill",
    Number.isFinite(r.fill) ? Math.min(1, Math.max(0, r.fill)).toFixed(3) : "0",
  );
  // A stage change flashes at the moment it shows up in the telemetry.
  const mark = r.watch ? r.label + r.value : "";
  if (mark && slot.mark && slot.mark !== mark) {
    slot.box.classList.remove("flash");
    void slot.box.offsetWidth;
    slot.box.classList.add("flash");
  }
  slot.mark = mark;
}
function bar(host) {
  const box = el("div", null, "bar"),
    name = el("span"),
    track = el("div", null, "track"),
    value = el("b");
  track.append(el("div"));
  box.append(name, track, value);
  host.append(box);
  return { box, name, value };
}
function level(b, g, long) {
  put(b.name, g.label);
  put(b.value, long ? g.long : g.text);
  b.box.style.setProperty("--p", (g.pct ?? 0).toFixed(1) + "%");
  b.box.classList.toggle("none", g.pct == null);
  b.box.classList.toggle("low", !!g.low);
  b.box.title = g.title;
}
function buildLive() {
  for (const id of Object.keys(names)) {
    const card = el("article", null, "player " + id),
      poster = crop("launch", ""),
      body = el("div", null, "who"),
      head = el("div", null, "playerhead"),
      signal = el("span", null, "signal"),
      status = el("div", null, "status"),
      phase = el("div", null, "phase"),
      clock = el("div", null, "clock"),
      craft = el("div", null, "craft"),
      meta = el("div", null, "meta"),
      readings = el("div", null, "readings"),
      bars = el("div", null, "bars"),
      last = el("div", null, "last"),
      follow = btn("", () => {
        followed = id;
        drawLive();
      }, "follow");
    poster.classList.add("poster");
    clock.title = "Czas misji";
    head.append(el("h2", names[id]), signal);
    status.append(phase, clock);
    body.append(head, status, craft, meta, readings, bars, follow, last);
    card.append(poster, body);
    $("cards").insertBefore(card, $("orbitmap"));
    ui[id] = {
      card,
      poster,
      signal,
      phase,
      clock,
      craft,
      meta,
      last,
      follow,
      slots: [0, 1, 2].map(() => slot(readings)),
      bars: [0, 1, 2].map(() => bar(bars)),
    };
  }
  ui.tanks = [0, 1, 2, 3].map(() => bar($("tanks")));
  buildMap();
}
function stateOf(row) {
  if (row.age_s == null) return "offline";
  const age = row.age_s + (performance.now() - lastReceive) / 1000;
  return age >= 45 ? "offline" : age >= 15 || !connected ? "stale" : "online";
}
// Each player has an own game clock. Says how far another clock is from the followed one.
function lag(from, to) {
  const d = to - from,
    n = Math.abs(d);
  if (!Number.isFinite(d)) return "";
  if (n < 1) return "ten sam czas gry";
  return (
    (n < 120
      ? fmt(n, "s")
      : n < 7200
        ? fmt(n / 60, "min")
        : fmt(n / 3600, "h")) + (d > 0 ? " później" : " wcześniej")
  );
}
function drawMap() {
  const main = nowData.players[followed]?.sample || {},
    away = [],
    clocks = [];
  put($("map-body"), main.body || "—");
  put(map.name, main.body || "");
  map.planet.setAttribute(
    "class",
    "planet b-" + (main.body || "").toLowerCase().replace(/[^a-z]/g, ""),
  );
  for (const [id, row] of Object.entries(nowData.players)) {
    const s = row.sample || {},
      m = map.marks[id];
    if (!m) continue;
    const here =
      !!main.body &&
      s.body === main.body &&
      [s.lon_deg, s.alt_m].every(Number.isFinite);
    const gap = id === followed ? "" : lag(main.game_ut, s.game_ut);
    m.g.setAttribute("display", here ? "inline" : "none");
    if (!here) {
      if (s.body && main.body && s.body !== main.body)
        away.push(
          names[id] + " jest przy: " + s.body + (gap ? ", " + gap : "") + ".",
        );
      continue;
    }
    if (gap)
      clocks.push(names[id] + ": UT " + fmt(s.game_ut, "s") + ", " + gap + ".");
    const r = radius(s.alt_m),
      a = (s.lon_deg * Math.PI) / 180,
      cx = Math.cos(a),
      cy = -Math.sin(a);
    m.g.setAttribute(
      "class",
      "m-mark " + id + " is-" + stateOf(row) + (id === followed ? " followed" : ""),
    );
    m.ring.setAttribute("r", s.situation === "ORBITING" ? r : 0);
    m.stem.setAttribute("x1", 170 + 62 * cx);
    m.stem.setAttribute("y1", 170 + 62 * cy);
    m.stem.setAttribute("x2", 170 + r * cx);
    m.stem.setAttribute("y2", 170 + r * cy);
    m.dot.setAttribute(
      "transform",
      "translate(" + (170 + r * cx).toFixed(1) + " " + (170 + r * cy).toFixed(1) + ")",
    );
    // The label sits on the outer side of the marker and flips inward at the rim.
    put(m.note, gap ? names[id] + " · " + gap : "");
    const half = (m.note.getComputedTextLength() || m.note.textContent.length * 6.4) / 2,
      y = 170 + r * cy,
      out = cy < 0 ? y - 19 : y + 27,
      inward = cy < 0 ? y + 27 : y - 19;
    m.note.setAttribute(
      "x",
      Math.min(336 - half, Math.max(4 + half, 170 + r * cx)).toFixed(1),
    );
    m.note.setAttribute("y", (out < 12 || out > 334 ? inward : out).toFixed(1));
  }
  const row = nowData.players[followed];
  const fix =
    [main.lat_deg, main.lon_deg, main.game_ut].every(Number.isFinite) &&
    main.body;
  put(
    $("mapnote"),
    (fix
      ? names[followed] +
        ": " +
        degrees(main.lat_deg, "N", "S") +
        ", " +
        degrees(main.lon_deg, "E", "W") +
        " · UT " +
        fmt(main.game_ut, "s") +
        " · źródło: " +
        main.source +
        " · " +
        labels[stateOf(row)] +
        " · " +
        when(main.observed_at_utc) +
        ". "
      : "Pozycja oczekuje na dane. ") +
      clocks.concat(away).join(" ") +
      (clocks.length + away.length ? " " : "") +
      "Schemat: widok od bieguna, kąt to długość geograficzna, wysokość w skali logarytmicznej.",
  );
}
/* ---------- odczyty zależne od fazy lotu ---------- */
function phaseOf(row) {
  const s = row.sample || {};
  if (s.quality === "idle" || !s.situation) return "idle";
  return row.flight?.phase || "idle";
}
// The drawing on the card follows the phase, so a descent to the Mun is not shown as a launch.
function sceneOf(row, phase) {
  if (["landing", "touchdown", "surface"].includes(phase))
    return row.sample?.situation === "SPLASHED" ||
      row.flight?.touchdown?.kind === "splashed"
      ? "splashdown"
      : "landing";
  if (["coast", "insertion", "orbit"].includes(phase)) return "orbit";
  return scenes[row.sample?.situation] || "launch";
}
function phaseLabel(row, phase) {
  const s = row.sample || {};
  if (!s.situation) return "Oczekiwanie na pomiar";
  if (phase === "touchdown" && row.flight?.touchdown?.kind === "splashed")
    return "Wodowanie";
  if (
    phase === "surface" ||
    (phase === "orbit" && s.situation !== "ORBITING")
  )
    return phases[s.situation] || stages[phase];
  return stages[phase];
}
// The nearest orbit point worth waiting for: an apsis that lies above the surface.
function nextPoint(s) {
  const points = [
    ["Do apoapsydy", s.time_to_ap_s, s.ap_m],
    ["Do peryapsydy", s.time_to_pe_s, s.pe_m],
  ].filter(([, t, height]) => Number.isFinite(t) && t >= 0 && height > 0);
  if (!points.length) return null;
  const [label, t] = points.sort((a, b) => a[1] - b[1])[0];
  return { label, value: span(t), unit: "" };
}
function parts(row) {
  const s = row.sample || {},
    f = row.flight || {},
    log = (m, decades) => Math.log10(1 + Math.max(0, m) / 1000) / decades,
    wide = "log · do 1000 km",
    fast = "do 3000 m/s",
    speed = { label: "Prędkość", ...velo(s.speed_m_s), fill: s.speed_m_s / 3000, scale: fast },
    low = Number.isFinite(s.agl_m);
  return {
    s,
    f,
    speed,
    alt: { label: "Wysokość", ...dist(s.alt_m), fill: log(s.alt_m, 3), scale: wide },
    ap: { label: "Apoapsyda", ...dist(s.ap_m), fill: log(s.ap_m, 3), scale: wide },
    pe: {
      label: "Peryapsyda",
      ...dist(s.pe_m),
      sub: trend(f.pe_rate_m_s),
      fill: log(s.pe_m, 3),
      scale: wide,
    },
    orbital: Number.isFinite(s.orbit_speed_m_s)
      ? {
          label: "Prędkość orbitalna",
          ...velo(s.orbit_speed_m_s),
          fill: s.orbit_speed_m_s / 3000,
          scale: fast,
        }
      : speed,
    climb: {
      ...vertical(f.vspeed_m_s),
      fill: Math.abs(f.vspeed_m_s) / 1000,
      scale: "do 1000 m/s",
    },
    sink: {
      ...vertical(f.vspeed_m_s),
      fill: Math.abs(f.vspeed_m_s) / 200,
      scale: "do 200 m/s",
    },
    ground: {
      label: low ? "Nad terenem" : "Wysokość",
      ...dist(low ? s.agl_m : s.alt_m),
      fill: Math.log10(1 + Math.max(0, low ? s.agl_m : s.alt_m)) / 5,
      scale: "log · do 100 km",
    },
    stage: Number.isInteger(s.stage)
      ? { label: "Stopień", value: String(s.stage), unit: "", watch: true }
      : null,
    throttle: Number.isFinite(s.throttle)
      ? { label: "Przepustnica", value: nf(s.throttle * 100), unit: "%" }
      : null,
    next: nextPoint(s),
    place: {
      label: "Miejsce",
      value: f.touchdown?.body || s.body || "—",
      unit: "",
      sub: [s.lat_deg, s.lon_deg].every(Number.isFinite)
        ? degrees(s.lat_deg, "N", "S") + " · " + degrees(s.lon_deg, "E", "W")
        : "",
    },
    before: {
      label: "Opadał przed kontaktem",
      ...velo(f.touchdown?.speed_m_s),
      sub: Number.isFinite(f.touchdown?.speed_m_s) ? "" : "nie zarejestrowano",
    },
    since: {
      label: "Od kontaktu",
      value: span(s.game_ut - f.touchdown?.game_ut),
      unit: "",
    },
  };
}
// The two or three readings that matter right now, for a player's card.
function hero(row, phase) {
  const p = parts(row),
    lead = (r) => ({ ...r, lead: true });
  const set = {
    idle: [],
    pad: [p.stage, p.alt, p.speed],
    ascent: [lead(p.climb), p.alt, p.stage || p.speed],
    coast: [lead(p.ap), p.next || p.speed, p.climb],
    insertion: [lead(p.pe), p.ap, p.orbital],
    orbit: [p.ap, p.pe, p.next || p.orbital],
    landing: [lead(p.ground), lead(p.sink), p.speed],
    touchdown: [p.place, p.before, p.since],
    surface: [{ ...p.alt, label: "Wysokość n.p.m." }, p.speed],
  };
  return (set[phase] || []).filter(Boolean).slice(0, 3);
}
// The fuller list under the cards, for the followed player.
function details(row, phase) {
  const p = parts(row),
    s = p.s,
    pause = (label, t) => ({ label, value: span(t), unit: "" }),
    sea = { ...p.alt, label: "Wysokość n.p.m." },
    reach =
      Number.isFinite(s.agl_m) && p.f.vspeed_m_s < -0.5
        ? { ...pause("Do powierzchni", s.agl_m / -p.f.vspeed_m_s), sub: "przy obecnym opadaniu" }
        : pause("Do powierzchni", NaN),
    toAp = pause("Do apoapsydy", s.ap_m > 0 ? s.time_to_ap_s : NaN),
    toPe = pause("Do peryapsydy", s.pe_m > 0 ? s.time_to_pe_s : NaN),
    climbing = [p.alt, p.climb, p.speed, p.ap, toAp, p.stage],
    circling = [p.orbital, p.ap, p.pe, toAp, toPe, p.alt];
  const set = {
    idle: [],
    pad: climbing,
    ascent: climbing,
    coast: circling,
    insertion: circling,
    orbit: circling,
    landing: [p.ground, p.sink, p.speed, reach, sea, p.stage],
    touchdown: [p.place, p.before, p.since, sea],
    surface: [p.place, sea, p.speed],
  };
  return (set[phase] || [])
    .filter(Boolean)
    .concat({ label: "Czas misji", value: met(s.met_s), unit: "" });
}
function gauges(row) {
  const s = row.sample || {},
    r = row.resources || {};
  const tank = (label, key, name) => {
    const amount = r[key + "_u"],
      capacity = r[key + "_max_u"],
      pct = r[key + "_pct"],
      units = Number.isFinite(amount)
        ? fmt(amount) + (Number.isFinite(capacity) ? " / " + fmt(capacity) : "") + " j."
        : "";
    return {
      label,
      pct,
      low: pct != null && pct < 15,
      // Without the tank capacity there is an amount, but no honest percentage.
      text: pct != null ? nf(pct) + "%" : units || "—",
      long: units ? units + (pct != null ? " · " + nf(pct) + "%" : "") : "brak odczytu",
      title:
        name +
        (units ? " · odczyt: " + when(r.observed_at_utc) : " · brak odczytu z tego statku"),
    };
  };
  const open = Number.isFinite(s.throttle) ? s.throttle * 100 : null,
    text = open == null ? "—" : nf(open) + "%";
  return [
    { label: "Przepustnica", pct: open, text, long: open == null ? "brak odczytu" : text, title: "Ustawienie przepustnicy" },
    tank("Paliwo", "fuel", "LiquidFuel"),
    tank("Utleniacz", "ox", "Oxidizer"),
    tank("Energia", "energy", "ElectricCharge"),
  ];
}
// Notes carry game time, so a callout ages with the flight and not with the wall clock.
function callout(row) {
  const ut = row.sample?.game_ut,
    notes = row.flight?.notes || [];
  for (let i = notes.length - 1; i >= 0; i--) {
    const age = ut - notes[i].game_ut;
    if (age >= 0 && age <= 60 && calls[notes[i].code])
      return { text: calls[notes[i].code](notes[i]), age, key: notes[i].code + notes[i].game_ut };
  }
  return null;
}
const sinking = (r, i, rows) => {
  if (Number.isFinite(r.vspeed_m_s)) return r.vspeed_m_s;
  const b = rows[i - 1];
  // An older collector sends no vertical speed. Two heights and two times give it.
  return b && r.game_ut > b.game_ut ? (r.alt_m - b.alt_m) / (r.game_ut - b.game_ut) : NaN;
};
const plots = {
  alt: { name: "Wysokość", pick: (r) => r.alt_m, none: "Brak pomiarów wysokości" },
  agl: {
    name: "Wysokość nad terenem",
    pick: (r) => (Number.isFinite(r.agl_m) ? r.agl_m : r.alt_m),
    none: "Brak pomiarów wysokości",
  },
  pe: { name: "Peryapsyda", pick: (r) => r.pe_m, none: "Brak pomiarów peryapsydy" },
  vs: {
    name: "Prędkość pionowa",
    pick: sinking,
    show: (v) => words(velo(v)),
    none: "Brak pomiarów prędkości pionowej",
  },
  sink: {
    name: "Prędkość opadania",
    pick: (r, i, rows) => -sinking(r, i, rows),
    show: (v) => words(velo(v)),
    none: "Brak pomiarów prędkości pionowej",
  },
};
const charts = {
  coast: ["pe", "alt"],
  insertion: ["pe", "alt"],
  orbit: ["pe", "alt"],
  landing: ["agl", "sink"],
  touchdown: ["agl", "sink"],
};
function drawLive() {
  if (!nowData) return;
  if (!nowData.players[followed]) followed = Object.keys(nowData.players)[0];
  $("cards").dataset.follow = followed;
  for (const [id, row] of Object.entries(nowData.players)) {
    const u = ui[id];
    if (!u) continue;
    const s = row.sample || {},
      status = stateOf(row),
      chosen = id === followed,
      phase = phaseOf(row);
    u.card.className =
      "player " + id + " is-" + status + (chosen ? " selected" : "");
    u.card.dataset.state = labels[status];
    u.card.dataset.phase = phase;
    u.poster.className = "press-crop poster art-" + sceneOf(row, phase);
    put(
      u.signal,
      labels[status] +
        " · " +
        (row.age_s == null
          ? "brak sygnału"
          : fmt(
              row.age_s + (performance.now() - lastReceive) / 1000,
              "s temu",
            )),
    );
    put(u.phase, phaseLabel(row, phase));
    u.phase.dataset.kind =
      phase === "idle"
        ? "none"
        : ["pad", "touchdown", "surface"].includes(phase)
          ? "rest"
          : "air";
    put(u.clock, phase === "idle" ? "" : met(s.met_s));
    put(u.craft, s.vessel_name || "Brak aktywnego pojazdu");
    u.craft.classList.toggle("empty", !s.vessel_name);
    put(
      u.meta,
      [s.body, s.quality === "idle" ? "Brak aktywnej telemetrii" : null]
        .filter(Boolean)
        .join(" · "),
    );
    const list = hero(row, phase);
    u.slots.forEach((slot, i) => show(slot, list[i]));
    const levels = gauges(row);
    u.bars.forEach((b, i) => level(b, levels[i]));
    u.card.classList.toggle("bare", phase === "idle");
    put(u.follow, (chosen ? "Śledzisz: " : "Śledź: ") + names[id]);
    u.follow.setAttribute("aria-pressed", chosen);
    const call = phase === "idle" ? null : callout(row),
      event = feed.find((e) => e.player_id === id);
    if (call) {
      // Rebuilt only for a new callout, so its highlight plays once.
      if (changed("last-" + id, "call " + call.key)) {
        u.last.className = "last call";
        u.last.replaceChildren(el("b", call.text), el("span"));
      }
      put(
        u.last.lastElementChild,
        call.age < 1 ? "teraz" : span(call.age) + " temu",
      );
    } else if (changed("last-" + id, event ? event.id : "")) {
      u.last.className = "last";
      u.last.replaceChildren();
      if (event)
        u.last.append(
          icon(event.type),
          el(
            "span",
            "Ostatnio: " +
              (brief[event.type] || event.type) +
              " · " +
              clock(event.real_timestamp) +
              " UTC",
          ),
        );
    }
  }
  const row = nowData.players[followed],
    s = row.sample || {},
    f = row.flight || {},
    phase = phaseOf(row),
    held = s.game_ut - f.since_ut;
  put($("flight-title"), "Telemetria · " + names[followed]);
  put(
    $("flight-phase"),
    phaseLabel(row, phase) +
      (phase !== "idle" && held >= 1 ? " · od " + span(held) : ""),
  );
  $("metrics").replaceChildren();
  for (const r of details(row, phase)) {
    const m = el("div", null, "metric"),
      b = el("b", r.value);
    if (r.unit && r.value !== "—") b.append(el("small", " " + r.unit));
    m.append(el("span", r.label), b);
    if (r.sub) m.append(el("i", r.sub));
    $("metrics").append(m);
  }
  const levels = gauges(row);
  ui.tanks.forEach((b, i) => level(b, levels[i], true));
  const notes = (f.notes || []).filter((n) => calls[n.code]).slice(-4).reverse();
  if (changed("ticker", [followed, notes.map((n) => [n.code, n.game_ut])])) {
    const items = notes.map((n) => {
      const item = el("li");
      item.append(
        el("time", met(s.met_s - (s.game_ut - n.game_ut))),
        el("span", calls[n.code](n)),
      );
      return item;
    });
    if (!items.length)
      items.push(el("li", "Jeszcze bez zdarzeń w tym locie.", "quiet"));
    $("ticker").replaceChildren(...items);
  }
  drawFlightTimeline(s);
  drawMap();
  const [first, second] = (charts[phase] || ["alt", "vs"]).map((key) => plots[key]);
  put($("trend-cap"), first.name + " · ostatnie 120 s");
  put($("trend2-cap"), second.name + " · ostatnie 120 s");
  graph($("trend"), row.trace || [], first);
  graph($("trend2"), row.trace || [], second);
}

/* ---------- zdarzenia ---------- */
const reactive = () => !!packet || nowData?.source === "telemachus";
const votes = (e, emoji) =>
  (e.reactions?.[emoji] || 0) + (mine[e.id] === emoji ? 1 : 0);
async function react(e, emoji) {
  if (packet) {
    // The demo has no server, so the reaction lives only in this tab.
    mine[e.id] = mine[e.id] === emoji ? null : emoji;
    return drawArchive();
  }
  try {
    const r = await fetch(
      "/api/v1/events/" + encodeURIComponent(e.id) + "/reaction",
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Pato-Intent": "react",
        },
        body: JSON.stringify({ emoji }),
      },
    );
    if (!r.ok) throw Error();
    await loadHistory();
  } catch {
    notice("Nie udało się zapisać reakcji.");
  }
}
async function openReplay(e) {
  try {
    const rows = packet
      ? packet.replays[e.id]
      : await get("/api/v1/events/" + encodeURIComponent(e.id) + "/replay");
    if (!rows?.length) throw Error();
    stopPlay();
    replay = rows;
    replayEvent = e;
    $("blackbox").classList.add("open");
    document.body.classList.add("boxopen");
    for (const id of ["scrub", "play", "closebox"]) $(id).hidden = false;
    $("scrub").max = Math.max(0, replay.length - 1);
    $("scrub").value = $("scrub").max;
    scrub();
    drawArchive();
    $("blackbox").scrollIntoView({ block: "nearest" });
  } catch {
    notice("Zapis jest niedostępny.");
  }
}
function scrub() {
  const i = Number($("scrub").value),
    s = replay[i];
  if (!s) return;
  const end = replay[replay.length - 1];
  $("replayinfo").textContent =
    (s.vessel_name || "Pojazd") +
    " · " +
    when(s.observed_at_utc) +
    " · UT " +
    fmt(s.game_ut, "s") +
    " · " +
    fmt(s.alt_m, "m");
  $("replaydata").replaceChildren();
  for (const [label, value] of [
    ["Wysokość", fmt(s.alt_m, "m")],
    ["Prędkość", fmt(s.speed_m_s, "m/s")],
    Number.isFinite(s.agl_m) ? ["Nad terenem", words(dist(s.agl_m))] : null,
    Number.isFinite(s.vspeed_m_s)
      ? [vertical(s.vspeed_m_s).label, words(velo(Math.abs(s.vspeed_m_s)))]
      : null,
    ["Faza", phases[s.situation] || s.situation || "—"],
    [
      "Do zdarzenia",
      Number.isFinite(end.game_ut - s.game_ut)
        ? fmt(end.game_ut - s.game_ut, "s")
        : "—",
    ],
  ].filter(Boolean)) {
    const box = el("div");
    box.append(el("dt", label), el("dd", value));
    $("replaydata").append(box);
  }
  $("blackbox").dataset.player = replayEvent?.player_id || "";
  graph($("replayplot"), replay, {
    selected: i,
    who: replayEvent?.player_id || followed,
  });
}
function stopPlay() {
  clearInterval(playTimer);
  playTimer = null;
  $("play").textContent = "Odtwórz";
}
$("scrub").oninput = () => {
  stopPlay();
  scrub();
};
$("play").onclick = () => {
  if (playTimer) return stopPlay();
  const bar = $("scrub");
  if (Number(bar.value) >= Number(bar.max)) bar.value = 0;
  $("play").textContent = "Pauza";
  playTimer = setInterval(() => {
    if (Number(bar.value) >= Number(bar.max)) return stopPlay();
    bar.value = Number(bar.value) + 1;
    scrub();
  }, 90);
};
$("closebox").onclick = () => {
  stopPlay();
  replayEvent = null;
  $("blackbox").classList.remove("open");
  document.body.classList.remove("boxopen");
  drawArchive();
};
function person(id) {
  return el("span", names[id] || id, "chip " + id);
}
function eventCard(e) {
  const row = el(
      "article",
      null,
      "event " + e.player_id + (e.id === replayEvent?.id ? " playing" : ""),
    ),
    time = el("time", null, "tl-time"),
    card = el("div", null, "tl-card"),
    meta = el("div", null, "meta"),
    actions = el("div", null, "tl-actions"),
    play = btn("Powtórka", () => openReplay(e), "replaybtn");
  time.dateTime = e.real_timestamp || "";
  time.append(el("b", clock(e.real_timestamp)), el("small", "UTC"));
  meta.append(
    person(e.player_id),
    el(
      "span",
      [
        e.body,
        "UT " + fmt(e.game_ut, "s"),
        Number.isFinite(e.alt_m) ? "wysokość " + fmt(e.alt_m, "m") : null,
        Number.isInteger(e.stage) ? "aktywny stopień " + e.stage : null,
        Number.isFinite(e.touchdown_m_s)
          ? "opadał " + words(velo(e.touchdown_m_s)) + " przed kontaktem"
          : null,
      ]
        .filter(Boolean)
        .join(" · "),
    ),
  );
  play.dataset.fk = e.id;
  actions.append(play);
  if (reactive()) {
    const bar = el("span", null, "reactions");
    for (const emoji of EMOJI) {
      const b = btn(glyph(emoji) + " " + votes(e, emoji), () =>
        react(e, emoji),
      );
      b.title = "Reakcja " + emoji;
      b.dataset.fk = e.id + emoji;
      if (mine[e.id] === emoji) b.setAttribute("aria-pressed", "true");
      bar.append(b);
    }
    actions.append(bar);
  }
  card.append(
    el("strong", kinds[e.type] || e.type, "tl-kind"),
    el("div", e.vessel_name || "Pojazd", "tl-ship"),
    meta,
    actions,
  );
  row.append(time, badge(e.type), card);
  return row;
}
function briefRow(e) {
  const row = el("div", null, "entry " + e.player_id),
    text = el("div");
  text.append(
    el("strong", (kinds[e.type] || e.type) + " · " + (e.vessel_name || "Pojazd")),
    el(
      "div",
      names[e.player_id] +
        " · " +
        when(e.real_timestamp) +
        " · UT " +
        fmt(e.game_ut, "s"),
      "meta",
    ),
  );
  row.append(badge(e.type), text);
  return row;
}
function buildLegend() {
  for (const kind of ["launch", "staging", "orbit", "landing", "splashdown"]) {
    const b = btn("", () => {
      $("kind").value = $("kind").value === kind ? "" : kind;
      page = 0;
      loadHistory();
    });
    b.dataset.kind = kind;
    b.title = kinds[kind];
    b.append(icon(kind), el("span", brief[kind]));
    $("legend").append(b);
  }
}
function drawArchive() {
  if (!archive) return;
  if (changed("log", feed.slice(0, 4).map((e) => e.id)))
    list("log", feed.slice(0, 4).map(briefRow), "Brak potwierdzonych zdarzeń.");
  const fleet = archive.vessels.map((v) => {
    const curr = nowData?.players[v.player_id];
    const active =
      curr &&
      stateOf(curr) === "online" &&
      curr.sample?.quality === "flight" &&
      (curr.sample?.vessel_id || curr.sample?.vessel_name) ===
        (v.vessel_id || v.vessel_name);
    return [v, !!active];
  });
  if (
    changed(
      "fleet",
      fleet.map(([v, a]) => [v.vessel_id, v.vessel_name, v.observed_at_utc, v.situation, a]),
    )
  )
    list(
      "fleet",
      fleet.map(([v, active]) => {
        const box = el("div", null, "entry " + v.player_id + (active ? " active" : "")),
          text = el("div"),
          history = btn("Historia pojazdu", () => {
            $("who").value = v.player_id;
            $("kind").value = "";
            $("ship").value = v.vessel_name || "";
            switchTab("history");
          });
        history.dataset.fk = "fleet" + (v.vessel_id || v.vessel_name);
        text.append(
          el("strong", v.vessel_name || v.vessel_id),
          el(
            "div",
            (active ? "Aktywna telemetria" : "Ostatnia obserwacja") +
              " · " +
              names[v.player_id] +
              " · " +
              (v.body || "—") +
              " · " +
              (phases[v.situation] || v.situation || "—") +
              " · " +
              when(v.observed_at_utc),
            "meta",
          ),
        );
        box.append(badge(scenes[v.situation] || "launch"), text, history);
        return box;
      }),
      "Brak obserwacji.",
    );
  const match = (e) =>
    (!$("who").value || $("who").value === e.player_id) &&
    (!$("kind").value || $("kind").value === e.type) &&
    (e.vessel_name || "").toLowerCase().includes($("ship").value.toLowerCase());
  const rows = archive.events.filter(match);
  for (const b of $("legend").children)
    b.setAttribute("aria-pressed", $("kind").value === b.dataset.kind);
  if (
    changed("timeline", [
      rows.map((e) => [e.id, EMOJI.map((emoji) => votes(e, emoji))]),
      replayEvent?.id,
      reactive(),
    ])
  ) {
    const nodes = [];
    let heading = "";
    for (const e of rows) {
      const date = e.real_timestamp ? day(e.real_timestamp, true) : "";
      if (date !== heading) nodes.push(el("h3", (heading = date), "tl-day"));
      nodes.push(eventCard(e));
    }
    list("timeline", nodes, "Brak pasujących zdarzeń na tej stronie.");
  }
  $("prev").disabled = page === 0;
  $("next").disabled = archive.events.length < 50 || !!packet;
  if (changed("sessions", [archive.sessions, archive.records]))
    list(
      "sessions",
      archive.sessions.map((s) => {
        const n = el("div", null, "session " + s.player),
          stats = archive.records.filter(
            (r) => r.player === s.player && r.sid === s.sid,
          ),
          head = el("strong");
        head.append(person(s.player), el("span", when(s.first * 1000)));
        n.append(
          head,
          el(
            "span",
            stats.map((r) => kinds[r.kind] + " ×" + r.n).join(" · ") ||
              "Brak potwierdzonych zdarzeń",
            "meta",
          ),
        );
        return n;
      }),
      "Brak sesji.",
    );
  if (changed("patches", archive.totals || []))
    list(
      "patches",
      Object.keys(names).map((p) => {
        const group = el("div", null, "patchrow " + p),
          set = el("div", null, "patchset");
        for (const kind of Object.keys(medals)) {
          const n =
              (archive.totals || []).find(
                (r) => r.player === p && r.kind === kind,
              )?.n || 0,
            medal = el("div", null, "medal" + (n ? " earned" : ""));
          medal.append(
            badge(kind),
            el("span", medals[kind]),
            el("small", n ? "×" + n : "jeszcze nie"),
          );
          set.append(medal);
        }
        group.append(el("strong", names[p] + " · osiągnięcia"), set);
        return group;
      }),
      "",
    );
  renderPress();
}

/* ---------- Gazeta ---------- */
function paper(article, event, figure) {
  const official = article.editorial_voice === "PATO Official",
    voice = voices[official ? "official" : "times"],
    column = el("section", null, "press-column " + (official ? "official" : "times")),
    mast = el("div", null, "mastblock"),
    line = el("div", null, "dateline");
  if (official) {
    const crest = draw("svg", { viewBox: "0 0 64 64", "aria-hidden": "true", class: "crest" });
    draw("use", { href: "#duck" }, crest);
    mast.append(crest);
  }
  mast.append(
    el("h2", article.editorial_voice, "masthead"),
    el("div", voice.tagline, "tagline"),
  );
  line.append(
    el("span", (event.body || "Kerbin") + ", " + (event.real_timestamp ? day(event.real_timestamp) : "bez daty")),
    el("span", voice.satire, "tag-satire"),
  );
  column.append(
    mast,
    line,
    el("div", voice.kicker[event.type] || "", "kicker"),
    el("h3", article.satire),
  );
  if (!official && figure) column.append(figure);
  for (const paragraph of article.paragraphs) column.append(el("p", paragraph));
  const foot = el("div", voice.foot, "signoff");
  if (official) {
    const seal = draw("svg", { viewBox: "0 0 120 120", "aria-hidden": "true", class: "seal" });
    seal.innerHTML = SEAL;
    column.append(seal);
  }
  column.append(foot);
  return column;
}
function spread(event) {
  const captions = {
    launch: "Rakieta wznosi się nad wyrzutnią.",
    orbit: "Statek z panelami słonecznymi okrąża planetę.",
    landing: "Lądownik stoi na powierzchni.",
    splashdown: "Kapsuła kołysze się na wodzie obok kaczki.",
  };
  const ship = event.vessel_name || "Pojazd",
    node = el("article", null, "press-spread " + event.player_id),
    dispatch = el("header", null, "press-dispatch"),
    heading = el("h2"),
    facts = el("dl", null, "facts"),
    figure = el("figure", null, "press-figure"),
    columns = el("div", null, "press-columns");
  heading.append(el("span", kinds[event.type] || event.type), " · " + ship);
  for (const [label, value] of [
    ["Gracz", names[event.player_id] || event.player_id],
    ["Miejsce", event.body],
    ["Czas", when(event.real_timestamp)],
    ["Czas gry", Number.isFinite(event.game_ut) ? "UT " + fmt(event.game_ut, "s") : null],
    ["Wysokość przy potwierdzeniu", Number.isFinite(event.alt_m) ? fmt(event.alt_m, "m") : null],
    [
      "Opadanie przed kontaktem",
      Number.isFinite(event.touchdown_m_s) ? words(velo(event.touchdown_m_s)) : null,
    ],
  ]) {
    if (!value) continue;
    const box = el("div");
    box.append(el("dt", label), el("dd", value));
    facts.append(box);
  }
  const text = el("div", null, "dispatch-text");
  text.append(
    el("div", "Fakty z telemetrii · depesza z dziennika lotów", "tag-fact"),
    heading,
    facts,
    btn("Zapis lotu w Kronice", () => {
      $("who").value = event.player_id;
      $("kind").value = event.type;
      $("ship").value = "";
      switchTab("history");
      openReplay(event);
    }, "link"),
  );
  dispatch.append(badge(event.type), text);
  figure.append(
    crop(event.type, captions[event.type] || "", true),
    el("figcaption", "Ilustracja redakcyjna"),
  );
  let placed = false;
  for (const article of archive.articles.filter((a) => a.event_id === event.id)) {
    const column = paper(article, event, placed ? null : figure);
    placed = placed || column.contains(figure);
    columns.append(column);
  }
  if (!placed) dispatch.append(figure);
  node.append(dispatch, columns);
  return node;
}
function renderPress() {
  if (tab !== "news") return;
  // A stage separation is a chronicle entry without an edition of its own.
  const printed = archive.events.filter((e) =>
    archive.articles.some((a) => a.event_id === e.id),
  );
  if (!changed("press", printed.map((e) => e.id))) return;
  const live = new Set(printed.map((e) => e.id));
  for (const id of spreads.keys()) if (!live.has(id)) spreads.delete(id);
  for (const event of printed)
    if (!spreads.has(event.id)) spreads.set(event.id, spread(event));
  list(
    "press",
    printed.map((e) => spreads.get(e.id)),
    "Pierwsze wydanie ukaże się po potwierdzonym zdarzeniu.",
  );
  list(
    "pressindex",
    printed.map((e) => {
      const b = btn("", () =>
        spreads.get(e.id)?.scrollIntoView({ behavior: "smooth", block: "start" }),
      );
      b.className = "indexchip " + e.player_id;
      b.dataset.fk = "idx" + e.id;
      b.append(
        icon(e.type),
        el("span", (kinds[e.type] || e.type) + " · " + (e.vessel_name || "Pojazd")),
        el("small", clock(e.real_timestamp)),
      );
      return b;
    }),
    "",
  );
}

function showFlightReplay(event) {
  for (const id of ["who", "kind", "ship"]) $(id).value = "";
  switchTab("history");
  openReplay(event);
}

function drawFlightTimeline(sample) {
  const events = feed.filter((event) =>
    event.player_id === followed && event.session_id === sample.session_id &&
    (event.vessel_id || event.vessel_name) === (sample.vessel_id || sample.vessel_name)
  ).slice(0, 6).reverse();
  if (!changed("flight-timeline", events.map((e) => e.id))) return;
  const timeline = $("flight-timeline");
  timeline.hidden = !events.length;
  timeline.replaceChildren(...events.map((event) =>
    btn(kinds[event.type] + " · " + clock(event.real_timestamp),
        () => showFlightReplay(event))));
}

let demoMission = false;
function renderMission({mission, can_start}) {
  $("mission-start").hidden = !can_start || (!!mission && !mission.complete);
  $("mission-start").textContent = packet ? "Pokaż przykładową misję" :
    mission?.complete ? "Rozpocznij kolejną misję" : "Rozpocznij misję";
  put($("mission-status"), packet ? (mission ? "Przykładowy przebieg" : "Podgląd misji w demie") :
    mission?.complete ? "Misja zakończona" :
    mission ? "Misja w toku" : can_start ? "Gotowa do rozpoczęcia" : "Czekamy na gospodarza");
  $("mission-pilots").replaceChildren(...Object.keys(names).map((id) => {
    const landing = mission?.landings[id];
    const row = el("p", names[id] + " · " + (landing ? "Lądowanie potwierdzone" : "Oczekuje na lądowanie"));
    if (landing) row.append(" ", btn("Powtórka", () => showFlightReplay(landing)));
    return row;
  }));
}

async function loadMission() {
  if (packet) {
    const landings = Object.fromEntries(Object.keys(names).map((id) => [
      id, archive?.events.find((e) => e.player_id === id && e.type === "landing" && e.body === "Mun")
    ]));
    renderMission({can_start: true, mission: demoMission ? {landings, complete: false} : null});
    return;
  }
  try {
    renderMission(await get("/api/v1/mission"));
  } catch {
    put($("mission-status"), "Misje chwilowo niedostępne.");
  }
}

$("mission-start").onclick = async () => {
  if (packet) {
    demoMission = true;
    return loadMission();
  }
  $("mission-start").disabled = true;
  try {
    const response = await fetch("/api/v1/mission", {method: "POST",
      headers: {"Content-Type": "application/json", "X-Pato-Intent": "mission"},
      body: JSON.stringify({kind: "mun-landing"})});
    if (!response.ok) throw Error();
    renderMission(await response.json());
  } catch {
    put($("mission-status"), "Nie udało się rozpocząć misji.");
  } finally {
    $("mission-start").disabled = false;
  }
};

async function loadLunaFleet() {
  try {
    const snapshot = await get("/api/v1/fleet");
    $("luna-fleet").hidden = snapshot.status === "disabled";
    put($("luna-status"), (snapshot.status === "online" ? "Ostatni odczyt" :
      snapshot.status === "connecting" ? "Oczekiwanie na odczyt" : "Nie można odświeżyć floty") +
      (snapshot.observed_at ? " · " + clock(snapshot.observed_at) : "") +
      (snapshot.truncated ? " · pierwsze 500 pojazdów" : ""));
    if (changed("luna-vessels", snapshot.vessels)) list("luna-vessels", snapshot.vessels.map((v) => {
      const box = el("details", null, "entry");
      const pos = v.lat == null || v.lon == null ? "Brak współrzędnych" :
        "Szerokość / długość: " + fmt(v.lat) + "° / " + fmt(v.lon) + "°";
      box.append(el("summary", v.name || "Pojazd " + v.id),
        el("p", (v.type || "Pojazd") + " · " + (v.alt == null ? "brak wysokości" : words(dist(v.alt)))),
        el("p", pos), el("small", "ID " + v.id));
      return box;
    }), "Brak pojazdów z Luny.");
  } catch {
    if (!$("luna-fleet").hidden) put($("luna-status"), "Flota chwilowo niedostępna.");
  }
}

function paint() {
  if (tab === "live") drawLive();
  drawArchive();
}
for (const id of ["who", "kind", "ship"])
  $(id).oninput = () => {
    page = 0;
    loadHistory();
  };
async function get(path) {
  const r = await fetch(path, { cache: "no-store" });
  if (!r.ok) throw Error(r.status);
  return r.json();
}
async function loadHistory() {
  const req = ++historyRequest;
  const params = new URLSearchParams({ page: String(page) });
  if (tab === "history") {
    params.set("player", $("who").value);
    params.set("kind", $("kind").value);
    params.set("vessel", $("ship").value);
  }
  try {
    const h = packet
      ? {
          ...packet.archives[packet.frames[tick].archive],
          sessions: packet.frames[tick].sessions,
          vessels: packet.frames[tick].vessels,
        }
      : await get("/api/v1/events?" + params);
    if (req !== historyRequest) return;
    archive = h;
    if (packet || (tab === "live" && page === 0)) feed = h.events;
    const top = h.events[0];
    if (
      tab === "live" &&
      page === 0 &&
      top &&
      lastEvent &&
      lastEvent !== top.id &&
      Date.now() - lastNotify > 15000
    ) {
      lastNotify = Date.now();
      if ($("auto").checked) followed = top.player_id;
      notice(
        kinds[top.type] +
          " · " +
          names[top.player_id] +
          (top.vessel_name ? " · " + top.vessel_name : ""),
        "event " + top.player_id,
      );
    }
    if (page === 0 && tab === "live") lastEvent = top?.id;
    paint();
  } catch {
    notice("Kronika chwilowo niedostępna.");
  }
}
$("prev").onclick = () => {
  page = Math.max(0, page - 1);
  loadHistory();
};
$("next").onclick = () => {
  page++;
  loadHistory();
};
function accept(d) {
  nowData = d;
  lastReceive = performance.now();
  connected = true;
  $("mode").textContent =
    d.source === "demo" ? "DEMO · dane fikcyjne" : "Kanał prywatny";
  $("mode").className = "mode " + (d.source === "demo" ? "demo" : "private");
  $("footer").textContent =
    d.source === "demo"
      ? "Symulacja dwóch graczy"
      : "Telemachus · odczyt klienta";
  if (d.problem)
    notice(
      d.problem === "low_disk"
        ? "Mało miejsca · zapis okresowy wstrzymany"
        : "Kronika niedostępna · telemetria w pamięci",
    );
  if (tab === "live") drawLive();
}
function start() {
  if (document.hidden) return;
  if (packet) {
    accept(packet.frames[tick].live);
    loadHistory();
    return;
  }
  loadHistory();
  loadLunaFleet();
  stream = new EventSource("/api/v1/stream");
  stream.onmessage = (e) => accept(JSON.parse(e.data));
  stream.onerror = () => {
    connected = false;
    notice("Przerwa w połączeniu · oczekiwanie na wznowienie");
    if (tab === "live") drawLive();
  };
  stream.onopen = () => notice("");
}
document.addEventListener("visibilitychange", () => {
  stream?.close();
  stream = null;
  if (!document.hidden) start();
});
addEventListener("resize", () => {
  if (tab === "live") drawLive();
  if (replay.length) scrub();
});
setInterval(() => {
  if (document.hidden) return;
  if (packet) {
    tick = (tick + 1) % packet.frames.length;
    accept(packet.frames[tick].live);
    loadHistory();
  } else if (tab === "live") drawLive();
}, 2000);
setInterval(() => {
  if (!packet && !document.hidden) loadHistory();
  if (tab === "missions" && !document.hidden) loadMission();
}, 6000);
setInterval(() => {
  if (!packet && !document.hidden && tab === "live") loadLunaFleet();
}, 15000);
const themes = { retro: "Retro", webcast: "Transmisja" };
function setTheme(name, keep) {
  if (!themes[name]) name = "retro";
  document.documentElement.dataset.theme = name;
  $("theme").lastElementChild.textContent = themes[name];
  $("theme").title = "Motyw: " + themes[name] + ". Kliknij, aby zmienić.";
  if (keep)
    try {
      localStorage.setItem("pato-theme", name);
    } catch {}
  paint();
  if (replay.length) scrub();
}
$("theme").onclick = () =>
  setTheme(
    document.documentElement.dataset.theme === "webcast" ? "retro" : "webcast",
    true,
  );
buildLive();
buildLegend();
try {
  setTheme(localStorage.getItem("pato-theme"));
} catch {
  setTheme("retro");
}
start();
