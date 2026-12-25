import tempfile
import time
import unittest
from pathlib import Path
from collector.mod import sample_fields
from pato.contracts import Chronicle, Live
from pato.demo import LOOP, fixture, frame
from pato.model import separated
from pato.phase import Tracker
from pato.store import Store, percent


def row(i, situation="FLYING", **edits):
    """One flight sample a second after the last, in real and in game time."""
    return {
        "quality": "flight",
        "vessel_id": "v1",
        "vessel_name": "Kaczor I",
        "body": "Kerbin",
        "situation": situation,
        "game_ut": 1000.0 + i,
        "met_s": 100.0 + i,
        "alt_m": 5000.0,
        "speed_m_s": 200.0,
        "pe_m": -500000.0,
        **edits,
    }


def run(tracker, rows, start=0):
    seen = []
    for i, r in enumerate(rows, start):
        tracker.feed(r, 50000 + i)
        seen.append(tracker.view()["phase"])
    return seen


class Phase(unittest.TestCase):
    def test_orbit_descent_is_not_a_landing(self):
        t = Tracker()
        # Half an orbit from apoapsis down to periapsis, well above the ground.
        rows = [
            row(
                i,
                "ORBITING",
                alt_m=120000 - 400 * i,
                agl_m=120000 - 400 * i,
                vspeed_m_s=-40,
                pe_m=90000,
                throttle=0,
            )
            for i in range(60)
        ]
        self.assertEqual(set(run(t, rows)), {"orbit"})
        # A suborbital arc also only becomes a landing close to the ground.
        t = Tracker()
        high = [
            row(i, "SUB_ORBITAL", alt_m=60000 - 50 * i, vspeed_m_s=-50, throttle=0)
            for i in range(20)
        ]
        self.assertNotIn("landing", run(t, high))
        low = [
            row(20 + i, "SUB_ORBITAL", alt_m=9000 - 50 * i, vspeed_m_s=-50, throttle=0)
            for i in range(4)
        ]
        self.assertEqual(run(t, low, 20)[-1], "landing")
        self.assertEqual(t.view()["notes"][-1]["code"], "approach")

    def test_boundary_does_not_flip_the_panel(self):
        t = Tracker()
        run(t, [row(0, "PRELAUNCH", throttle=0)])
        # The throttle flickers every sample. Ascent and coast would alternate.
        climb = [
            row(1 + i, vspeed_m_s=80, throttle=1 if i % 2 == 0 else 0)
            for i in range(21)
        ]
        self.assertEqual(set(run(t, climb, 1)), {"ascent"})
        # Three samples in a row with the engine off are a coast.
        coast = [row(22 + i, vspeed_m_s=80, throttle=0) for i in range(3)]
        self.assertEqual(run(t, coast, 22), ["ascent", "ascent", "coast"])
        # A hover above the ground keeps the landing view through small hops.
        t = Tracker()
        down = [row(i, agl_m=600 - 20 * i, vspeed_m_s=-20) for i in range(5)]
        self.assertEqual(run(t, down)[-1], "landing")
        hover = [
            row(5 + i, agl_m=500, vspeed_m_s=3 if i % 2 else -3) for i in range(12)
        ]
        self.assertEqual(set(run(t, hover, 5)), {"landing"})

    def test_vessel_change_and_revert(self):
        t = Tracker()
        run(t, [row(0, vspeed_m_s=-5, agl_m=20), row(1, "LANDED", agl_m=0)])
        self.assertEqual(t.view()["phase"], "touchdown")
        other = row(2, "PRELAUNCH", vessel_id="v2", vessel_name="Perkoz 02", met_s=0)
        self.assertEqual(run(t, [other], 2), ["pad"])
        view = t.view()
        self.assertIsNone(view["touchdown"])
        self.assertEqual(view["notes"], [])
        # A revert to launch: the same vessel, the mission clock back at zero.
        run(t, [dict(other, situation="FLYING", game_ut=1010, met_s=8, stage=3)], 3)
        self.assertEqual(t.view()["notes"][-1]["code"], "liftoff")
        run(t, [dict(other, game_ut=1011, met_s=0)], 4)
        self.assertEqual((t.view()["phase"], t.view()["notes"]), ("pad", []))

    def test_signal_loss_proves_no_contact(self):
        t = Tracker()
        run(t, [row(i, vspeed_m_s=-30, agl_m=3000 - 30 * i) for i in range(4)])
        self.assertEqual(t.view()["phase"], "landing")
        # The link comes back a minute later with the vessel already on the ground.
        t.feed(row(64, "LANDED", agl_m=0), 50064)
        view = t.view()
        self.assertEqual(view["phase"], "surface")
        self.assertIsNone(view["touchdown"])
        self.assertNotIn("contact", [n["code"] for n in view["notes"]])
        # Pause and scenes without telemetry show as idle and keep the picture.
        t.feed({"quality": "idle"}, 50065)
        self.assertEqual(t.view()["phase"], "idle")
        t.feed(row(66, "LANDED", agl_m=0), 50066)
        self.assertEqual(t.view()["phase"], "surface")

    def test_time_warp(self):
        t = Tracker()
        # 50 game seconds a sample. The climb rate comes from the game, not the clock.
        rows = [
            row(50 * i, "ORBITING", alt_m=90000, pe_m=80000, vspeed_m_s=-3, warp=50)
            for i in range(6)
        ]
        self.assertEqual(set(run(t, rows)), {"orbit"})
        self.assertEqual(t.view()["vspeed_m_s"], -3)
        # Without the game's own reading, two heights 50 s apart give no honest rate.
        t = Tracker()
        run(t, [row(50 * i, alt_m=5000 - 100 * i) for i in range(3)])
        self.assertIsNone(t.view()["vspeed_m_s"])
        # Contact under warp: the landing is real, the last speed is too old to quote.
        t.feed(row(150, vspeed_m_s=-9, agl_m=300), 50003)
        t.feed(row(200, "LANDED", agl_m=0), 50004)
        self.assertEqual(t.view()["touchdown"]["kind"], "landed")
        self.assertIsNone(t.view()["touchdown"]["speed_m_s"])

    def test_touchdown_speed_and_bounce(self):
        t = Tracker()
        run(t, [row(i, vspeed_m_s=-4.2, agl_m=30 - 4 * i) for i in range(4)])
        seen = run(
            t,
            [
                row(4, "LANDED", agl_m=0),
                row(5, vspeed_m_s=1.5, agl_m=1),
                row(6, "LANDED", agl_m=0),
                row(7, "LANDED", agl_m=0),
            ],
            4,
        )
        self.assertEqual(set(seen), {"touchdown"})
        view = t.view()
        self.assertEqual(view["touchdown"]["speed_m_s"], 4.2)
        self.assertEqual([n["code"] for n in view["notes"]].count("contact"), 1)
        # An older collector sends no vertical speed. Two heights a second apart do.
        t = Tracker()
        run(t, [row(i, alt_m=100 - 6 * i) for i in range(3)])
        t.feed(row(3, "SPLASHED", alt_m=0), 50003)
        self.assertEqual(
            t.view()["touchdown"],
            dict(kind="splashed", speed_m_s=6.0, body="Kerbin", game_ut=1003.0),
        )

    def test_touchdown_after_an_upward_reading_has_no_measured_speed(self):
        for vertical_speed in (0, 4.98):
            with self.subTest(vertical_speed=vertical_speed):
                tracker = Tracker()
                run(tracker, [
                    row(0, vspeed_m_s=-12.49, agl_m=18),
                    row(1, vspeed_m_s=vertical_speed, agl_m=1.3),
                    row(2, "LANDED", vspeed_m_s=1.04, agl_m=2.1),
                    row(3, "LANDED", vspeed_m_s=0.16, agl_m=0.9),
                ])
                touchdown = tracker.view()["touchdown"]
                self.assertEqual(touchdown["kind"], "landed")
                self.assertIsNone(touchdown["speed_m_s"])

    def test_stage_change(self):
        self.assertIsNone(separated({"stage": 3}, {"stage": 2}))
        self.assertIsNone(separated({"mass_t": 9.0}, {"mass_t": 4.0}))
        self.assertTrue(
            separated({"stage": 3, "mass_t": 9.0}, {"stage": 2, "mass_t": 4})
        )
        self.assertFalse(
            separated({"stage": 3, "mass_t": 9.0}, {"stage": 2, "mass_t": 8.9})
        )
        t = Tracker()
        run(
            t,
            [
                row(0, vspeed_m_s=90, stage=3, mass_t=9.0, throttle=1),
                # Igniting the next engine moves the counter and drops nothing.
                row(1, vspeed_m_s=90, stage=2, mass_t=8.95, throttle=1),
                row(2, vspeed_m_s=90, stage=1, mass_t=4.1, throttle=1),
            ],
        )
        notes = [(n["code"], n["stage"]) for n in t.view()["notes"]]
        self.assertEqual(notes, [("stage", 2), ("separation", 1)])


