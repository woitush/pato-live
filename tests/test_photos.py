import os
import tempfile
import time
import unittest
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from secrets import token_urlsafe
from uuid import uuid4

from fastapi.testclient import TestClient
from PIL import Image

from pato.app import make_app
from pato.demo import fixture
from pato.photos import Photos


class FlightPhotosTest(unittest.TestCase):
    def test_confirmed_event_upload_and_private_retrieval(self):
        keys = {f"{p}_{role}": token_urlsafe(34) for p in ("p1", "p2") for role in ("view", "ingest")}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app = make_app(db_path=root / "flight.db", photo_dir=root / "photos", secrets=keys)
            with TestClient(app) as client:
                token = {"Authorization": "Bearer " + keys["p1_ingest"]}
                epoch = int(time.time()) - 10
                eids = []
                for tick in range(12):
                    reading = fixture("p1", tick, epoch).model_dump(mode="json")
                    result = client.post("/api/v1/ingest", headers=token, json=reading)
                    self.assertEqual(result.status_code, 200)
                    if result.json()["photo_event_id"]:
                        eids.append(result.json()["photo_event_id"])
                    time.sleep(0.45)
                self.assertEqual(len(eids), 1)
                self.assertTrue(eids[0].endswith(".launch"))
                event_path = f"/api/v1/events/{eids[0]}"
                path = event_path + "/photo"
                photo = BytesIO()
                Image.new("RGB", (480, 270), "navy").save(photo, "JPEG")
                headers = {**token, "Content-Type": "image/jpeg"}
                other = {**headers, "Authorization": "Bearer " + keys["p2_ingest"]}
                self.assertEqual(client.put(path, headers=other, content=photo.getvalue()).status_code, 404)
                self.assertEqual(client.put(path, headers=headers, content=b"fake").status_code, 422)
                self.assertEqual(client.put(path, headers=headers, content=b"x" * 300_001).status_code, 413)
                self.assertEqual(client.put(path, headers=headers, content=photo.getvalue()).status_code, 204)
                self.assertEqual(client.put(path, headers=headers, content=photo.getvalue()).status_code, 204)
                self.assertEqual(len(list((root / "photos").glob("*.jpg"))), 1)
                self.assertEqual(client.get(path).status_code, 401)
                viewer = ("p2", keys["p2_view"])
                result = client.get(path, auth=viewer)
                self.assertEqual(result.headers["content-type"], "image/jpeg")
                self.assertEqual(client.get("/api/v1/events", auth=viewer).json()["events"][0]["has_photo"], True)
                app.state.photos.path(eids[0]).unlink()
                self.assertEqual(client.get(path, auth=viewer).status_code, 404)
                self.assertEqual(client.get(event_path + "/replay", auth=viewer).status_code, 200)

    def test_crash_receipt_allows_one_private_photo(self):
        keys = {f"{p}_{role}": token_urlsafe(34) for p in ("p1", "p2") for role in ("view", "ingest")}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app = make_app(db_path=root / "flight.db", photo_dir=root / "photos", secrets=keys)
            with TestClient(app) as client:
                token = {"Authorization": "Bearer " + keys["p1_ingest"]}
                report = dict(id=str(uuid4()), vessel_name="Capsule", vessel_id=str(uuid4()),
                              at=datetime.now(timezone.utc).isoformat(), body="Kerbin", cause="water")
                receipt = client.post("/api/v1/crashes", headers=token, json=report)
                self.assertEqual(receipt.status_code, 204)
                eid = receipt.headers["X-Pato-Event-Id"]
                self.assertTrue(eid.endswith(".crash"))
                photo = BytesIO()
                Image.new("RGB", (480, 270), "navy").save(photo, "JPEG")
                path = f"/api/v1/events/{eid}/photo"
                headers = {**token, "Content-Type": "image/jpeg"}
                other = {**headers, "Authorization": "Bearer " + keys["p2_ingest"]}
                self.assertEqual(client.put(path, headers=other, content=photo.getvalue()).status_code, 404)
                self.assertEqual(client.put(path, headers=headers, content=photo.getvalue()).status_code, 204)
                viewer = ("p2", keys["p2_view"])
                self.assertEqual(client.get(path).status_code, 401)
                self.assertEqual(client.get(path, auth=viewer).status_code, 200)
                chronicle = client.get("/api/v1/events?kind=crash", auth=viewer).json()
                self.assertEqual(chronicle["events"][0]["id"], eid)
                self.assertTrue(chronicle["events"][0]["has_photo"])
                self.assertEqual({article["event_id"] for article in chronicle["articles"]}, {eid})
                self.assertEqual(len(list((root / "photos").glob("*.jpg"))), 1)

    def test_photo_budget_evicts_oldest_managed_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            photos = Photos(tmp, budget=64)
            photos.save("first", b"x" * 22)
            os.utime(photos.path("first"), (1, 1))
            photos.save("second", b"x" * 20)
            photos.save("third", b"x" * 30)
            self.assertFalse(photos.path("first").exists())
            self.assertTrue(photos.path("second").exists())
            self.assertTrue(photos.path("third").exists())
