
from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
import unittest

from pato.statistics import press_totals, report
from pato.store import Store

NOW = 1798062300


class PilotStatistics(unittest.TestCase):
    def test_scopes_and_records_keep_distinct_attempts_and_valid_touchdowns(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "pato.db")
            try:
                rows = [
                    ("old", "p1", -86400 * 20, "launch", {}),
                    ("week", "p1", -86400 * 4, "orbit", {"body": "Mun"}),
                    ("land", "p2", -40, "landing", {"touchdown_m_s": 0.4}),
                    ("splash", "p2", -30, "splashdown", {"touchdown_m_s": 7.0}),
                    ("unknown", "p1", -20, "landing", {}),
                    ("test", "p2", -18, "landing", {"touchdown_m_s": 0, "game_mode": "SANDBOX"}),
                    ("undo1", "p2", -16, "launch", {"attempt_id": "r", "reverted": True}),
                    ("undo2", "p2", -10, "crash", {"attempt_id": "r", "reverted": True}),
                ]
                with store.db:
                    for eid, pilot, ago, kind, extra in rows:
                        event = {"id": eid, "type": kind, "body": "Kerbin", **extra}
                        store.db.execute("INSERT INTO events VALUES(?,?,?,?,?,?)",
                                         (eid, pilot, "test", NOW + ago, json.dumps(event), "[]"))
                    stamp = datetime.fromtimestamp(NOW - 32, timezone.utc).isoformat()
                    store.db.execute("INSERT INTO science_awards VALUES(?,?,?,?,?,?,?,?,?,?)",
                                     ("p2", "science", "subject", "Report", 3, 10, 3, None, stamp, None))
                current = report(store.db, "session", NOW)
                self.assertEqual(press_totals(store.db, NOW - 60, NOW)["p2"], {"launch": 0, "crash": 0})
                self.assertEqual(current["pilots"]["p2"]["reverted"], 1)
                self.assertEqual(current["pilots"]["p2"]["counts"], {"landing": 1, "splashdown": 1})
                self.assertEqual(current["pilots"]["p2"]["softest"]["event_id"], "land")
                self.assertEqual(current["pilots"]["p2"]["hardest"]["speed"], 7.0)
                self.assertIsNone(current["pilots"]["p1"]["softest"])
                self.assertEqual(current["pilots"]["p2"]["science_points"], 3)
                week = report(store.db, "week", NOW)
                self.assertEqual(week["pilots"]["p1"]["visited"], 2)
                self.assertNotIn("launch", week["pilots"]["p1"]["counts"])
                self.assertEqual(report(store.db, "month", NOW)["pilots"]["p1"]["counts"]["launch"], 1)
            finally:
                store.close()
