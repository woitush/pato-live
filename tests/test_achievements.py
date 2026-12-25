from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
import time
import unittest
from uuid import uuid4

from pato import achievements
from pato.demo import LOOP, fixture, frame
from pato.model import Sample
from pato.store import Store

FEATS = {"heavy_orbit", "mun_round_trip", "ksc_return", "two_moons", "fumes_landing"}
CAREER = dict(game_mode="CAREER", campaign_id="00000000000000aa")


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

    def event(self, player, kind, ts, reading=None, **data):
        """One chronicle event. reading: fields of the reading that confirmed it."""
        eid = f"{player}.{uuid4().hex}.{kind}"
        sid = data.pop("sid", "s1")
        replay = []
        if reading is not None:
            replay = [dict(session_id=sid, sequence=6, mass_t=999.0, fuel_u=0.0, fuel_max_u=100.0),
                      dict(session_id=sid, sequence=7, **reading)]
            data.setdefault("evidence_refs", [5, 6, 7])
        with self.s.db:
            self.s.db.execute("INSERT INTO events VALUES(?,?,?,?,?,?)", (
                eid, player, sid, ts, json.dumps({"id": eid, "type": kind, "player_id": player, "session_id": sid, **data}),
                json.dumps(replay)))
        return eid

    def career(self, player, kind, ts, **data):
        data.setdefault("game_mode", "CAREER")
        data.setdefault("campaign_id", "00000000000000aa")
        data.setdefault("vessel_id", "ship-1")
        return self.event(player, kind, ts, **data)

    def got(self, player="p1"):
        self.s.update_achievements(self.t + 1000)
        return {i for i, o in self.unlocked() if o == player}

    def climb(self, player, masses, start=0, **extra):
        """A real ascent through the store: on the pad, flying, then two readings in orbit."""
        sid = uuid4()
        states = ["PRELAUNCH", "PRELAUNCH", "FLYING", "FLYING", "ORBITING", "ORBITING"]
        for i, (state, mass) in enumerate(zip(states, masses)):
            orbiting = state == "ORBITING"
            fields = dict(
                schema_version=1, session_id=sid, sequence=i + 1,
                observed_at_utc=datetime.fromtimestamp(self.t + start + i, timezone.utc), quality="flight",
                game_ut=5000 + start + i, warp=1, met_s=i, vessel_name="Kowadło", vessel_id="anvil",
                vessel_type="Ship", body="Kerbin", situation=state,
                alt_m=72 if state == "PRELAUNCH" else 90000 if orbiting else 30000,
                pe_m=85000 if orbiting else -500000, stage=3, **extra)
            if mass is not None:
                fields["mass_t"] = mass
            self.s.ingest(player, Sample(**fields), self.t + start + i)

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
        for lang in ("pl", "en"):
            names = [x["name"][lang] for x in achievements.CATALOG]
            self.assertEqual(len(names), len(set(names)))
        for x in achievements.CATALOG:
            self.assertIn(x["status"], ("active", "pending"))
            self.assertTrue(x["name"]["pl"] and x["name"]["en"] and x["description"]["pl"] and x["description"]["en"])

    def test_earlier_ids_and_names_are_kept(self):
        kept = {"launches_10": "Duży Młotek I", "launches_50": "Duży Młotek II", "launches_100": "Duży Młotek III",
                "soft_landing": "Aksamitna rękawica", "mun_landing": "Polak na Munie", "first_docking":
                "Kosmiczny uścisk dłoni"}
        for ident, name in kept.items():
            self.assertEqual(achievements.BY_ID[ident]["name"]["pl"], name)
        self.assertEqual(len(achievements.CATALOG), 38)
        hammer = achievements.BY_ID["heavy_orbit"]
        self.assertEqual((hammer["name"]["pl"], hammer["name"]["en"]), ("Wielki młotek", "Big Hammer"))
        for lang, banned in (("pl", "ładun"), ("en", "payload")):
            self.assertNotIn(banned, hammer["description"][lang].lower())
        self.assertIn("160 t", hammer["description"]["pl"])
        self.assertIn("160 t", hammer["description"]["en"])

    # ------------------------------------------------------------ Big Hammer

    def test_big_hammer_starts_at_exactly_160_tonnes(self):
        self.activate(self.t)
        self.career("p1", "orbit", self.t + 1, body="Kerbin", reading=dict(mass_t=159.99))
        self.assertNotIn("heavy_orbit", self.got())
        heavy = self.career("p1", "orbit", self.t + 2, body="Kerbin", reading=dict(mass_t=160))
        self.assertIn("heavy_orbit", self.got())
        row = self.s.db.execute("SELECT event_id FROM achievements WHERE id='heavy_orbit'").fetchall()
        self.assertEqual([tuple(r) for r in row], [(heavy,)])
        self.assertNotIn("heavy_orbit", self.got("p2"))

    def test_big_hammer_needs_the_mass_of_the_confirming_reading(self):
        self.activate(self.t)
        # No reading kept with the event, a reading without mass, and a mass that is not a number.
        self.career("p1", "orbit", self.t + 1, body="Kerbin")
        self.career("p1", "orbit", self.t + 2, body="Kerbin", reading={})
        self.career("p1", "orbit", self.t + 3, body="Kerbin", reading=dict(mass_t=None))
        self.career("p1", "orbit", self.t + 4, body="Kerbin", reading=dict(mass_t="400"))
        # A design mass, a pad mass or a lift estimate written on the event itself is not evidence.
        self.career("p1", "orbit", self.t + 5, body="Kerbin", mass_t=400, launch_mass_t=900, payload_t=200)
        # The last stored reading belongs to another event or another session.
        self.career("p1", "orbit", self.t + 6, body="Kerbin", reading=dict(mass_t=400), evidence_refs=[7, 8, 9])
        self.career("p1", "orbit", self.t + 7, body="Kerbin", reading=dict(mass_t=400), session_id="elsewhere")
        # Mass in a launch or a landing reading says nothing about an orbit.
        self.career("p1", "launch", self.t + 8, body="Kerbin", reading=dict(mass_t=900))
        self.career("p1", "landing", self.t + 9, body="Mun", reading=dict(mass_t=400, fuel_u=50, fuel_max_u=100))
        self.assertNotIn("heavy_orbit", self.got())

    def test_big_hammer_is_for_a_known_career_only(self):
        self.activate(self.t)
        for i, mode in enumerate(("SANDBOX", "SCIENCE_SANDBOX", None)):
            self.event("p1", "orbit", self.t + i, body="Kerbin", reading=dict(mass_t=500),
                       **({"game_mode": mode} if mode else {}))
        self.assertNotIn("heavy_orbit", self.got())
        # The plain first orbit still counts as before for an unknown mode.
        self.assertIn("first_orbit", self.got())

    def test_big_hammer_is_not_backfilled_from_before_activation(self):
        self.activate(self.t)
        self.career("p1", "orbit", self.t - 5, body="Kerbin", reading=dict(mass_t=500))
        self.assertNotIn("heavy_orbit", self.got())

    def test_big_hammer_is_withdrawn_on_revert_and_given_once(self):
        self.activate(self.t)
        attempt = str(uuid4())
        first = self.career("p1", "orbit", self.t + 1, body="Kerbin", reading=dict(mass_t=200), attempt_id=attempt)
        self.assertEqual([x[:2] for x in self.s.update_achievements(self.t + 1) if x[0] == "heavy_orbit"],
                         [("heavy_orbit", "p1")])
        # The same result seen again, and a later heavier orbit, announce nothing new.
        self.assertEqual(self.s.update_achievements(self.t + 2), [])
        self.career("p1", "orbit", self.t + 3, body="Kerbin", reading=dict(mass_t=300), vessel_id="ship-2",
                    attempt_id=str(uuid4()))
        self.assertEqual(self.s.update_achievements(self.t + 3), [])
        self.assertEqual(self.s.db.execute("SELECT event_id FROM achievements WHERE id='heavy_orbit'").fetchone()[0],
                         first)
        self.s.revert("p1", attempt)
        # The kept orbit now carries it. Reverting that one too leaves nothing.
        row = self.s.db.execute("SELECT unlocked FROM achievements WHERE id='heavy_orbit'").fetchone()
        self.assertEqual(row[0], self.t + 3)
        attempt = json.loads(self.s.db.execute(
            "SELECT data FROM events WHERE ts=?", (self.t + 3,)).fetchone()[0])["attempt_id"]
        self.s.revert("p1", attempt)
        self.assertNotIn(("heavy_orbit", "p1"), self.unlocked())

    def test_big_hammer_reads_the_orbit_reading_of_a_real_ascent(self):
        self.activate(self.t - 1)
        # 900 t on the pad and 400 t while climbing prove nothing: 159.99 t reached orbit.
        self.climb("p1", [900, 900, 400, 300, 170, 159.99], **CAREER)
        self.assertIn("first_orbit", self.got())
        self.assertNotIn("heavy_orbit", self.got())
        # The reading before the confirming one is lighter here. The confirming one counts.
        self.climb("p2", [900, 900, 400, 300, 150, 160.0], **CAREER)
        self.assertIn("heavy_orbit", self.got("p2"))
        event = json.loads(self.s.db.execute(
            "SELECT e.data FROM achievements a JOIN events e ON e.id=a.event_id WHERE a.id='heavy_orbit'"
        ).fetchone()[0])
        self.assertEqual((event["type"], event["player_id"]), ("orbit", "p2"))

    def test_a_real_ascent_without_mass_or_in_sandbox_earns_no_hammer(self):
        self.activate(self.t - 1)
        self.climb("p1", [None] * 6, **CAREER)
        self.climb("p2", [900, 900, 400, 300, 250, 250], game_mode="SANDBOX", campaign_id="00000000000000bb")
        self.assertIn("first_orbit", self.got())
        self.assertNotIn("heavy_orbit", self.got())
        self.assertEqual(self.got("p2"), set())

    def test_the_demo_evening_is_too_ordinary_for_any_feat(self):
        # Fictional flights: a 118 t rocket that reaches orbit at about 4 t, and a Mun
        # landing with 29% of the fuel left. Neither is a feat.
        self.activate(self.t - 20)
        for tick in range(2 * LOOP):
            frame(self.s, tick, self.t)
        self.assertIn("first_orbit", self.got())
        self.assertIn("mun_landing", self.got("p2"))
        self.assertFalse(FEATS & (self.got() | self.got("p2")))

    # ------------------------------------------------------------ other feats

    def test_return_ticket_needs_the_same_vessel_back_on_kerbin(self):
        self.activate(self.t)
        self.career("p1", "landing", self.t + 1, body="Mun")
        self.career("p1", "splashdown", self.t + 2, body="Kerbin", vessel_id="ship-2")
        self.career("p1", "splashdown", self.t + 3, body="Kerbin", campaign_id="00000000000000bb")
        self.career("p1", "landing", self.t + 4, body="Kerbin", touchdown_m_s=11.0, hard=True)
        self.assertNotIn("mun_round_trip", self.got())
        # The hard return ended that trip. A later hop of the same vessel is not a return from the Mun.
        self.career("p1", "landing", self.t + 5, body="Kerbin")
        self.assertNotIn("mun_round_trip", self.got())
        self.career("p1", "landing", self.t + 6, body="Mun")
        home = self.career("p1", "splashdown", self.t + 7, body="Kerbin")
        self.assertIn("mun_round_trip", self.got())
        self.assertEqual(self.s.db.execute(
            "SELECT event_id FROM achievements WHERE id='mun_round_trip'").fetchone()[0], home)

    def test_return_ticket_needs_identity_and_a_kept_mun_landing(self):
        self.activate(self.t)
        attempt = str(uuid4())
        # By name alone two vessels cannot be told apart.
        self.event("p1", "landing", self.t + 1, body="Mun", vessel_name="Kaczor", game_mode="CAREER")
        self.event("p1", "landing", self.t + 2, body="Kerbin", vessel_name="Kaczor", game_mode="CAREER")
        # Home before the Mun is the wrong order.
        self.career("p2", "landing", self.t + 3, body="Kerbin")
        self.career("p2", "landing", self.t + 4, body="Mun", attempt_id=attempt)
        self.assertNotIn("mun_round_trip", self.got())
        self.assertNotIn("mun_round_trip", self.got("p2"))
        self.career("p2", "landing", self.t + 5, body="Kerbin")
        self.assertIn("mun_round_trip", self.got("p2"))
        self.s.revert("p2", attempt)
        self.assertNotIn(("mun_round_trip", "p2"), self.unlocked())

    def test_parallel_parking_is_a_return_from_orbit_near_the_space_center(self):
        self.activate(self.t)
        near = dict(body="Kerbin", lat_deg=-0.05, lon_deg=-74.72)  # the runway
        # A hop that never reached orbit.
        self.career("p1", "launch", self.t + 1, body="Kerbin")
        self.career("p1", "landing", self.t + 2, **near)
        self.assertNotIn("ksc_return", self.got())
        # From orbit, but 12 km away, in the sea, hard, or without coordinates.
        tries = [dict(kind="landing", body="Kerbin", lat_deg=-0.0972, lon_deg=-74.5577 + 1.15),
                 dict(kind="splashdown", **near), dict(kind="landing", hard=True, **near),
                 dict(kind="landing", body="Kerbin")]
        for i, x in enumerate(tries):
            self.career("p1", "orbit", self.t + 10 + 2 * i, body="Kerbin")
            self.career("p1", x.pop("kind"), self.t + 11 + 2 * i, **x)
        self.assertNotIn("ksc_return", self.got())
        # One orbit is one return: the next landing of the same vessel is a hop again.
        self.career("p1", "landing", self.t + 30, **near)
        # Another vessel's orbit, and an orbit of the Mun, are not this vessel's Kerbin orbit.
        self.career("p1", "orbit", self.t + 31, body="Kerbin", vessel_id="ship-2")
        self.career("p1", "orbit", self.t + 32, body="Mun")
        self.career("p1", "landing", self.t + 33, **near)
        self.assertNotIn("ksc_return", self.got())
        self.career("p1", "orbit", self.t + 40, body="Kerbin")
        self.career("p1", "landing", self.t + 41, body="Kerbin", lat_deg=-0.0972, lon_deg=-74.5577 + 0.9)
        self.assertIn("ksc_return", self.got())

    def test_distance_from_the_space_center(self):
        self.assertAlmostEqual(achievements.ksc_km(dict(lat_deg=-0.0972, lon_deg=-74.5577)), 0)
        self.assertAlmostEqual(achievements.ksc_km(dict(lat_deg=0.9028, lon_deg=-74.5577)), 10.47, places=2)
        # Across the date line the short way round is measured.
        self.assertAlmostEqual(achievements.ksc_km(dict(lat_deg=-0.0972, lon_deg=179.9)), 1105.2, delta=0.5)
        self.assertGreater(achievements.ksc_km(dict(lat_deg=0, lon_deg=105.4423)), 1880)
        self.assertIsNone(achievements.ksc_km(dict(lat_deg=None, lon_deg=3)))

    def test_two_moons_one_ship(self):
        self.activate(self.t)
        self.career("p1", "landing", self.t + 1, body="Mun")
        self.career("p1", "landing", self.t + 2, body="Mun")
        self.career("p1", "landing", self.t + 3, body="Minmus", vessel_id="ship-2")
        self.career("p1", "orbit", self.t + 4, body="Minmus")
        self.career("p1", "landing", self.t + 5, body="Minmus", game_mode="SANDBOX")
        self.assertNotIn("two_moons", self.got())
        # Both worlds separately still count for the older achievements.
        self.assertTrue({"mun_landing", "minmus_landing"} <= self.got())
        self.career("p1", "landing", self.t + 6, body="Mun", vessel_id="ship-2")
        self.assertIn("two_moons", self.got())
        half = next(x for x in self.s.achievements(self.t + 9)["items"] if x["id"] == "two_moons")
        self.assertEqual((half["progress"]["p1"]["value"], half["progress"]["p2"]["value"]), (2, 0))

    def test_running_on_fumes(self):
        self.activate(self.t)
        low = dict(fuel_u=5.0, fuel_max_u=100.0)
        self.career("p1", "landing", self.t + 1, body="Mun", reading=dict(fuel_u=5.01, fuel_max_u=100.0))
        self.career("p1", "landing", self.t + 2, body="Kerbin", reading=low)
        self.career("p1", "landing", self.t + 3, body="Mun", reading=low, touchdown_m_s=9.0, hard=True)
        self.career("p1", "landing", self.t + 4, body="Mun", reading=dict(fuel_u=0.0, fuel_max_u=0.0))
        self.career("p1", "landing", self.t + 5, body="Mun", reading=dict(fuel_u=0.0))
        self.career("p1", "landing", self.t + 6, body="Mun")
        self.career("p1", "splashdown", self.t + 7, body="Laythe", reading=low)
        self.event("p1", "landing", self.t + 8, body="Mun", reading=low, game_mode="SANDBOX")
        self.event("p1", "landing", self.t + 9, body="Mun", reading=low)
        self.assertNotIn("fumes_landing", self.got())
        self.career("p1", "landing", self.t + 10, body="Minmus", reading=low)
        self.assertIn("fumes_landing", self.got())


if __name__ == "__main__":
    unittest.main()