class Scene(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.s = Store(Path(self.tmp.name) / "pato.db", "demo", True)
        self.t = int(time.time()) - LOOP

    def tearDown(self):
        self.s.close()
        self.tmp.cleanup()

    def test_two_flights_at_once(self):
        seen = {"p1": [], "p2": []}
        at = {}
        for tick in range(LOOP):
            frame(self.s, tick, self.t)
            live = self.s.live(self.t + tick)
            Live.model_validate(live)
            for player, order in seen.items():
                phase = live["players"][player]["flight"]["phase"]
                if not order or order[-1] != phase:
                    order.append(phase)
            at[tick] = live["players"]
        self.assertEqual(seen["p1"], ["pad", "ascent", "coast", "insertion", "orbit"])
        self.assertEqual(seen["p2"], ["orbit", "landing", "touchdown"])
        # One moment, two different pictures.
        p1, p2 = at[88]["p1"], at[88]["p2"]
        self.assertEqual(p1["flight"]["phase"], "insertion")
        self.assertGreater(p1["flight"]["pe_rate_m_s"], 1000)
        self.assertEqual(p2["flight"]["phase"], "landing")
        self.assertAlmostEqual(p2["sample"]["agl_m"], 84, delta=3)
        self.assertAlmostEqual(p2["flight"]["vspeed_m_s"], -6, delta=0.5)
        heights = [at[t]["p2"]["sample"]["agl_m"] for t in range(60, 89)]
        self.assertEqual(heights, sorted(heights, reverse=True))
        self.assertAlmostEqual(p1["resources"]["fuel_pct"], 41, delta=1)
        self.assertEqual(
            sorted(k for k in p1["trace"][0]),
            ["agl_m", "alt_m", "break_before", "game_ut", "hot_part_ratio", "hot_part_temp_k", "observed_at_utc",
             "pe_m", "speed_m_s", "stage", "throttle", "vspeed_m_s"],
        )
        history = self.s.history()
        Chronicle.model_validate(history)
        events = [(e["type"], e["player_id"]) for e in reversed(history["events"])]
        self.assertEqual(
            events,
            [
                ("splashdown", "p2"),
                ("launch", "p1"),
                ("staging", "p1"),
                ("staging", "p2"),
                ("staging", "p1"),
                ("orbit", "p1"),
                ("landing", "p2"),
            ],
        )
        landing = history["events"][0]
        self.assertAlmostEqual(landing["touchdown_m_s"], 2.66, delta=0.05)
        self.assertEqual([e.get("stage") for e in history["events"][2:5]], [1, 1, 2])
        # A stage separation is a chronicle entry, not a newspaper edition.
        told = {a["event_id"] for a in history["articles"]}
        self.assertEqual(
            told, {e["id"] for e in history["events"] if e["type"] != "staging"}
        )

    def test_older_collector_and_missing_readings(self):
        self.assertIsNone(percent(None, 100))
        self.assertIsNone(percent(40, None))
        self.assertIsNone(percent(40, 0))
        self.assertEqual(percent(0, 100), 0.0)
        self.assertEqual(percent(45, 180), 25.0)
        # The fixture is what the collector sent before this change.
        seen = []
        for tick in range(45):
            self.s.ingest("p1", fixture("p1", tick, self.t), self.t + tick)
            live = self.s.live(self.t + tick)
            Live.model_validate(live)
            seen.append(live["players"]["p1"]["flight"]["phase"])
        row = live["players"]["p1"]
        self.assertEqual(
            [p for i, p in enumerate(seen) if i == 0 or seen[i - 1] != p],
            ["pad", "ascent", "insertion", "orbit"],
        )
        self.assertEqual(row["resources"]["fuel_u"], 190 - 44)
        self.assertIsNone(row["resources"]["fuel_pct"])
        self.assertIsNone(row["resources"]["ox_u"])
        self.assertNotIn("stage", row["sample"])
        # A dry tank is a reading of zero, not a missing one.
        dry = fixture("p1", 45, self.t).model_copy(
            update=dict(fuel_u=0, fuel_max_u=180)
        )
        self.s.ingest("p1", dry, self.t + 45)
        tanks = self.s.live(self.t + 45)["players"]["p1"]["resources"]
        self.assertEqual((tanks["fuel_u"], tanks["fuel_pct"]), (0, 0.0))


class Reading(unittest.TestCase):
    def test_collector_fields(self):
        raw = {
            "antenna": 0,
            "alt_m": 1930.5,
            "height_m": 84.2,
            "terrain_m": 1846.3,
            "vspeed_m_s": -6.1,
            "stage": 2.0,
            "throttle": 0.34,
            "mass_t": 4.2,
            "fuel_u": 0,
            "fuel_max_u": 180,
            # The mod answers -1 for a resource the vessel does not carry.
            "ox_u": -1,
            "ox_max_u": -1,
            "energy_u": "NaN",
            "time_to_ap_s": float("inf"),
        }
        self.assertEqual(
            sample_fields(raw),
            {
                "quality": "flight",
                "alt_m": 1930.5,
                "vspeed_m_s": -6.1,
                "stage": 2,
                "throttle": 0.34,
                "mass_t": 4.2,
                "fuel_u": 0,
                "fuel_max_u": 180,
                "agl_m": 84.2,
            },
        )
        # Over the sea the ground is the water. Without a radar height, the map's.
        sea = sample_fields(
            {"antenna": 0, "alt_m": 40, "height_m": 310, "terrain_m": -270}
        )
        self.assertEqual(sea["agl_m"], 40)
        hill = sample_fields(
            {"antenna": 0, "alt_m": 900, "height_m": -1, "terrain_m": 650}
        )
        self.assertEqual(hill["agl_m"], 250)
        self.assertNotIn("agl_m", sample_fields({"antenna": 0, "alt_m": 900}))
        self.assertEqual(sample_fields({"antenna": 1, "alt_m": 5}), {"quality": "idle"})


if __name__ == "__main__":
    unittest.main()
