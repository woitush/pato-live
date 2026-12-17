"""Whole stories: running affairs, races, colonies and achievements."""

import json
from string import Formatter
import unittest

from pato import editorial
from pato.contracts import Article
from pato.editorial_stories import STORIES
from pato.press import HOUR

import test_press


DAY = 24 * HOUR


def story(data):
    return (data["context"].get("story") or {}).get("key")


class Stories(unittest.TestCase):
    tearDown = test_press.Desk.tearDown
    edition = test_press.Desk.edition

    def setUp(self):
        test_press.Desk.setUp(self)
        with self.s.db:
            # Achievements count from activation: here, from the start of the test.
            self.s.db.execute("UPDATE progression SET value=? WHERE key='activated'", (repr(float(self.t)),))

    def record(self, *args, **kwargs):
        """As the store records it: the event, then achievements, then the paper."""
        write, self.s.write_press = self.s.write_press, lambda: None
        try:
            eid = test_press.Desk.record(self, *args, **kwargs)
        finally:
            self.s.write_press = write
        self.s.update_achievements(self.t)
        self.s.write_press()
        return eid

    def article(self, eid, voice="The Kerbin Times"):
        data = self.edition(eid)[2]
        return next(a for a in data["articles"] if a["editorial_voice"] == voice)

    def test_every_story_reads_the_same_in_both_languages(self):
        known = {"ship", "pilot", "other_pilot", "body", "body_gen", "body_loc", "body_ins", "the_body",
                 "touchdown", "touchdown_unmeasured", "alt_km", "record_prev", "hard_n", "hard_n_ord", "hard_n_ord_n", "name_career_n",
                 "pilot_launches", "other_recent", "pilot_bodies", "series_days", "colony_days", "other_days",
                 "other_today", "colony_issue", "other_issue", "insurance_part", "insurance_roman", "colony_ship",
                 "colony_body", "colony_body_gen", "colony_body_loc", "colony_the_body", "badge_name", "badge_desc",
                 "badge_agency", "pilot_launches_many", "other_yesterday", "part", "part_roman", "prev_list", "first_ref", "last_ref"}
        for key, spec in STORIES.items():
            self.assertIn(spec["tier"], editorial.TIER_ORDER, key)
            voices = [(v, spec[v]) for v in ("official", "times") if v in spec]
            voices += [("official", part) for part in spec.get("official_by_part", [])]
            for voice, text in voices:
                pl, en = text["pl"], text["en"]
                self.assertEqual(len(pl), len(en), f"{key}/{voice}")
                for a, b in zip(pl, en):
                    a, b = ([a] if isinstance(a, str) else a), ([b] if isinstance(b, str) else b)
                    for text in a + b:
                        need, body = editorial._needs(text)
                        self.assertLessEqual(need, known, f"{key}: {text[:60]}")
                    # Optional beats are optional in both languages alike.
                    self.assertEqual({t.startswith("?") for t in a} == {True}, {t.startswith("?") for t in b} == {True}, key)

    def test_conference_prints_only_the_measured_or_unmeasured_account(self):
        for speed in (None, 5.0):
            facts = {"type": "splashdown", "body": "Kerbin", "ship": "Fixture", "pilot": "Riva", "touchdown": speed}
            for lang, missing in (("pl", "nie zmierzono"), ("en", "not measured")):
                for seed in range(10):
                    col = editorial.column(self.s.press, {"key": "conference"}, lang, "times", facts, {}, seed)
                    text = " ".join(col["paragraphs"])
                    self.assertEqual(missing in text, speed is None)
                    self.assertEqual(("m/s" in text), speed is not None)

    def test_mun_race_uses_a_single_article_and_capitalizes_the_headline(self):
        facts = {"type": "orbit", "body": "Mun", "ship": "Fixture", "pilot": "Riva",
                 "other_pilot": "Milo", "alt_m": 80000}
        used = {"s:race_lead:times:en:0:0": (1, 1)}
        col = editorial.column(self.s.press, {"key": "race_lead"}, "en", "times", facts, used, 0)
        self.assertTrue(col["satire"].startswith("The Mun:"))
        self.assertIn("The row for the Mun", " ".join(col["paragraphs"]))
        self.assertNotIn("the the ", " ".join(col["paragraphs"]).lower())

    def test_an_affair_runs_in_episodes_and_ends_on_a_calm_landing(self):
        eids = []
        for speed in (9.5, 14.0, 16.8):
            self.t += 4 * HOUR
            self.record("launch", name="Mewa")
            eids.append(self.record("landing", name="Mewa", body="Minmus", touchdown=speed, alt=0))
        keys = [story(self.edition(e)[2]) for e in eids]
        self.assertEqual(keys, ["insurance_1", "insurance_2", "insurance_3"])
        issues = [self.edition(e)[2]["articles"][0]["issue"] for e in eids]
        third = self.article(eids[2])
        self.assertEqual(third["series"]["part"], 3)
        self.assertEqual(third["series"]["refs"], issues[:2])
        self.assertEqual(third["refs"], issues[:2])
        self.assertEqual(third["format"], "investigation")
        text = " ".join(third["paragraphs"])
        self.assertIn("16,8 m/s", text)
        self.assertIn("3 starty na nazwisko Riva", text)
        self.assertIn(f"nr {issues[0]} i {issues[1]}", text)
        self.assertGreaterEqual(len(text.split()), 300)
        box = next(x for x in third["extras"] if x.get("role") == "facts")
        self.assertIn("16,8 m/s", box["text"])
        Article.model_validate(third)
        # Both papers: the agency answers the Times in its own column.
        official = self.article(eids[2], "PATO Official")
        self.assertEqual(official["series"]["part"], 3)
        # A boring landing ends the affair; the next hard one brings it back.
        self.t += 4 * HOUR
        calm = self.record("landing", name="Mewa", body="Minmus", touchdown=0.9, alt=0)
        self.assertEqual(story(self.edition(calm)[2]), "insurance_soft")
        self.assertTrue(self.article(calm)["series"]["closed"])
        self.t += 3 * DAY
        back = self.record("landing", name="Mewa", body="Minmus", touchdown=11.0, alt=0)
        self.assertEqual(story(self.edition(back)[2]), "insurance_return")
        self.assertIn("3 dniach", self.article(back)["satire"])
        # The other pilot's folder is a story of its own.
        other = self.record("landing", name="Kret", body="Mun", touchdown=12.0, alt=0, player="p2", sid="s2")
        data = self.edition(other)[2]
        self.assertEqual(story(data), "insurance_1")
        self.assertEqual(data["context"]["story"]["series"], "insurance:p2")

    def test_a_reverted_episode_leaves_the_numbering(self):
        self.t += 4 * HOUR
        self.record("landing", name="Mewa", touchdown=9.5, alt=0, attempt_id="a1")
        self.s.revert("p1", "a1")
        self.t += 4 * HOUR
        eid = self.record("landing", name="Mewa", touchdown=9.5, alt=0)
        self.assertEqual(story(self.edition(eid)[2]), "insurance_1")

    def test_the_paper_writes_about_an_achievement(self):
        for i in range(9):
            self.t += HOUR
            self.record("launch", name=f"Probe {i}", sid=f"s{i}")
        self.t += HOUR
        eid = self.record("launch", name="Probe 10", sid="s10")
        data = self.edition(eid)[2]
        self.assertEqual(story(data), "hammer")
        times = self.article(eid)
        self.assertIn("Duży Młotek I", times["satire"])
        self.assertIn("Duży Młotek I", next(x for x in times["extras"] if x.get("role") == "facts")["text"])

    def test_the_joint_mission_and_the_race(self):
        with self.s.db:
            self.s.db.execute("INSERT INTO missions(started,kind) VALUES (?,?)", (self.t, "mun-landing"))
        self.record("orbit", name="Kaczor", body="Mun", alt=30000)
        second = self.record("orbit", name="Kret", body="Mun", alt=40000, player="p2", sid="s2")
        self.assertEqual(story(self.edition(second)[2]), "race_catchup_orbit")
        self.record("landing", name="Kaczor", body="Mun", touchdown=3.0, alt=0)
        done = self.record("landing", name="Kret", body="Mun", touchdown=3.0, alt=0, player="p2", sid="s2")
        data = self.edition(done)[2]
        self.assertEqual(story(data), "mission")
        official = self.article(done, "PATO Official")
        self.assertTrue(any(x["format"] == "ad" and "PATO TRAVEL" in x["title"] for x in official["extras"]))
        self.assertIn("Riva", " ".join(official["paragraphs"]))
        self.assertIn("Milo", " ".join(official["paragraphs"]))

    def test_a_silent_lander_becomes_a_colony_until_it_leaves(self):
        self.record("landing", name="Duna Dream", body="Duna", touchdown=4.0, alt=0)
        self.t += 9 * DAY
        eid = self.record("launch", name="Kaczor", sid="s2")
        data = self.edition(eid)[2]
        self.assertEqual(story(data), "colony")
        self.assertEqual(data["context"]["facts"]["colony_days"], 9)
        self.assertIn("nie mamy zapisu kolejnego startu", " ".join(self.article(eid)["paragraphs"]))
        self.t += DAY
        gone = self.record("launch", name="Duna Dream", body="Duna", sid="s3", alt=100)
        self.assertEqual(story(self.edition(gone)[2]), "colony_end")
        self.t += DAY
        later = self.record("launch", name="Kaczor", sid="s4")
        self.assertNotEqual(story(self.edition(later)[2]), "colony")

    def test_a_lander_seen_again_without_its_id_is_no_colony(self):
        self.record("landing", name="Duna Dream", body="Duna", touchdown=4.0, alt=0, vessel_id="lander-1")
        self.t += DAY
        # The next launch came without the add-on's identity, under the same name.
        self.record("launch", name="Duna Dream", body="Duna", sid="s3", alt=100)
        self.t += 9 * DAY
        eid = self.record("launch", name="Kaczor", sid="s2")
        self.assertNotIn(story(self.edition(eid)[2]), ("colony", "colony_end"))


if __name__ == "__main__":
    unittest.main()
