from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
import unittest
from uuid import uuid4

from pato import missions
from pato.model import Sample
from pato.store import Store

CAMPAIGN = "0123456789abcdef"
OTHER_CAMPAIGN = "0123456789abcdee"
START = 1797380000


class ProgressionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.store = Store(Path(temp.name) / "pato.db", stock=True)
        self.addCleanup(self.store.close)

    def event(self, event_id, pilot, ts, body="Mun", kind="landing", mode="CAREER", campaign=CAMPAIGN,
              attempt=None):
        data = dict(id=event_id, player_id=pilot, type=kind, body=body, game_mode=mode,
                    campaign_id=campaign, vessel_name="Fixture", session_id="s",
                    real_timestamp=datetime.fromtimestamp(ts, timezone.utc).isoformat())
        if attempt:
            data["attempt_id"] = attempt
        with self.store.db:
            self.store.db.execute("INSERT INTO events VALUES(?,?,?,?,?,?)",
                                  (event_id, pilot, "s", ts, json.dumps(data), "[]"))

    def test_strict_mission_rejects_sandbox_unknown_and_another_campaign(self):
        self.store.start_mission("mun-landing", START)
        self.event("sandbox1", "p1", START + 1, mode="SANDBOX")
        self.event("sandbox2", "p2", START + 2, mode="SANDBOX", campaign=OTHER_CAMPAIGN)
        self.event("unknown", "p2", START + 3, mode=None, campaign=None)
        self.assertEqual(self.store.mission()["campaign_state"], "waiting")
        self.event("first", "p1", START + 4)
        self.event("wrong", "p2", START + 5, campaign=OTHER_CAMPAIGN)
        self.assertFalse(self.store.mission()["complete"])
        self.event("second", "p2", START + 6)
        self.assertTrue(self.store.mission()["complete"])
        self.assertEqual(self.store.mission()["landings"]["p2"]["id"], "second")
        self.assertEqual({stamp["event_id"] for stamp in missions.passport(self.store.db)}, {"first", "wrong", "unknown"})
        self.assertTrue(any(event["id"] == "sandbox1" for event in self.store.history()["events"]))

    def test_revert_keeps_pinned_campaign_and_marks_lost_step(self):
        mission = self.store.start_mission("minmus-expedition", START)
        attempt = str(uuid4())
        self.event("orbit", "p1", START + 1, body="Minmus", kind="orbit", attempt=attempt)
        self.event("wrong-orbit", "p1", START + 2, body="Minmus", kind="orbit", campaign=OTHER_CAMPAIGN)
        self.event("wrong-landing", "p2", START + 3, body="Minmus", campaign=OTHER_CAMPAIGN)
        self.event("landing", "p2", START + 4, body="Minmus")
        self.assertTrue(self.store.mission()["complete"])
        self.store.revert("p1", attempt)
        board = missions.board(self.store.db, "p1")
        self.assertEqual(board["mission"]["id"], mission["id"])
        self.assertEqual(board["mission"]["campaign_state"], "bound")
        self.assertTrue(board["mission"]["steps"][0]["reverted"])
        self.assertIsNone(board["mission"]["steps"][0]["event"])
        self.assertEqual(board["mission"]["steps"][1]["event"]["id"], "landing")
        self.assertFalse(board["mission"]["complete"])

    def test_solo_is_credited_to_its_owner_and_start_retry_is_idempotent(self):
        nonce = uuid4()
        first = self.store.start_mission("kerbin-orbit", START, "p2", CAMPAIGN, nonce)
        self.event("other", "p1", START + 1, body="Kerbin", kind="orbit")
        self.assertFalse(self.store.mission()["complete"])
        self.event("solo", "p2", START + 2, body="Kerbin", kind="orbit")
        self.assertTrue(self.store.mission()["complete"])
        self.assertEqual(self.store.start_mission("kerbin-orbit", START + 3, "p2", CAMPAIGN, nonce)["id"], first["id"])
        second = self.store.start_mission("mun-landing", START + 4)
        self.assertEqual(self.store.abandon_mission(START + 5, "p2", second["id"]), "forbidden")
        self.assertEqual(self.store.abandon_mission(START + 5, "p1", first["id"]), "stale")
        self.assertEqual(self.store.abandon_mission(START + 5, "p1", second["id"]), "accepted")
        self.assertEqual([row["id"] for row in missions.board(self.store.db, "p1")["recent"]], [first["id"]])

    def test_solo_can_use_legacy_telemetry_until_a_campaign_is_known(self):
        mission = self.store.start_mission("kerbin-orbit", START)
        self.assertEqual(mission["campaign_state"], "legacy")
        self.event("sandbox", "p1", START + 1, body="Kerbin", kind="orbit", mode="SANDBOX", campaign=None)
        self.assertFalse(self.store.mission()["complete"])
        self.event("legacy", "p1", START + 2, body="Kerbin", kind="orbit", mode=None, campaign=None)
        self.assertTrue(self.store.mission()["complete"])
        self.event("known", "p1", START + 3)
        next_mission = self.store.start_mission("kerbin-orbit", START + 4)
        self.assertEqual(next_mission["campaign_state"], "waiting")
        self.event("unknown", "p1", START + 5, body="Kerbin", kind="orbit", mode=None, campaign=None)
        self.assertFalse(self.store.mission()["complete"])
        self.event("career", "p1", START + 6, body="Kerbin", kind="orbit")
        self.assertTrue(self.store.mission()["complete"])

    def test_finale_uses_mission_evidence_and_disappears_after_revert(self):
        attempt = str(uuid4())
        self.store.start_mission("minmus-expedition", START)
        self.event("min-orbit", "p1", START + 1, body="Minmus", kind="orbit", attempt=attempt)
        self.event("min-landing", "p2", START + 2, body="Minmus")
        self.store.write_press()
        articles = [a for a in self.store.history()["articles"] if a["event_id"] == "min-landing"]
        self.assertTrue(articles)
        self.assertTrue(any("Minmus" in a["satire"] for a in articles))
        self.store.revert("p1", attempt)
        self.assertFalse(any(a["event_id"] == "min-landing" for a in self.store.history()["articles"]))

    def test_only_a_continuously_observed_escape_earns_a_flyby(self):
        for pilot, sequence_steps in (
            ("p1", [(1, "Kerbin", "ESCAPING"), (2, "Mun", "ESCAPING"),
                    (3, "Mun", "ESCAPING"), (4, "Kerbin", "ESCAPING")]),
            ("p2", [(1, "Kerbin", "ESCAPING"), (2, "Mun", "ESCAPING"),
                    (4, "Mun", "ESCAPING"), (5, "Kerbin", "ESCAPING")]),
        ):
            vessel, attempt, session = str(uuid4()), uuid4(), uuid4()
            for sequence, body, situation in sequence_steps:
                ts = START + sequence
                sample = Sample(schema_version=1, session_id=session, sequence=sequence, quality="flight",
                                observed_at_utc=datetime.fromtimestamp(ts, timezone.utc),
                                vessel_id=vessel, vessel_name="Fixture", attempt_id=attempt,
                                body=body, situation=situation, game_ut=sequence, warp=1,
                                game_mode="CAREER", campaign_id=CAMPAIGN)
                self.store.ingest(pilot, sample, ts)
        events = [event for event in self.store.history()["events"] if event["type"] == "flyby"]
        self.assertEqual([(event["player_id"], event["body"]) for event in events], [("p1", "Mun")])
        self.assertEqual(events[0]["evidence_refs"], [1, 2, 3, 4])
