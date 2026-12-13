"""Media packs are local input. Public builds take only the curated web assets."""

import hashlib
from dataclasses import dataclass
from io import BytesIO
import json
import logging
from pathlib import Path
import re
from zipfile import ZipFile

from PIL import Image


FORMATS = {".webp": ("WEBP", "image/webp"), ".png": ("PNG", "image/png"),
           ".jpg": ("JPEG", "image/jpeg"), ".jpeg": ("JPEG", "image/jpeg")}
SLUG = re.compile(r"[a-z0-9][a-z0-9_-]{0,47}")
MAX_BYTES = 8_000_000
KINDS = {"public", "private", "screenshot"}
# Review each bundled pack's provenance before adding image and manifest hashes.
# Paths are relative to pato/web; include the pack's manifest.json as well.
PUBLIC_PACK_HASHES = {}
PUBLIC_PACK_FOLDER = "media/public/"
PUBLIC_WEB = {
    "duck.svg", "press/kerbin.jpg", *PUBLIC_PACK_HASHES,
    *(f"atlas/tex/{body}-{size}.webp"
      for body in ("bop", "dres", "duna", "eeloo", "eve", "gilly", "ike", "jool",
                   "kerbin", "laythe", "minmus", "moho", "mun", "pol", "star",
                   "tylo", "vall") for size in (128, 256, 512, 1024)),
}
IMAGE_EXTENSIONS = set(FORMATS) | {".svg", ".gif", ".avif", ".bmp", ".tif", ".tiff", ".ico"}
PUBLIC_HASHES = {
    "duck.svg": "fc6dcbb929d8ac0366106eaff98f5dc8d28a24be066f3275cc604f114524bca3",
    "press/kerbin.jpg": "65f0527c42ad919acbc201fa862460f09529c44f4ccd2191ee5e20a8452f398e",
}
TK_IMAGES = {
    "_internal/_tk_data/images/" + name + ".gif"
    for name in ("logo100", "logo64", "logoLarge", "logoMed", "pwrdLogo100",
                 "pwrdLogo150", "pwrdLogo175", "pwrdLogo200", "pwrdLogo75", "tai-ku")
}
LOG = logging.getLogger(__name__)


def external_directory(path):
    folder = Path(path).resolve()
    web = Path(__file__).with_name("web").resolve()
    if folder.is_relative_to(web) or any((parent / ".git").exists() for parent in (folder, *folder.parents)):
        raise ValueError("Media directories must be outside Git and the static web root")
    return folder


def image_path(name):
    return Path(name).suffix.casefold() in IMAGE_EXTENSIONS


# Files that hold a player's secrets, saved state or packed-up artwork. None of
# them belongs in the public page or in a release, whatever folder they sit in.
PRIVATE_SUFFIXES = {".pato", ".db", ".sqlite", ".b64"}
PRIVATE_NAMES = {".env", "launcher.dat", "pato.env"}


def private_path(name):
    path = Path(name)
    file = path.name.casefold()
    return (
        file in PRIVATE_NAMES
        or file.startswith(".env.") and file != ".env.example"
        or path.suffix.casefold() in PRIVATE_SUFFIXES
        or file.endswith((".db-wal", ".db-shm"))
        or path.as_posix().casefold().endswith("collector/config.json")
    )


def check_public_web(web):
    hashes = {**PUBLIC_HASHES, **PUBLIC_PACK_HASHES}
    atlas = web / "atlas/tex/manifest.json"
    if atlas.is_file():
        for entry in json.loads(atlas.read_text(encoding="utf-8"))["files"]:
            hashes["atlas/tex/" + entry["file"]] = entry["sha256"]
    for path in web.rglob("*"):
        if path.is_symlink() or path.is_junction():
            raise ValueError(f"Linked public web asset: {path.name}")
        name = path.relative_to(web).as_posix()
        if path.is_file() and private_path(name):
            raise ValueError(f"Private file in the public web folder: {name}")
        if path.is_file() and (image_path(path) or name.startswith(PUBLIC_PACK_FOLDER)):
            if name not in PUBLIC_WEB or hashlib.sha256(path.read_bytes()).hexdigest() != hashes.get(name):
                raise ValueError(f"Unapproved public web image: {name}")
    bundled = web / PUBLIC_PACK_FOLDER
    if bundled.is_dir():
        MediaPacks.load(bundled, public=True)


def check_release_zip(path):
    with ZipFile(path) as archive:
        for name in archive.namelist():
            if private_path(name):
                raise ValueError(f"Private file in the release: {name}")
            prefix = "_internal/pato/web/"
            if not (image_path(name) or name.startswith(prefix + PUBLIC_PACK_FOLDER)) or name in TK_IMAGES:
                continue
            expected = PUBLIC_PACK_HASHES.get(name[len(prefix):]) or PUBLIC_HASHES.get(name[len(prefix):])
            if not name.startswith(prefix) or name[len(prefix):] not in PUBLIC_WEB or (
                expected and hashlib.sha256(archive.read(name)).hexdigest() != expected
            ):
                raise ValueError(f"Unapproved release image: {name}")


