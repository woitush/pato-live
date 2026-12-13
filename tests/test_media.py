import base64
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from fastapi.testclient import TestClient
from PIL import Image

from pato.app import make_app
from pato.demo import frame
from pato.media import MediaPacks, check_public_web, check_release_zip
from pato.press import Press
from pato.store import Store
from tools.export_demo import build


def make_pack(root):
    folder = root / "example"
    folder.mkdir(parents=True)
    records = []
    for asset, extension, fmt, kind, color in (
        ("a", "webp", "WEBP", "private", "crimson"),
        ("b", "png", "PNG", "public", "orange"),
        ("c", "jpeg", "JPEG", "screenshot", "black"),
    ):
        file = f"{asset}.{extension}"
        Image.new("RGB", (37, 19), color).save(folder / file, fmt)
        records.append(dict(
            id=asset, file=file, kind=kind,
            distribution="approved" if kind == "public" else "restricted",
            events=["launch", "landing", "orbit"], categories=[], characters=[],
            locations=["Kerbin"], provenance=dict(source="fixture", credit="tests", permission="fixture"),
        ))
    manifest = folder / "manifest.json"
    manifest.write_text(json.dumps(dict(version=1, id="example", assets=records)), encoding="utf-8")
    return folder


class TestMediaPacks(unittest.TestCase):
    def test_assignment_survives_restart_and_serving_requires_viewer(self):
        keys = {f"{p}_{role}": (p + role) * 32 for p in ("p1", "p2") for role in ("view", "ingest")}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = make_pack(root / "media")
            packs = MediaPacks(root / "media")
            self.assertEqual(len(packs.assets), 3)
            db = root / "flight.db"
            store = Store(db, stock=True, press=Press({"p1": "One", "p2": "Two"}, media=packs))
            for tick in range(120):
                frame(store, tick, 1796745600)
            articles = [a for a in store.history()["articles"] if a.get("media_id")]
            store.close()
            self.assertEqual({a["media_id"] for a in articles}, {"example:a", "example:b"})
            private = next(a for a in articles if a["media_id"] == "example:a")
            path = f"/api/v1/press/media/{private['media_id']}/{private['media_digest']}"
            viewer = ("p1", keys["p1_view"])
            with TestClient(make_app(db_path=db, media_dir=root / "media", secrets=keys)) as client:
                self.assertEqual(client.get(path).status_code, 401)
                self.assertEqual(client.get(path, auth=viewer).headers["content-type"], "image/webp")
                snapshot = packs.assets["example:c"]
                self.assertEqual(client.get(f"/api/v1/press/media/{snapshot.id}/{snapshot.digest}", auth=viewer).status_code, 404)
                (folder / "a.webp").unlink()
                self.assertEqual(client.get(path, auth=viewer).status_code, 404)
                history = client.get("/api/v1/events", auth=viewer).json()["articles"]
                self.assertTrue(any(a.get("media_digest") == private["media_digest"] for a in history))

    def test_public_demo_has_no_pack_ids_or_bytes_and_release_rejects_leaks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = make_pack(root / "media")
            with patch.dict(os.environ, {"PATO_MEDIA_DIR": str(root / "media")}):
                out = root / "demo.html"
                build(out)
            data = out.read_bytes()
            for file in ("a.webp", "b.png", "c.jpeg"):
                self.assertNotIn(base64.b64encode((folder / file).read_bytes()), data)
            self.assertNotIn(b"example:a", data)
            web = root / "web"
            web.mkdir()
            (web / "private.png").write_bytes((folder / "b.png").read_bytes())
            with self.assertRaises(ValueError):
                check_public_web(web)
            release = root / "release.zip"
            with ZipFile(release, "w") as archive:
                archive.write(folder / "a.webp", "_internal/pato/web/press/private.webp")
            with self.assertRaises(ValueError):
                check_release_zip(release)
            with ZipFile(release, "w") as archive:
                archive.write(Path(__file__).resolve().parents[1] / "pato/web/press/kerbin.jpg", "_internal/pato/web/press/kerbin.jpg")
                archive.writestr("PATO.exe", b"fixture")
            check_release_zip(release)
            for leak in (".env", "pilot.pato", "_internal/pato/web/pato.db", "launcher.dat",
                         "_internal/collector/config.json", "art.b64"):
                with ZipFile(release, "w") as archive:
                    archive.writestr("PATO.exe", b"fixture")
                    archive.writestr(leak, b"fixture")
                with self.assertRaises(ValueError, msg=leak):
                    check_release_zip(release)
            (web / "private.png").unlink()
            check_public_web(web)
            (web / "pilot.pato").write_bytes(b"fixture")
            with self.assertRaises(ValueError):
                check_public_web(web)

    def test_bundled_pack_needs_matching_public_provenance_and_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            web = Path(tmp)
            folder = make_pack(web / "media/public")
            manifest = folder / "manifest.json"
            raw = json.loads(manifest.read_bytes())
            raw["assets"] = [raw["assets"][1]]
            manifest.write_text(json.dumps(raw), encoding="utf-8")
            (folder / "a.webp").unlink()
            (folder / "c.jpeg").unlink()
            files = {path.relative_to(web).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                     for path in (manifest, folder / "b.png")}
            with patch.dict("pato.media.PUBLIC_PACK_HASHES", files), patch("pato.media.PUBLIC_WEB", set(files)):
                self.assertIn("example:b", MediaPacks(web=web).assets)
                (folder / "b.png").write_bytes(b"changed")
                with self.assertRaises(ValueError):
                    MediaPacks(web=web)

    def test_rejects_escaping_and_mislabeled_packs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = make_pack(root)
            manifest = folder / "manifest.json"
            data = json.loads(manifest.read_bytes())
            data["assets"][0]["file"] = "../outside.webp"
            (root / "outside.webp").write_bytes((folder / "a.webp").read_bytes())
            manifest.write_text(json.dumps(data), encoding="utf-8")
            self.assertFalse(MediaPacks(root).assets)
            data["assets"][0]["file"] = "a.webp"
            data["assets"][0]["distribution"] = "approved"
            manifest.write_text(json.dumps(data), encoding="utf-8")
            self.assertFalse(MediaPacks(root).assets)


