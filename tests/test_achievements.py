import json
from pathlib import Path
import tempfile
import time
import unittest
from uuid import uuid4

from pato import achievements
from pato.demo import fixture
from pato.store import Store


class Achievements(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.s = Store(Path(self.tmp.name) / "pato.db", stock=True)
        self.t = int(time.time()) + 10

    def tearDown(self):
        self.s.close()
        self.tmp.cleanup()

    def activate(self, at):
        with self.s.db:
            self.s.db.execute("UPDATE progression SET value=? WHERE key='activated'", (repr(float(at)),))

    def event(self, player, kind, ts, **data):
        eid = f"{player}.{uuid4().hex}.{kind}"
        sid = data.pop("sid", "s1")
        with self.s.db:
            self.s.db.execute("INSERT INTO events VALUES(?,?,?,?,?,?)", (
                eid, player, sid, ts, json.dumps(dict(id=eid, type=kind, player_id=player, session_id=sid, **data)), "[]"))
        return eid

    def unlocked(self):
        return {(i, o) for i, o in self.s.db.execute("SELECT id, owner FROM achievements")}

    def test_activation_is_set_once_and_older_history_counts_for_nothing(self):
        self.activate(self.t)
        self.event("p1", "launch", self.t - 100, vessel_name="Kaczor")
        self.event("p1", "landing", self.t - 50, body="Mun")
        self.s.update_achievements(self.t)
        self.assertEqual(self.unlocked(), set())
        self.s.close()
        self.s = Store(Path(self.tmp.name) / "pato.db", stock=True)
        # Reopening the chronicle keeps the original activation.
        self.assertEqual(self.s.db.execute("SELECT value FROM progression WHERE key='activated'").fetchone()[0],
                         repr(float(self.t)))

    def test_a_real_flight_unlocks_the_first_steps(self):
        self.activate(self.t - 1)
        for i in range(80):
            self.s.ingest("p1", fixture("p1", i, self.t), self.t + i)
        got = self.unlocked()
        for item in ("first_launch", "first_orbit", "first_landing", "hard_1"):
            self.assertIn((item, "p1"), got)
        self.assertNotIn(("first_launch", "p2"), got)
        self.assertNotIn(("duo_orbit", "agency"), got)

    def test_agency_needs_both_pilots(self):
        self.activate(self.t)
        self.event("p1", "landing", self.t + 1, body="Mun")
        self.s.update_achievements(self.t + 1)
        self.assertNotIn(("duo_mun", "agency"), self.unlocked())
        last = self.event("p2", "landing", self.t + 2, body="Mun")
        self.s.update_achievements(self.t + 2)
        row = self.s.db.execute("SELECT event_id FROM achievements WHERE id='duo_mun'").fetchone()
        self.assertEqual(row[0], last)

    def test_revert_and_sandbox_earn_nothing(self):
        self.activate(self.t)
        attempt = str(uuid4())
        self.event("p1", "landing", self.t + 1, body="Duna", attempt_id=attempt)
        self.event("p2", "landing", self.t + 2, body="Duna", game_mode="SANDBOX")
        self.s.update_achievements(self.t + 2)
        self.assertIn(("duna_landing", "p1"), self.unlocked())
        self.assertNotIn(("duna_landing", "p2"), self.unlocked())
        self.s.revert("p1", attempt)
        self.assertNotIn(("duna_landing", "p1"), self.unlocked())

    def test_counters_name_repeats_and_soft_landings(self):
        self.activate(self.t)
        for i in range(10):
            self.event("p2", "launch", self.t + i, vessel_name="Test 2", sid=f"s{i // 5}")
        self.event("p2", "landing", self.t + 20, body="Minmus", touchdown_m_s=0.6)
        self.event("p2", "landing", self.t + 21, body="Mun", touchdown_m_s=9.0, hard=True)
        self.s.update_achievements(self.t + 21)
        got = {i for i, o in self.unlocked() if o == "p2"}
        self.assertTrue({"launches_10", "same_name_10", "session_5", "soft_landing", "hard_1",
                         "minmus_landing", "mun_landing"} <= got)
        self.assertNotIn("hard_5", got)

    def test_reverted_unlock_points_to_next_valid_event(self):
        self.activate(self.t)
        attempt = str(uuid4())
        self.event("p1", "landing", self.t + 1, body="Mun", attempt_id=attempt)
        replacement = self.event("p1", "landing", self.t + 2, body="Mun")
        self.s.update_achievements(self.t + 2)
        self.s.revert("p1", attempt)
        row = self.s.db.execute(
            "SELECT unlocked, event_id FROM achievements WHERE id='mun_landing' AND owner='p1'"
        ).fetchone()
        self.assertEqual(tuple(row), (self.t + 2, replacement))

    def test_pending_achievements_never_unlock(self):
        self.activate(self.t)
        self.event("p1", "docking", self.t + 1, other_vessel="ISS-PATO")
        self.event("p1", "crash", self.t + 2, body="Kerbin")
        self.s.update_achievements(self.t + 2)
        self.assertFalse({("first_docking", "p1"), ("first_crash", "p1"), ("agency_docking", "agency")}
                         & self.unlocked())

    def test_collection_hides_secrets_until_someone_unlocks_them(self):
        self.activate(self.t)
        data = self.s.achievements(self.t)
        hard = next(x for x in data["items"] if x["id"] == "hard_5")
        self.assertIsNone(hard["name"])
        self.assertEqual(set(hard["progress"]), {"p1", "p2"})
        self.event("p1", "landing", self.t + 1, body="Mun", touchdown_m_s=12.0, hard=True)
        self.s.update_achievements(self.t + 1)
        one = next(x for x in self.s.achievements(self.t + 2)["items"] if x["id"] == "hard_1")
        self.assertEqual(one["name"]["pl"], "Stanowcze przyziemienie")
        self.assertTrue(one["progress"]["p1"]["unlocked"])
        self.assertIsNone(one["progress"]["p2"]["unlocked"])

    def test_catalog_is_well_formed(self):
        ids = [x["id"] for x in achievements.CATALOG]
        self.assertEqual(len(ids), len(set(ids)))
        for x in achievements.CATALOG:
            self.assertIn(x["status"], ("active", "pending"))
            self.assertTrue(x["name"]["pl"] and x["name"]["en"] and x["description"]["pl"])


if __name__ == "__main__":
    unittest.main()
