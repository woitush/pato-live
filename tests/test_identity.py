"""Vessel and campaign identity through docking, undocking and reverts.

The game behaviour itself (which id survives a docking, whether a revert
restores the launch id) is checked in real play: guides/REAL-PLAY-TESTS.md.
These tests pin down what the server does with whatever ids arrive.
"""

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import time
import unittest
from uuid import uuid4

from pydantic import ValidationError

from collector.identity import Identity, craft_brief
from pato import craft
from pato.demo import fixture
from pato.model import CraftBrief, Sample
from pato.store import Store

CAMPAIGN = "0123456789abcdef"


class Identities(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.s = Store(Path(self.tmp.name) / "pato.db", stock=True)
        self.t = int(time.time())

    def tearDown(self):
        self.s.close()
        self.tmp.cleanup()

    def fly(self, ticks, change=lambda i: {}):
        for i in ticks:
            edits = {**dict(campaign_id=CAMPAIGN, game_mode="CAREER"), **change(i)}
            self.s.ingest("p1", fixture("p1", i, self.t).model_copy(update=edits), self.t + i)

    def events(self):
        return [(e["type"], e.get("vessel_id")) for e in reversed(self.s.history()["events"])]

    def test_events_carry_campaign_and_mode(self):
        self.fly(range(80))
        for e in self.s.history()["events"]:
            self.assertEqual((e["campaign_id"], e["game_mode"]), (CAMPAIGN, "CAREER"))

    def test_campaign_must_be_a_hash_not_a_save_name(self):
        base = fixture("p1", 1, self.t).model_dump()
        for bad in ("Kariera Buły", "0123", "0123456789ABCDEF"):
            with self.assertRaises(ValidationError):
                Sample(**{**base, "campaign_id": bad})
        with self.assertRaises(ValidationError):
            Sample(**{**base, "game_mode": "MISSION"})

    def test_editor_plan_stays_with_its_attempt_and_keeps_parentage(self):
        first, second = uuid4(), uuid4()
        plan = "Zbliżenie do Muna / osadzenie satelity wokół Muna"
        brief = CraftBrief(**craft_brief("Seria: Sonda¨Wersja: 1¨" + plan))
        edited = CraftBrief(family="Sonda", version="1", plan="Inny cel")
        for i in range(80):
            self.fly([i], lambda _: dict(attempt_id=first, craft=brief if i < 15 else edited))
        events = self.s.history()["events"]
        self.assertTrue(events)
        self.assertEqual({e["craft"]["plan"] for e in events}, {plan})
        orbit = next(e for e in events if e["type"] == "orbit")
        note = craft.press_note(orbit, "pl")
        self.assertIn(plan, note["text"])
        self.assertIn("Potwierdzono orbitę wokół Kerbinu.", note["text"])
        self.assertTrue(note["text"].endswith("Wypuszczenie satelity wymaga osobnego potwierdzenia."))

        child = CraftBrief(**craft_brief("Seria: Sonda\nWersja: 2\nNa bazie: 1\nDruga próba"))
        for i in range(30):
            sample = fixture("p1", i, self.t).model_copy(update=dict(
                attempt_id=second, sequence=100 + i, campaign_id=CAMPAIGN, game_mode="CAREER",
                vessel_name="Sonda 2", vessel_id="second", craft=child,
                observed_at_utc=datetime.fromtimestamp(self.t + 100 + i, timezone.utc)))
            self.s.ingest("p1", sample, self.t + 100 + i)
        group, = craft.families(self.s.db)
        self.assertEqual([(v["key"], v["parent"]) for v in group["versions"]],
                         [("1", None), ("2", "1")])

    def test_docking_in_orbit_changes_id_without_a_false_launch(self):
        # Docked to a station: the game now flies the merged vessel under its id and name.
        docked = lambda i: dict(vessel_id="station", vessel_name="ISS-PATO") if i >= 40 else {}
        self.fly(range(80), docked)
        self.assertEqual(self.events(), [("launch", "demo-p1"), ("orbit", "demo-p1"),
                                         ("landing", "station")])

    def test_undocked_lander_lands_under_its_own_id(self):
        lander = lambda i: dict(vessel_id="lander", vessel_name="Kaczor Lądownik") if i >= 45 else {}
        self.fly(range(80), lander)
        self.assertEqual([t for t, _ in self.events()], ["launch", "orbit", "landing"])
        self.assertEqual(self.events()[-1], ("landing", "lander"))

    def test_revert_keeps_the_vessel_id_and_drops_only_that_attempt(self):
        first, second = uuid4(), uuid4()
        self.fly(range(20), lambda i: dict(attempt_id=first))
        self.assertTrue(self.s.revert("p1", str(first)))
        # Reverted to launch: same vessel, mission clock back to zero, new attempt.
        for i in range(30):
            sample = fixture("p1", i, self.t).model_copy(update=dict(
                attempt_id=second, sequence=100 + i, campaign_id=CAMPAIGN,
                observed_at_utc=datetime.fromtimestamp(self.t + 100 + i, timezone.utc)))
            self.s.ingest("p1", sample, self.t + 100 + i)
        launches = [e for e in self.s.history()["events"] if e["type"] == "launch"]
        self.assertEqual(sorted((e["attempt_id"], e.get("reverted", False)) for e in launches),
                         sorted([(str(first), True), (str(second), False)]))
        self.assertEqual({e["vessel_id"] for e in launches}, {"demo-p1"})


class ChronicleFacts(Identities):
    def test_docking_and_undocking_are_recorded_once(self):
        from pato.flight_plan import Change
        self.fly(range(40))
        dock = Change(id=uuid4(), kind="dock", first="Kaczor I", second="ISS-PATO", ut=918300)
        for _ in range(3):  # the same change arrives in several forecasts
            self.s.coupling("p1", dock, self.t + 41)
        self.s.coupling("p1", Change(id=uuid4(), kind="undock", first="Kaczor I", second="ISS-PATO",
                                     ut=918400), self.t + 42)
        self.s.coupling("p1", Change(id=uuid4(), kind="separate", first="Kaczor I", second="Debris",
                                     ut=918410), self.t + 43)
        refreshed = []
        self.s.update_achievements = refreshed.append
        self.s.coupling("p1", dock, self.t + 44)
        self.assertEqual(refreshed, [], "a change already recorded unlocks nothing")
        # Real play has not confirmed the detection yet: the chronicle keeps quiet about it.
        hidden = self.s.history()
        self.assertFalse([e for e in hidden["events"] if e["type"] in ("docking", "undocking")])
        self.assertFalse([t for t in hidden["totals"] if t["kind"] in ("docking", "undocking")])
        self.s.dockings = True
        couplings = [e for e in self.s.history()["events"] if e["type"] in ("docking", "undocking")]
        self.assertEqual(sorted(e["type"] for e in couplings), ["docking", "undocking"])
        for e in couplings:
            self.assertEqual((e["other_vessel"], e["body"], e["campaign_id"]), ("ISS-PATO", "Kerbin", CAMPAIGN))

    def test_a_reading_without_identity_loses_no_event(self):
        # The collector can miss the add-on's snapshot for one reading. Whichever
        # reading it is, the flight goes on with its identity and campaign.
        for gap in (9, 26, 73):
            with self.subTest(gap=gap):
                self.s.close()
                self.s = Store(Path(self.tmp.name) / f"gap{gap}.db", stock=True)
                missing = dict(vessel_id=None, campaign_id=None, game_mode=None)
                self.fly(range(80), lambda i: missing if i == gap else {})
                events = self.s.history()["events"]
                self.assertEqual(sorted(e["type"] for e in events), ["landing", "launch", "orbit"])
                for e in events:
                    self.assertEqual((e["vessel_id"], e["campaign_id"], e["game_mode"]),
                                     ("demo-p1", CAMPAIGN, "CAREER"))

    def test_the_last_crash_is_from_the_career(self):
        with self.s.db:
            for n, mode in enumerate(("CAREER", "SANDBOX")):
                event = dict(id=f"c{n}", type="crash", player_id="p1", vessel_name=f"Wrak {n}",
                             body="Kerbin", game_mode=mode, campaign_id=CAMPAIGN)
                self.s.db.execute("INSERT INTO events VALUES(?,?,?,?,?,?)",
                                  (f"c{n}", "p1", "s", self.t + n, json.dumps(event), "[]"))
        self.assertEqual(self.s.history()["last_crash"]["vessel_name"], "Wrak 0")

    def test_landing_records_whether_it_was_hard(self):
        self.fly(range(80))
        landing = next(e for e in self.s.history()["events"] if e["type"] == "landing")
        # The fixture comes down far too fast: a hard landing by any measure.
        self.assertGreater(landing["touchdown_m_s"], 8)
        self.assertTrue(landing["hard"])


class Collector(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name) / "GameData/PatoFlightPhotos/PluginData"
        self.dir.mkdir(parents=True)
        self.now = datetime.now(timezone.utc)

    def tearDown(self):
        self.tmp.cleanup()

    def snapshot(self, **edits):
        snap = dict(observed_utc=self.now.isoformat(), vessel_id="8d2f9a6e-1c3b-4e8a-9f00-2b7c5d1e4a90",
                    vessel_name="Kaczor I", body="Kerbin", campaign_id=CAMPAIGN, game_mode="CAREER")
        snap.update(edits)
        (self.dir / "Identity.json").write_text(json.dumps(snap), encoding="utf-8")

    def attach(self, **reading):
        r = dict(quality="flight", vessel_name="Kaczor I", body="Kerbin", **reading)
        Identity(self.tmp.name).attach(r, self.now)
        return r

    def test_matching_snapshot_adds_identity(self):
        self.snapshot()
        r = self.attach()
        self.assertEqual((r["vessel_id"], r["campaign_id"], r["game_mode"]),
                         ("8d2f9a6e-1c3b-4e8a-9f00-2b7c5d1e4a90", CAMPAIGN, "CAREER"))

    def test_only_the_matching_vessel_gets_its_editor_brief(self):
        desc = "Seria: Sonda¨Wersja: 2¨Na bazie: 1¨Orbita Muna"
        self.snapshot(craft_description=desc)
        self.assertEqual(self.attach()["craft"], dict(family="Sonda", version="2", parent="1", plan="Orbita Muna"))
        self.snapshot(craft_description=desc, vessel_name="Inny pojazd")
        self.assertNotIn("craft", self.attach())

    def test_other_vessel_stale_or_broken_snapshot_adds_nothing(self):
        for edits in (dict(vessel_name="Inny"), dict(body="Mun"),
                      dict(observed_utc=(self.now - timedelta(seconds=10)).isoformat()),
                      dict(vessel_id="nie-guid")):
            self.snapshot(**edits)
            self.assertNotIn("vessel_id", self.attach(), edits)
        (self.dir / "Identity.json").write_text("{", encoding="utf-8")
        self.assertNotIn("vessel_id", self.attach())

    def test_followed_vessel_keeps_its_identity_across_a_sphere_of_influence(self):
        identity = Identity(self.tmp.name)
        self.snapshot()
        identity.attach(dict(quality="flight", vessel_name="Kaczor I", body="Kerbin"), self.now)
        # The reading has reached the Mun, the add-on's snapshot still says Kerbin.
        r = dict(quality="flight", vessel_name="Kaczor I", body="Mun")
        identity.attach(r, self.now)
        self.assertEqual(r["vessel_id"], "8d2f9a6e-1c3b-4e8a-9f00-2b7c5d1e4a90")
        # Another vessel of the same name elsewhere is not the one followed.
        self.snapshot(vessel_id="0f2f9a6e-1c3b-4e8a-9f00-2b7c5d1e4a91")
        r = dict(quality="flight", vessel_name="Kaczor I", body="Mun")
        identity.attach(r, self.now)
        self.assertNotIn("vessel_id", r)

    def test_odd_campaign_or_mode_is_left_out(self):
        self.snapshot(campaign_id="Moja kariera", game_mode="MISSION")
        r = self.attach()
        self.assertIn("vessel_id", r)
        self.assertNotIn("campaign_id", r)
        self.assertNotIn("game_mode", r)

    def test_a_snapshot_between_heartbeats_is_fresh(self):
        # The add-on rewrites an unchanged snapshot about once a second.
        from collector.identity import FRESH_S, campaign_id, fresh_snapshot

        self.snapshot(observed_utc=(self.now - timedelta(seconds=2)).isoformat())
        self.assertIn("vessel_id", self.attach())
        snap = fresh_snapshot(self.dir / "Identity.json", self.now)
        self.assertEqual(campaign_id(snap), CAMPAIGN)
        self.snapshot(observed_utc=(self.now - timedelta(seconds=FRESH_S + 1)).isoformat())
        self.assertIsNone(fresh_snapshot(self.dir / "Identity.json", self.now))


if __name__ == "__main__":
    unittest.main()
