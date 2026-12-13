import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient
from pato.app import make_app
from pato.demo import fixture
from test_pato import keys


class CrashTest(unittest.TestCase):
    def test_confirmed_crash_archives_final_samples_and_writes_edition_once(self):
        with tempfile.TemporaryDirectory() as work:
            auth = keys()
            app = make_app(db_path=Path(work) / "pato.db", secrets=auth)
            with TestClient(app) as client:
                viewer = ("p1", auth["p1_view"])
                token = {"Authorization": "Bearer " + auth["p1_ingest"]}
                now = datetime.now(timezone.utc)
                started = int(time.time()) - 10
                attempt = str(uuid4())
                vessel = str(uuid4())
                for i in range(3):
                    reading = fixture("p1", i, started).model_dump(mode="json")
                    reading.update(vessel_name="Test ship", vessel_id=vessel, body="Kerbin", attempt_id=attempt,
                                   situation="FLYING", speed_m_s=60-5*i, agl_m=3-i, vspeed_m_s=-20)
                    self.assertEqual(client.post("/api/v1/ingest", headers=token, json=reading).status_code, 200)
                idle = dict(schema_version=1, session_id=reading["session_id"], sequence=reading["sequence"] + 1,
                            quality="idle", observed_at_utc=now.isoformat())
                self.assertEqual(client.post("/api/v1/ingest", headers=token, json=idle).status_code, 200)
                self.assertFalse(client.get("/api/v1/events?kind=crash", auth=viewer).json()["events"])
                incident = dict(id=str(uuid4()), vessel_name="Test ship", vessel_id=vessel, body="Kerbin",
                                at=(now - timedelta(seconds=5)).isoformat(), session_id=reading["session_id"],
                                attempt_id=attempt, cause="water", impact_m_s=46, tolerance_m_s=16.8)
                self.assertEqual(client.post("/api/v1/crashes", auth=viewer, json=incident).status_code, 401)
                for _ in range(2):
                    self.assertEqual(client.post("/api/v1/crashes", headers=token, json=incident).status_code, 204)
                state = client.get("/api/v1/events?kind=crash", auth=viewer).json()
                event, = state["events"]
                self.assertEqual(event["analysis"]["cause"], "water")
                self.assertEqual(event["analysis"]["sample_count"], 3)
                self.assertEqual(event["analysis"]["speed_m_s"], 50)
                self.assertEqual(event["analysis"]["impact_m_s"], 46)
                self.assertEqual({a["event_id"] for a in state["articles"]}, {event["id"]})
                replay = client.get(f"/api/v1/events/{event['id']}/replay", auth=viewer).json()
                self.assertEqual(len(replay), 3)
                self.assertEqual(client.post("/api/v1/reverts/" + attempt, headers=token).status_code, 204)
                self.assertFalse(client.get("/api/v1/events?scope=career&kind=crash", auth=viewer).json()["events"])

    def test_crash_from_a_pc_with_a_fast_clock_is_kept(self):
        with tempfile.TemporaryDirectory() as work:
            auth = keys()
            with TestClient(make_app(db_path=Path(work) / "pato.db", secrets=auth)) as client:
                token = {"Authorization": "Bearer " + auth["p1_ingest"]}
                # The PC stamps its readings and the loss five minutes ahead of the server.
                pc_now = datetime.now(timezone.utc) + timedelta(minutes=5)
                vessel = str(uuid4())
                for i in range(3):
                    reading = fixture("p1", i, int(pc_now.timestamp()) - 3).model_dump(mode="json")
                    reading.update(vessel_name="Test ship", vessel_id=vessel, body="Kerbin", situation="FLYING",
                                   observed_at_utc=(pc_now - timedelta(seconds=3 - i)).isoformat())
                    self.assertEqual(client.post("/api/v1/ingest", headers=token, json=reading).status_code, 200)
                incident = dict(id=str(uuid4()), vessel_name="Test ship", vessel_id=vessel, body="Kerbin",
                                at=pc_now.isoformat(), session_id=reading["session_id"])
                self.assertEqual(client.post("/api/v1/crashes", headers=token, json=incident).status_code, 204)
                event, = client.get("/api/v1/events?kind=crash", auth=("p1", auth["p1_view"])).json()["events"]
                self.assertEqual(event["analysis"]["sample_count"], 3)
                self.assertLess(abs(datetime.fromisoformat(event["real_timestamp"]).timestamp() - time.time()), 30)
