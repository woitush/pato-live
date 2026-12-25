import json
import sqlite3
import unittest

from pato.craft import families


class CraftLineage(unittest.TestCase):
    def test_numeric_branches_roman_versions_and_reverted_prototypes(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE events (id INTEGER PRIMARY KEY, ts INTEGER, data TEXT)")
        records = (
            ("Heron I", {}),
            ("Heron III", {"reverted": True}),
            ("Heron II", {"vessel_id": "heron-two"}),
            ("Heron II", {"vessel_id": "heron-two", "campaign_id": None, "type": "crash"}),
            ("Tern-3.1", {}),
            ("Tern-4", {}),
            ("Tern-3", {}),
            ("Tern-2", {}),
        )
        for i, (name, fields) in enumerate(records):
            event = dict(player_id="p1", game_mode="CAREER", campaign_id="fiction",
                         vessel_name=name, type="launch")
            event.update(fields)
            db.execute("INSERT INTO events VALUES (?,?,?)", (i, i, json.dumps(event)))
        heron, tern = families(db)
        self.assertEqual([(n["version"], n["parent"]) for n in heron["versions"]],
                         [("I", None), ("II", "i"), ("III", "ii")])
        self.assertEqual(heron["versions"][1]["last_kind"], "crash")
        self.assertTrue(heron["versions"][2]["trial_only"])
        self.assertEqual(heron["versions"][2]["launches"], 0)
        self.assertEqual([(n["version"], n["parent"], n["parent_inferred"]) for n in tern["versions"]],
                         [("2", None, False), ("3", "2", True), ("3.1", "3", True), ("4", "3", True)])
