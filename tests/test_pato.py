import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from uuid import uuid4
from fastapi.testclient import TestClient
from pato.app import make_app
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
            dict(sequence=70),
            dict(met_s=0),
            dict(vessel_id=None),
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
        self.s.db.execute("PRAGMA user_version=1")
        self.s.close()
        self.s = Store(self.path)
        self.assertEqual(self.s.db.execute("PRAGMA user_version").fetchone()[0], 3)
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
            ):
                event = json.dumps(dict(id=ident, type="landing", body=body))
                db.execute("INSERT INTO events VALUES(?,?,?,?,?,?)",
                           (ident, player, "s", first["started"] + offset, event, "[]"))
        active = self.c.get(path, auth=guest).json()["mission"]
        self.assertFalse(active["complete"])
        self.assertEqual(active["landings"]["p1"]["id"], "first")
        self.assertIsNone(active["landings"]["p2"])
        with closing(sqlite3.connect(Path(self.tmp.name) / "x.db")) as db, db:
            db.execute("INSERT INTO events VALUES(?,?,?,?,?,?)", (
                "second", "p2", "s", first["started"] + 3,
                json.dumps(dict(id="second", type="landing", body="Mun")), "[]"))
        self.assertTrue(self.c.get(path, auth=guest).json()["mission"]["complete"])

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

    def test_player_names(self):
        page = self.c.get("/", auth=self.auth).text
        self.assertIn('<html lang="pl" data-p1="Gracz 1" data-p2="Gracz 2">', page)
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
