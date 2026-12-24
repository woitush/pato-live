"""One evening of play, put together from what the chronicle already holds."""

import json
from pathlib import Path
import tempfile
import unittest
from uuid import uuid4

from pato import evening
from pato.store import Store

T = 1798000000
MIN = 60


class Evening(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.s = Store(Path(self.tmp.name) / "pato.db", stock=True)
        with self.s.db:
            self.s.db.execute("UPDATE progression SET value=? WHERE key='activated'", (repr(float(T - 1)),))

    def tearDown(self):
        self.s.close()
        self.tmp.cleanup()

    def session(self, player, first, last, sid="s1", quality="flight"):
        """A collector that ran the whole time and sent the same kind of reading."""
        with self.s.db:
            self.s.db.execute("INSERT INTO sessions VALUES(?,?,?,?,?)", (player, sid, T + first * MIN, T + last * MIN, 1))
            self.s.db.executemany("INSERT INTO observations VALUES(?,?,?,?,?)", [
                (player, sid, i, T + at * MIN, json.dumps({"quality": quality})) for i, at in enumerate(range(first, last + 1, 5))])

    def event(self, player, kind, at, ship, flight=None, sid="s1", **data):
        ts = T + at * MIN
        eid = f"{player}.{uuid4().hex}.{kind}"
        data = dict(id=eid, type=kind, player_id=player, session_id=sid, vessel_name=ship,
                    vessel_id=flight or ship, body=data.pop("body", "Kerbin"), game_mode="CAREER", **data)
        with self.s.db:
            self.s.db.execute("INSERT INTO events VALUES(?,?,?,?,?,?)", (eid, player, sid, ts, json.dumps(data), "[]"))
        return eid

    def view(self, at):
        self.s.update_achievements(T + at * MIN)
        return self.s.evening(T + at * MIN)

    def real_evening(self):
        """The evening of 23/24 December, as the two pilots flew it."""
        self.session("p1", 0, 127)
        self.session("p2", 0, 122)
        self.event("p2", "launch", 7, "BLZK-1")
        self.crash = self.event("p2", "crash", 9, "BLZK-1", analysis=dict(cause="terrain", impact_m_s=94, sample_count=9))
        self.event("p1", "launch", 22, "KACZOR I")
        self.event("p1", "staging", 24, "KACZOR I")
        self.event("p1", "orbit", 30, "KACZOR I")
        self.home = self.event("p1", "splashdown", 52, "KACZOR I", touchdown_m_s=6.8)
        self.event("p2", "launch", 46, "BLZK-2")
        self.event("p2", "orbit", 55, "BLZK-2")
        self.back = self.event("p2", "splashdown", 89, "BLZK-2", touchdown_m_s=7.4)
        self.event("p1", "launch", 104, "EMBRAER I")
        self.soft = self.event("p1", "landing", 119, "EMBRAER I", touchdown_m_s=0.8)

    def test_the_real_evening_becomes_four_moments_in_order(self):
        self.real_evening()
        got = self.view(200)
        self.assertEqual([(m["kind"], m["event"]["id"]) for m in got["moments"]], [
            ("crash", self.crash), ("return", self.home), ("return", self.back), ("landing", self.soft)])
        self.assertEqual([m["comeback"] for m in got["moments"]], [False, False, True, False])
        self.assertEqual(got["moments"][1]["orbit_at"], T + 30 * MIN)
        self.assertIn("soft_landing", [b["id"] for b in got["moments"][3]["badges"]])
        self.assertEqual((got["start"], got["end"]), (T + 7 * MIN, T + 119 * MIN))
        self.assertFalse(got["active"])

    def test_the_tally_counts_events_and_never_staging(self):
        self.real_evening()
        self.assertEqual(self.view(200)["tally"], {"orbit": 2, "splashdown": 2, "landing": 1, "crash": 1})
        self.assertGreater(self.view(200)["badges"], 0)

    def test_the_softest_splashdown_needs_both_pilots(self):
        self.event("p1", "splashdown", 1, "A", touchdown_m_s=6.8)
        self.assertIsNone(self.view(5)["softest"])
        self.event("p2", "splashdown", 2, "B", touchdown_m_s=None)
        self.assertIsNone(self.view(5)["softest"])
        self.event("p2", "splashdown", 3, "C", touchdown_m_s=7.4)
        self.assertEqual(self.view(5)["softest"], {"winner": "p1", "speeds": {"p1": 6.8, "p2": 7.4}})
        # A difference nobody would see on the page is a draw.
        self.event("p2", "splashdown", 4, "D", touchdown_m_s=6.82)
        self.assertIsNone(self.view(5)["softest"]["winner"])

    def test_reverted_attempts_are_listed_once_and_left_out_of_everything(self):
        a = str(uuid4())
        self.event("p1", "launch", 1, "KACZOR I", attempt_id=a)
        self.event("p1", "crash", 2, "KACZOR I", attempt_id=a)
        self.event("p1", "launch", 5, "KACZOR I", flight="other")
        self.event("p1", "orbit", 9, "KACZOR I", flight="other")
        self.s.revert("p1", a)
        got = self.view(10)
        self.assertEqual([(r["player_id"], r["vessel_name"], r["at"]) for r in got["reverted"]], [("p1", "KACZOR I", T + MIN)])
        self.assertEqual(got["tally"], {"orbit": 1})
        self.assertEqual([m["kind"] for m in got["moments"]], ["orbit"])
        self.assertEqual(len(got["flights"]), 1)

    def test_a_long_break_starts_a_new_evening(self):
        self.event("p1", "crash", 0, "Stary")
        self.event("p1", "orbit", 180, "Nowy")
        got = self.view(181)
        self.assertEqual([m["event"]["vessel_name"] for m in got["moments"]], ["Nowy"])

    def test_a_long_quiet_flight_keeps_the_evening_together(self):
        self.session("p1", 0, 200)
        self.event("p1", "launch", 1, "Daleki")
        self.event("p1", "landing", 199, "Daleki", body="Duna")
        self.assertEqual(self.view(200)["start"], T + MIN)

    def test_a_new_session_without_flights_waits_and_shows_the_previous_one(self):
        self.session("p1", 0, 10)
        self.event("p1", "orbit", 5, "Kaczor")
        self.session("p1", 1000, 1003, "s2", "idle")
        got = self.view(1004)
        self.assertTrue(got["active"] and got["waiting"])
        self.assertEqual(len(got["moments"]), 1)

    def test_a_launcher_left_running_overnight_does_not_join_two_days(self):
        self.session("p1", 0, 700, quality="idle")
        self.event("p1", "crash", 5, "Wczoraj")
        self.event("p1", "orbit", 690, "Dzisiaj")
        got = self.view(700)
        self.assertEqual([m["event"]["vessel_name"] for m in got["moments"]], ["Dzisiaj"])
        self.assertFalse(got["waiting"])

    def test_a_quiet_cruise_after_the_last_event_is_still_the_same_evening(self):
        self.event("p1", "orbit", 0, "Daleki")
        self.session("p1", 0, 300)
        self.assertFalse(self.view(301)["waiting"])

    def test_todays_reverted_attempts_stay_out_of_yesterday(self):
        self.event("p1", "orbit", 0, "Wczoraj")
        self.event("p1", "launch", 900, "Dzisiaj", attempt_id="a")
        self.s.revert("p1", "a")
        self.assertEqual(self.view(905)["reverted"], [])

    def test_a_quiet_pilot_keeps_a_last_event(self):
        old = self.event("p2", "splashdown", 0, "Stary")
        self.event("p2", "staging", 1, "Stary")
        for i in range(60):
            self.event("p1", "launch", 5000 + i, f"Seria {i}")
        last = self.view(5100)["last"]
        self.assertEqual((last["p2"]["id"], last["p1"]["vessel_name"]), (old, "Seria 59"))

    def test_a_hard_or_distant_landing_after_a_crash_is_no_comeback(self):
        self.event("p1", "crash", 1, "A")
        self.event("p1", "landing", 5, "B", touchdown_m_s=14.0, hard=True)
        self.event("p1", "landing", 9, "C", body="Mun", touchdown_m_s=1.0)
        self.assertEqual([m["comeback"] for m in self.view(10)["moments"]], [False, False, False])

    def test_an_unknown_place_is_not_another_world(self):
        self.event("p1", "orbit", 1, "Kaczor")
        self.event("p1", "splashdown", 5, "Kaczor", body=None)
        self.assertEqual(self.view(6)["moments"][0]["kind"], "return")

    def test_an_empty_chronicle_has_no_moments(self):
        got = self.view(0)
        self.assertEqual((got["moments"], got["tally"], got["reverted"], got["start"]), ([], {}, [], None))

    def test_a_long_evening_keeps_five_and_repeats_give_way(self):
        for i in range(8):
            self.event("p2", "launch", i * 3, f"Test {i}")
            self.event("p2", "crash", i * 3 + 1, f"Test {i}")
        self.event("p1", "orbit", 30, "Kaczor")
        landing = self.event("p1", "landing", 40, "Kaczor", body="Mun")
        self.event("p1", "docking", 50, "Moduł")
        self.s.dockings = True
        kinds = [m["kind"] for m in self.view(60)["moments"]]
        self.assertEqual(len(kinds), 5)
        self.assertIn("docking", kinds)
        self.assertIn(landing, [m["event"]["id"] for m in self.view(60)["moments"]])

    def test_the_same_name_launched_twice_is_two_flights(self):
        # Older collectors gave no vessel id: only the name and a new launch tell flights apart.
        for at, end in ((1, "crash"), (10, "splashdown")):
            self.event("p1", "launch", at, "Test 2", flight="Test 2")
            self.event("p1", end, at + 2, "Test 2", flight="Test 2")
        got = self.view(20)
        self.assertEqual([[p["kind"] for p in f["points"]] for f in got["flights"]],
                         [["launch", "crash"], ["launch", "splashdown"]])
        self.assertTrue(got["moments"][1]["comeback"])

    def test_a_crash_report_without_the_attempt_belongs_to_its_flight(self):
        self.event("p1", "launch", 1, "Kaczor", attempt_id="a1")
        self.event("p1", "crash", 3, "Kaczor")
        self.assertEqual(len(self.view(5)["flights"]), 1)

    def test_landing_on_another_world_is_not_a_return(self):
        self.event("p1", "orbit", 1, "Perkoz")
        self.event("p1", "landing", 9, "Perkoz", body="Mun")
        self.assertEqual([m["kind"] for m in self.view(10)["moments"]], ["landing"])

    def test_sandbox_flights_stay_out(self):
        self.event("p1", "orbit", 1, "Kaczor")
        with self.s.db:
            self.s.db.execute("UPDATE events SET data=json_set(data,'$.game_mode','SANDBOX')")
        self.assertEqual(self.view(5)["moments"], [])

    def test_dockings_stay_hidden_until_the_operator_shows_them(self):
        self.event("p1", "orbit", 1, "Kaczor")
        self.event("p1", "docking", 5, "Kaczor")
        self.assertEqual((self.view(6)["tally"], self.view(6)["moments"][0]["kind"]), ({"orbit": 1}, "orbit"))
        self.s.dockings = True
        self.assertEqual(self.view(6)["moments"][0]["kind"], "docking")

    def test_moments_know_their_newspaper_issue(self):
        self.event("p1", "orbit", 1, "Kaczor")
        self.s.write_press()
        issue, tier = self.s.db.execute("SELECT issue, tier FROM editions").fetchone()
        self.assertNotEqual(tier, "folded")
        self.assertEqual(self.view(5)["moments"][0]["issue"], issue)
        # An event folded into the evening's summary has no page of its own to open.
        with self.s.db:
            self.s.db.execute("UPDATE editions SET tier='folded'")
        self.assertIsNone(self.view(5)["moments"][0]["issue"])

    def test_limits_are_the_documented_ones(self):
        self.assertEqual((evening.BREAK_S, evening.MOMENTS), (7200, 5))


if __name__ == "__main__":
    unittest.main()
