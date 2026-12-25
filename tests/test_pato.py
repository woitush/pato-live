from base64 import b64decode, b64encode
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from uuid import uuid4
from fastapi.testclient import TestClient
from pato.app import make_app
from pato.scans import MASK_BYTES
from pato.demo import fixture
from pato.contracts import Chronicle, Live
from pato.store import Store, Ignored
from ops import snapshot, create_env, rotate
from collector.mod import batch, sample_fields, mod_address
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from urllib.parse import parse_qs, urlsplit


def keys():
    return {p + "_" + r: uuid4().hex for p in ("p1", "p2") for r in ("view", "ingest")}


class Flight(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "pato.db"
        self.s = Store(self.path, stock=True)
        self.t = int(time.time())

    def tearDown(self):
        self.s.close()
        self.tmp.cleanup()

    def send(self, i, **edits):
        data = fixture("p1", i, self.t).model_copy(update=edits)
        return self.s.ingest("p1", data, self.t + i)

    def test_known_campaign_change_breaks_flight_without_filling_unknown_campaign(self):
        career = "0123456789abcdef"
        for tick in range(8):
            self.send(tick, campaign_id=career, game_mode="CAREER")
        self.send(8, campaign_id=None, game_mode="CAREER")
        self.assertNotIn("campaign_id", self.s.latest["p1"])
        self.send(9, campaign_id=career, game_mode="CAREER")
        self.send(10, campaign_id="fedcba9876543210", game_mode="CAREER")
        self.assertEqual(len(self.s.samples["p1"]), 1)

    def test_confirmed_and_evidence(self):
        for i in range(80):
            self.send(i)
        h = self.s.history()
        self.assertEqual(
            [e["type"] for e in h["events"]], ["landing", "orbit", "launch"]
        )
        self.assertEqual(len(h["articles"]), 6)
        for e in h["events"]:
            self.assertEqual(len(e["evidence_refs"]), 3)
            clip = json.loads(
                self.s.select("SELECT replay FROM events WHERE id=?", (e["id"],))[0][0]
            )
            self.assertEqual(clip[-1]["sequence"], e["evidence_refs"][-1])

    def test_warp_soi_revert_switch_gap_subspace(self):
        for edit in (
            dict(warp=5),
            dict(game_ut=1),
            dict(vessel_name="Other"),
            dict(body="Mun"),
            dict(subspace="B"),
            dict(met_s=0),
            # Another vessel of the same name. A reading without an id is not one.
            dict(vessel_id="other-vessel"),
        ):
            self.s.close()
            self.path = Path(self.tmp.name) / (uuid4().hex + ".db")
            self.s = Store(self.path)
            self.send(7)
            self.send(8, **edit)
            try:
                self.send(9)
            except Ignored:
                pass
            self.assertFalse(self.s.history()["events"], edit)

    def test_stale_offline_absence_not_incident(self):
        self.send(3)
        self.assertEqual(
            [self.s.live(self.t + i)["players"]["p1"]["state"] for i in (4, 18, 48)],
            ["online", "stale", "offline"],
        )
        self.assertEqual(self.s.history()["events"], [])

    def test_persistent_reconnect_order(self):
        self.send(0)
        self.send(1)
        self.s.close()
        self.s = Store(self.path)
        with self.assertRaises(Ignored):
            self.send(1)
        with self.assertRaises(Ignored):
            self.send(0)
        self.send(3, session_id=uuid4(), sequence=1)
        with self.assertRaises(Ignored):
            self.send(4)

    def test_missing_data(self):
        self.send(7, game_ut=None, alt_m=None)
        self.send(8)
        self.send(9)
        self.assertFalse(self.s.history()["events"])
        self.assertIsNone(sample_fields({"antenna": 0, "alt_m": None}).get("alt_m"))
        self.assertEqual(
            sample_fields({"antenna": 1, "alt_m": 42}), {"quality": "idle"}
        )
        self.assertNotIn("fuel_u", sample_fields({"antenna": 0, "fuel_u": -1}))

    def test_disk_reserve(self):
        with patch("pato.store.shutil.disk_usage") as usage:
            usage.return_value.free = 0
            for i in range(12):
                self.send(i)
        self.assertEqual(len(self.s.history()["events"]), 1)
        self.assertFalse(self.s.select("SELECT seq FROM observations"))
        self.assertEqual(self.s.live(self.t + 11)["problem"], "low_disk")

    def test_db_failure_live_and_recovery(self):
        self.s.db.execute("PRAGMA query_only=ON")
        self.assertFalse(self.send(3)["archived"])
        self.assertEqual(
            self.s.live(self.t + 3)["players"]["p1"]["sample"]["sequence"], 4
        )
        self.s.retry_at = 0
        self.assertTrue(self.send(4)["archived"])

    def test_bounded_and_backup(self):
        for i in range(380):
            self.send(i)
        self.assertLessEqual(len(self.s.samples["p1"]), 121)
        backup = self.path.with_name("backup.db")
        restored = self.path.with_name("restored.db")
        snapshot(self.path, backup)
        snapshot(backup, restored)
        with self.assertRaises(FileExistsError):
            snapshot(backup, restored)
        other = Store(restored)
        try:
            self.assertEqual(self.s.history(), other.history())
        finally:
            other.close()

    def test_stock_profile_only(self):
        self.s.stock = False
        for i in range(30):
            self.send(i)
        self.assertNotIn("orbit", [e["type"] for e in self.s.history()["events"]])

    def test_vessel_search_ignores_case_of_polish_letters(self):
        for i in range(80):
            self.send(i, vessel_name="Łabędź Ż")
        for query in ("łabędź ż", "ŁABĘDŹ", "Łabędź Ż"):
            self.assertEqual(len(self.s.history(kind="launch", vessel=query)["events"]), 1, query)

    def test_filter_and_migration(self):
        for i in range(80):
            self.send(i)
        self.assertEqual(
            len(self.s.history(player="p1", kind="launch", vessel="acz")["events"]),
            1,
        )
        self.assertFalse(self.s.history(player="p2")["events"])
        self.s.db.execute("DROP TABLE reactions")
        self.s.db.execute("DROP INDEX event_session")
        self.s.db.execute("DROP TABLE missions")
        self.s.db.execute("PRAGMA user_version=1")
        self.s.close()
        self.s = Store(self.path)
        self.assertEqual(self.s.db.execute("PRAGMA user_version").fetchone()[0], 9)
        self.assertEqual(len(self.s.history()["events"]), 3)

    def test_rotation(self):
        path = self.path.with_name("secret.env")
        create_env(path)
        before = path.read_text().splitlines()
        rotate(path, "PATO_P1_VIEW")
        after = path.read_text().splitlines()
        self.assertEqual(sum(a != b for a, b in zip(before, after)), 1)
        with self.assertRaises(FileExistsError):
            create_env(path)

    def test_offline_press(self):
        with patch("socket.socket.connect", side_effect=OSError("offline")):
            for i in range(12):
                self.send(i)
            articles = self.s.history()["articles"]
            self.assertEqual(
                [a["facts"]["id"] for a in articles], [articles[0]["event_id"]] * 2
            )

    def test_press_in_english(self):
        """Every column is printed in both languages with the same structure."""
        with patch("socket.socket.connect", side_effect=OSError("offline")):
            for i in range(80):
                self.send(i)
            history = self.s.history()
            self.assertTrue(history["articles"])
            for article in history["articles"]:
                self.assertTrue(article["en"]["satire"])
                self.assertTrue(article["paragraphs"])
                self.assertEqual(len(article["en"]["paragraphs"]), len(article["paragraphs"]))
                self.assertNotIn("{", " ".join(article["paragraphs"] + article["en"]["paragraphs"]))
            Chronicle.model_validate(history)


class Chronicle_(unittest.TestCase):
    """What a real flight looks like to the chronicle: slow rockets, physics
    warp, planes, other bodies, hops, and a PC whose clock is wrong."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.s = Store(Path(self.tmp.name) / "pato.db")
        self.t = int(time.time()) - 600
        self.i = 0

    def tearDown(self):
        self.s.close()
        self.tmp.cleanup()

    def fly(self, rows, warp=1, skew=0, **common):
        """One row is one real second: (situation, altitude) or a dict of edits."""
        for row in rows:
            edits = row if isinstance(row, dict) else dict(situation=row[0], alt_m=row[1])
            i = self.i
            base = fixture("p1", i, self.t + skew)
            self.s.ingest(
                "p1",
                base.model_copy(
                    update={
                        "warp": warp,
                        "game_ut": 918200 + i * warp,
                        "pe_m": -1000,
                        **common,
                        **edits,
                    }
                ),
                self.t + i,
            )
            self.i += 1

    def kinds(self):
        return [e["type"] for e in reversed(self.s.history()["events"])]

    def test_heavy_rocket_leaves_the_pad_slowly(self):
        self.fly([("PRELAUNCH", 72)] * 3)
        self.fly([("FLYING", 72 + h) for h in (0.5, 2, 4, 8, 13)])
        self.assertEqual(self.kinds(), [])
        self.fly([("FLYING", 72 + h) for h in (19, 26, 60)])
        self.assertEqual(self.kinds(), ["launch"])

    def test_lost_readings_keep_the_launch_and_the_landing(self):
        pad = 70  # the ground under the pad; heights above it come with each reading
        self.fly([dict(situation="PRELAUNCH", alt_m=72, agl_m=72 - pad)] * 3)
        self.i += 7  # the collector lost the server just as the rocket left the pad
        self.fly([dict(situation="FLYING", alt_m=72 + 40 * k, agl_m=72 + 40 * k - pad) for k in range(1, 4)])
        self.assertEqual(self.kinds(), ["launch"])
        self.i += 30
        self.fly([dict(situation="LANDED", alt_m=75, agl_m=0)] * 2)
        self.assertEqual(self.kinds(), ["launch", "landing"])
        self.i += 200  # too long a silence proves nothing about the next flight
        self.fly([("FLYING", 300), ("FLYING", 400), ("FLYING", 500)])
        self.assertEqual(self.kinds(), ["launch", "landing"])

    def test_rover_climbing_during_lost_readings_does_not_launch(self):
        mun = dict(body="Mun", vessel_name="Rover")
        self.fly([dict(situation="LANDED", alt_m=1000, agl_m=0)] * 3, **mun)
        self.i += 60  # readings lost while the rover drives 40 m uphill
        self.fly([dict(situation="FLYING", alt_m=1040, agl_m=0.5),
                  dict(situation="FLYING", alt_m=1040.5, agl_m=0.8),
                  dict(situation="LANDED", alt_m=1040, agl_m=0)], **mun)
        self.assertEqual(self.kinds(), [])

    def test_touchdown_across_lost_readings_is_a_landing(self):
        mun = dict(body="Mun", vessel_name="Lander")
        self.fly([dict(situation="FLYING", alt_m=700 - 100 * k, agl_m=600 - 100 * k) for k in range(4)], **mun)
        self.fly([dict(situation="LANDED", alt_m=100, agl_m=0)], **mun)
        self.i += 8  # the second reading on the ground arrives after a break
        self.fly([dict(situation="LANDED", alt_m=100, agl_m=0)], **mun)
        self.assertEqual(self.kinds(), ["landing"])

    def test_wrong_pc_clock_does_not_age_the_signal(self):
        for skew in (-19, -16, -6, 8):
            self.s.close()
            self.s = Store(Path(self.tmp.name) / f"clock{skew}.db")
            self.i = 0
            self.fly([("PRELAUNCH", 72)] * 2, skew=skew)
            row = self.s.live(self.t + 1)["players"]["p1"]
            self.assertEqual((row["state"], row["age_s"]), ("online", 0), skew)

    def test_physics_warp_keeps_events_and_rails_warp_does_not(self):
        for warp in (2, 4):
            self.fly([("PRELAUNCH", 72)] * 3, warp)
            self.fly([("FLYING", 72 + 40 * k) for k in range(1, 5)], warp)
            self.fly([("FLYING", 200 - 40 * k) for k in range(4)], warp)
            self.fly([("LANDED", 75)] * 3, warp)
        self.assertEqual(self.kinds(), ["launch", "landing"] * 2)
        self.fly([("PRELAUNCH", 72)] * 3, warp=5)
        self.fly([("FLYING", 72 + 400 * k) for k in range(1, 5)], warp=5)
        self.assertEqual(self.kinds(), ["launch", "landing"] * 2)

    def test_plane_and_other_body(self):
        self.fly([("PRELAUNCH", 70)] * 2 + [("LANDED", 70)] * 4)
        self.fly([("FLYING", 70 + 6 * k) for k in range(1, 6)])
        self.assertEqual(self.kinds(), ["launch"])
        self.fly([("LANDED", 610)] * 3, body="Mun", vessel_name="Lander")
        self.fly(
            [("SUB_ORBITAL", 610 + 20 * k) for k in range(1, 5)],
            body="Mun",
            vessel_name="Lander",
        )
        self.assertEqual(self.kinds(), ["launch", "launch"])
        self.assertEqual(self.s.history()["events"][0]["body"], "Mun")

    def test_hops_after_a_landing_are_not_landings(self):
        mun = dict(body="Mun")
        self.fly([("SUB_ORBITAL", 900 - 60 * k) for k in range(5)], **mun)
        self.fly([("LANDED", 610)] * 3, **mun)
        for _ in range(6):
            self.fly([("FLYING", 613)] * 2 + [("LANDED", 610)] * 3, **mun)
        self.assertEqual(self.kinds(), ["landing"])
        # A real hop to another spot is a flight of its own.
        self.fly([("FLYING", 610 + 30 * k) for k in (1, 2, 1)] + [("LANDED", 612)] * 2, **mun)
        self.assertEqual(self.kinds(), ["landing", "launch", "landing"])

    def test_kerbal_on_eva_writes_nothing(self):
        eva = dict(body="Mun", vessel_type="EVA", vessel_name="Jebediah Kerman")
        self.fly([("LANDED", 610)] * 3, **eva)
        for _ in range(3):
            self.fly([("FLYING", 630)] * 3 + [("LANDED", 610)] * 3, **eva)
        self.assertEqual(self.kinds(), [])

    def test_orbit_of_another_body(self):
        mun = dict(body="Mun")
        self.fly([dict(situation="SUB_ORBITAL", alt_m=20000, pe_m=-500)] * 3, **mun)
        self.fly([dict(situation="ORBITING", alt_m=20000, pe_m=-5)], **mun)
        self.fly([dict(situation="ORBITING", alt_m=20000, pe_m=15000)] * 3, **mun)
        self.assertEqual(self.kinds(), [])
        self.fly([dict(situation="ESCAPING", alt_m=20000, pe_m=15000)] * 2, **mun)
        self.fly([dict(situation="ORBITING", alt_m=20000, pe_m=15000)] * 2, **mun)
        self.assertEqual(self.kinds(), ["orbit"])

    def test_return_to_orbit_requires_a_confirmed_departure(self):
        self.s.stock = True
        craft = dict(body="Kerbin", vessel_id="satellite")
        orbiting = dict(situation="ORBITING", alt_m=375000, pe_m=103000)
        below = dict(situation="SUB_ORBITAL", alt_m=375000, pe_m=49000)
        self.fly([below, orbiting, orbiting], **craft)
        self.assertEqual(self.kinds(), ["orbit"])

        self.fly([below, orbiting, orbiting], **craft)  # one misleading reading
        self.i += 200
        self.fly([below, orbiting, orbiting], **craft)  # silence is not a departure
        self.fly([dict(below, pe_m=94000)] * 2 + [orbiting] * 2, **craft)
        self.assertEqual(self.kinds(), ["orbit"])

        self.fly([below, below, orbiting, orbiting], **craft)
        self.assertEqual(self.kinds(), ["orbit", "orbit"])

        self.fly([below, below], **craft)
        self.i += 200
        self.fly([orbiting, orbiting], **craft)
        self.assertEqual(self.kinds(), ["orbit", "orbit", "orbit"])

    def test_wrong_pc_clock_does_not_cut_the_player_off(self):
        for skew in (60, -7200):
            self.s.close()
            self.s = Store(Path(self.tmp.name) / (uuid4().hex + ".db"))
            self.i = 0
            self.fly([("PRELAUNCH", 72)] * 3, skew=skew)
            self.fly([("FLYING", 72 + 40 * k) for k in range(1, 4)], skew=skew)
            now = self.t + self.i - 1
            player = self.s.live(now)["players"]["p1"]
            self.assertEqual(player["state"], "online", skew)
            event = self.s.history()["events"][0]
            self.assertEqual(event["type"], "launch", skew)
            from pato.model import stamp

            self.assertAlmostEqual(stamp(event["real_timestamp"]), now, delta=2)
            # The spacing between readings is still the collector's own.
            trace = [stamp(r["observed_at_utc"]) for r in player["trace"]]
            self.assertEqual([round(b - a) for a, b in zip(trace, trace[1:])], [1] * 5)


class Collector(unittest.TestCase):
    def test_launcher_hooks(self):
        """The launcher passes its own transport and takes the status lines."""
        import sys

        sys.path.insert(0, str(Path(__file__).parents[1] / "collector"))
        try:
            import collect
        finally:
            sys.path.pop(0)
        sent, said = [], []

        class Answer:
            def __enter__(me):
                return me

            def __exit__(me, *args):
                pass

            def read(me, limit):
                return b'{"archived": true, "interval_s": 1}'

        class Transport:
            def open(me, request, timeout):
                sent.append(request)
                return Answer()

        with tempfile.TemporaryDirectory() as tmp:
            stop = Path(tmp) / "stop"

            def report(line):
                said.append(line)
                stop.touch()

            reading = {"antenna": 0, "v.situation": "PRELAUNCH"}
            with (
                patch.object(collect, "listener_check"),
                patch.object(collect, "batch", return_value=reading),
            ):
                collect.run(
                    "http://127.0.0.1:8085",
                    "https://10.0.0.5:18940",
                    "token",
                    stop,
                    transport=Transport(),
                    report=report,
                )
        self.assertEqual(said, ["telemetria podlaczona"])
        self.assertEqual(sent[0].full_url, "https://10.0.0.5:18940/api/v1/ingest")
        self.assertEqual(json.loads(sent[0].data)["sequence"], 1)


class API(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.k = keys()
        self.app = make_app(db_path=Path(self.tmp.name) / "x.db", secrets=self.k)
        self.c = TestClient(self.app)
        self.c.__enter__()
        self.auth = ("p1", self.k["p1_view"])

    def tearDown(self):
        self.c.__exit__(None, None, None)
        self.tmp.cleanup()

    def post(self, body, p="p1"):
        return self.c.post(
            "/api/v1/ingest",
            json=body,
            headers={"Authorization": "Bearer " + self.k[p + "_ingest"]},
        )

    def test_forecast_records_its_dockings_and_updates_achievements_once(self):
        from datetime import datetime, timezone
        t = int(time.time())
        for i in range(3):
            self.assertEqual(self.post(fixture("p1", i, t).model_dump(mode="json")).status_code, 200)
        craft = dict(id=uuid4().hex, name="Kaczor I", body="Kerbin", situation="ORBITING",
                     altitude_m=90000, active=True)
        changes = [dict(id=uuid4().hex, ut=900000 + i, kind=("dock", "undock")[i % 2],
                        first="Kaczor I", second="ISS-PATO") for i in range(3)]
        plan = dict(version=1, observed_utc=datetime.now(timezone.utc).isoformat(), ut=900010,
                    active=craft, events=changes)
        store = self.app.state.store
        refreshes = []
        update = store.update_achievements
        store.update_achievements = lambda now: refreshes.append(now) or update(now)
        reply = self.c.post("/api/v1/flight-plan", json=plan,
                            headers={"Authorization": "Bearer " + self.k["p1_ingest"]})
        self.assertEqual(reply.status_code, 204)
        self.assertEqual(len(refreshes), 1)
        events = self.c.get("/api/v1/events", auth=self.auth).json()["events"]
        self.assertFalse([e for e in events if e["type"] in ("docking", "undocking")])
        store.dockings = True  # PATO_SHOW_DOCKING=1
        events = self.c.get("/api/v1/events", auth=self.auth).json()["events"]
        kinds = [e["type"] for e in events if e["type"] in ("docking", "undocking")]
        self.assertEqual(sorted(kinds), ["docking", "docking", "undocking"])

    def test_shared_mission_counts_only_new_mun_landings_once(self):
        from contextlib import closing
        import json
        import sqlite3

        path = "/api/v1/mission"
        request = {"json": {"kind": "mun-landing"}, "headers": {"X-Pato-Intent": "mission"}}
        guest = ("p2", self.k["p2_view"])
        self.assertEqual(self.c.post(path, auth=guest, **request).status_code, 403)
        first = self.c.post(path, auth=self.auth, **request).json()["mission"]
        self.assertEqual(self.c.post(path, auth=self.auth, **request).json()["mission"]["id"], first["id"])
        with closing(sqlite3.connect(Path(self.tmp.name) / "x.db")) as db, db:
            for ident, player, offset, body in (
                ("old", "p2", -1, "Mun"),
                ("wrong-body", "p2", 1, "Minmus"),
                ("first", "p1", 1, "Mun"),
                ("duplicate", "p1", 2, "Mun"),
                ("other-career", "p2", 2, "Mun"),
            ):
                event = json.dumps(dict(id=ident, type="landing", body=body,
                                        game_mode="CAREER", campaign_id=(
                                            "fedcba9876543210" if ident == "other-career" else "0123456789abcdef"
                                        )))
                db.execute("INSERT INTO events VALUES(?,?,?,?,?,?)",
                           (ident, player, "s", first["started"] + offset, event, "[]"))
        active = self.c.get(path, auth=guest).json()["mission"]
        self.assertFalse(active["complete"])
        self.assertEqual(active["landings"]["p1"]["id"], "first")
        self.assertIsNone(active["landings"]["p2"])
        with closing(sqlite3.connect(Path(self.tmp.name) / "x.db")) as db, db:
            db.execute("INSERT INTO events VALUES(?,?,?,?,?,?)", (
                "second", "p2", "s", first["started"] + 3,
                json.dumps(dict(id="second", type="landing", body="Mun",
                                game_mode="CAREER", campaign_id="0123456789abcdef")), "[]"))
        self.assertTrue(self.c.get(path, auth=guest).json()["mission"]["complete"])

    def test_revert_keeps_replay_and_updates_mission_for_only_the_owner(self):
        from contextlib import closing
        import sqlite3

        mission_url = "/api/v1/mission"
        mission = self.c.post(mission_url, auth=self.auth, json={"kind": "mun-landing"},
                              headers={"X-Pato-Intent": "mission"}).json()["mission"]
        attempt = str(uuid4())
        with closing(sqlite3.connect(Path(self.tmp.name) / "x.db")) as db, db:
            for player in ("p1", "p2"):
                event = dict(id=player + ".landing", player_id=player, type="landing", body="Mun",
                             attempt_id=attempt, lat_deg=1, lon_deg=2,
                             game_mode="CAREER", campaign_id="0123456789abcdef")
                db.execute("INSERT INTO events VALUES(?,?,?,?,?,?)", (
                    event["id"], player, "s", mission["started"] + 1,
                    json.dumps(event), '[{"alt_m":1}]',
                ))
        replay_url = "/api/v1/events/p1.landing/replay"
        original = self.c.get(replay_url, auth=self.auth)
        self.assertEqual(original.status_code, 200)
        self.assertTrue(self.c.get(mission_url, auth=self.auth).json()["mission"]["complete"])

        url = "/api/v1/reverts/" + attempt
        self.assertEqual(self.c.post(url, auth=self.auth).status_code, 401)
        for _ in range(2):
            self.assertEqual(self.c.post(url, headers={
                "Authorization": "Bearer " + self.k["p1_ingest"]
            }).status_code, 204)
        state = self.c.get(mission_url, auth=self.auth).json()["mission"]
        self.assertFalse(state["complete"])
        self.assertIsNone(state["landings"]["p1"])
        self.assertEqual(state["landings"]["p2"]["id"], "p2.landing")
        archive = self.c.get("/api/v1/events", auth=self.auth).json()
        self.assertEqual({e["id"]: e.get("reverted", False) for e in archive["events"]},
                         {"p1.landing": True, "p2.landing": False})
        self.assertEqual(archive["totals"], [{"player": "p2", "kind": "landing", "n": 1}])
        self.assertEqual([place["id"] for place in archive["places"]], ["p2.landing"])
        self.assertEqual(self.c.get(replay_url, auth=self.auth).json(), original.json())

    def test_access_identity_and_openapi(self):
        self.assertEqual(self.c.get("/api/v1/live").status_code, 401)
        self.assertEqual(self.c.get("/").status_code, 401)
        self.assertEqual(
            self.c.get(
                "/api/v1/live",
                headers={"Authorization": "Bearer " + self.k["p1_ingest"]},
            ).status_code,
            401,
        )
        self.assertEqual(self.c.get("/api/v1/schema", auth=self.auth).status_code, 200)
        s = fixture("p1", 0, int(time.time())).model_dump(mode="json")
        self.assertEqual(self.post(dict(s, player_id="p2")).status_code, 422)
        self.assertEqual(
            self.c.post("/api/v1/ingest", json=s, auth=self.auth).status_code, 401
        )
        for p in ("p1", "p2"):
            self.assertEqual(self.post(s, p).status_code, 200)
        d = self.c.get("/api/v1/live", auth=self.auth).json()
        for p in ("p1", "p2"):
            self.assertEqual(d["players"][p]["sample"]["player_id"], p)
        self.assertEqual(self.post(s).status_code, 409)

    def test_the_evening_is_private_and_matches_its_contract(self):
        from pato.contracts import EveningView

        self.assertEqual(self.c.get("/api/v1/evening").status_code, 401)
        empty = self.c.get("/api/v1/evening", auth=self.auth).json()
        self.assertEqual((empty["moments"], empty["start"]), ([], None))
        path, epoch = Path(self.tmp.name) / "flown.db", int(time.time()) - 80
        store = Store(path, stock=True)
        for tick in range(80):
            store.ingest("p1", fixture("p1", tick, epoch), epoch + tick)
        store.close()
        with TestClient(make_app(db_path=path, secrets=self.k)) as client:
            got = client.get("/api/v1/evening", auth=self.auth).json()
        EveningView.model_validate(got)
        self.assertEqual([m["kind"] for m in got["moments"]], ["return"])
        self.assertTrue(got["active"])
        self.assertFalse(got["waiting"])

    def test_scan_coverage_merges_only_under_the_authenticated_pilot(self):
        path = "/api/v1/scans"
        first, later = (bytes([bits]) + bytes(MASK_BYTES - 1) for bits in (1, 2))
        p1 = {"Authorization": "Bearer " + self.k["p1_ingest"]}
        p2 = {"Authorization": "Bearer " + self.k["p2_ingest"]}

        def upload(mask, body="Mun"):
            return dict(body=body, mask=b64encode(mask).decode())

        self.assertEqual(self.c.get(path).status_code, 401)
        self.assertEqual(self.c.put(path, json=upload(first), auth=self.auth).status_code, 401)
        self.assertEqual(self.c.put(path, json=dict(upload(first), player="p2"), headers=p1).status_code, 422)
        self.assertEqual(self.c.put(path, json=dict(body="Mun", mask="!" * 32400), headers=p1).status_code, 422)
        for mask, token in ((first, p1), (later, p1), (first, p1), (first, p2)):
            self.assertEqual(self.c.put(path, json=upload(mask), headers=token).status_code, 204)
        self.assertEqual(self.c.put(path, json=upload(first, "Minmus"), headers=p2).status_code, 204)
        result = self.c.get(path + "?body=Mun", auth=self.auth).json()
        self.assertEqual(result["bodies"], ["Minmus", "Mun"])
        self.assertEqual(b64decode(result["players"]["p1"]["mask"])[0], 3)
        self.assertEqual(b64decode(result["players"]["p2"]["mask"])[0], 1)
        self.assertEqual(set(self.c.get(path + "?body=Minmus", auth=self.auth).json()["players"]), {"p2"})

    def test_player_names(self):
        page = self.c.get("/", auth=self.auth).text
        self.assertIn('<html lang="en" data-p1="Player 1" data-p2="Player 2">', page)
        with patch.dict("os.environ", {"PATO_P1_NAME": "  Ala  <b>  "}):
            app = make_app(
                db_path=Path(self.tmp.name) / "y.db",
                secrets=self.k,
                names={"p2": 'Ola "Sowa"' + "x" * 40},
            )
        with TestClient(app) as c:
            page = c.get("/", auth=self.auth).text
        self.assertIn('data-p1="Ala &lt;b&gt;"', page)
        self.assertIn('data-p2="Ola &quot;Sowa&quot;xxxxxxxxxxxxxx"', page)
        demo = make_app(demo_mode=True)
        with TestClient(demo) as c:
            self.assertIn('data-p1="Mewa" data-p2="Bocian"', c.get("/").text)

    def test_limits(self):
        s = fixture("p1", 0, int(time.time())).model_dump(mode="json")
        self.assertEqual(self.post(dict(s, lat_deg=91)).status_code, 422)
        self.assertEqual(self.post(dict(s, vessel_name="a" * 5000)).status_code, 413)
        self.assertEqual(self.post(dict(s, vessel_name="a" * 121)).status_code, 422)
        for _ in range(5):
            self.post(s)
        self.assertEqual(self.post(s).status_code, 429)

    def test_reaction(self):
        t = int(time.time()) - 10
        for i in range(7, 10):
            self.assertEqual(
                self.post(fixture("p1", i, t).model_dump(mode="json")).status_code,
                200,
            )
        event = self.c.get("/api/v1/events", auth=self.auth).json()["events"][0]
        path = "/api/v1/events/" + event["id"] + "/reaction"
        self.assertEqual(
            self.c.post(path, json={"emoji": "👏"}, auth=self.auth).status_code, 403
        )
        for emoji in ("👏", "😂"):
            self.assertEqual(
                self.c.post(
                    path,
                    json={"emoji": emoji},
                    auth=self.auth,
                    headers={"X-Pato-Intent": "react"},
                ).status_code,
                200,
            )
        self.assertEqual(
            self.c.get("/api/v1/events", auth=self.auth).json()["events"][0][
                "reactions"
            ],
            {"😂": 1},
        )

    def test_demo_isolation(self):
        with TestClient(make_app(demo_mode=True)) as c:
            self.assertEqual(
                Live.model_validate(c.get("/api/v1/live").json()).source, "demo"
            )
            self.assertTrue(
                Chronicle.model_validate(c.get("/api/v1/events").json()).events
            )
            self.assertEqual(c.post("/api/v1/ingest", json={}).status_code, 401)
            intent = {"X-Pato-Intent": "mission"}
            self.assertEqual(c.post("/api/v1/mission", json={"kind": "kerbin-orbit"}, headers=intent).status_code, 403)
            self.assertEqual(c.post("/api/v1/mission/abandon", json={"id": 1}, headers=intent).status_code, 403)
        self.assertFalse(self.c.get("/api/v1/events", auth=self.auth).json()["events"])


class Mod(unittest.TestCase):
    def test_fixture_batch(self):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(me):
                q = parse_qs(urlsplit(me.path).query)
                result = {
                    name: {"v.altitude": 123, "p.paused": 0}[value[0]]
                    for name, value in q.items()
                }
                me.send_response(200)
                me.end_headers()
                me.wfile.write(json.dumps(result).encode())

            def log_message(me, *args):
                pass

        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            worker = Thread(target=server.handle_request)
            worker.start()
            raw = batch(
                "http://127.0.0.1:" + str(server.server_port),
                {"alt_m": "v.altitude", "antenna": "p.paused"},
            )
            worker.join()
            self.assertEqual(sample_fields(raw), {"quality": "flight", "alt_m": 123})
        for url in (
            "http://192.168.1.1:8085",
            "https://example.com",
            "http://127.0.0.1:8085/api/f.stage",
        ):
            with self.assertRaises(ValueError):
                mod_address(url)


if __name__ == "__main__":
    unittest.main()
