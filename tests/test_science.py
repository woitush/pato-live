import tempfile
import unittest
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch

from fastapi.testclient import TestClient
from pato.app import make_app
from test_pato import keys
from tools.import_science import run


class ScienceTest(unittest.TestCase):
    def test_import_candidates_credit_and_revert(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            snapshot = folder / "science.txt"
            snapshot.write_text("""Science
{
    id = temperatureScan@KerbinSrfLandedShores
    title = Temperature on the shores
    sci = 2
    cap = 5
}
""", encoding="utf-8")
            db = folder / "pato.db"
            auth = keys()
            with TestClient(make_app(db_path=db, secrets=auth)) as client:
                run(db, snapshot)
                viewer = ("p1", auth["p1_view"])
                token = {"Authorization": "Bearer " + auth["p2_ingest"]}
                url = "/api/v1/science"
                self.assertEqual(client.get(url).status_code, 401)
                self.assertEqual(client.put(url + "/catalog", headers=token, json={
                    "bodies": [dict(name="Kerbin", biomes=["Shores", "Grasslands"], surface=True, ocean=True, atmosphere=True)],
                    "experiments": [dict(id="temperatureScan", title="Temperature", situations=1, biome_mask=1, atmosphere=False)],
                }).status_code, 204)
                data = client.get(url, auth=viewer).json()
                self.assertEqual(data["imported"], 1)
                self.assertIsNone(data["imported_player"])
                with patch.dict("os.environ", {"PATO_SCIENCE_SEED_PLAYER": "p1"}):
                    attributed = client.get(url, auth=viewer).json()
                    self.assertEqual(attributed["imported_player"], "p1")
                    self.assertEqual(attributed["imported_points"], 2)
                    self.assertEqual(next(row for row in attributed["rows"] if row["biome"] == "Shores")["imported_player"], "p1")
                    self.assertEqual(attributed["totals"], [])
                self.assertEqual({row["biome"]: row["earned"] for row in data["rows"]},
                                 {"Shores": 2, "Grasslands": None})
                attempt = str(uuid4())
                award = dict(id=str(uuid4()), subject="temperatureScan@KerbinSrfLandedShores",
                             title="Temperature on the shores", earned=5, cap=5, points=3,
                             vessel="Research 1", attempt=attempt)
                for _ in range(2):
                    self.assertEqual(client.post(url, headers=token, json=award).status_code, 204)
                data = client.get(url, auth=viewer).json()
                self.assertEqual(data["totals"], [dict(player="p2", points=3, subjects=1)])
                self.assertEqual(data["recent"][0]["vessel"], "Research 1")
                self.assertEqual(next(row for row in data["rows"] if row["biome"] == "Shores")["earned"], 5)
                self.assertEqual(client.post("/api/v1/reverts/" + attempt, headers=token).status_code, 204)
                restored = client.get(url, auth=viewer).json()
                self.assertEqual(restored["totals"], [])
                self.assertEqual(next(row for row in restored["rows"] if row["biome"] == "Shores")["earned"], 2)