def tagged_pack(root, rows):
    """A private pack whose assets carry the given editorial tags."""
    folder = root / "tags"
    folder.mkdir(parents=True)
    records = []
    for n, row in enumerate(rows):
        file = f"{row['id']}.png"
        Image.new("RGB", (16, 9), (n * 9 % 255, 80, 120)).save(folder / file, "PNG")
        records.append(dict(file=file, kind="private", distribution="restricted", characters=[],
                            provenance=dict(source="fixture", credit="tests"), **{
                                k: [] for k in ("events", "categories", "locations")} | row))
    (folder / "manifest.json").write_text(json.dumps(dict(version=1, id="tags", assets=records)), encoding="utf-8")


class TestEditorialChoice(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def packs(self, rows):
        tagged_pack(self.root / "media", rows)
        return MediaPacks(self.root / "media")

    def store(self, packs=None):
        store = Store(self.root / "flight.db", stock=True, press=Press({"p1": "One", "p2": "Two"}, media=packs))
        self.addCleanup(store.close)
        return store

    def test_never_shows_another_body_mission_or_character(self):
        from pato.media import MediaRequest
        packs = self.packs([
            dict(id="mun-flag", events=["landing"], locations=["Mun"], moods=["triumph", "routine"]),
            dict(id="duna-1-crew", events=["landing"], missions=["Duna-1"], moods=["triumph"]),
            dict(id="wreck", events=["landing", "crash"], moods=["mishap", "disaster"]),
            dict(id="field", events=["landing"], moods=["routine", "homecoming"]),
        ])
        db = self.store().db
        pick = lambda **kw: [m.id.split(":")[1] for m in packs.pick(db, MediaRequest(kind="landing", **kw), 4)]
        self.assertEqual(set(pick(category="landing", bodies={"Minmus"})), {"field"})
        self.assertIn("mun-flag", pick(category="landing", bodies={"Mun"}))
        self.assertIn("duna-1-crew", pick(category="landing_first", bodies={"Duna"}, ship="Duna 1",
                                          moods={"triumph"}))
        self.assertNotIn("duna-1-crew", pick(category="landing_first", bodies={"Duna"}, ship="Kaczor",
                                             moods={"triumph"}))
        hard = pick(category="landing_hard", bodies={"Mun"}, moods={"mishap"})
        self.assertEqual(hard, ["wreck"])

    def test_columns_get_their_own_pictures_and_satire_needs_its_subject(self):
        from pato.media import MediaRequest
        packs = self.packs([
            dict(id="hq", events=["launch"], voices=["official"]),
            dict(id="panic", events=["launch"], voices=["times"]),
            dict(id="insurer", roles=["ad", "figure"], topics=["insurance", "ads"], institutions=["insurer"]),
        ])
        db = self.store().db
        for voice, expected in (("official", "hq"), ("times", "panic")):
            found = packs.pick(db, MediaRequest(kind="launch", category="launch", voice=voice), 3)
            self.assertEqual([m.id for m in found], [f"tags:{expected}"])
        report = MediaRequest(kind="launch", category="launch", institutions={"insurer"}, voice="times")
        self.assertNotIn("tags:insurer", [m.id for m in packs.pick(db, report, 3)])
        report.focus = "satire"
        self.assertIn("tags:insurer", [m.id for m in packs.pick(db, report, 3)])
        self.assertEqual(report.lead, "illustration")
        ad = MediaRequest(kind="launch", category="launch", role="ad", topics={"ads", "advertising"})
        self.assertEqual(packs.pick(db, ad), [])
        ad.topics = frozenset({"insurance"})
        self.assertEqual([m.id for m in packs.pick(db, ad)], ["tags:insurer"])

    def test_editions_rotate_pictures_and_never_repeat_one_back_to_back(self):
        packs = self.packs([dict(id=f"pad-{n}", events=["launch", "orbit", "landing"], group="pad" if n < 2 else "")
                            for n in range(5)])
        store = self.store(packs)
        for tick in range(240):
            frame(store, tick, 1796745600)
        editions = [json.loads(d) for (d,) in store.db.execute(
            "SELECT data FROM editions WHERE tier!='folded' ORDER BY issue")]
        shown = [set(e.get("media", [])) for e in editions]
        flights = [s for e, s in zip(editions, shown) if e["context"]["facts"]["type"] in ("launch", "orbit", "landing")]
        self.assertTrue(flights and all(flights))
        self.assertFalse([n for n, (a, b) in enumerate(zip(shown, shown[1:])) if a & b])
        for edition in editions:
            columns = edition["articles"]
            ids = [a["media_id"] for a in columns if a.get("media_id")]
            self.assertEqual(len(ids), len(set(ids)), "two columns of one edition share a picture")
            self.assertTrue(all(a["media_lead"] in ("photo", "illustration") for a in columns))
            self.assertLessEqual(len({i for i in ids if i.startswith("tags:pad-") and int(i[-1]) < 2}), 1)
        self.assertEqual(len(set().union(*shown)), 5)
