"""The data the Universe Atlas draws: orbits, landing sites, Luna's fleet."""

from io import BytesIO
import json
from math import cos, radians
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from collector.mod import FIELDS, sample_fields
from pato import luna
from pato.contracts import Chronicle, Event
from pato.demo import LOOP, RADIUS, fixture, scene
from pato.model import Sample
from pato.store import Store

ORBIT_KEYS = ("orbit_body", "sma_m", "ecc", "inc_deg", "lan_deg", "argpe_deg", "true_anomaly_deg", "soi_change_s")


class CollectorOrbit(unittest.TestCase):
    def test_orbit_is_read_in_the_same_request(self):
        # One batch per reading: the orbit adds keys to it, not requests.
        for key in ORBIT_KEYS:
            self.assertIn(key, FIELDS)
        self.assertEqual(FIELDS["sma_m"], "o.sma")
        self.assertEqual(FIELDS["true_anomaly_deg"], "o.trueAnomaly")

    def test_orbit_fields_are_checked(self):
        raw = {"antenna": 0, "orbit_body": "Mun", "sma_m": 214500.0, "ecc": 0.071, "inc_deg": 3.1,
               "lan_deg": 12.0, "argpe_deg": 210.0, "true_anomaly_deg": 45.0, "soi_change_s": 0}
        out = sample_fields(raw)
        self.assertEqual(out["orbit_body"], "Mun")
        self.assertEqual(out["sma_m"], 214500.0)
        # No transition ahead is not a transition in zero seconds.
        self.assertNotIn("soi_change_s", out)
        self.assertEqual(sample_fields(dict(raw, soi_change_s=7200))["soi_change_s"], 7200)
        for bad in (dict(inc_deg=181), dict(lan_deg=400), dict(true_anomaly_deg=float("nan")), dict(ecc=-0.1)):
            key = next(iter(bad))
            self.assertNotIn(key, sample_fields(dict(raw, **bad)), bad)
        # An escape trajectory: negative semi-major axis, eccentricity above one.
        escape = sample_fields(dict(raw, sma_m=-900000.0, ecc=1.4))
        self.assertEqual((escape["sma_m"], escape["ecc"]), (-900000.0, 1.4))
        Sample(schema_version=1, session_id="00000000-0000-4000-8000-000000000000", sequence=1,
               observed_at_utc="2026-12-09T12:00:00Z", **escape)


class LandingSites(unittest.TestCase):
    def test_events_carry_where_they_happened(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "x.db", stock=True)
            t = int(time.time())
            for i in range(80):
                store.ingest("p1", fixture("p1", i, t), t + i)
            events = store.history()["events"]
            store.close()
        self.assertEqual([e["type"] for e in events], ["landing", "orbit", "launch"])
        for e in events:
            Event.model_validate(dict(e, reactions={}))
            self.assertTrue(-90 <= e["lat_deg"] <= 90)
            self.assertTrue(-180 <= e["lon_deg"] < 180)

    def test_the_chronicle_counts_each_body_and_lists_places(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "x.db", stock=True)
            t = int(time.time())
            for i in range(80):
                store.ingest("p1", fixture("p1", i, t), t + i)
            for i in range(80):
                store.ingest("p2", fixture("p1", i, t + 1000), t + 1000 + i)
            page = store.history()
            store.close()
        Chronicle.model_validate(dict(page, events=[dict(e, reactions={}) for e in page["events"]]))
        counts = {(b["body"], b["kind"]): b for b in page["bodies"]}
        landing = counts[(page["events"][0]["body"], "landing")]
        # Both players landed; the first one is named, and the count covers the whole chronicle.
        self.assertEqual((landing["n"], landing["first_player"]), (2, "p1"))
        self.assertEqual([p["player_id"] for p in page["places"]], ["p2", "p1"])
        self.assertTrue(all(p["type"] == "landing" for p in page["places"]))

    def test_old_events_without_a_place_still_read(self):
        old = dict(id="x", type="landing", player_id="p1", vessel_name=None, body="Mun",
                   real_timestamp="2026-01-01T00:00:00Z", game_ut=None, alt_m=None, session_id="s",
                   vessel_id=None, source="telemachus", schema_version=1, dedup_key="x",
                   evidence_refs=[], severity="info", confidence="high", confirmed=True, reactions={})
        self.assertIsNone(Event.model_validate(old).lat_deg)