@dataclass(frozen=True)
class Media:
    id: str
    path: Path
    kind: str
    categories: frozenset
    characters: frozenset
    locations: frozenset
    events: frozenset
    digest: str
    mime: str

    def bytes(self):
        try:
            with self.path.open("rb") as stream:
                data = stream.read(MAX_BYTES + 1)
        except OSError:
            return None
        return data if len(data) <= MAX_BYTES and hashlib.sha256(data).hexdigest() == self.digest else None


def tags(row, field):
    values = row.get(field, [])
    if not isinstance(values, list) or not all(isinstance(value, str) and value.strip() for value in values):
        raise ValueError(field)
    return frozenset(value.strip().casefold() for value in values)


def read_asset(root, pack, row):
    asset = row["id"]
    kind = row["kind"]
    status = row["distribution"]
    if not SLUG.fullmatch(asset) or kind not in KINDS:
        raise ValueError("Invalid asset ID or kind")
    expected = "approved" if kind == "public" else "restricted"
    provenance = row["provenance"]
    if status != expected or not provenance["source"].strip() or not provenance["credit"].strip():
        raise ValueError("Missing or incompatible rights information")
    if kind == "public" and not provenance["permission"].strip():
        raise ValueError("Public assets need a permission reference")
    file = (root / row["file"]).resolve(strict=True)
    file.relative_to(root)
    image_format, mime = FORMATS[file.suffix.casefold()]
    with file.open("rb") as stream:
        contents = stream.read(MAX_BYTES + 1)
    if len(contents) > MAX_BYTES:
        raise ValueError("Image too large")
    with Image.open(BytesIO(contents), formats=[image_format]) as image:
        if image.width * image.height > 8_000_000 or getattr(image, "n_frames", 1) != 1:
            raise ValueError("Expected a single frame of at most eight megapixels")
        image.verify()
    return Media(f"{pack}:{asset}", file, kind, tags(row, "categories"), tags(row, "characters"),
                 tags(row, "locations"), tags(row, "events"), hashlib.sha256(contents).hexdigest(), mime)


class MediaPacks:
    def __init__(self, directory=None, *, web=None):
        self.assets = {}
        if web is not None:
            public = web / PUBLIC_PACK_FOLDER
            if public.is_dir():
                check_public_web(web)
                self.assets.update(self.load(public, public=True))
        if not directory:
            return
        try:
            root = external_directory(directory)
            if not root.is_dir():
                raise ValueError("Missing media library")
        except (OSError, RuntimeError, ValueError):
            LOG.warning("PATO_MEDIA_DIR must be an existing directory outside a Git checkout")
            return
        for key, asset in self.load(root).items():
            self.assets.setdefault(key, asset)

    @staticmethod
    def load(root, *, public=False):
        try:
            folders = sorted(root.iterdir())
        except OSError:
            LOG.warning("Cannot list PATO media packs")
            return {}
        packs = {}
        for folder in folders:
            manifest = folder / "manifest.json"
            if folder.is_symlink() or folder.is_junction() or not manifest.is_file() or manifest.is_symlink():
                continue
            try:
                raw = json.loads(manifest.read_text(encoding="utf-8"))
                pack = raw["id"]
                if raw["version"] != 1 or not SLUG.fullmatch(pack) or folder.name != pack:
                    raise ValueError("Invalid pack ID or version")
                assets = {}
                for row in raw["assets"]:
                    media = read_asset(folder.resolve(), pack, row)
                    if public and (media.kind != "public" or not media.path.is_relative_to(folder)):
                        raise ValueError("Bundled packs require reviewed public artwork")
                    if media.id in assets:
                        raise ValueError("Duplicate asset ID")
                    assets[media.id] = media
                packs.update(assets)
            except (OSError, RuntimeError, TypeError, ValueError, KeyError, AttributeError, Image.DecompressionBombError):
                if public:
                    raise
                LOG.warning("Ignoring invalid PATO media pack: %s", folder.name)
        return packs

    def choose(self, db, category, facts):
        kind = (facts.get("type") or "").casefold()
        body = (facts.get("body") or "").casefold()
        # A file described as a screenshot is never picked as documentary
        # evidence for another event. The Chronicle has its own verified route.
        matches = []
        for asset in self.assets.values():
            if asset.kind == "screenshot" or (asset.locations and body not in asset.locations):
                continue
            category_match = category.casefold() in asset.categories
            event_match = kind in asset.events
            if (asset.categories or asset.events) and not (category_match or event_match):
                continue
            matches.append((asset, 4 * category_match + 2 * event_match + bool(asset.locations)))
        if not matches:
            return None
        recent = []
        for (raw,) in db.execute("SELECT data FROM editions WHERE tier!='folded' ORDER BY issue DESC LIMIT 12"):
            for article in json.loads(raw)["articles"][:1]:
                recent.append(article.get("media_id"))
        return min(matches, key=lambda match: (
            match[0].id in recent[:3], -match[1], recent.count(match[0].id), match[0].id
        ))[0]
