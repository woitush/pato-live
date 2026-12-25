/* PATO LIVE Atlas: the map of the Tracking view (variant C, Hybrid Space Companion).
   Layers: catalog.js (data) · kepler.js (geometry) · textures.js (art) · this file (drawing
   and interaction). It draws only when something changed: a new reading, a click, a resize.
   It asks the server for nothing; the portal hands it what it already has (see draw()). */
(function () {
  "use strict";
  const A = (window.Atlas = window.Atlas || {});
  const K = A.kepler,
    TX = A.textures,
    stats = A.stats;
  const fin = Number.isFinite;

  const PROFILES = {
    eco: { name: "ECO", dpr: 1, tex: 128, texNear: 256, surf: 512, spriteMax: 220, anim: 0, glow: 0, stars: 260, labels: 12 },
    standard: { name: "STANDARD", dpr: Math.min(devicePixelRatio || 1, 1.5), tex: 256, texNear: 512, surf: 1024, spriteMax: 560, anim: 420, glow: 1, stars: 900, labels: 26 },
    cinematic: { name: "CINEMATIC", dpr: Math.min(devicePixelRatio || 1, 2), tex: 512, texNear: 1024, surf: 1024, spriteMax: 900, anim: 700, glow: 1.4, stars: 2200, labels: 40 },
  };
  const PROFILE_ORDER = ["eco", "standard", "cinematic"];
  // Variant C: true-looking bodies, few labels, the data kept legible.
  const LOOK = { scale: 1.15, desat: 0.06, glow: 0.65, orbit: "rgba(160,192,238,0.22)", amb: 0.06, lz: 0.2 };
  const TYPES = ["vessel", "station", "satellite", "base", "rover", "lander", "probe", "flag", "debris", "site", "target"];
  // Three kinds of line, told apart by their pattern first and their colour second:
  // an orbit from a reading, the path ahead of a vessel, and a target orbit to aim for.
  const LINE = {
    measured: { w: 1.5, a: 0.62 },
    fleet: { w: 1, a: 0.42 },
    approx: { w: 1.3, a: 0.5, dash: [6, 5] },
    ahead: { w: 2.6, a: 0.95, dash: [0.1, 6], cap: "round" },
    target: { w: 1.6, a: 0.95, dash: [11, 4, 2, 4], band: 7 },
  };
  const TARGET_COLOR = "#5fe0c8";
  const LINE_KEYS = ["measured", "approx", "ahead", "target", "open"];
  const SWATCH = {
    measured: '<path d="M1 5h30"/>',
    approx: '<path d="M1 5h30" stroke-dasharray="6 5"/>',
    ahead: '<path d="M2 5h20" stroke-width="2.6" stroke-linecap="round" stroke-dasharray="0.1 6"/><path d="M31 5l-6-3.5v7z" fill="currentColor" stroke="none"/>',
    target: '<path d="M1 5h30" stroke-width="7" opacity="0.22"/><path d="M1 5h30" stroke-dasharray="11 4 2 4"/>',
    open: '<path d="M1 5h20M21 1.5 25 5l-4 3.5M26 1.5 30 5l-4 3.5"/>',
  };
  const swatch = (k) => `<svg class="at-swatch" viewBox="0 0 32 10" aria-hidden="true">${SWATCH[k]}</svg>`;
  const TYPE_COLOR = { station: "#8fd3ff", satellite: "#b7c4ff", base: "#3ddc97", rover: "#f5d06f", lander: "#e7edf6", probe: "#d7a6ff", vessel: "#e7edf6", flag: "#ffd84a", debris: "#8c97ab" };
  // Luna's vessel types, as the game names them, onto the map's layers.
  const LUNA_TYPE = { ship: "vessel", plane: "vessel", eva: "vessel", unknown: "vessel", station: "station", relay: "satellite", probe: "probe", lander: "lander", rover: "rover", base: "base", flag: "flag", debris: "debris", spaceobject: "debris" };
  A.layerOf = (type) => LUNA_TYPE[String(type || "").toLowerCase()] || "vessel";
  const LEVELS = ["system", "planet", "orbit", "surface"];
  const depth = (l) => Math.max(0, LEVELS.indexOf(l));
  const ICON = {
    vessel: '<path d="M8 1.5c2 1.6 3 4 3 7v3H5v-3c0-3 1-5.4 3-7z"/><path d="M5 11.5 3.5 14M11 11.5l1.5 2.5M8 11.5V14"/>',
    lander: '<path d="M4.5 9h7l-1-4h-5z"/><path d="M5 9 3 13.5M11 9l2 4.5M8 5V2.5"/>',
    station: '<rect x="6" y="6" width="4" height="4"/><path d="M1.5 8H6M10 8h4.5M2 5.5v5M14 5.5v5M8 2v4M8 10v4"/>',
    satellite: '<rect x="6" y="6" width="4" height="4" transform="rotate(45 8 8)"/><path d="M2 2l3 3M11 11l3 3"/><path d="M11 3.5a2.5 2.5 0 0 1 1.5 1.5"/>',
    base: '<path d="M2 13h12M3.5 13a4.5 4.5 0 0 1 9 0"/><path d="M8 8.5V5.5h3"/>',
    rover: '<rect x="3" y="6" width="10" height="4" rx="1"/><circle cx="5" cy="12" r="1.5"/><circle cx="11" cy="12" r="1.5"/><path d="M10 6V3.5"/>',
    probe: '<circle cx="8" cy="9" r="3.5"/><path d="M8 5.5V1.5M5.5 2.5 8 1.5l2.5 1"/>',
    flag: '<path d="M4 14.5V1.5"/><path d="M4 2h8l-2 3 2 3H4"/>',
    debris: '<path d="M3 9l3-5 4 2 3 5-5 3z"/>',
    site: '<circle cx="8" cy="8" r="5.5"/><circle cx="8" cy="8" r="1.5"/>',
    target: '<circle cx="8" cy="8" r="4.5" stroke-dasharray="3 2"/><path d="M8 1v3M8 12v3M1 8h3M12 8h3"/>',
  };
  const icon = (k) => `<svg viewBox="0 0 16 16" aria-hidden="true">${ICON[k] || ICON.vessel}</svg>`;
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  function hexA(h, a) {
    const n = /^#[0-9a-f]{6}$/i.test(h) ? parseInt(h.slice(1), 16) : 0xe7edf6;
    return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
  }

  A.mount = function (host, ui) {
    const cat = A.catalog("stock");
    const saved = (() => {
      try {
        return JSON.parse(localStorage.getItem("pato-atlas") || "{}");
      } catch {
        return {};
      }
    })();
    const reduced = matchMedia("(prefers-reduced-motion: reduce)");
    const lowEnd = navigator.connection?.saveData || (navigator.deviceMemory && navigator.deviceMemory <= 2);
    const st = {
      level: LEVELS.includes(saved.level) ? saved.level : "system",
      body: cat.known(saved.body) ? saved.body : cat.sys.star,
      follow: saved.follow ?? true,
      profile: PROFILES[saved.profile] ? saved.profile : lowEnd ? "eco" : "standard",
      filters: Object.assign(Object.fromEntries(TYPES.map((k) => [k, k !== "debris"])), saved.filters || {}),
      globe: !!saved.globe,
      // The orbit level: seen from above the pole, or square-on to the followed orbit's plane.
      view: saved.view === "plane" ? "plane" : "pole",
      globeLon: 0,
      cam: { s: 1, x: 0, y: 0 },
      sel: null,
    };
    const persist = () => {
      try {
        const { level, body, follow, profile, filters, globe, view } = st;
        localStorage.setItem("pato-atlas", JSON.stringify({ level, body, follow, profile, filters, globe, view }));
      } catch {}
    };
    const P = () => PROFILES[st.profile];
    let W0 = { lang: "pl", players: [], fleet: [], vessels: [], places: [], bodies: [], subspaces: [], names: {} };

    /* ---------- text ---------- */
    const t = (key, ...a) => {
      const v = A.L[key];
      if (!v) return key;
      const pair = typeof v === "function" ? v(...a) : v;
      return pair[W0.lang === "en" ? 1 : 0];
    };
    const loc = () => (W0.lang === "en" ? "en-GB" : "pl-PL");
    const nf = (x, d = 0) => x.toLocaleString(loc(), { maximumFractionDigits: d, minimumFractionDigits: d });
    function dist(m) {
      const a = Math.abs(m);
      if (a < 10000) return nf(m) + " m";
      if (a < 1e7) return nf(m / 1000, a < 1e5 ? 1 : 0) + " km";
      if (a < 1e9) return nf(m / 1e6, 1) + " Mm";
      return nf(m / 1e9, 1) + " Gm";
    }
    // Real time, for the age of a reading.
    function span(s) {
      s = Math.abs(s);
      if (s < 90) return Math.round(s) + " s";
      if (s < 5400) return Math.round(s / 60) + " min";
      if (s < 172800) return Math.round(s / 3600) + " h";
      return Math.round(s / 86400) + (W0.lang === "en" ? " d" : " dni");
    }
    // Game time, in Kerbin days of 6 hours.
    function gspan(s) {
      s = Math.abs(s);
      if (s < 3600) return Math.round(s / 60) + " min";
      const d = Math.floor(s / 21600),
        h = Math.round((s - d * 21600) / 3600);
      return (d ? d + " d " : "") + h + " h";
    }
    const pname = (id) => W0.names[id] || id;
    const latlon = (lat, lon) => `${nf(Math.abs(lat), 1)}°${lat >= 0 ? "N" : "S"} ${nf(Math.abs(lon), 1)}°${lon >= 0 ? "E" : "W"}`;

    /* ---------- the world at one moment ---------- */
    // Positions are drawn for one game time: the followed player's. Other clocks are noted.
    function ref() {
      const ps = W0.players.filter((p) => fin(p.ut));
      const p = ps.find((x) => x.id === W0.refId) || ps[0];
      if (p) return { ut: p.ut, who: p.id };
      const ss = W0.subspaces || [];
      if (ss.length) return { ut: Math.max(...ss.map((s) => s.time_s)), who: null };
      return { ut: null, who: null };
    }
    const bodyUT = () => ref().ut ?? 0;
    const objects = () => [...W0.fleet, ...W0.vessels].filter((o) => st.filters[o.type] !== false && cat.known(o.body));
    const players = () => W0.players.filter((p) => cat.known(p.body));
    // Target orbits: an optional layer. A portal that has no source for them hands over
    // none, and then nothing of the layer shows: no line, no legend entry, no filter.
    // A target whose elements do not make a closed orbit is left out.
    const targets = () =>
      !W0.targetManaged && st.filters.target === false
        ? []
        : (W0.targets || []).map((g) => ({ ...g, orbit: K.fromElements(g) })).filter((g) => g.key && g.orbit && cat.known(g.body));
    // In flight with no orbit in the reading: the path is not drawn, and the legend says so.
    const noOrbit = (p) => !p.orbit && !p.onGround;
    const objKind = (o) => (o.orbit && !o.onGround ? "computed" : "historic");
    const objPos = (o, ut) => (o.orbit ? K.position(o.orbit, cat.get(o.body).gm, fin(ut) ? ut : o.orbit.epoch) : null);
    const playerKind = (p) => (p.state === "online" ? "real" : "historic");

    /* ---------- DOM ---------- */
    host.classList.add("atlas-host");
    host.tabIndex = 0;
    host.setAttribute("role", "application");
    host.innerHTML =
      '<canvas class="at-canvas" aria-hidden="true"></canvas><div class="at-overlay"></div><div class="at-card" hidden></div>';
    const canvas = host.querySelector(".at-canvas"),
      ctx = canvas.getContext("2d"),
      overlay = host.querySelector(".at-overlay"),
      card = host.querySelector(".at-card"),
      tools = ui.tools;
    const root = host.closest(".trmap") || host;
    tools.hidden = false;
    let W = 0,
      H = 0,
      dpr = 1;
    function resize() {
      dpr = P().dpr;
      W = Math.round(host.clientWidth);
      H = Math.round(host.clientHeight);
      canvas.width = Math.max(1, Math.round(W * dpr));
      canvas.height = Math.max(1, Math.round(H * dpr));
      canvas.style.width = W + "px";
      canvas.style.height = H + "px";
      starCache = null;
    }
    let starCache = null;
    function stars() {
      const n = P().stars,
        key = [W, H, n, dpr].join("|");
      if (starCache?.key === key) return starCache.c;
      const c = document.createElement("canvas");
      c.width = Math.max(1, W * dpr);
      c.height = Math.max(1, H * dpr);
      const g = c.getContext("2d");
      g.scale(dpr, dpr);
      let seed = 7;
      const rnd = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
      for (let i = 0; i < n; i++) {
        const x = rnd() * W,
          y = rnd() * H,
          m = rnd();
        g.globalAlpha = 0.15 + m * m * 0.75;
        g.fillStyle = m > 0.92 ? "#ffe2b8" : m > 0.85 ? "#bcd4ff" : "#ffffff";
        g.fillRect(x, y, m > 0.97 ? 1.6 : 1, m > 0.97 ? 1.6 : 1);
      }
      starCache = { key, c };
      return c;
    }

    /* ---------- camera ---------- */
    const S = (x, y) => [W / 2 + st.cam.x + x * st.cam.s, H / 2 + st.cam.y + y * st.cam.s];
    const fitR = () => Math.min(W, H) * (W < 720 ? 0.4 : 0.4);

    /* ---------- drawing helpers ---------- */
    function body(id, x, y, r, lightAngle, o = {}) {
      const b = cat.get(id),
        p = P();
      if (r < 0.8) return;
      const glow = p.glow * LOOK.glow;
      if (b.look.recipe === "star" && glow) {
        const g = ctx.createRadialGradient(x, y, r * 0.6, x, y, r * (3 + 2 * glow));
        g.addColorStop(0, "rgba(255,200,110,0.55)");
        g.addColorStop(0.25, "rgba(255,170,70,0.16)");
        g.addColorStop(1, "rgba(255,150,60,0)");
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.arc(x, y, r * (3 + 2 * glow), 0, Math.PI * 2);
        ctx.fill();
      } else if (b.atm && glow && b.look.atm) {
        const ra = r * (1 + Math.max(0.06, (b.atm / b.R) * 1.4));
        const g = ctx.createRadialGradient(x, y, r * 0.92, x, y, ra);
        g.addColorStop(0, hexA(b.look.atm, 0.5 * Math.min(1, glow)));
        g.addColorStop(1, hexA(b.look.atm, 0));
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.arc(x, y, ra, 0, Math.PI * 2);
        ctx.fill();
      }
      const D = Math.max(2, Math.min(p.spriteMax, r * 2 * dpr));
      const flat = (st.profile === "eco" && D < 24) || b.unknown;
      const spr = flat
        ? null
        : TX.sphere(b.look.recipe, D, { light: lightAngle, emissive: b.look.recipe === "star", texW: D > 300 ? p.texNear : p.tex, ambient: LOOK.amb, lz: LOOK.lz, desat: LOOK.desat, lon0: o.lon0 || 0 });
      if (spr) ctx.drawImage(spr, x - r, y - r, r * 2, r * 2);
      else {
        // No texture (yet): a shaded disc in the body's tint.
        const g = ctx.createRadialGradient(x + Math.cos(lightAngle) * r * 0.5, y + Math.sin(lightAngle) * r * 0.5, r * 0.1, x, y, r);
        g.addColorStop(0, b.look.tint);
        g.addColorStop(1, "#05080f");
        ctx.fillStyle = b.look.recipe === "star" ? b.look.tint : g;
        ctx.beginPath();
        ctx.arc(x, y, r, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    function polyline(pts, color, width, dash) {
      if (pts.length < 2) return;
      ctx.strokeStyle = color;
      ctx.lineWidth = width;
      ctx.setLineDash(dash || []);
      ctx.beginPath();
      pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
      ctx.stroke();
      ctx.setLineDash([]);
    }
    // A line of one of the LINE kinds, noted for the legend. A path is never closed here:
    // a whole ellipse already ends where it began, and an open one keeps its two ends.
    const lines = new Set();
    function trace(pts, color, kind, dim = 1) {
      if (pts.length < 2) return;
      const s = LINE[kind];
      lines.add(kind === "fleet" ? "measured" : kind);
      if (s.band) polyline(pts, hexA(color, 0.13 * dim), s.band);
      ctx.lineCap = s.cap || "butt";
      polyline(pts, hexA(color, s.a * dim), s.w, s.dash);
      ctx.lineCap = "butt";
    }
    // The stretches of a path whose points pass a test, each with `pad` neighbours kept at
    // its ends so that two complementary sets of stretches meet without a gap.
    function runs(pts, keep, pad = 0) {
      const out = [];
      let from = -1;
      for (let i = 0; i <= pts.length; i++) {
        const ok = i < pts.length && keep(pts[i]);
        if (ok && from < 0) from = i;
        else if (!ok && from >= 0) {
          out.push(pts.slice(Math.max(0, from - pad), Math.min(pts.length, i + pad)));
          from = -1;
        }
      }
      return out;
    }
    // The outbound end of an open path: two open chevrons, unlike the filled arrow of a heading.
    function openEnd(x, y, ang, color) {
      lines.add("open");
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(ang);
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      for (const d of [0, 6]) {
        ctx.moveTo(d - 4, -5);
        ctx.lineTo(d + 1, 0);
        ctx.lineTo(d - 4, 5);
      }
      ctx.stroke();
      ctx.restore();
    }
    // The anchor of a target orbit: a reticle, a shape no vessel or body marker has.
    function reticle(x, y, color) {
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.arc(x, y, 4.5, 0, Math.PI * 2);
      for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        ctx.moveTo(x + dx * 4.5, y + dy * 4.5);
        ctx.lineTo(x + dx * 9, y + dy * 9);
      }
      ctx.stroke();
    }
    // A node of the followed orbit: a small triangle, pointing north for the ascending one.
    function nodeMark(x, y, north, color) {
      const s = north ? -1 : 1;
      ctx.fillStyle = "#0a1120";
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(x, y + s * 5);
      ctx.lineTo(x - 4.5, y - s * 3.5);
      ctx.lineTo(x + 4.5, y - s * 3.5);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    }
    function dot(x, y, r, fill, stroke) {
      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2);
      if (fill) {
        ctx.fillStyle = fill;
        ctx.fill();
      }
      if (stroke) {
        ctx.strokeStyle = stroke;
        ctx.lineWidth = 1.5;
        ctx.stroke();
      }
    }
    // One marker per kind of position: solid live, hollow computed, greyed last known, diamond schematic.
    const shown = new Set();
    function kindMark(x, y, kind, color, r = 4.5) {
      shown.add(kind);
      if (kind === "real") {
        dot(x, y, r + 4, hexA(color, 0.18));
        dot(x, y, r, color, "#0a1120");
      } else if (kind === "computed") dot(x, y, r - 0.5, "#0a1120", color);
      else if (kind === "historic") dot(x, y, r - 0.5, hexA(color, 0.25), hexA(color, 0.7));
      else {
        ctx.save();
        ctx.translate(x, y);
        ctx.rotate(Math.PI / 4);
        ctx.strokeStyle = color;
        ctx.lineWidth = 1.5;
        ctx.strokeRect(-r * 0.7, -r * 0.7, r * 1.4, r * 1.4);
        ctx.restore();
      }
    }
    function arrowAt(x, y, ang, color) {
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(ang);
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.moveTo(7, 0);
      ctx.lineTo(-3, -4);
      ctx.lineTo(-1, 0);
      ctx.lineTo(-3, 4);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    }
    // The direction of the star, seen from a body: opposite to where the body is around it.
    function lightOf(bid) {
      const b = cat.get(bid);
      let id = bid;
      if (b.parent && b.parent !== cat.sys.star) id = b.parent;
      const o = cat.get(id).orbit;
      if (!o) return -Math.PI * 0.75;
      const hp = K.position(o, cat.get(cat.get(id).parent).gm, bodyUT());
      return hp ? Math.atan2(hp.y, -hp.x) : -Math.PI * 0.75;
    }
    function sunPointer(cx, cy, la, R) {
      const x = cx + Math.cos(la) * R * 1.12 * Math.min(1, st.cam.s),
        y = cy + Math.sin(la) * R * 1.12 * Math.min(1, st.cam.s);
      // Kept clear of the crumbs, the tool column on the right and the legend.
      const lx = Math.max(40, Math.min(W - 140, x)),
        ly = Math.max(W < 760 ? 140 : 70, Math.min(H - (W < 760 ? 200 : 110), y));
      arrowAt(lx, ly, la, "rgba(255,207,107,0.8)");
      ctx.fillStyle = "rgba(255,207,107,0.85)";
      ctx.font = "11px Bahnschrift, 'Segoe UI', sans-serif";
      ctx.textAlign = lx > W / 2 ? "right" : "left";
      ctx.fillText(cat.sys.star, lx + (lx > W / 2 ? -12 : 12), ly + 4);
      ctx.textAlign = "start";
    }

    /* ---------- overlay: buttons over the canvas, with labels that never overlap ---------- */
    let items = [];
    const push = (it) => items.push(it);
    const pool = new Map();
    // Where a label may go, the wanted side first. Left is only ever asked for.
    const SIDES = { right: ["right", "up", "down"], left: ["left", "up", "down", "right"], up: ["up", "right", "left", "down"], down: ["down", "up", "right"] };
    function placeOverlay() {
      const max = P().labels,
        boxes = [],
        seen = new Set();
      const hit = (b) => boxes.some((o) => b.l < o.r && b.r > o.l && b.t < o.b && b.b > o.t);
      items.sort((a, b) => (b.pri || 0) - (a.pri || 0));
      let count = 0;
      for (const it of items) {
        if (it.x < -40 || it.y < -40 || it.x > W + 40 || it.y > H + 40 || seen.has(it.key)) continue;
        seen.add(it.key);
        let el = pool.get(it.key);
        if (!el) {
          el = document.createElement("button");
          el.type = "button";
          overlay.appendChild(el);
          pool.set(it.key, el);
        }
        const r = Math.max(8, it.r || 8);
        el.style.left = it.x - r + "px";
        el.style.top = it.y - r + "px";
        el.style.width = el.style.height = r * 2 + "px";
        el.className = "mk " + (it.cls || "") + (it.sel ? " sel" : "");
        el.setAttribute("aria-label", [it.label, it.sub].filter(Boolean).join(", ") || it.key);
        el.dataset.at = it.act;
        el.dataset.id = it.id;
        let lab = "";
        if (it.label && (it.always || it.sel || count < max)) {
          const w = Math.max(String(it.label).length, String(it.sub || "").length) * 6.6 + 12,
            h = it.sub ? 30 : 16;
          // The preferred side first, then the others: the first place that is on screen and free.
          const at = {
            right: { l: it.x + r + 2, r: it.x + r + 2 + w, t: it.y - h / 2, b: it.y + h / 2 },
            left: { l: it.x - r - 2 - w, r: it.x - r - 2, t: it.y - h / 2, b: it.y + h / 2 },
            down: { l: it.x - w / 2, r: it.x + w / 2, t: it.y + r + 2, b: it.y + r + 2 + h },
            up: { l: it.x - w / 2, r: it.x + w / 2, t: it.y - r - 2 - h, b: it.y - r - 2 },
          };
          const side = (SIDES[it.side] || SIDES.down).find((s) => {
            const b = at[s];
            return !hit(b) && b.l > 0 && b.r < W && b.t > 0 && b.b < H;
          });
          if (side) {
            boxes.push(at[side]);
            count++;
            lab = `<span class="lb ${side}"><b>${esc(it.label)}</b>${it.sub ? `<small>${esc(it.sub)}</small>` : ""}</span>`;
          }
        }
        const html = (it.inner || "") + lab;
        if (el._html !== html) {
          el.innerHTML = html;
          el._html = html;
        }
        boxes.push({ l: it.x - r * 0.6, r: it.x + r * 0.6, t: it.y - r * 0.6, b: it.y + r * 0.6 });
      }
      for (const [k, el] of pool)
        if (!seen.has(k)) {
          el.remove();
          pool.delete(k);
        }
    }
    const isSel = (t2, id) => st.sel?.t === t2 && st.sel.id === id;
    const playerItem = (p, x, y, r, sub) =>
      push({ key: "p:" + p.id, x, y, r, act: "player", id: p.id, label: p.vessel || pname(p.id), sub, cls: "pl " + p.id, side: "right", pri: p.id === W0.refId ? 10 : 9, always: true, sel: p.id === W0.refId });
    // A target orbit's name sits at its far point, by a reticle. It opens the target's card.
    function targetItem(g, x, y, side) {
      reticle(x, y, TARGET_COLOR);
      push({ key: "t:" + g.key, x, y, r: 11, act: "target", id: g.key, label: g.name || t("targetOrbit"), sub: g.client ? t("targetFor", g.client) : "", cls: "tg", side, pri: 4, sel: isSel("target", g.key) });
    }
    const farPoint = (o, rMax) => [K.at(o, 180), K.at(o, 0)].find((q) => q && q.r <= rMax) || null;
    // The targets around one body on a level with a compressed scale, seen from the pole.
    function flatTargets(bid, proj, rMax) {
      for (const g of targets().filter((x) => x.body === bid)) {
        trace(K.path(g.orbit, 200, rMax).map(proj), TARGET_COLOR, "target");
        const far = farPoint(g.orbit, rMax);
        if (far) targetItem(g, ...proj(far), "right");
      }
    }
    // The path of a vessel on such a level, and the double chevron where it leaves the sphere of influence.
    function flatOrbit(o, color, proj, rMax, steps) {
      const path = K.path(o, steps, rMax),
        pts = path.map(proj);
      trace(pts, color, o.approx ? "approx" : "measured");
      if (!path.closed && pts.length > 1) lines.add("open");
      if (path.exit && pts.length > 1) {
        const [x, y] = pts[pts.length - 1],
          [x0, y0] = pts[pts.length - 2];
        openEnd(x, y, Math.atan2(y - y0, x - x0), color);
      }
    }

    /* ---------- level 1: the star system ---------- */
    const planets = () => cat.bodies.filter((b) => b.parent === cat.sys.star);
    function countIn(pid) {
      const ids = new Set([pid, ...cat.children(pid).map((m) => m.id)]);
      return objects().filter((o) => ids.has(o.body)).length;
    }
    function drawSystem() {
      const R = fitR(),
        ut = bodyUT(),
        star = cat.get(cat.sys.star);
      const maxA = Math.max(...planets().map((b) => b.orbit.sma * (1 + b.orbit.ecc)));
      const f = (d) => Math.sqrt(d / maxA) * R;
      const proj = (p) => {
        const r = Math.hypot(p.x, p.y) || 1,
          k = f(r) / r;
        return S(p.x * k, -p.y * k);
      };
      const [sx, sy] = S(0, 0);
      const sunR = Math.max(10, R * 0.055 * LOOK.scale) * Math.sqrt(st.cam.s);
      const live = new Map(players().map((p) => [cat.planetOf(p.body), p]));
      for (const b of planets()) {
        const p = live.get(b.id);
        polyline(K.path(b.orbit, 160).map(proj), p ? hexA(p.color, 0.55) : LOOK.orbit, p ? 1.4 : 1);
      }
      body(cat.sys.star, sx, sy, sunR, 0);
      push({ key: "b:" + cat.sys.star, x: sx, y: sy, r: sunR, act: "body", id: cat.sys.star, label: cat.sys.star, cls: "body", pri: 5, always: true, sel: isSel("body", cat.sys.star) });
      for (const b of planets()) {
        const [x, y] = proj(K.position(b.orbit, star.gm, ut));
        const r = Math.max(3.5, (4 + 5.2 * Math.log10(b.R / 40000)) * LOOK.scale) * Math.sqrt(st.cam.s);
        body(b.id, x, y, r, Math.atan2(sy - y, sx - x));
        const n = countIn(b.id),
          moons = cat.children(b.id).length;
        push({ key: "b:" + b.id, x, y, r: r + 4, act: "body", id: b.id, label: b.id, sub: n ? t("objects", n) : moons ? t("moons", moons) : "", cls: "body", pri: 4 + (n ? 1 : 0), sel: isSel("body", b.id) });
      }
      // Vessels on their way between planets: their own orbit around the star.
      flatTargets(cat.sys.star, proj, star.soi);
      for (const p of players().filter((q) => q.body === cat.sys.star && q.orbit)) {
        flatOrbit(p.orbit, p.color, proj, star.soi, 200);
        const here = K.at(p.orbit, p.orbit.nu);
        if (here) {
          const [x, y] = proj(here);
          kindMark(x, y, playerKind(p), p.color, 5);
          playerItem(p, x, y, 11, pname(p.id) + " · " + t("helio"));
        }
      }
      // Everyone else: a badge by the planet whose system they are in.
      const stack = {};
      for (const p of players().filter((q) => q.body !== cat.sys.star)) {
        const pid = cat.planetOf(p.body),
          [x, y] = proj(K.position(cat.get(pid).orbit, star.gm, ut)),
          k = (stack[pid] = (stack[pid] || 0) + 1);
        const px = x + 26 + (k - 1) * 4,
          py = y - 22 - (k - 1) * 30;
        polyline([[x, y], [px, py]], hexA(p.color, 0.6), 1);
        kindMark(px, py, playerKind(p), p.color, 5);
        playerItem(p, px, py, 11, pname(p.id) + " · " + p.body);
      }
      return t("scaleSystem");
    }

    /* ---------- level 2: a planet and its moons ---------- */
    function drawPlanet(pid) {
      const R = fitR(),
        ut = bodyUT(),
        pb = cat.get(pid);
      const moons = cat.children(pid);
      const orbs = objects().filter((o) => o.body === pid && o.orbit && !o.onGround);
      const pls = players().filter((p) => p.body === pid && p.orbit && !p.onGround);
      const reachOf = (o) => Math.min(pb.soi, K.ellipse(o) ? o.sma * (1 + o.ecc) : pb.soi);
      const aims = targets().filter((g) => g.body === pid);
      const reach = Math.max(...moons.map((m) => reachOf(m.orbit)), ...orbs.map((o) => reachOf(o.orbit)), ...pls.map((p) => reachOf(p.orbit)), ...aims.map((g) => reachOf(g.orbit)), pb.R * 8);
      const Rp = Math.min(R * 0.2, Math.max(18, R * 0.14 * LOOK.scale));
      const f = (d) => Rp * 1.25 + (R - Rp * 1.25) * Math.sqrt(Math.max(0, d - pb.R) / (reach - pb.R));
      const proj = (p) => {
        const r = Math.hypot(p.x, p.y) || 1,
          k = f(r) / r;
        return S(p.x * k, -p.y * k);
      };
      const [cx, cy] = S(0, 0);
      const la = lightOf(pid);
      if (pb.orbit) sunPointer(cx, cy, la, R);
      for (const m of moons) polyline(K.path(m.orbit, 160).map(proj), LOOK.orbit, 1);
      for (const o of orbs) trace(K.path(o.orbit, 120, pb.soi).map(proj), TYPE_COLOR[o.type], "fleet");
      flatTargets(pid, proj, pb.soi);
      for (const p of pls) flatOrbit(p.orbit, p.color, proj, pb.soi, 160);
      const rp = Rp * Math.sqrt(st.cam.s);
      body(pid, cx, cy, rp, la);
      push({ key: "b:" + pid, x: cx, y: cy, r: rp, act: "body", id: pid, label: pid, sub: t(pb.parent === cat.sys.star ? "planet" : "moon"), cls: "body", pri: 6, always: true, sel: isSel("body", pid) });
      for (const m of moons) {
        const [x, y] = proj(K.position(m.orbit, pb.gm, ut));
        const r = Math.max(5, Math.min(rp * 0.55, rp * Math.sqrt(m.R / pb.R) * 0.9));
        body(m.id, x, y, r, la);
        const n = objects().filter((o) => o.body === m.id).length;
        push({ key: "b:" + m.id, x, y, r: r + 4, act: "body", id: m.id, label: m.id, sub: n ? t("objects", n) : "", cls: "body", pri: 5, sel: isSel("body", m.id) });
        players()
          .filter((p) => p.body === m.id)
          .forEach((p, i) => {
            const a = ((p.lon || 0) * Math.PI) / 180,
              px = x + Math.cos(a) * (r + 10 + i * 8),
              py = y - Math.sin(a) * (r + 10 + i * 8);
            kindMark(px, py, playerKind(p), p.color, 4.5);
            playerItem(p, px, py, 10, pname(p.id) + " · " + m.id);
          });
      }
      for (const o of orbs) {
        const pos = objPos(o, ut);
        if (!pos) continue;
        const [x, y] = proj(pos);
        kindMark(x, y, "computed", TYPE_COLOR[o.type], 3.5);
        push({ key: "o:" + o.key, x, y, r: 8, act: "obj", id: o.key, label: o.name, cls: "ob", pri: 3, inner: `<i class="ic">${icon(o.type)}</i>`, sel: isSel("obj", o.key) });
      }
      const ground = objects().filter((o) => o.body === pid && o.onGround);
      if (ground.length) notes.push(t("onSurface", ground.length, pid));
      for (const p of players().filter((q) => q.body === pid && (q.onGround || !q.orbit))) {
        const a = ((p.lon || 0) * Math.PI) / 180,
          x = cx + Math.cos(a) * rp,
          y = cy - Math.sin(a) * rp;
        kindMark(x, y, "schematic", p.color, 5);
        playerItem(p, x, y, 10, pname(p.id) + " · " + (p.onGround ? t("surfaceObj") : fin(p.alt) ? dist(p.alt) : t("k.schematic")));
        if (noOrbit(p)) notes.push(t("noOrbit", p.vessel || pname(p.id)));
      }
      for (const p of pls) {
        const here = K.at(p.orbit, p.orbit.nu);
        if (!here) continue;
        const [x, y] = proj(here);
        kindMark(x, y, playerKind(p), p.color, 5);
        playerItem(p, x, y, 10, pname(p.id) + " · " + dist(p.alt));
      }
      return t("scalePlanet");
    }

    /* ---------- level 3: the orbit at true scale ---------- */
    const niceStep = (s) => {
      const raw = s / 3,
        p = Math.pow(10, Math.floor(Math.log10(raw || 1))),
        n = raw / p;
      return (n < 1.5 ? 1 : n < 3.5 ? 2 : n < 7.5 ? 5 : 10) * p;
    };
    function drawOrbit(bid) {
      const b = cat.get(bid),
        ut = ref().ut;
      const orbs = objects().filter((o) => o.body === bid && o.orbit && !o.onGround);
      const pls = players().filter((p) => p.body === bid);
      const flying = pls.filter((p) => p.orbit && !p.onGround);
      const aims = targets().filter((g) => g.body === bid);
      const reachOf = (o) => Math.min(b.soi, K.ellipse(o) ? o.sma * (1 + o.ecc) : b.R * 4);
      const tracked = flying.find((p) => p.id === W0.refId);
      // The orbit the picture is about: the followed pilot's, else that of the selected object or target.
      const picked = st.sel?.t === "obj" ? orbs.find((o) => o.key === st.sel.id) : st.sel?.t === "target" ? aims.find((g) => g.key === st.sel.id) : null;
      const lead = (tracked || picked)?.orbit || null;
      // The point of view. An orbit whose plane is not known has no plane to look at square-on.
      const plane = st.view === "plane" && !!lead && !lead.approx;
      const V = plane ? K.planeView(lead) : K.TOP;
      orbitView = { can: !!lead && !lead.approx, plane };
      const see = (p) => K.project(p, V);

      // What the frame has to hold: the body with its atmosphere, the followed orbit as it
      // looks from here, and the target orbits. Without a followed pilot, every orbit here.
      const held = [];
      let reach = 0;
      const ring = (r) => {
        held.push({ x: -r, y: -r }, { x: r, y: r });
        reach = Math.max(reach, r);
      };
      const hold = (o, rMax) => {
        for (const p of K.path(o, 72, rMax)) {
          const q = see(p);
          held.push(q);
          reach = Math.max(reach, Math.hypot(q.x, q.y));
        }
      };
      ring((b.R + b.atm) * 1.1 + b.R * 0.15);
      if (tracked) {
        const o = tracked.orbit,
          here = K.at(o, o.nu),
          whole = K.ellipse(o) && o.sma * (1 + o.ecc) <= b.soi;
        // An open path has no far end to frame: the periapsis, the vessel and some room beyond.
        hold(o, whole ? b.soi : Math.min(b.soi, Math.max(b.R * 4, o.sma * (1 - o.ecc) * 3, here ? here.r * 1.5 : 0)));
      } else {
        for (const o of orbs) ring(Math.min(reachOf(o.orbit), b.R * 9));
        for (const p of flying) ring(reachOf(p.orbit));
      }
      for (const g of aims) hold(g.orbit, b.soi);
      let x0 = Infinity,
        x1 = -Infinity,
        y0 = Infinity,
        y1 = -Infinity;
      for (const q of held) {
        x0 = Math.min(x0, q.x);
        x1 = Math.max(x1, q.x);
        y0 = Math.min(y0, q.y);
        y1 = Math.max(y1, q.y);
      }
      // The frame is centred on what it holds, not on the body: an eccentric orbit has
      // the body at one focus, well off the middle of the picture.
      const padX = Math.max(60, W * 0.09),
        padY = Math.max(44, H * 0.1),
        k = Math.min(Math.max(40, W - 2 * padX) / (x1 - x0), Math.max(40, H - 2 * padY) / (y1 - y0)),
        mx = (x0 + x1) / 2,
        my = (y0 + y1) / 2;
      // A point from the focus, on screen: [x, y], with its depth towards the viewer (z),
      // its true distance from the centre of the body (r) and its distance in the picture (flat).
      const scr = (p) => {
        const q = see(p),
          [x, y] = S((q.x - mx) * k, -(q.y - my) * k);
        return Object.assign([x, y], { z: q.z, r: Math.hypot(p.x, p.y, p.z), flat: Math.hypot(q.x, q.y) });
      };
      const [cx, cy] = S(-mx * k, my * k);
      // Behind: clearly on the far side of the body's centre, not a fraction of a degree under it.
      const behind = (s) => s.z < -0.03 * s.r,
        hidden = (s) => behind(s) && s.flat < b.R,
        above = (s) => !behind(s) && s.r >= b.R;
      const sideOf = (s) => {
        const dx = s[0] - cx,
          dy = s[1] - cy;
        return Math.abs(dx) >= Math.abs(dy) ? (dx >= 0 ? "right" : "left") : dy >= 0 ? "down" : "up";
      };
      // The star lies in the equator's plane; its direction is turned into this view as well.
      const la0 = lightOf(bid),
        sun = see({ x: Math.cos(la0), y: -Math.sin(la0), z: 0 }),
        la = Math.atan2(-sun.y, sun.x);
      // Height rings, at least 8 px apart; the labels at least 26 px apart.
      ctx.strokeStyle = "rgba(126,166,226,0.08)";
      ctx.lineWidth = 1;
      const px = k * st.cam.s;
      let step = niceStep(reach - b.R);
      while (step * px < 8) step *= 2;
      for (let r = b.R + step, i = 0; r < reach * 1.3 && i < 60; r += step, i++) {
        ctx.beginPath();
        ctx.arc(cx, cy, r * px, 0, Math.PI * 2);
        ctx.stroke();
      }
      if (b.orbit) sunPointer(cx, cy, la, fitR());

      // Lines are collected first and drawn in two passes around the body: what lies behind
      // it goes under the disc and is dimmed, what lies in front goes over it. Nothing is
      // drawn below the surface. Marks and labels wait until the body is drawn.
      const jobs = [],
        over = [];
      const line = (pts, color, kind) => jobs.push({ pts, color, kind });
      const label = (key, s, text, p, pri) => push({ key: key + ":" + p.id, x: s[0], y: s[1], r: 7, act: "player", id: p.id, label: text, cls: "apsis", pri, side: sideOf(s) });
      for (const o of orbs) line(K.path(o.orbit, 180, b.soi).map(scr), TYPE_COLOR[o.type], "fleet");
      for (const g of aims) {
        line(K.path(g.orbit, 360, b.soi).map(scr), TARGET_COLOR, "target");
        const far = farPoint(g.orbit, b.soi),
          s = far && scr(far);
        if (s && !hidden(s)) over.push(() => targetItem(g, s[0], s[1], sideOf(s)));
      }
      if (aims.length) notes.push(t("targetNote"));
      if (aims.some((g) => g.orbit.approx)) notes.push(t("targetFlat"));
      for (const p of flying) {
        const o = p.orbit,
          path = K.path(o, 360, b.soi),
          pts = path.map(scr);
        line(pts, p.color, o.approx ? "approx" : "measured");
        // The path ahead, as long as nothing changes: a quarter of the orbit, or up to where
        // the vessel leaves this sphere of influence. It is never carried on past that.
        const per = K.period(o, b.gm),
          out = K.exit(o, b.gm, b.soi),
          fwd = K.ahead(o, b.gm, Math.min(fin(per) ? per / 4 : Infinity, out ? out.dt : Infinity, fin(p.soiChange) ? p.soiChange : Infinity)).map(scr);
        line(fwd, p.color, "ahead");
        if (fwd.length > 1)
          over.push(() => {
            const e = fwd[fwd.length - 1],
              e0 = fwd[fwd.length - 2];
            if (!hidden(e)) arrowAt(e[0], e[1], Math.atan2(e[1] - e0[1], e[0] - e0[0]), p.color);
          });
        // An open path keeps its two ends apart. Where the outbound one reaches the edge of
        // the sphere of influence it is marked; the path is not drawn beyond.
        if (!path.closed && pts.length > 1) lines.add("open");
        if (path.exit && pts.length > 1) {
          const e = pts[pts.length - 1],
            e0 = pts[pts.length - 2];
          if (!hidden(e)) {
            over.push(() => openEnd(e[0], e[1], Math.atan2(e[1] - e0[1], e[0] - e0[0]), p.color));
            label("x", e, t("soiExit"), p, 3);
          }
        }
        const ap = K.apsides(o);
        if (ap && K.ellipse(o) && o.ecc < 1e-4) {
          // A circle has no highest and lowest point: one height, shown opposite the vessel.
          const far = K.at(o, o.nu + 180),
            s = far && scr(far);
          if (s && !hidden(s)) label("pe", s, t("circular", dist(ap.peR - b.R)), p, 4);
        } else if (ap) {
          if (ap.peR > b.R * 0.98) {
            const s = scr(ap.pe);
            if (!hidden(s)) {
              over.push(() => dot(s[0], s[1], 3.5, "#0a1120", p.color));
              label("pe", s, "Pe " + dist(ap.peR - b.R), p, 4);
            }
          }
          if (ap.ap && ap.apR < b.soi) {
            const s = scr(ap.ap);
            if (!hidden(s)) {
              over.push(() => dot(s[0], s[1], 3.5, p.color));
              label("ap", s, "Ap " + dist(ap.apR - b.R), p, 4);
            }
          }
        }
        // Where the followed orbit crosses the equator, once it is tilted enough to tell.
        if (o === lead && !o.approx && Math.abs(Math.sin(o.inc * K.RAD)) > 0.035) {
          const nd = K.nodes(o);
          for (const key of ["an", "dn"]) {
            const q = nd[key],
              s = q && q.r >= b.R && q.r <= b.soi ? scr(q) : null;
            if (!s || hidden(s)) continue;
            over.push(() => nodeMark(s[0], s[1], key === "an", p.color));
            label(key, s, t(key), p, 2);
          }
          notes.push(t("nodesNote"));
        }
      }
      let dimmed = false;
      for (const j of jobs)
        for (const run of runs(j.pts, behind, 1)) {
          trace(run, j.color, j.kind, 0.5);
          dimmed = true;
        }
      const r = b.R * k * st.cam.s;
      body(bid, cx, cy, r, la);
      for (const j of jobs) for (const run of runs(j.pts, above)) trace(run, j.color, j.kind);
      for (const draw of over) draw();
      if (dimmed) notes.push(t("depthNote"));
      // A body bigger than its button is not ringed when selected: the ring would sit inside the disc.
      push({ key: "b:" + bid, x: cx, y: cy, r: Math.min(r, 60), act: "body", id: bid, label: bid, sub: b.atm ? t("atmosphere") + " " + dist(b.atm) : "", cls: "body", pri: 6, always: true, sel: r <= 60 && isSel("body", bid) });
      for (const o of orbs) {
        const pos = objPos(o, ut);
        if (!pos) continue;
        const [x, y] = scr(pos),
          next = objPos(o, (fin(ut) ? ut : o.orbit.epoch) + 30),
          [x2, y2] = next ? scr(next) : [x + 1, y];
        kindMark(x, y, "computed", TYPE_COLOR[o.type], 4);
        arrowAt(x, y, Math.atan2(y2 - y, x2 - x), hexA(TYPE_COLOR[o.type], 0.8));
        push({ key: "o:" + o.key, x, y, r: 10, act: "obj", id: o.key, label: o.name, sub: t("k.computed") + (fin(o.ageS) ? " · " + span(o.ageS) : ""), cls: "ob", pri: 3, sel: isSel("obj", o.key) });
      }
      const ground = objects().filter((o) => o.body === bid && o.onGround);
      if (ground.length) notes.push(t("onSurface", ground.length, bid));
      for (const p of pls) {
        if (p.orbit && !p.onGround) {
          const pos = K.at(p.orbit, p.orbit.nu);
          if (!pos) continue;
          const s = scr(pos),
            [x, y] = s,
            nxt = K.position(p.orbit, b.gm, p.orbit.epoch + 20) || K.at(p.orbit, p.orbit.nu + 1);
          if (nxt) {
            const [x2, y2] = scr(nxt);
            arrowAt(x, y, Math.atan2(y2 - y, x2 - x), p.color);
          }
          kindMark(x, y, playerKind(p), p.color, 6);
          const soi = fin(p.soiChange) ? " · " + t("soiIn", gspan(p.soiChange)) : "";
          playerItem(p, x, y, 13, pname(p.id) + " · " + dist(p.alt) + (fin(p.speed) ? " · " + nf(p.speed) + " m/s" : "") + soi + (hidden(s) ? " · " + t("behindBody") : ""));
        } else {
          if (noOrbit(p)) notes.push(t("noOrbit", p.vessel || pname(p.id)));
          if (!fin(p.lon)) continue;
          // On the ground, or no orbit in the reading: placed by longitude alone, the body's turn unknown.
          const a = (p.lon * Math.PI) / 180,
            x = cx + Math.cos(a) * r,
            y = cy - Math.sin(a) * r;
          kindMark(x, y, "schematic", p.color, 5.5);
          playerItem(p, x, y, 12, pname(p.id) + " · " + (p.onGround ? t("surfaceObj") : fin(p.alt) ? dist(p.alt) : t("k.schematic")));
        }
      }
      if (flying.some((p) => p.orbit.approx)) notes.push(t("approxOrbit"));
      if (!plane && lead && !lead.approx && Math.abs(Math.cos(lead.inc * K.RAD)) < 0.5) notes.push(t("tiltNote", nf(lead.inc)));
      return t("scaleOrbit", plane);
    }

    /* ---------- level 4: the surface ---------- */
    function drawSurface(bid) {
      const b = cat.get(bid),
        pad = W < 720 ? 12 : 40;
      const sites = st.filters.site ? W0.places.filter((e) => e.body === bid) : [];
      // On the ground, or known only by the point below it (no orbit in the record).
      const objs = objects().filter((o) => o.body === bid && (o.onGround || !o.orbit) && fin(o.lat) && fin(o.lon));
      const pls = players().filter((p) => p.body === bid && fin(p.lat) && fin(p.lon));
      if (st.globe) {
        const R = fitR() * st.cam.s,
          [cx, cy] = S(0, 0),
          lon0 = st.globeLon;
        body(bid, cx, cy, R, -Math.PI * 0.75, { lon0 });
        // Orthographic projection of latitude and longitude on the near hemisphere.
        const G = (lat, lon) => {
          const a = (lat * Math.PI) / 180,
            o = (lon * Math.PI) / 180 - lon0;
          const z = Math.cos(a) * Math.cos(o);
          return z < 0 ? null : [cx + Math.cos(a) * Math.sin(o) * R, cy - Math.sin(a) * R];
        };
        for (let lon = -180; lon < 180; lon += 30) {
          const pts = [];
          for (let lat = -90; lat <= 90; lat += 6) {
            const g = G(lat, lon);
            if (g) pts.push(g);
          }
          polyline(pts, "rgba(231,237,246,0.13)", 1);
        }
        for (let lat = -60; lat <= 60; lat += 30) {
          const pts = [];
          for (let lon = -180; lon <= 180; lon += 4) {
            const g = G(lat, lon);
            if (g) pts.push(g);
            else if (pts.length) polyline(pts.splice(0), "rgba(231,237,246,0.13)", 1);
          }
          polyline(pts, "rgba(231,237,246,0.13)", 1);
        }
        surfaceMarks(G, sites, objs, pls);
        return t("scaleGlobe");
      }
      const mw0 = Math.min(W - pad * 2, (H - pad * 2 - 40) * 2);
      // Following a vessel here: the map fills the frame, centred on it as far as the
      // edges allow. Zooming in still works; zooming out stops where the frame is full.
      const me = st.follow && pls.find((p) => p.id === W0.refId);
      if (me) {
        st.cam.s = Math.max(st.cam.s, W / mw0, H / (mw0 / 2));
        const fw = mw0 * st.cam.s,
          fh = fw / 2,
          clamp = (v, room) => Math.max(-room, Math.min(room, v));
        st.cam.x = clamp(-((me.lon + 180) / 360 - 0.5) * fw, (fw - W) / 2);
        st.cam.y = clamp(-((90 - me.lat) / 180 - 0.5) * fh, (fh - H) / 2);
      }
      const mw = mw0 * st.cam.s,
        mh = mw / 2;
      const ox = W / 2 + st.cam.x - mw / 2,
        oy = H / 2 + st.cam.y - mh / 2;
      const X = (lon) => ox + ((lon + 180) / 360) * mw,
        Y = (lat) => oy + ((90 - lat) / 180) * mh;
      const tex = TX.textureCanvas(b.unknown ? null : TX.texture(b.look.recipe, P().surf));
      if (tex) {
        ctx.imageSmoothingEnabled = true;
        ctx.globalAlpha = 0.92;
        ctx.drawImage(tex, ox, oy, mw, mh);
        ctx.globalAlpha = 1;
      } else {
        ctx.fillStyle = hexA(b.look.tint, 0.35);
        ctx.fillRect(ox, oy, mw, mh);
      }
      const stepDeg = st.cam.s > 2.5 ? 10 : st.cam.s > 1.4 ? 15 : 30;
      ctx.font = "10px Cascadia Mono, Consolas, monospace";
      ctx.fillStyle = "rgba(231,237,246,0.7)";
      for (let lon = -180; lon <= 180; lon += stepDeg) {
        polyline([[X(lon), oy], [X(lon), oy + mh]], lon === 0 ? "rgba(231,237,246,0.3)" : "rgba(231,237,246,0.12)", 1);
        if (lon % (stepDeg * 2) === 0 && X(lon) > 20 && X(lon) < W - 20) ctx.fillText(lon === 0 ? "0°" : Math.abs(lon) + "°" + (lon > 0 ? "E" : "W"), X(lon) + 3, Math.min(H - 6, oy + mh) - 4);
      }
      for (let lat = -90; lat <= 90; lat += stepDeg) {
        polyline([[ox, Y(lat)], [ox + mw, Y(lat)]], lat === 0 ? "rgba(231,237,246,0.3)" : "rgba(231,237,246,0.12)", 1);
        if (Math.abs(lat) < 90 && Y(lat) > 20 && Y(lat) < H - 20) ctx.fillText(lat === 0 ? "0°" : Math.abs(lat) + "°" + (lat > 0 ? "N" : "S"), Math.max(4, ox) + 3, Y(lat) - 3);
      }
      surfaceMarks((lat, lon) => [X(lon), Y(lat)], sites, objs, pls);
      return t("scaleSurface");
    }
    function surfaceMarks(G, sites, objs, pls) {
      for (const e of sites) {
        const g = G(e.lat, e.lon);
        if (!g) continue;
        const c = W0.players.find((p) => p.id === e.player)?.color || "#e7edf6";
        dot(g[0], g[1], 7, null, hexA(c, 0.85));
        dot(g[0], g[1], 1.8, c);
        shown.add("historic");
        push({ key: "s:" + e.id, x: g[0], y: g[1], r: 9, act: "site", id: e.id, label: (e.type === "splashdown" ? t("splashSite") : t("landingSite")) + (e.vessel ? " · " + e.vessel : ""), sub: fin(e.ageS) ? t("ago", span(e.ageS)) : "", cls: "site", pri: 2, sel: isSel("site", e.id) });
      }
      for (const o of objs) {
        const g = G(o.lat, o.lon);
        if (!g) continue;
        kindMark(g[0], g[1], "historic", TYPE_COLOR[o.type], 4);
        push({ key: "o:" + o.key, x: g[0], y: g[1], r: 12, act: "obj", id: o.key, label: o.name, sub: t("one." + o.type) + " · " + t("k.historic"), cls: "ob big", pri: 5, inner: `<i class="ic">${icon(o.type)}</i>`, sel: isSel("obj", o.key) });
      }
      for (const p of pls) {
        const g = G(p.lat, p.lon);
        if (!g) continue;
        kindMark(g[0], g[1], playerKind(p), p.color, 6);
        playerItem(p, g[0], g[1], 13, pname(p.id) + " · " + (p.onGround ? t("surfaceObj") : dist(p.alt)));
      }
    }

    /* ---------- frame ---------- */
    let notes = [],
      scaleNote = "",
      // Whether the orbit level has an orbit to look at square-on, and whether it does now.
      orbitView = { can: false, plane: false };
    function frame(anim) {
      const t0 = performance.now();
      items = [];
      notes = [];
      shown.clear();
      lines.clear();
      orbitView = { can: false, plane: false };
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const g = ctx.createRadialGradient(W * 0.5, H * 0.45, 0, W * 0.5, H * 0.5, Math.max(W, H) * 0.75);
      g.addColorStop(0, "#0a1326");
      g.addColorStop(1, "#04070e");
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, W, H);
      ctx.drawImage(stars(), 0, 0, W, H);
      if (anim) {
        ctx.translate(anim.x, anim.y);
        ctx.scale(anim.s, anim.s);
        ctx.translate(-anim.x, -anim.y);
      }
      const lv = st.level;
      scaleNote = lv === "system" ? drawSystem() : lv === "planet" ? drawPlanet(st.body) : lv === "orbit" ? drawOrbit(st.body) : drawSurface(st.body);
      if (!anim) {
        const dt = performance.now() - t0;
        stats.frames = stats.frames || [];
        stats.frames.push(dt);
        if (stats.frames.length > 300) stats.frames.shift();
        stats.frameCount = (stats.frameCount || 0) + 1;
      }
    }
    let queued = false,
      animId = null;
    function invalidate() {
      if (queued) return;
      queued = true;
      requestAnimationFrame(() => {
        queued = false;
        if (animId || W < 50 || H < 50) return;
        frame();
        placeOverlay();
        chrome();
      });
    }

    /* ---------- moving between levels ---------- */
    function go(level, bodyId, opts = {}) {
      const from = { level: st.level, body: st.body };
      if (bodyId) st.body = bodyId;
      st.level = level;
      st.cam = { s: 1, x: 0, y: 0 };
      persist();
      const ms = !reduced.matches && W > 50 ? P().anim : 0;
      if (!ms || (from.level === level && from.body === st.body)) return invalidate();
      const snap = document.createElement("canvas");
      snap.width = canvas.width;
      snap.height = canvas.height;
      snap.getContext("2d").drawImage(canvas, 0, 0);
      const deeper = depth(level) > depth(from.level) || (depth(level) === depth(from.level) && opts.inward);
      const [ax, ay] = opts.anchor || [W / 2, H / 2];
      overlay.classList.add("fade");
      const t0 = performance.now();
      if (animId) cancelAnimationFrame(animId);
      const step = (now) => {
        const k = Math.min(1, (now - t0) / ms),
          e = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
        // The new scene grows from the anchor (or shrinks to it) while the old one zooms past.
        frame({ x: ax, y: ay, s: deeper ? 0.55 + 0.45 * e : 1.6 - 0.6 * e });
        const sOld = deeper ? 1 + 1.6 * e : 1 - 0.45 * e;
        ctx.setTransform(sOld, 0, 0, sOld, ax * dpr * (1 - sOld), ay * dpr * (1 - sOld));
        ctx.globalAlpha = 1 - e;
        ctx.drawImage(snap, 0, 0);
        ctx.globalAlpha = 1;
        if (k < 1) animId = requestAnimationFrame(step);
        else {
          animId = null;
          overlay.classList.remove("fade");
          frame();
          placeOverlay();
          chrome();
        }
      };
      animId = requestAnimationFrame(step);
      chrome();
    }
    function stopFollowing() {
      if (st.follow) {
        st.follow = false;
        persist();
      }
    }
    function openBody(id, anchor) {
      stopFollowing();
      st.sel = { t: "body", id };
      if (id === cat.sys.star) return go("system", id, { anchor });
      if (st.level === "system") return go("planet", cat.planetOf(id), { anchor });
      if (st.level === "planet" && id !== st.body) return go("orbit", id, { anchor, inward: true });
      if (st.level === "planet") return go("orbit", id, { anchor });
      if (st.level === "orbit" && id === st.body) return go("surface", id, { anchor });
      if (st.level === "orbit") return go("orbit", id, { anchor });
      invalidate();
    }
    function up() {
      stopFollowing();
      if (st.level === "surface") go("orbit", st.body);
      else if (st.level === "orbit") go("planet", cat.planetOf(st.body));
      else if (st.level === "planet") go("system", cat.sys.star);
    }
    function target() {
      const p = W0.players.find((q) => q.id === W0.refId);
      if (!p || !p.body || !cat.known(p.body)) return { level: "system", body: cat.sys.star };
      if (p.body === cat.sys.star) return { level: "system", body: p.body };
      return { level: p.onGround || p.landing ? "surface" : "orbit", body: p.body };
    }
    function follow(anchor) {
      st.follow = true;
      persist();
      const g = target();
      if (g.level !== st.level || g.body !== st.body) {
        // A card about the place being left would describe something off screen.
        st.sel = null;
        go(g.level, g.body, { anchor });
      } else invalidate();
    }

    /* ---------- chrome: crumbs, levels, legend, tools, layers, card ---------- */
    const setHTML = (el, html) => {
      if (el && el._html !== html) {
        el.innerHTML = html;
        el._html = html;
      }
    };
    function chrome() {
      host.dataset.level = st.level;
      const parts = [{ level: "system", body: cat.sys.star, label: cat.sys.star }];
      if (st.level !== "system")
        cat
          .chain(st.body)
          .slice(1)
          .forEach((b, i) => parts.push({ level: i === 0 ? "planet" : "orbit", body: b, label: b }));
      if (st.level === "orbit" && parts.length === 2) parts.push({ level: "orbit", body: st.body, label: t("lv.orbit") });
      if (st.level === "surface") parts.push({ level: "surface", body: st.body, label: t("lv.surface") });
      setHTML(
        ui.crumbs,
        parts
          .map((p, i) => `<button type="button" data-at="crumb" data-level="${p.level}" data-body="${esc(p.body)}"${i === parts.length - 1 ? ' aria-current="location"' : ""}>${esc(p.label)}</button>`)
          .join('<span class="sep" aria-hidden="true">›</span>'),
      );
      setHTML(ui.zoom, LEVELS.map((l) => `<button type="button" data-at="level" data-level="${l}" aria-pressed="${l === st.level}">${t("lv." + l)}</button>`).join(""));
      setHTML(
        tools,
        `<button type="button" class="tb wide" data-at="follow" aria-pressed="${st.follow}" title="${esc(t("followHint"))}">${esc(st.follow ? t("following") : t("follow"))}</button>` +
          `<button type="button" class="tb" data-at="in" aria-label="${esc(t("zoomIn"))}" title="${esc(t("zoomIn"))}">+</button>` +
          `<button type="button" class="tb" data-at="out" aria-label="${esc(t("zoomOut"))}" title="${esc(t("zoomOut"))}">−</button>` +
          (st.level === "surface" ? `<button type="button" class="tb wide" data-at="globe" aria-pressed="${st.globe}">${esc(st.globe ? t("map") : t("globe"))}</button>` : "") +
          (st.level === "orbit" && orbitView.can ? `<button type="button" class="tb wide" data-at="view" aria-pressed="${orbitView.plane}" title="${esc(t("viewHint"))}">${esc(t("viewPlane"))}</button>` : "") +
          `<button type="button" class="tb wide" data-at="profile">${esc(t("profile") + ": " + P().name)}</button>` +
          `<button type="button" class="tb" data-at="full" aria-label="${esc(t("fullscreen"))}" title="${esc(t("fullscreen"))}">⛶</button>`,
      );
      // Time: every position is drawn for one game time; say whose, and who is elsewhere in time.
      const r = ref(),
        timeNotes = [];
      if (r.ut == null) timeNotes.push(t("noGameTime"));
      const ps = W0.players.filter((p) => fin(p.ut));
      if (r.who && ps.length > 1) {
        const me = ps.find((p) => p.id === r.who);
        for (const p of ps)
          if (p !== me && Math.abs(p.ut - me.ut) > 60) timeNotes.push(t("gameAhead", p.ut > me.ut ? pname(p.id) : pname(me.id), gspan(p.ut - me.ut), pname(r.who)));
      }
      const ss = (W0.subspaces || []).map((s) => s.time_s);
      if (ss.length > 1 && Math.max(...ss) - Math.min(...ss) > 60) timeNotes.push(t("subspaces", ss.length, gspan(Math.max(...ss) - Math.min(...ss))));
      const rp = W0.players.find((p) => p.id === r.who);
      if (rp && rp.warp > 1) timeNotes.push(t("warp", nf(rp.warp)));
      if (W0.demo) timeNotes.push(t("demoWorld"));
      const kinds = ["real", "computed", "historic", "schematic"].filter((k) => shown.has(k)),
        drawn = LINE_KEYS.filter((k) => lines.has(k));
      setHTML(
        ui.legend,
        `<div class="at-kinds">${kinds.map((k) => `<span class="k-${k}"><i></i>${esc(t("k." + k))}</span>`).join("")}</div>` +
          (drawn.length ? `<div class="at-kinds at-lines">${drawn.map((k) => `<span class="l-${k}">${swatch(k)}${esc(t("l." + k))}</span>`).join("")}</div>` : "") +
          `<p class="at-scale">${esc(scaleNote)}</p>` +
          [...new Set(notes), ...timeNotes].map((n) => `<p class="at-note">${esc(n)}</p>`).join(""),
      );
      if (ui.layers) {
        const count = (k) => (k === "site" ? W0.places.length : k === "target" ? (W0.targets || []).length : [...W0.fleet, ...W0.vessels].filter((o) => o.type === k).length);
        const present = TYPES.filter((k) => count(k) && (k !== "target" || !W0.targetManaged));
        ui.layers.hidden = !present.length;
        setHTML(
          ui.layers,
          `<h3 class="lbl">${esc(t("filters"))}</h3><div class="at-chips">${present
            .map((k) => `<button type="button" class="at-chip" data-at="filter" data-id="${k}" aria-pressed="${st.filters[k] !== false}"><i class="ic">${icon(k)}</i>${esc(t("t." + k))} <span class="num">${count(k)}</span></button>`)
            .join("")}</div>`,
        );
      }
      drawCard();
    }

    /* ---------- the card: an atlas page for a body, or what is known of an object ---------- */
    function passport(id) {
      const b = cat.get(id),
        kind = !b.parent ? "star" : b.parent === cat.sys.star ? "planet" : "moon";
      const rows = W0.bodies.filter((x) => x.body === id),
        n = (k) => rows.filter((x) => x.kind === k).reduce((s, x) => s + x.n, 0);
      const first = rows.slice().sort((a, c) => a.first_ts - c.first_ts)[0];
      const fleet = objects().filter((o) => o.body === id && o.source === "luna"),
        nf2 = (k) => fleet.filter((o) => o.type === k).length;
      const row = (k, v) => `<div><dt>${esc(k)}</dt><dd>${v}</dd></div>`;
      const per = b.orbit ? K.period(b.orbit, cat.get(b.parent).gm) : NaN;
      const kids = cat.children(id);
      return `<div class="ch"><span class="eyebrow">${esc(t(kind))}${b.parent ? " · " + esc(b.parent) : ""}</span><h2>${esc(id)}</h2></div>
        <dl class="facts">${row(t("radius"), dist(b.R))}${row(t("atmosphere"), b.atm && kind !== "star" ? dist(b.atm) : esc(t("none")))}${row(t("gravity"), nf(b.gm / (b.R * b.R) / 9.81, 2) + " g")}${fin(per) ? row(t("year"), gspan(per)) : ""}${fin(b.soi) ? row(t("soi"), dist(b.soi)) : ""}${kids.length ? row(kind === "star" ? t("planets") : t("moonsLabel"), esc(kids.map((x) => x.id).join(", "))) : ""}</dl>
        <p class="fine">${esc(t("stockValues"))}</p>
        ${
          kind === "star"
            ? ""
            : `<h3>${esc(t("agency"))}</h3><dl class="facts">${row(t("firstVisit"), first ? esc(new Date(first.first_ts * 1000).toLocaleDateString(loc())) + "<small>" + esc(pname(first.first_player) + (first.first_vessel ? " · " + first.first_vessel : "")) + "</small>" : esc(t("never")))}${row(t("landings"), n("landing") + n("splashdown"))}${row(t("orbitsDone"), n("orbit"))}${row(t("launches"), n("launch"))}${fleet.length ? row(t("lunaNow"), fleet.length) + (nf2("base") ? row(t("bases"), nf2("base")) : "") + (nf2("station") ? row(t("stations"), nf2("station")) : "") + (nf2("satellite") ? row(t("sats"), nf2("satellite")) : "") : ""}</dl>
        <p class="fine">${esc(t(W0.fleet.length ? "fromDataLuna" : "fromData"))}</p>`
        }`;
    }
    function objectCard(o) {
      const b = cat.get(o.body),
        ap = o.orbit ? K.apsides(o.orbit) : null,
        kind = objKind(o);
      const row = (k, v) => `<div><dt>${esc(k)}</dt><dd>${v}</dd></div>`;
      return `<div class="ch"><span class="eyebrow">${esc(t("one." + o.type))} · ${esc(o.source === "luna" ? "Luna" : t("chronicle"))}</span><h2>${esc(o.name)}</h2><span class="kind k-${kind}"><i></i>${esc(t("k." + kind))}${fin(o.ageS) ? " · " + esc(span(o.ageS)) : ""}</span></div>
        <p class="fine">${esc(t("kd." + kind))}</p>
        <dl class="facts">${o.player ? row(t("operator"), esc(pname(o.player))) : ""}${row(t("location"), esc(o.body) + (o.orbit && !o.onGround ? " · " + esc(t("lv.orbit").toLowerCase()) : fin(o.lat) && fin(o.lon) ? " · " + latlon(o.lat, o.lon) : ""))}${o.situation ? row(t("status"), esc(t("sit." + o.situation) !== "sit." + o.situation ? t("sit." + o.situation) : o.situation)) : ""}${ap && !o.onGround ? row(t("ap"), dist(ap.apR - b.R)) + row(t("pe"), dist(ap.peR - b.R)) + row(t("inc"), nf(o.orbit.inc, 1) + "°") + row(t("period"), gspan(K.period(o.orbit, b.gm))) : ""}</dl>`;
    }
    function siteCard(e) {
      const row = (k, v) => `<div><dt>${esc(k)}</dt><dd>${v}</dd></div>`;
      return `<div class="ch"><span class="eyebrow">${esc(e.type === "splashdown" ? t("splashSite") : t("landingSite"))} · ${esc(e.body)}</span><h2>${esc(e.vessel || "—")}</h2></div>
        <dl class="facts">${row(t("operator"), esc(pname(e.player)))}${row(t("location"), latlon(e.lat, e.lon))}${fin(e.ageS) ? row(t("seen"), esc(t("ago", span(e.ageS)))) : ""}</dl>
        <p class="fine">${esc(t("siteNote"))}</p>`;
    }
    // A target orbit: who asks for it, its shape, and how the followed orbit differs from it.
    // The card compares geometry and says so; it never calls a contract done.
    function targetCard(g) {
      const b = cat.get(g.body),
        o = g.orbit,
        ap = K.apsides(o);
      const row = (k, v) => `<div><dt>${esc(k)}</dt><dd>${v}</dd></div>`;
      const deg = (x) => nf(x, 1) + "°";
      const me = W0.players.find((p) => p.id === W0.refId && p.body === g.body && p.orbit && !p.onGround && K.ellipse(p.orbit)),
        mine = me && K.apsides(me.orbit);
      const delta = (m) => (m >= 0 ? "+" : "−") + dist(Math.abs(m));
      return `<div class="ch"><span class="eyebrow">${esc(t("targetOrbit"))} · ${esc(g.body)}</span><h2>${esc(g.name || t("targetOrbit"))}</h2><span class="kind l-target">${swatch("target")}${esc(t(g.fictional ? "targetFictional" : "l.target"))}</span></div>
        <dl class="facts">${g.client ? row(t("client"), esc(g.client)) : ""}${row(t("ap"), dist(ap.apR - b.R)) + row(t("pe"), dist(ap.peR - b.R))}${o.approx ? "" : row(t("inc"), deg(o.inc)) + row(t("lan"), deg(o.lan)) + (o.ecc > 1e-4 ? row(t("argPe"), deg(o.argPe)) : "")}${row(t("period"), gspan(K.period(o, b.gm)))}</dl>
        ${o.approx ? `<p class="fine">${esc(t("targetFlat"))}</p>` : ""}
        ${
          mine
            ? `<h3>${esc(t("targetVs", me.vessel || pname(me.id)))}</h3><dl class="facts">${row(t("ap"), delta(ap.apR - mine.apR)) + row(t("pe"), delta(ap.peR - mine.peR))}${o.approx || me.orbit.approx ? "" : row(t("planeAngle"), deg(K.planeAngle(me.orbit, o)))}</dl>`
            : ""
        }
        <p class="fine">${esc(t("targetFine"))}</p>`;
    }
    function drawCard() {
      const s = st.sel;
      let html = "";
      if (s?.t === "body") html = passport(s.id);
      else if (s?.t === "target") {
        const g = targets().find((x) => x.key === s.id);
        html = g ? targetCard(g) : "";
      }
      else if (s?.t === "obj") {
        const o = [...W0.fleet, ...W0.vessels].find((x) => x.key === s.id);
        html = o ? objectCard(o) : "";
      } else if (s?.t === "site") {
        const e = W0.places.find((x) => x.id === s.id);
        html = e ? siteCard(e) : "";
      }
      card.hidden = !html;
      setHTML(card, html ? `<button type="button" class="at-x" data-at="close" aria-label="${esc(t("close"))}">×</button>${html}` : "");
    }

    /* ---------- input ---------- */
    function zoomBy(f, mx, my) {
      const s0 = st.cam.s,
        max = st.level === "orbit" ? 40 : st.level === "surface" ? 8 : 12,
        s1 = Math.min(max, Math.max(0.6, s0 * f));
      const px = (mx - W / 2 - st.cam.x) / s0,
        py = (my - H / 2 - st.cam.y) / s0;
      st.cam.s = s1;
      st.cam.x = mx - W / 2 - px * s1;
      st.cam.y = my - H / 2 - py * s1;
      invalidate();
    }
    function onClick(ev) {
      const el = ev.target.closest("[data-at]");
      if (!el) return;
      const act = el.dataset.at,
        id = el.dataset.id;
      const r = el.getBoundingClientRect(),
        mr = host.getBoundingClientRect();
      const anchor = el.classList.contains("mk") ? [r.left + r.width / 2 - mr.left, r.top + r.height / 2 - mr.top] : undefined;
      if (act === "body") openBody(id, anchor);
      else if (act === "player") {
        st.sel = null;
        W0 = { ...W0, refId: id };
        follow(anchor);
        ui.onFollow?.(id);
      } else if (act === "obj" || act === "site" || act === "target") {
        st.sel = { t: act, id };
        invalidate();
      } else if (act === "view") {
        st.view = orbitView.plane ? "pole" : "plane";
        st.cam = { s: 1, x: 0, y: 0 };
        persist();
        invalidate();
      } else if (act === "close") {
        st.sel = null;
        invalidate();
      } else if (act === "crumb" || act === "level") {
        stopFollowing();
        const lv = el.dataset.level;
        let b = el.dataset.body || st.body;
        if (act === "level") {
          const here = st.level === "system" ? target().body : st.body;
          b = lv === "system" ? cat.sys.star : lv === "planet" ? cat.planetOf(here === cat.sys.star ? "Kerbin" : here) : here === cat.sys.star ? "Kerbin" : here;
        }
        st.sel = lv === "system" ? null : st.sel;
        go(lv, b);
      } else if (act === "follow") {
        if (st.follow) {
          st.follow = false;
          persist();
          invalidate();
        } else follow();
      } else if (act === "in") zoomBy(1.4, W / 2, H / 2);
      else if (act === "out") zoomBy(1 / 1.4, W / 2, H / 2);
      else if (act === "globe") {
        st.globe = !st.globe;
        st.cam = { s: 1, x: 0, y: 0 };
        persist();
        invalidate();
      } else if (act === "profile") {
        st.profile = PROFILE_ORDER[(PROFILE_ORDER.indexOf(st.profile) + 1) % PROFILE_ORDER.length];
        TX.clearSprites();
        persist();
        resize();
        invalidate();
      } else if (act === "full") {
        if (document.fullscreenElement) document.exitFullscreen?.();
        else root.requestFullscreen?.();
      } else if (act === "filter") {
        st.filters[id] = st.filters[id] === false;
        persist();
        invalidate();
      }
    }
    root.addEventListener("click", onClick);
    ui.layers?.addEventListener("click", onClick);
    host.addEventListener("keydown", (e) => {
      if (e.target !== host) return;
      if (e.key === "Escape") up();
      else if (e.key === "+" || e.key === "=") zoomBy(1.25, W / 2, H / 2);
      else if (e.key === "-") zoomBy(0.8, W / 2, H / 2);
      else return;
      e.preventDefault();
    });
    canvas.addEventListener(
      "wheel",
      (e) => {
        e.preventDefault();
        const r = canvas.getBoundingClientRect();
        zoomBy(Math.exp(-e.deltaY * 0.0015), e.clientX - r.left, e.clientY - r.top);
      },
      { passive: false },
    );
    // Drag to pan, pinch to zoom; on the globe a sideways drag turns it.
    const ptrs = new Map();
    let pinch = null;
    let dragged = 0;
    canvas.addEventListener("pointerdown", (e) => {
      canvas.setPointerCapture(e.pointerId);
      ptrs.set(e.pointerId, [e.clientX, e.clientY]);
      dragged = 0;
      if (ptrs.size === 2) {
        const [a, b] = [...ptrs.values()];
        pinch = { d: Math.hypot(a[0] - b[0], a[1] - b[1]), s: st.cam.s };
      }
    });
    canvas.addEventListener("pointermove", (e) => {
      const prev = ptrs.get(e.pointerId);
      if (!prev) return;
      ptrs.set(e.pointerId, [e.clientX, e.clientY]);
      if (ptrs.size === 2 && pinch) {
        const [a, b] = [...ptrs.values()],
          r = canvas.getBoundingClientRect();
        zoomBy((pinch.s * Math.hypot(a[0] - b[0], a[1] - b[1])) / pinch.d / st.cam.s, (a[0] + b[0]) / 2 - r.left, (a[1] + b[1]) / 2 - r.top);
        return;
      }
      const dx = e.clientX - prev[0],
        dy = e.clientY - prev[1];
      if (st.level === "surface" && st.globe) st.globeLon -= dx * 0.008;
      else {
        // Moving the map by hand leaves the followed vessel, as in any map app.
        dragged += Math.abs(dx) + Math.abs(dy);
        if (st.follow && st.level === "surface" && dragged > 6) {
          stopFollowing();
          chrome();
        }
        st.cam.x += dx;
        st.cam.y += dy;
      }
      invalidate();
    });
    const release = (e) => {
      ptrs.delete(e.pointerId);
      if (ptrs.size < 2) pinch = null;
    };
    canvas.addEventListener("pointerup", release);
    canvas.addEventListener("pointercancel", release);
    const ro = new ResizeObserver(() => {
      resize();
      invalidate();
    });
    ro.observe(host);
    TX.useBaked(A.manifest, A.texBase || "/assets/atlas/tex/", invalidate);
    resize();

    return {
      state: st,
      // world: what the portal knows now. See atlas-world in app.js for its shape.
      draw(world) {
        W0 = world;
        if (st.follow) {
          const g = target();
          if (g.level !== st.level || g.body !== st.body) {
            st.sel = null;
            return go(g.level, g.body);
          }
        }
        invalidate();
      },
      follow,
      focusBody(body) {
        if (!cat.known(body)) return;
        stopFollowing();
        st.sel = null;
        go("orbit", body);
      },
      selectObject(key) {
        const object = objects().find((o) => o.key === key);
        if (!object) return;
        stopFollowing();
        go("orbit", object.body);
        st.sel = { t: "obj", id: key };
        invalidate();
      },
      frame: () => (frame(), placeOverlay(), chrome()),
      zoomBy,
      go,
      destroy() {
        ro.disconnect();
        tools.hidden = true;
        root.removeEventListener("click", onClick);
        ui.layers?.removeEventListener("click", onClick);
      },
    };
  };
})();
