"""The press photo archive: ingest, rights and the reference choice."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

try:
    from PIL import Image
except ImportError:  # the archive tool is optional; the server does not need Pillow
    Image = None

import photo_archive as pa  # noqa: E402


def picture(path, colour, size=(2000, 1000)):
    img = Image.new("RGB", size, colour)
    for x in range(0, size[0], 50):  # some structure, so near-duplicate hashing has work
        for y in range(size[1] // 3):
            img.putpixel((x, y), (255 - colour[0], 255 - colour[1], 255 - colour[2]))
    img.save(path)


@unittest.skipIf(Image is None, "Pillow is not installed")
class ArchiveTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        root = Path(self.tmp.name)
        self.src, self.root = root / "in", root / "archive"
        self.src.mkdir()
        picture(self.src / "Launch Day.png", (200, 120, 40))
        picture(self.src / "Press.png", (20, 40, 90))

    def tearDown(self):
        self.tmp.cleanup()

    def scan(self):
        arch = pa.Archive(self.root)
        added, known, failed = arch.scan(self.src)
        return arch, added, known, failed

    def test_ingest_keeps_the_input_and_sizes_the_copies(self):
        before = {p.name: p.read_bytes() for p in self.src.iterdir()}
        arch, added, known, failed = self.scan()
        m = arch.build()
        self.assertEqual((len(added), known, failed), (2, 0, []))
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.src.iterdir()})
        for a in m["assets"]:
            self.assertLessEqual(a["files"]["web"]["width"], 1600)
            self.assertLessEqual(a["files"]["thumb"]["width"], 800)
            self.assertEqual(a["files"]["web"]["height"], a["files"]["web"]["width"] // 2)
            self.assertEqual(a["rights"]["status"], "RIGHTS_UNVERIFIED")
            self.assertEqual(a["review"], "pending")
            self.assertTrue((self.root / a["files"]["original"]["path"]).exists())

    def test_a_rescan_skips_known_files_and_ids_follow_the_content(self):
        _, first, _, _ = self.scan()
        (self.src / "copy.png").write_bytes((self.src / "Press.png").read_bytes())
        arch, added, known, _ = self.scan()
        self.assertEqual((added, known), ([], 3))
        m = arch.build()
        self.assertEqual(sorted(first), [a["id"] for a in m["assets"]])
        press = next(a for a in m["assets"] if "Press.png" in a["origin"]["source_files"])
        self.assertEqual(sorted(press["origin"]["source_files"]), ["Press.png", "copy.png"])

    def test_a_slug_renames_files_but_not_the_id(self):
        arch, added, _, _ = self.scan()
        aid = added[0]
        (self.root / "catalog").mkdir(parents=True, exist_ok=True)
        (self.root / "catalog" / "catalog.json").write_text(json.dumps({aid: {"slug": "Nowa Nazwa"}}), "utf-8")
        m = pa.Archive(self.root).build()
        a = next(a for a in m["assets"] if a["id"] == aid)
        self.assertTrue(a["files"]["web"]["path"].endswith(f"{aid}--nowa-nazwa.webp"))
        self.assertTrue((self.root / a["files"]["web"]["path"]).exists())

    def catalogued(self, entries):
        arch, added, _, _ = self.scan()
        launch, press = sorted(added, key=lambda i: arch.state[i]["sources"][0])
        (self.root / "catalog").mkdir(parents=True, exist_ok=True)
        (self.root / "catalog" / "catalog.json").write_text(
            json.dumps(entries(launch, press)), "utf-8")
        return pa.Archive(self.root).build(), launch, press

    def test_the_choice_respects_rights_incidents_and_paper(self):
        def entries(launch, press):
            base = {"description": "x", "rights": {"status": "PRIVATE_ONLY"}}
            return {
                launch: dict(base, categories=["launch", "headquarters"], fit={"official": 3, "times": 1}),
                press: dict(base, categories=["press_conference", "crash"], depicts_incident=True,
                            incident="crash", fit={"official": 0, "times": 3}),
            }

        m, launch, press = self.catalogued(entries)
        private = ("PUBLIC_APPROVED", "PRIVATE_ONLY")
        self.assertIsNone(pa.select(m, "launch", "official"))  # nothing public yet
        self.assertEqual(pa.select(m, "launch", "official", allow=private)["id"], launch)
        self.assertEqual(pa.select(m, "summary", "times", allow=private)["id"], launch)
        # The wreck never illustrates an ordinary event, nor any incident before it is switched on.
        self.assertIsNone(pa.select(m, "landing_hard", "times", allow=private))
        self.assertIsNone(pa.select(m, "crash", "times", allow=private))
        self.assertEqual(pa.select(m, "crash", "times", allow=private, experimental=True)["id"], press)
        self.assertIsNone(pa.select(m, "deorbit", "times", allow=private, experimental=True))
        self.assertIsNone(pa.select(m, "crash", "official", allow=private, experimental=True))

    def test_a_body_in_the_picture_must_match(self):
        def entries(launch, press):
            return {launch: {"description": "x", "categories": ["landing"], "bodies": ["Mun"],
                             "rights": {"status": "PUBLIC_APPROVED"}}}

        m, launch, _ = self.catalogued(entries)
        self.assertEqual(pa.select(m, "landing", "times", body="Mun")["id"], launch)
        self.assertIsNone(pa.select(m, "landing", "times", body="Duna"))

    def test_export_takes_only_public_pictures_without_game_assets(self):
        def entries(launch, press):
            return {
                launch: {"description": "x", "categories": ["launch"], "rights": {"status": "PUBLIC_APPROVED"}},
                press: {"description": "x", "categories": ["launch"],
                        "rights": {"status": "PRIVATE_ONLY", "ksp_ip": ["Kerbals"]}},
            }

        m, launch, press = self.catalogued(entries)
        out = Path(self.tmp.name) / "public"
        self.assertEqual(pa.export(m, self.root, out), 1)
        public = json.loads((out / "manifest.json").read_text("utf-8"))
        self.assertEqual([a["id"] for a in public["assets"]], [launch])
        self.assertNotIn("original", public["assets"][0]["files"])
        self.assertFalse(any(press in p.name for p in out.rglob("*")))

    def public_and_private(self, launch_entry=None):
        def entries(launch, press):
            return {
                launch: dict({"description": "x", "categories": ["launch"], "rights": {"status": "PUBLIC_APPROVED"}},
                             **(launch_entry or {})),
                press: {"description": "x", "categories": ["launch"], "rights": {"status": "PRIVATE_ONLY"}},
            }

        return self.catalogued(entries)

    def test_a_demoted_picture_leaves_the_export(self):
        m, launch, _ = self.public_and_private()
        out = Path(self.tmp.name) / "public"
        self.assertEqual(pa.export(m, self.root, out), 1)
        self.assertTrue(any(launch in p.name for p in out.rglob("*.webp")))
        catalog = json.loads((self.root / "catalog" / "catalog.json").read_text("utf-8"))
        catalog[launch]["rights"]["status"] = "PRIVATE_ONLY"
        (self.root / "catalog" / "catalog.json").write_text(json.dumps(catalog), "utf-8")
        m = pa.Archive(self.root).build()
        self.assertEqual(pa.export(m, self.root, out), 0)
        self.assertEqual([p.name for p in out.rglob("*") if p.is_file()], ["manifest.json"])
        self.assertEqual(json.loads((out / "manifest.json").read_text("utf-8"))["assets"], [])
        # Nothing of the old export or the build is left beside it.
        self.assertEqual(sorted(p.name for p in out.parent.iterdir()), ["archive", "in", "public"])

    def test_the_public_manifest_names_only_allowed_fields(self):
        m, launch, press = self.public_and_private({
            "notes": "tajna uwaga", "variant_of": None,
            "origin": {"statement": "prywatna deklaracja", "author": "Autor", "license": "CC-BY-4.0"},
            "rights": {"status": "PUBLIC_APPROVED", "reason": "prywatne uzasadnienie"},
        })
        a = next(a for a in m["assets"] if a["id"] == launch)
        a["similar_to"], a["variant_of"] = [press], press
        out = Path(self.tmp.name) / "public"
        pa.export(m, self.root, out)
        text = (out / "manifest.json").read_text("utf-8")
        for secret in ("tajna uwaga", "prywatna deklaracja", "prywatne uzasadnienie", "Launch Day", press,
                       "source_files", "ingested_at", "original"):
            self.assertNotIn(secret, text)
        public = json.loads(text)["assets"][0]
        self.assertEqual(set(public), set(pa.PUBLIC_ASSET) | {"origin", "rights", "variant_of", "similar_to", "files"})
        self.assertEqual(set(public["origin"]), set(pa.PUBLIC_ORIGIN))
        self.assertEqual(set(public["rights"]), set(pa.PUBLIC_RIGHTS))
        self.assertEqual((public["similar_to"], public["variant_of"]), ([], None))
        self.assertEqual((public["origin"]["author"], public["origin"]["license"]), ("Autor", "CC-BY-4.0"))
        self.assertEqual(set(public["files"]), {"web", "thumb"})
        # select() still works on the public manifest.
        self.assertEqual(pa.select(json.loads(text), "launch", "official")["id"], launch)

    def test_export_paths_must_stay_inside_and_match_the_picture(self):
        m, launch, press = self.public_and_private()
        out = Path(self.tmp.name) / "public"
        a = next(a for a in m["assets"] if a["id"] == launch)
        good = a["files"]["web"]["path"]
        outside = Path(self.tmp.name) / "secret.webp"
        outside.write_bytes(b"x")
        for bad in ("../secret.webp", "web/../../secret.webp", str(outside), "web/" + press + "--x.webp",
                    "thumb/" + Path(good).name, "web/" + launch + "--x.png"):
            a["files"]["web"]["path"] = bad
            with self.assertRaises(ValueError, msg=bad):
                pa.export(m, self.root, out)
            self.assertFalse(out.exists(), bad)
        self.assertEqual(sorted(p.name for p in out.parent.iterdir()), ["archive", "in", "secret.webp"])
        a["files"]["web"]["path"] = good
        with self.assertRaises(ValueError):  # never into the archive itself
            pa.export(m, self.root, self.root / "public")
        with self.assertRaises(ValueError):  # never over a folder of other files
            (out / "notes").mkdir(parents=True)
            pa.export(m, self.root, out)
        self.assertTrue((out / "notes").is_dir())

    def test_the_gallery_escapes_humor(self):
        arch, _, _, _ = self.scan()
        arch.build()
        page = (self.root / "galeria.html").read_text("utf-8")
        self.assertIn('row("Humor (0–3)", esc(i.humor ?? ""))', page)
        self.assertNotIn('row("Humor (0–3)", i.humor', page)

    def test_problems_name_unsafe_rights(self):
        def entries(launch, press):
            return {launch: {"description": "x", "categories": ["launch", "bogus"],
                             "rights": {"status": "PUBLIC_APPROVED", "ksp_ip": ["Kerbals"]}}}

        m, _, _ = self.catalogued(entries)
        text = "\n".join(m["problems"])
        self.assertIn("nieznana kategoria bogus", text)
        self.assertIn("PUBLIC_APPROVED, a zawiera elementy KSP", text)
        self.assertIn("czeka na opis", text)  # the second picture

    def test_the_gallery_carries_the_manifest(self):
        arch, _, _, _ = self.scan()
        arch.build()
        page = (self.root / "galeria.html").read_text("utf-8")
        self.assertNotIn("/*DATA*/null", page)
        self.assertIn('"schema": "pato-photo-archive/1"', page)
        self.assertTrue((self.root / "ASSET_RIGHTS.md").exists())
        self.assertTrue((self.root / "reports" / "POKRYCIE.md").exists())


if __name__ == "__main__":
    unittest.main()
