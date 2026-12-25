"""The cover of a first Mun expedition: an exact request, an honest fallback."""

import json
from pathlib import Path
import tempfile
import unittest

from pato import editorial_cover as cover
from pato.photos import PHOTO_KINDS, Photos

FACTS = {"ship": "Kaczor {3}", "pilot": "Riva", "body": "Mun"}


class Cover(unittest.TestCase):
    def test_each_milestone_has_its_own_exact_brief(self):
        briefs = {key: cover.brief(key, FACTS) for key in cover.STEPS}
        self.assertEqual({b["step"] for b in briefs.values()}, {"flyby", "orbit", "landing"})
        shots = {b["shot"]["pl"] for b in briefs.values()} | {b["shot"]["en"] for b in briefs.values()}
        self.assertEqual(len(shots), 6)
        for brief in briefs.values():
            json.dumps(brief)  # stored with the story as plain data
            self.assertEqual((brief["body"], brief["ship"], brief["pilot"]), ("Mun", "Kaczor {3}", "Riva"))
            self.assertEqual((brief["orientation"], brief["aspect"]), ("landscape", "16:9"))
            for lang in ("pl", "en"):
                self.assertIn("Kaczor {3}", brief["shot"][lang])
                self.assertTrue(brief["moment"][lang] and brief["must_not"][lang] and brief["open"][lang])
            self.assertEqual(brief["sources"][-2:], ["illustration", "typographic"])
        # A brief exists only for these stories and only for a named vessel.
        self.assertIsNone(cover.brief("first_world", FACTS))
        self.assertIsNone(cover.brief("mun_landing", {"pilot": "Riva"}))

    def test_the_authentic_frame_is_preferred_only_where_the_addon_takes_one(self):
        for key, step in cover.STEPS.items():
            brief = cover.brief(key, FACTS)
            self.assertEqual("event_frame" in brief["sources"], step in PHOTO_KINDS, key)
        self.assertEqual(cover.FRAMED, PHOTO_KINDS & set(cover.STEPS.values()))
        landing = cover.brief("mun_landing", FACTS)
        shown = cover.resolve(landing, frame=True, illustration="pack:mun")
        self.assertEqual((shown["source"], shown["authentic"], shown["media_id"]), ("event_frame", True, None))
        self.assertIn("Kaczor {3}", shown["caption"]["pl"])
        # A flyby has no frame of its own, whatever the caller believes.
        flyby = cover.resolve(cover.brief("mun_flyby", FACTS), frame=True, illustration="pack:mun")
        self.assertEqual((flyby["source"], flyby["authentic"], flyby["media_id"]), ("illustration", False, "pack:mun"))

    def test_without_a_frame_the_cover_never_claims_a_photograph(self):
        landing = cover.brief("mun_landing", FACTS)
        drawn = cover.resolve(landing, frame=False, illustration="pack:mun")
        bare = cover.resolve(landing)
        self.assertEqual((drawn["source"], drawn["media_id"]), ("illustration", "pack:mun"))
        self.assertEqual((bare["source"], bare["media_id"]), ("typographic", None))
        for shown in (drawn, bare):
            self.assertFalse(shown["authentic"])
            self.assertIn("Kadru z tego zdarzenia redakcja nie ma", shown["caption"]["pl"])
            self.assertIn("no frame of this event", shown["caption"]["en"])
            for text in shown["caption"].values():
                self.assertNotIn("Kadr z gry", text)
                self.assertNotIn("In-game frame", text)
                self.assertNotIn("fotograf", text.lower())
                self.assertNotIn("photograph", text.lower())
        self.assertIsNone(cover.resolve(None, frame=True))

    def test_a_frame_counts_only_when_it_is_this_events_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            photos = Photos(Path(tmp) / "photos")
            article = {"event_id": "p1.s1.7.landing", "media_id": "pack:mun"}
            landing = cover.brief("mun_landing", FACTS)
            self.assertFalse(cover.frame_on_disk(photos, article["event_id"]))
            self.assertEqual(cover.for_article(landing, article, photos)["source"], "illustration")
            self.assertEqual(cover.for_article(landing, {"event_id": article["event_id"]}, photos)["source"], "typographic")
            photos.directory.mkdir(parents=True)
            photos.path("p1.s1.6.orbit").write_bytes(b"another event")
            self.assertEqual(cover.for_article(landing, article, photos)["source"], "illustration")
            photos.path(article["event_id"]).write_bytes(b"this event")
            self.assertEqual(cover.for_article(landing, article, photos)["source"], "event_frame")
            self.assertEqual(cover.for_article(landing, article)["source"], "illustration")
        self.assertFalse(cover.frame_on_disk(None, "p1.s1.7.landing"))

    def test_no_brief_asks_for_vector_art(self):
        for key in cover.STEPS:
            brief = cover.brief(key, FACTS)
            text = json.dumps(brief, ensure_ascii=False).lower()
            self.assertNotIn(".svg", text)
            self.assertIn("grafika wektorowa", " ".join(brief["must_not"]["pl"]))


if __name__ == "__main__":
    unittest.main()
