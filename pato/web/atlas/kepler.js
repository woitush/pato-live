/* PATO LIVE Atlas: Keplerian orbits. Pure functions, no DOM.
   An orbit is { sma, ecc, inc, lan, argPe, m0, epoch }: metres, degrees, the mean anomaly
   at the epoch in radians, the epoch in seconds of game time. A vessel's orbit also keeps
   nu, its true anomaly in degrees at the moment of the reading.
   Every point is given from the focus, which is the centre of the body the orbit is around:
   x towards the reference direction, z towards the body's north pole. */
(function () {
  "use strict";
  const A = (window.Atlas = window.Atlas || {});
  const RAD = Math.PI / 180,
    TAU = Math.PI * 2;
  const fin = Number.isFinite;

  const ellipse = (o) => o && o.sma > 0 && o.ecc >= 0 && o.ecc < 1;
  const hyperbola = (o) => o && o.sma < 0 && o.ecc > 1;
  const conic = (o) => ellipse(o) || hyperbola(o);
  const meanMotion = (o, gm) => Math.sqrt(gm / Math.pow(Math.abs(o.sma), 3));
  const period = (o, gm) => (gm > 0 && ellipse(o) ? TAU / meanMotion(o, gm) : NaN);

  function eccentricAnomaly(M, e) {
    let E = e < 0.8 ? M : Math.PI;
    for (let i = 0; i < 16; i++) {
      const d = (E - e * Math.sin(E) - M) / (1 - e * Math.cos(E));
      E -= d;
      if (Math.abs(d) < 1e-10) break;
    }
    return E;
  }
  // The same for an open path: e·sinh H − H = M.
  function hyperbolicAnomaly(M, e) {
    let H = Math.asinh(M / e);
    for (let i = 0; i < 40; i++) {
      const d = (e * Math.sinh(H) - H - M) / (e * Math.cosh(H) - 1);
      H -= d;
      if (Math.abs(d) < 1e-11) break;
    }
    return H;
  }

  // Mean anomaly (radians) of a point given by its true anomaly (degrees). On an open path
  // it is NaN for a direction the path never reaches.
  function meanFromTrue(nuDeg, e) {
    const nu = nuDeg * RAD;
    if (e > 1) {
      const H = 2 * Math.atanh(Math.sqrt((e - 1) / (e + 1)) * Math.tan(nu / 2));
      return e * Math.sinh(H) - H;
    }
    const E = 2 * Math.atan2(Math.sqrt(1 - e) * Math.sin(nu / 2), Math.sqrt(1 + e) * Math.cos(nu / 2));
    return E - e * Math.sin(E);
  }

  // Rotate a point in the orbital plane (radius, true anomaly in radians) by the argument
  // of periapsis, the inclination and the ascending node into the parent's frame.
  function toFrame(o, r, nu) {
    const w = (o.argPe || 0) * RAD,
      i = (o.inc || 0) * RAD,
      W = (o.lan || 0) * RAD;
    const u = w + nu,
      cu = Math.cos(u),
      su = Math.sin(u),
      cW = Math.cos(W),
      sW = Math.sin(W),
      ci = Math.cos(i);
    return { x: r * (cW * cu - sW * su * ci), y: r * (sW * cu + cW * su * ci), z: r * su * Math.sin(i) };
  }
  const radiusAt = (o, nu) => (o.sma * (1 - o.ecc * o.ecc)) / (1 + o.ecc * Math.cos(nu));
  const point = (o, nu) => {
    const r = radiusAt(o, nu);
    return r > 0 && fin(r) ? { ...toFrame(o, r, nu), r, nu } : null;
  };
  // The true anomaly (radians, 0 to π) at which the path is r from the focus, or null.
  function anomalyAt(o, r) {
    if (!(o.ecc > 1e-12) || !(r > 0)) return null;
    const c = ((o.sma * (1 - o.ecc * o.ecc)) / r - 1) / o.ecc;
    return c >= -1 && c <= 1 ? Math.acos(c) : null;
  }

  // Where the vessel was at its reading: no propagation, only geometry.
  function at(o, nuDeg) {
    return o && fin(nuDeg) ? point(o, nuDeg * RAD) : null;
  }

  // Position at a game time, propagated from the epoch.
  function position(o, gm, ut) {
    if (!conic(o) || !(gm > 0) || !fin(ut) || !fin(o.m0)) return null;
    const M = o.m0 + meanMotion(o, gm) * (ut - (o.epoch || 0)),
      e = o.ecc;
    if (hyperbola(o)) {
      const H = hyperbolicAnomaly(M, e),
        r = o.sma * (1 - e * Math.cosh(H));
      const nu = 2 * Math.atan2(Math.sqrt(e + 1) * Math.sinh(H / 2), Math.sqrt(e - 1) * Math.cosh(H / 2));
      return fin(r) && r > 0 ? { ...toFrame(o, r, nu), nu, r } : null;
    }
    let m = M % TAU;
    if (m < 0) m += TAU;
    const E = eccentricAnomaly(m, e);
    const nu = 2 * Math.atan2(Math.sqrt(1 + e) * Math.sin(E / 2), Math.sqrt(1 - e) * Math.cos(E / 2));
    const r = o.sma * (1 - e * Math.cos(E));
    return { ...toFrame(o, r, nu), nu, r };
  }

  // The drawn path, as points from the focus. A whole ellipse comes back with closed = true:
  // its last point is its first. Anything that leaves the sphere of radius rMax is an open
  // arc through the periapsis, and exit is its outbound end when that end is at rMax.
  // A hyperbola is never closed.
  function path(o, steps = 180, rMax = Infinity) {
    const pts = [];
    pts.closed = false;
    pts.exit = null;
    if (!conic(o) || o.sma * (1 - o.ecc) > rMax) return pts;
    let lim = Math.PI,
      cut = null;
    if (hyperbola(o)) {
      lim = Math.acos(-1 / o.ecc) - 1e-3;
      cut = fin(rMax) ? anomalyAt(o, rMax) : null;
    } else if (o.sma * (1 + o.ecc) > rMax) cut = anomalyAt(o, rMax);
    else pts.closed = true;
    if (cut !== null) lim = Math.min(lim, cut);
    if (!(lim > 0)) return pts;
    for (let k = 0; k <= steps; k++) {
      const p = point(o, -lim + (2 * lim * k) / steps);
      if (p) pts.push(p);
    }
    if (cut !== null && lim === cut) pts.exit = pts[pts.length - 1] || null;
    return pts;
  }

  // When the path leaves the sphere of radius rMax: the true anomaly there (radians) and
  // the seconds of game time from the epoch. Null for an orbit that stays inside.
  function exit(o, gm, rMax) {
    if (!conic(o) || !(gm > 0) || !fin(rMax) || !fin(o.m0)) return null;
    if (ellipse(o) && o.sma * (1 + o.ecc) <= rMax) return null;
    const nu = anomalyAt(o, rMax);
    if (nu === null) return null;
    let dM = meanFromTrue(nu / RAD, o.ecc) - o.m0;
    if (ellipse(o)) {
      dM %= TAU;
      if (dM < 0) dM += TAU;
    }
    return fin(dM) && dM >= 0 ? { nu, dt: dM / meanMotion(o, gm) } : null;
  }

  // The arc ahead of a vessel from its reading, for up to `span` seconds of game time.
  function ahead(o, gm, span, steps = 48) {
    if (!conic(o) || !(gm > 0) || !(span > 0) || !fin(span)) return [];
    const out = [];
    for (let k = 0; k <= steps; k++) out.push(position(o, gm, o.epoch + (span * k) / steps));
    return out.filter(Boolean);
  }

  const apsides = (o) =>
    conic(o)
      ? {
          pe: toFrame(o, o.sma * (1 - o.ecc), 0),
          ap: ellipse(o) && o.ecc > 1e-4 ? toFrame(o, o.sma * (1 + o.ecc), Math.PI) : null,
          peR: o.sma * (1 - o.ecc),
          apR: ellipse(o) ? o.sma * (1 + o.ecc) : Infinity,
        }
      : null;

  // Where the path crosses the reference plane: going north (an) and going south (dn).
  // An open path may not reach one of them.
  function nodes(o) {
    if (!conic(o)) return null;
    const w = (o.argPe || 0) * RAD,
      lim = hyperbola(o) ? Math.acos(-1 / o.ecc) : Infinity;
    const one = (a) => {
      const nu = Math.atan2(Math.sin(a), Math.cos(a));
      return Math.abs(nu) < lim ? point(o, nu) : null;
    };
    return { an: one(-w), dn: one(Math.PI - w) };
  }

  /* ---------- the point of view ---------- */
  // A view is three unit vectors in the parent's frame: right and up span the picture,
  // out points at the viewer. TOP looks down from above the north pole.
  const TOP = { right: [1, 0, 0], up: [0, 1, 0], out: [0, 0, 1] };
  const normal = (o) => {
    const i = (o.inc || 0) * RAD,
      W = (o.lan || 0) * RAD;
    return [Math.sin(W) * Math.sin(i), -Math.cos(W) * Math.sin(i), Math.cos(i)];
  };
  // Square-on to an orbit's plane: TOP turned about the line of nodes by the inclination,
  // so an equatorial orbit looks exactly as it does from the pole.
  function planeView(o) {
    const i = (o.inc || 0) * RAD,
      W = (o.lan || 0) * RAD,
      n = [Math.cos(W), Math.sin(W), 0],
      c = Math.cos(i),
      s = Math.sin(i);
    const turn = (v) => {
      const d = n[0] * v[0] + n[1] * v[1] + n[2] * v[2];
      const x = [n[1] * v[2] - n[2] * v[1], n[2] * v[0] - n[0] * v[2], n[0] * v[1] - n[1] * v[0]];
      return v.map((q, k) => q * c + x[k] * s + n[k] * d * (1 - c));
    };
    return { right: turn(TOP.right), up: turn(TOP.up), out: turn(TOP.out) };
  }
  // A point seen in a view: x to the right, y up, z towards the viewer. The rest is kept.
  const project = (p, v) => ({
    ...p,
    x: p.x * v.right[0] + p.y * v.right[1] + p.z * v.right[2],
    y: p.x * v.up[0] + p.y * v.up[1] + p.z * v.up[2],
    z: p.x * v.out[0] + p.y * v.out[1] + p.z * v.out[2],
  });
  // The angle between the planes of two orbits, in degrees.
  function planeAngle(a, b) {
    const p = normal(a),
      q = normal(b);
    return Math.acos(Math.max(-1, Math.min(1, p[0] * q[0] + p[1] * q[1] + p[2] * q[2]))) / RAD;
  }

  /* ---------- orbits from data ---------- */
  // The orbit a portal reading carries, or null. The epoch is the reading's game time.
  // A reading without all three angles does not say how the orbit lies: no orbit from it.
  function fromSample(s) {
    if (!s || ![s.sma_m, s.ecc, s.true_anomaly_deg, s.game_ut, s.inc_deg, s.lan_deg, s.argpe_deg].every(fin)) return null;
    const o = { sma: s.sma_m, ecc: s.ecc, inc: s.inc_deg, lan: s.lan_deg, argPe: s.argpe_deg, nu: s.true_anomaly_deg, epoch: s.game_ut };
    if (!conic(o)) return null;
    o.m0 = meanFromTrue(o.nu, o.ecc);
    return fin(o.m0) && at(o, o.nu) ? o : null;
  }

  // Readings from collectors older than the orbit fields carry only apoapsis, periapsis,
  // height and longitude. That fixes the size and shape of the orbit, not its plane:
  // the result is drawn flat in the equator and marked approximate.
  function fromApsides(s, R) {
    if (!s || !(R > 0) || ![s.ap_m, s.pe_m, s.alt_m, s.lon_deg].every(fin) || !(s.ap_m > 0)) return null;
    const ra = R + s.ap_m,
      rp = Math.max(R * 0.02, R + s.pe_m);
    if (ra < rp) return null;
    const a = (ra + rp) / 2,
      e = (ra - rp) / (ra + rp),
      r = Math.min(Math.max(R + s.alt_m, rp), ra);
    let c = e > 1e-6 ? ((a * (1 - e * e)) / r - 1) / e : 1;
    c = Math.max(-1, Math.min(1, c));
    const nu = (Math.acos(c) / RAD) * ((s.vspeed_m_s ?? 1) >= 0 ? 1 : -1);
    const o = { sma: a, ecc: e, inc: 0, lan: 0, argPe: s.lon_deg - nu, nu, epoch: s.game_ut, approx: true };
    o.m0 = meanFromTrue(nu, e);
    return o;
  }

  // An orbit from Luna's snapshot (mean anomaly at its own epoch), or null.
  function fromLuna(v) {
    const o = v && v.orbit;
    if (!o || ![o.sma_m, o.ecc, o.mean_anomaly_rad, o.epoch_ut].every(fin)) return null;
    const out = { sma: o.sma_m, ecc: o.ecc, inc: o.inc_deg || 0, lan: o.lan_deg || 0, argPe: o.argpe_deg || 0, m0: o.mean_anomaly_rad, epoch: o.epoch_ut };
    return ellipse(out) ? out : null;
  }

  // A target orbit given by its elements alone: a shape to aim for, with no vessel and no
  // time on it. Closed orbits only. The node of an equatorial orbit and the periapsis of a
  // circular one mean nothing and may be left out; any other missing angle leaves the
  // plane unknown, and the orbit is then flat in the equator and marked approximate.
  function fromElements(e) {
    if (!e || !fin(e.sma_m) || !fin(e.ecc)) return null;
    const o = { sma: e.sma_m, ecc: e.ecc, inc: e.inc_deg, lan: e.lan_deg, argPe: e.argpe_deg };
    if (!ellipse(o)) return null;
    if (!fin(o.lan) && fin(o.inc) && Math.abs(Math.sin(o.inc * RAD)) < 1e-6) o.lan = 0;
    if (!fin(o.argPe) && o.ecc < 1e-6) o.argPe = 0;
    if (![o.inc, o.lan, o.argPe].every(fin)) Object.assign(o, { inc: 0, lan: 0, argPe: 0, approx: true });
    return o;
  }

  A.kepler = { position, path, ahead, at, exit, apsides, nodes, period, meanMotion, meanFromTrue, fromSample, fromApsides, fromLuna, fromElements, TOP, planeView, project, planeAngle, ellipse, hyperbola, RAD, TAU };
})();
