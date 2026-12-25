"""The press: what it prints, when, and that printed issues stay printed."""

from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from pato.app import make_app
from pato.contracts import Article
from pato.press import HOUR, QUIET_S, Library, Press, check, clash
from pato.store import Store

NAMES = {"p1": "Riva", "p2": "Milo"}


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat()


class Desk(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.path = Path(self.tmp.name) / "pato.db"
        self.s = Store(self.path, names=NAMES)
        self.t = 1_700_000_000
        self.seq = 0

    def tearDown(self):
        self.s.close()
        self.tmp.cleanup()

    def record(self, kind, name="Kaczor 3", body="Kerbin", player="p1", sid="s1", touchdown=None, alt=80000,
               vessel_id=None, attempt_id=None):
        """One event, recorded the way Store.ingest records it."""
        self.t += 60
        self.seq += 1
        d = dict(
            session_id=sid, sequence=self.seq, observed_at_utc=iso(self.t), received_at=iso(self.t),
            player_id=player, source="demo", body=body, alt_m=alt, game_ut=float(self.t),
        )
        if name:
            d["vessel_name"] = name
        if attempt_id:
            d["attempt_id"] = attempt_id
        if vessel_id:
            d["vessel_id"] = vessel_id
        self.s.track[player].touchdown = None if touchdown is None else {"speed_m_s": touchdown}
        with self.s.db:
            self.s.persist(player, d, self.t, self.t, kind)
        self.s.write_press()
        return f"{player}.{sid}.{self.seq}.{kind}"

    def edition(self, eid):
        row = self.s.db.execute("SELECT tier, category, data FROM editions WHERE key=?", (eid,)).fetchone()
        return row and (row[0], row[1], json.loads(row[2]))

    def test_many_reverts_keep_career_pages_and_summary_clean(self):
        for i in range(30):
            attempt = f"attempt-{i}"
            self.record("launch", attempt_id=attempt)
            self.record("orbit", attempt_id=attempt)
            self.s.revert("p1", attempt)
        kept = self.record("launch", attempt_id="kept")
        self.record("orbit", attempt_id="kept")
        self.record("landing", attempt_id="kept")
        first = self.s.history(scope="career")
        self.assertEqual(len(first["events"]), 3)
        self.assertEqual(first["reverted_count"], 30)
        self.assertFalse(first["has_more"])
        self.assertIn(kept, {a["event_id"] for a in first["articles"]})
        self.assertEqual(self.edition(kept)[2]["context"]["facts"]["total"], 1)
        hidden = self.s.history(scope="reverted")
        self.assertEqual(len(hidden["events"]), 50)
        self.assertTrue(hidden["has_more"])
        self.assertEqual(hidden["articles"], [])
        self.assertEqual(len(self.s.history(page=1, scope="reverted")["events"]), 10)
        self.assertEqual(self.s.history(scope="career", kind="launch")["reverted_count"], 30)
        self.s.tick(self.t + QUIET_S + 1)
        self.assertEqual(self.s.summaries()[0]["facts"]["counts"]["launch"], 1)
        self.s.revert("p1", "kept")
        self.assertEqual(self.s.summaries(), [])
        self.assertEqual(self.s.history(scope="career")["articles"], [])

    def test_library_is_clean(self):
        self.assertEqual(check(Library()), [])

    def test_the_paper_selects(self):
        first = self.record("launch")
        self.assertEqual(self.edition(first)[:2], ("feature", "launch_first"))
        # Relaunches minutes apart fold into the summary; only the fifth gets a brief.
        again = [self.edition(self.record("launch"))[0] for _ in range(4)]
        self.assertEqual(again, ["folded", "folded", "folded", "brief"])
        self.assertEqual(self.edition(self.record("launch", name="Nowy"))[0], "folded")
        # Nobody had orbited the Mun: a special edition, whatever the budget.
        self.assertEqual(self.edition(self.record("orbit", body="Mun"))[:2], ("special", "orbit_first"))
        # Another vessel in the same orbit is routine, and the hour's brief is spent.
        self.assertEqual(self.edition(self.record("orbit", name="Inny", body="Mun"))[:2], ("folded", "orbit"))
        self.t += HOUR
        self.assertEqual(self.edition(self.record("orbit", name="Trzeci", body="Mun"))[0], "brief")

    def test_routine_scores_below_the_news(self):
        score = lambda kind, *tags, **facts: Press.classify(kind, set(tags), facts)
        self.assertEqual(score("launch", "new_name"), ("launch", 12))
        self.assertEqual(score("launch", "repeat_session", name_n=2), ("launch_repeat", 0))
        self.assertEqual(score("launch", "repeat_session", name_n=5), ("launch_repeat", 25))
        self.assertEqual(score("orbit", "other_body"), ("orbit", 20))
        self.assertEqual(score("splashdown", "kerbin"), ("splashdown", 10))
        self.assertEqual(score("landing", "kerbin", "returned"), ("landing_return", 25))
        self.assertEqual(score("landing", "other_body", "normal"), ("landing", 20))
        # Verified firsts keep their room.
        self.assertEqual(score("launch", "first_pilot"), ("launch_first", 70))
        self.assertEqual(score("orbit", "other_body", "first_pilot_body", "first_agency_body"), ("orbit_first", 90))
        self.assertEqual(score("landing", "other_body", "first_pilot_body", "first_agency_body"), ("landing_first", 90))
        self.assertEqual(score("landing", "kerbin", "returned", "first_return"), ("landing_return", 60))
        # A flyby has no room of its own and is never mistaken for an orbit or a landing.
        self.assertEqual(score("flyby", "other_body", "first_pilot_body"), ("flyby_first", 0))
        self.assertEqual(score("flyby", "other_body"), ("flyby", 0))

    def test_touchdown_verdicts(self):
        cases = [(None, "unmeasured"), (1.5, "soft"), (5.0, "normal"), (7.9, "normal"), (8.0, "hard")]
        for speed, tag in cases:
            tags = self.edition(self.record("landing", touchdown=speed, alt=0))[2]["context"]["tags"]
            self.assertIn(tag, tags, speed)
        self.t += HOUR
        tier, cat, data = self.edition(self.record("landing", touchdown=12.0, alt=0))
        # The insurer's running story gets one episode an evening; this is news.
        self.assertEqual((tier, cat), ("news", "landing_hard"))
        self.assertIsNone(data["context"].get("story"))
        self.assertIn("repeat_hard", data["context"]["tags"])
        self.assertEqual(data["context"]["facts"]["hard_n"], 2)

    def test_firsts_are_firsts_on_record(self):
        self.record("landing", body="Mun", touchdown=3.0, alt=0)
        self.record("landing", body="Mun", touchdown=3.0, alt=0, player="p2", sid="s2")
        tier, cat, data = self.edition(self.record("landing", body="Mun", touchdown=3.0, alt=0))
        self.assertEqual(cat, "landing")
        self.assertNotIn("first_pilot_body", data["context"]["tags"])

    def test_shared_mission(self):
        with self.s.db:
            self.s.db.execute("INSERT INTO missions(started,kind) VALUES (?,?)", (self.t, "mun-landing"))
        one = self.record("landing", body="Mun", touchdown=3.0, alt=0)
        two = self.record("landing", body="Mun", touchdown=3.0, alt=0, player="p2", sid="s2")
        self.assertIn("mission_first", self.edition(one)[2]["context"]["tags"])
        self.assertEqual(self.edition(two)[:2], ("special", "mission_complete"))

    def test_return_from_orbit(self):
        self.record("launch")
        self.record("orbit")
        self.assertEqual(self.edition(self.record("splashdown", alt=0))[1], "splashdown_return")
        # The same name in another session did not orbit: no return.
        self.assertEqual(self.edition(self.record("landing", sid="s9", alt=0))[1], "landing")

    def test_a_name_is_not_a_vessel(self):
        self.record("launch")
        self.record("orbit")
        self.record("splashdown", alt=0)
        # Next evening, the same name: the paper may recall the name, not the vessel.
        self.t += 2 * HOUR
        data = self.edition(self.record("launch", sid="s2"))[2]
        self.assertNotIn("callback", data["context"]["tags"])
        self.assertIn("name_callback", data["context"]["tags"])
        # Reverted and launched again: the orbit belonged to the earlier vessel.
        self.record("orbit", sid="s2")
        self.record("launch", sid="s2")
        self.assertNotIn("returned", self.edition(self.record("landing", sid="s2", alt=0))[2]["context"]["tags"])
        # Without a launch on record nothing is known about the vessel.
        self.assertNotIn("callback", self.edition(self.record("orbit", sid="s3", body="Mun"))[2]["context"]["tags"])

    def test_a_vessel_id_is_a_vessel(self):
        self.record("launch", vessel_id="v1")
        self.record("orbit", vessel_id="v1")
        self.t += 2 * HOUR
        data = self.edition(self.record("landing", sid="s2", alt=0, vessel_id="v1"))[2]
        self.assertIn("returned", data["context"]["tags"])
        self.assertIn("callback", data["context"]["tags"])

    def test_columns_do_not_contradict_themselves(self):
        lib = self.s.press.lib
        frags = {f.id: f for f in lib.fragments}
        for i in range(40):
            self.t += HOUR
            self.record("launch", name=f"K{i}", sid=f"s{i}")
            self.record("orbit", name=f"K{i}", sid=f"s{i}", body="Mun" if i % 2 else "Kerbin")
            self.record("landing", name=f"K{i}", sid=f"s{i}", alt=0, touchdown=[None, 1.0, 9.0][i % 3])
        columns = 0
        for (raw,) in self.s.db.execute("SELECT data FROM editions WHERE tier!='folded'"):
            for voice in json.loads(raw)["picks"].values():
                for picks in voice.values():
                    said = set()
                    for slot, frag in picks.items():
                        if slot == "scenario":  # a whole story, checked in test_editorial
                            continue
                        self.assertFalse(clash(frags[frag].says, said), frags[frag].text)
                        said |= frags[frag].says
                    columns += 1
        self.assertGreater(columns, 40)

    def test_no_unqualified_praise_for_a_hard_landing(self):
        frags = {f.id: f for f in self.s.press.lib.fragments}
        with self.s.db:
            self.s.db.execute("INSERT INTO missions(started,kind) VALUES (?,?)", (self.t, "mun-landing"))
        self.record("landing", body="Mun", touchdown=3.0, alt=0)
        eid = self.record("landing", body="Mun", touchdown=20.0, alt=0, player="p2", sid="s2")
        tier, cat, data = self.edition(eid)
        self.assertEqual(cat, "mission_complete")
        for voice in data["picks"].values():
            for picks in voice.values():
                for slot, frag in picks.items():
                    if slot == "scenario":
                        continue
                    f = frags[frag]
                    self.assertFalse("congrats" in f.motifs and "hard" not in f.when, f.text)
        # A whole story about it names the hard touchdown, in both papers.
        for article in data["articles"]:
            if article.get("series") or data["context"].get("story"):
                self.assertIn("20,0", " ".join(article["paragraphs"]))
                self.assertIn("20.0", " ".join(article["en"]["paragraphs"]))

    def test_a_tie_needs_launches(self):
        self.record("orbit")
        self.record("orbit", player="p2", sid="s2")
        self.record("landing", alt=0)
        ctx = self.s.press.summary_context(self.s.db, 0, self.t)
        self.assertNotIn("tie", ctx["tags"])
        self.assertNotIn("lead_pilot", ctx["facts"])

    def test_summary_highlight_excludes_incidents_and_negative_storylines(self):
        safe = self.record("orbit", body="Mun")
        crash = self.record("crash")
        hard = self.record("landing", touchdown=8.0)
        colony = self.record("landing", body="Minmus", touchdown=1.0)
        self.assertTrue(all(self.edition(key) for key in (safe, crash, hard, colony)))
        with self.s.db:
            self.s.db.execute("UPDATE editions SET tier='special',score=1000 WHERE key IN (?,?)", (crash, hard))
            self.s.db.execute(
                "UPDATE editions SET tier='special',score=1000,data=json_set(data,'$.context.story.key','colony_return') WHERE key=?",
                (colony,),
            )
        ctx = self.s.press.summary_context(self.s.db, 0, self.t)
        issue = self.s.db.execute("SELECT issue FROM editions WHERE key=?", (safe,)).fetchone()[0]
        self.assertEqual(ctx["facts"]["prev_issue"], issue)
        with self.s.db:
            self.s.db.execute("UPDATE editions SET tier='news' WHERE key=?", (safe,))
        ctx = self.s.press.summary_context(self.s.db, 0, self.t)
        self.assertNotIn("has_feature", ctx["tags"])

    def test_routine_folds_into_the_summary(self):
        self.record("launch")
        for _ in range(6):
            self.record("launch", name="Rutyna")
        self.s.tick(self.t + QUIET_S)
        (official, times) = self.s.summaries()
        self.assertFalse(official["extras"] and official["extras"][0]["title"] == "Z kroniki wieczoru")
        digest = times["extras"][0]
        self.assertEqual(digest["title"], "Z kroniki wieczoru")
        self.assertIn("start", digest["text"])
        self.assertEqual(times["en"]["extras"][0]["title"], "Also in the Chronicle")

    def test_deorbits_wait_for_detection(self):
        eid = self.record("deorbit")
        self.assertIsNone(self.edition(eid))
        self.s.close()
        self.s = Store(self.path, names=NAMES, press=Press(NAMES, experimental=True))
        self.s.tick(self.t)
        self.assertEqual(self.edition(eid)[1], "deorbit")

    def test_columns_keep_the_contract(self):
        self.record("launch")
        self.record("orbit")
        self.record("landing", touchdown=9.0, alt=0)
        self.record("launch", name=None)
        history = self.s.history()
        for a in history["articles"]:
            Article.model_validate(a)
        issues = {a["issue"] for a in history["articles"]}
        for a in history["articles"]:
            for col in (a, a["en"]):
                self.assertTrue(col["paragraphs"])
                self.assertEqual([b["text"] for b in col["blocks"]], col["paragraphs"])
                for b in col["blocks"]:
                    if b["role"] == "quote":
                        self.assertTrue(b["speaker"])
                        self.assertFalse(any(n in b["text"] for n in NAMES.values()))
            self.assertEqual(len(a["paragraphs"]), len(a["en"]["paragraphs"]))
            self.assertTrue(set(a["refs"]) <= issues | set(range(1, a["issue"])))

    def test_a_failing_press_loses_no_event(self):
        with patch.object(Press, "compose", side_effect=RuntimeError("ink ran out")), self.assertLogs("pato.press"):
            eid = self.record("launch")
        self.assertEqual([e["id"] for e in self.s.history()["events"]], [eid])
        self.assertFalse(self.s.history()["articles"])
        # After a restart the missing edition is written, once.
        self.s.close()
        self.s = Store(self.path, names=NAMES)
        self.s.tick(self.t)
        self.s.tick(self.t)
        self.assertEqual(self.s.db.execute("SELECT count(*) FROM editions").fetchone()[0], 1)
        self.assertEqual(len(self.s.history()["articles"]), 2)

    def test_printed_issues_stay_printed(self):
        self.record("launch")
        self.record("orbit")
        before = self.s.history()
        self.s.close()
        other = Path(self.tmp.name) / "newsroom"
        shutil.copytree(Library().root, other)
        for f in other.glob("*/*.toml"):
            f.write_text(f.read_text("utf-8").replace("PATO", "PATO-2"), "utf-8")
        changed = Library(other)
        self.s = Store(self.path, names=NAMES, press=Press(NAMES, changed))
        self.s.tick(self.t)
        self.assertEqual(self.s.history(), before)
        new = self.record("landing", touchdown=4.0, alt=0)
        self.assertEqual(self.edition(new)[2]["articles"][0]["library"], changed.version)

    def test_summary_after_collectors_fall_silent(self):
        for kind in ("launch", "orbit", "landing"):
            self.record(kind, alt=0)
        # The game is still open: the collector keeps reporting, no summary.
        self.s.tick(self.t + QUIET_S - 1)
        self.assertFalse(self.s.summaries())
        self.s.tick(self.t + QUIET_S)
        self.s.tick(self.t + QUIET_S + 30)
        found = self.s.summaries()
        self.assertEqual(len({a["issue"] for a in found}), 1)
        for a in found:
            Article.model_validate(a)
            self.assertEqual(a["facts"]["counts"]["launch"], 1)
            self.assertIsNone(a["event_id"])
        _, times = found
        tally = next(x for x in times["extras"] if x["title"] == "Bilans pilotów")
        english = next(x for x in times["en"]["extras"] if x["title"] == "Pilot tally")
        self.assertEqual(tally["role"], "facts")
        self.assertIn("1 launch", english["text"])
        self.assertEqual(self.s.history()["summaries"], found)
        self.assertEqual(self.s.summaries(before=found[0]["issue"]), [])

    def test_old_events_keep_their_columns(self):
        self.record("launch")
        self.record("staging")
        with self.s.db:
            self.s.db.execute("DROP TABLE editions")
            self.s.db.execute("DROP TABLE press_usage")
            self.s.db.execute("DROP TABLE missions")
            self.s.db.execute("CREATE TABLE missions (id INTEGER PRIMARY KEY, started REAL NOT NULL, kind TEXT NOT NULL)")
            self.s.db.execute("PRAGMA user_version=3")
        self.s.close()
        self.s = Store(self.path, names=NAMES)
        (article, *rest) = self.s.history()["articles"]
        self.assertEqual(article["status"], "legacy")
        self.assertIn("Kaczor 3", " ".join(article["paragraphs"]))
        self.assertEqual(len(rest), 1)

    def test_summaries_endpoint(self):
        client = TestClient(make_app(demo_mode=True))
        with client:
            self.assertEqual(client.get("/api/v1/press/summaries?limit=5").status_code, 200)
            self.assertEqual(client.get("/api/v1/press/summaries?limit=500").status_code, 422)


if __name__ == "__main__":
    unittest.main()
