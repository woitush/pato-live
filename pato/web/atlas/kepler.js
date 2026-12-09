/* PATO LIVE Atlas: Keplerian orbits. Pure functions, no DOM.
   An orbit is { sma, ecc, inc, lan, argPe, m0, epoch }: metres, degrees, the mean anomaly
   at the epoch in radians, the epoch in seconds of game time. A vessel's orbit also keeps
   nu, its true anomaly in degrees at the moment of the reading. */
(function () {
  "use strict";
  const A = (window.Atlas = window.Atlas || {});
  const RAD = Math.PI / 180,
    TAU = Math.PI * 2;
  const fin = Number.isFinite;

  const ellipse = (o) => o && o.sma > 0 && o.ecc >= 0 && o.ecc < 1;
  const hyperbola = (o) => o && o.sma < 0 && o.ecc > 1;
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

  // Mean anomaly (radians) of a point on an ellipse given by its true anomaly (degrees).
  function meanFromTrue(nuDeg, e) {
    const nu = nuDeg * RAD,
      E = 2 * Math.atan2(Math.sqrt(1 - e) * Math.sin(nu / 2), Math.sqrt(1 + e) * Math.cos(nu / 2));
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

  // Where the vessel was at its reading: no propagation, only geometry.
  function at(o, nuDeg) {
    if (!o || !fin(nuDeg)) return null;
    const nu = nuDeg * RAD,
      r = radiusAt(o, nu);
    return r > 0 ? { ...toFrame(o, r, nu), r, nu } : null;
  }

  // Position at a game time, propagated from the epoch. Ellipses only.
  function position(o, gm, ut) {
    if (!ellipse(o) || !(gm > 0) || !fin(ut)) return null;
    let M = (o.m0 + meanMotion(o, gm) * (ut - (o.epoch || 0))) % TAU;
    if (M < 0) M += TAU;
    const e = o.ecc,
      E = eccentricAnomaly(M, e);
    const nu = 2 * Math.atan2(Math.sqrt(1 + e) * Math.sin(E / 2), Math.sqrt(1 - e) * Math.cos(E / 2));
    const r = o.sma * (1 - e * Math.cos(E));
    return { ...toFrame(o, r, nu), nu, r };
  }

  // The drawn path: a closed ellipse, or the arc of a hyperbola out to rMax.
  function path(o, steps = 180, rMax = Infinity) {
    const pts = [];
    if (ellipse(o)) {
      for (let k = 0; k <= steps; k++) {
        const nu = (k / steps) * TAU;
        pts.push(toFrame(o, radiusAt(o, nu), nu));
      }
    } else if (hyperbola(o)) {
      const lim = Math.acos(-1 / o.ecc) - 1e-3;
      for (let k = 0; k <= steps; k++) {
        const nu = -lim + (2 * lim * k) / steps,
          r = radiusAt(o, nu);
        if (r > 0 && r <= rMax) pts.push(toFrame(o, r, nu));
      }
    }
    return pts;
  }

  // The arc ahead of a vessel from its reading, for up to `span` seconds of game time.
  function ahead(o, gm, span, steps = 48) {
    if (!ellipse(o) || !(gm > 0) || !(span > 0)) return [];
    const out = [];
    for (let k = 0; k <= steps; k++) out.push(position(o, gm, o.epoch + (span * k) / steps));
    return out.filter(Boolean);
  }

  const apsides = (o) =>
    o && (ellipse(o) || hyperbola(o))
      ? {
          pe: toFrame(o, o.sma * (1 - o.ecc), 0),
          ap: ellipse(o) && o.ecc > 1e-4 ? toFrame(o, o.sma * (1 + o.ecc), Math.PI) : null,
          peR: o.sma * (1 - o.ecc),
          apR: ellipse(o) ? o.sma * (1 + o.ecc) : Infinity,
        }
      : null;

  // The orbit a portal reading carries, or null. The epoch is the reading's game time.
  function fromSample(s) {
    if (!s || ![s.sma_m, s.ecc, s.true_anomaly_deg, s.game_ut].every(fin)) return null;
    const o = { sma: s.sma_m, ecc: s.ecc, inc: s.inc_deg || 0, lan: s.lan_deg || 0, argPe: s.argpe_deg || 0, nu: s.true_anomaly_deg, epoch: s.game_ut };
    if (!ellipse(o) && !hyperbola(o)) return null;
    o.m0 = ellipse(o) ? meanFromTrue(o.nu, o.ecc) : NaN;
    return o;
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

  A.kepler = { position, path, ahead, at, apsides, period, meanMotion, meanFromTrue, fromSample, fromApsides, fromLuna, ellipse, hyperbola, RAD, TAU };
})();