class DemoOrbits(unittest.TestCase):
    def test_demo_orbits_agree_with_the_scene(self):
        seen = 0
        for player in ("p1", "p2"):
            for tick in range(LOOP):
                s = scene(player, tick, 0)
                if s.sma_m is None:
                    self.assertIn(s.situation, ("PRELAUNCH", "LANDED", "SPLASHED", "FLYING", "SUB_ORBITAL"))
                    continue
                seen += 1
                radius = RADIUS[s.body]
                # The radius the elements give is the vessel's own height above the centre.
                p = s.sma_m * (1 - s.ecc**2)
                r = p / (1 + s.ecc * cos(radians(s.true_anomaly_deg)))
                self.assertAlmostEqual(r, min(max(radius + s.alt_m, radius + s.pe_m), radius + s.ap_m), delta=1)
                self.assertAlmostEqual(s.sma_m * (1 + s.ecc) - radius, s.ap_m, delta=1)
                # The vessel sits at its own longitude on the drawn orbit.
                d = (s.argpe_deg + s.true_anomaly_deg - s.lon_deg) % 360
                self.assertLess(min(d, 360 - d), 0.01)
        self.assertGreater(seen, 100)


def luna_page(vessels, subspaces=None):
    state = {"CurrentVessels": vessels}
    if subspaces is not None:
        state["Subspaces"] = subspaces
    return json.dumps({"CurrentState": state}).encode()


class Opener:
    def __init__(self, body):
        self.body = body

    def open(self, url, timeout):
        return BytesIO(self.body)


class LunaFleet(unittest.TestCase):
    def read(self, body):
        with patch.object(luna, "build_opener", lambda *a: Opener(body)):
            return luna.read_fleet("http://127.0.0.1:8900/")

    def test_orbit_and_subspaces_pass_through(self):
        vessels, truncated, subspaces = self.read(luna_page(
            [{"Id": "b6", "Name": "ORBITA-1", "Type": "Station", "Situation": "ORBITING",
              "Lat": 0.4, "Lon": -12.0, "Alt": 250312, "ReferenceBody": 1,
              "SemiMajorAxis": 850000, "Eccentricity": 0.002, "Inclination": 0.6,
              "LongitudeOfAscendingNode": 0, "ArgumentOfPeriapsis": 40, "MeanAnomaly": 0.4,
              "Epoch": 21248210}],
            [{"Id": 0, "Time": 21251810.0, "Creator": "x"}, {"Id": 1, "Time": 21518210.0}, {"Id": "bad", "Time": 1}]))
        self.assertFalse(truncated)
        v = vessels[0]
        self.assertEqual(v["situation"], "ORBITING")
        self.assertEqual(v["referencebody"], 1)
        self.assertEqual(v["orbit"], {"sma_m": 850000, "ecc": 0.002, "inc_deg": 0.6, "lan_deg": 0,
                                      "argpe_deg": 40, "mean_anomaly_rad": 0.4, "epoch_ut": 21248210})
        self.assertEqual(subspaces, [{"id": 0, "time_s": 21251810.0}, {"id": 1, "time_s": 21518210.0}])

    def test_an_older_server_gives_positions_only(self):
        vessels, _, subspaces = self.read(luna_page(
            [{"Id": "c1", "Name": "Old", "Type": "Probe", "Lat": 1, "Lon": 2, "Alt": 3, "ReferenceBody": 6}]))
        self.assertIsNone(vessels[0]["orbit"])
        self.assertEqual((vessels[0]["lat"], vessels[0]["lon"]), (1, 2))
        self.assertEqual(subspaces, [])


if __name__ == "__main__":
    unittest.main()
