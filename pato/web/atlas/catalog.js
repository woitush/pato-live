/* PATO LIVE Atlas: the catalogue of planetary systems.
   A system is data, not code: a modded one is another entry in SYSTEMS with the same
   shape, and it is not called compatible until someone has tested it. A body the catalogue
   does not know is drawn as a plain disc and never placed in an orbit.
   Stock values: radius, atmosphere height, gravitational parameter, sphere of influence
   in metres and m³/s²; the orbit's angles in degrees, mean anomaly at UT 0 in radians;
   index is the body's number in the game (Luna reports bodies by it). */
(function () {
  "use strict";
  const A = (window.Atlas = window.Atlas || {});
  const B = (id, index, parent, R, atm, gm, soi, orbit, look) => ({ id, index, parent, R, atm, gm, soi, orbit, look });
  const O = (sma, ecc, inc, lan, argPe, m0) => ({ sma, ecc, inc, lan, argPe, m0, epoch: 0 });

  A.SYSTEMS = A.SYSTEMS || {};
  A.SYSTEMS.stock = {
    id: "stock",
    star: "Kerbol",
    tested: true,
    bodies: [
      B("Kerbol", 0, null, 261600000, 600000, 1.1723328e18, Infinity, null, { recipe: "star", tint: "#ffcf6b" }),
      B("Moho", 4, "Kerbol", 250000, 0, 1.6860938e11, 9646663, O(5263138304, 0.2, 7, 70, 15, 3.14), { recipe: "moho", tint: "#8f6f5a" }),
      B("Eve", 5, "Kerbol", 700000, 90000, 8.1717302e12, 85109365, O(9832684544, 0.01, 2.1, 15, 0, 3.14), { recipe: "eve", tint: "#7b4fa8", atm: "#b07cff" }),
      B("Gilly", 13, "Eve", 13000, 0, 8289449.8, 126123, O(31500000, 0.55, 12, 80, 10, 0.9), { recipe: "gilly", tint: "#8d7a6a" }),
      B("Kerbin", 1, "Kerbol", 600000, 70000, 3.5316e12, 84159286, O(13599840256, 0, 0, 0, 0, 3.14), { recipe: "kerbin", tint: "#2f7fa0", atm: "#7cc4ff" }),
      B("Mun", 2, "Kerbin", 200000, 0, 6.5138398e10, 2429559, O(12000000, 0, 0, 0, 0, 1.7), { recipe: "mun", tint: "#9a9ca3" }),
      B("Minmus", 3, "Kerbin", 60000, 0, 1.7658e9, 2247428, O(47000000, 0, 6, 78, 38, 0.9), { recipe: "minmus", tint: "#a9dcc6" }),
      B("Duna", 6, "Kerbol", 320000, 50000, 3.0136321e11, 47921949, O(20726155264, 0.051, 0.06, 135.5, 0, 3.14), { recipe: "duna", tint: "#b4553a", atm: "#ffb08a" }),
      B("Ike", 7, "Duna", 130000, 0, 1.8568369e10, 1049599, O(3200000, 0.03, 0.2, 0, 0, 1.7), { recipe: "ike", tint: "#86878c" }),
      B("Dres", 15, "Kerbol", 138000, 0, 2.1484489e10, 32832840, O(40839348203, 0.145, 5, 280, 90, 3.14), { recipe: "dres", tint: "#a39a8e" }),
      B("Jool", 8, "Kerbol", 6000000, 200000, 2.82528e14, 2455985200, O(68773560320, 0.05, 1.304, 52, 0, 0.1), { recipe: "jool", tint: "#6fa34a", atm: "#b8f08a" }),
      B("Laythe", 9, "Jool", 500000, 50000, 1.962e12, 3723645, O(27184000, 0, 0, 0, 0, 3.14), { recipe: "laythe", tint: "#3d6fa3", atm: "#8fc6ff" }),
      B("Vall", 10, "Jool", 300000, 0, 2.074815e11, 2406401, O(43152000, 0, 0, 0, 0, 0.9), { recipe: "vall", tint: "#a7c0d4" }),
      B("Tylo", 12, "Jool", 600000, 0, 2.82528e12, 10856518, O(68500000, 0, 0.025, 0, 0, 3.14), { recipe: "tylo", tint: "#cbbca8" }),
      B("Bop", 11, "Jool", 65000, 0, 2.4868349e9, 1221061, O(128500000, 0.235, 15, 10, 25, 0.9), { recipe: "bop", tint: "#8b6f58" }),
      B("Pol", 14, "Jool", 44000, 0, 7.2170208e8, 1042139, O(179890000, 0.17085, 4.25, 2, 15, 0.9), { recipe: "pol", tint: "#d8c98a" }),
      B("Eeloo", 16, "Kerbol", 210000, 0, 7.4410815e10, 119082940, O(90118820000, 0.26, 6.15, 50, 260, 3.14), { recipe: "eeloo", tint: "#d9dde0" }),
    ],
  };

  // Index helpers that never throw on an unknown body.
  A.catalog = function (systemId) {
    const sys = A.SYSTEMS[systemId] || A.SYSTEMS.stock;
    const byId = new Map(sys.bodies.map((b) => [b.id, b]));
    const byIndex = new Map(sys.bodies.map((b) => [b.index, b]));
    const known = (id) => byId.has(id);
    const get = (id) => byId.get(id) || { id, parent: sys.star, R: 100000, atm: 0, gm: 0, soi: 0, orbit: null, look: { recipe: "unknown", tint: "#7b8496" }, unknown: true };
    const children = (id) => sys.bodies.filter((b) => b.parent === id);
    const chain = (id) => {
      const out = [];
      for (let b = id, i = 0; b && i < 6; i++, b = get(b).parent) out.unshift(b);
      return out;
    };
    // The planet a body belongs to: itself for a planet, the parent for a moon.
    const planetOf = (id) => {
      const c = chain(id);
      return c[1] || c[0];
    };
    return { sys, get, known, children, chain, planetOf, bodies: sys.bodies, name: (i) => byIndex.get(i)?.id ?? null };
  };
})();
