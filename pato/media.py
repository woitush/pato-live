"""Media packs are local input. Public builds take only the curated web assets."""

import hashlib
from dataclasses import dataclass
from hashlib import blake2b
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
# The launcher's own icons (launcher/assets, drawn by tools/make_launcher_icon.py).
LAUNCHER_IMAGES = {
    "_internal/assets/pato.ico": "54e4e75fccce33b30ffdba22294e735ea0d1682ed3127e8835edada98fb1af9a",
    "_internal/assets/pato-16.png": "4032fa721dc4e40240c694689f7c4396df060319325405669ec8ecf386146ac2",
    "_internal/assets/pato-24.png": "666856f2a1ea5719e4aa228e76428315d85ba19731c30ed59f6c0cc5b612e0ed",
    "_internal/assets/pato-32.png": "181fbdc74056a245854492254fbd1fa1a086bae78c62a94d489cd46d6859eb66",
    "_internal/assets/pato-48.png": "dbdd0bfbf28de1f0ede898f9a0f9d67cdd518481100c47e7a24f3b73e3deb34c",
    "_internal/assets/pato-64.png": "409b4eeaada1c71b2f30a3a759a6989d19f88afb4c8387661da289a3ede98811",
    "_internal/assets/pato-128.png": "57b81c35228dac5d33f1a1e7e163e08e52240c913a7e861a017bf5d84db0cac3",
    "_internal/assets/pato-256.png": "50501e2c8b87d21517fb271192184e0417b6a41e6801b68657f7b267c8125926",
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
            if name in LAUNCHER_IMAGES:
                if hashlib.sha256(archive.read(name)).hexdigest() != LAUNCHER_IMAGES[name]:
                    raise ValueError(f"Unapproved release image: {name}")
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
    # Optional editorial tags. An empty set leaves the asset open on that axis.
    moods: frozenset = frozenset()
    voices: frozenset = frozenset()
    topics: frozenset = frozenset()
    institutions: frozenset = frozenset()
    missions: frozenset = frozenset()
    roles: frozenset = frozenset({"figure"})
    group: str = ""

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
    moods, voices, roles = tags(row, "moods"), tags(row, "voices"), tags(row, "roles") or frozenset({"figure"})
    if not moods <= MOODS or not voices <= VOICES or not roles <= ROLES:
        raise ValueError("Unknown mood, voice or role")
    group = row.get("group", "")
    if not isinstance(group, str) or group and not SLUG.fullmatch(group):
        raise ValueError("Invalid group")
    return Media(f"{pack}:{asset}", file, kind, tags(row, "categories"), tags(row, "characters"),
                 tags(row, "locations"), tags(row, "events"), hashlib.sha256(contents).hexdigest(), mime,
                 moods, voices, tags(row, "topics"), tags(row, "institutions"),
                 frozenset(filter(None, map(plain, tags(row, "missions")))), roles, group)


# ---------- choosing artwork for an article ----------

MOODS = frozenset({"triumph", "routine", "homecoming", "mishap", "disaster", "review"})
VOICES = frozenset({"official", "times"})
ROLES = frozenset({"figure", "ad"})
# Events the flight photo add-on photographs. A report on one of them leads
# with the authentic frame when there is one.
PHOTO_KINDS = frozenset({"launch", "orbit", "landing", "splashdown", "crash"})
# Headline angles about the agency's institutions rather than the flight itself.
SATIRE_ANGLES = frozenset("""scandal inquiry insurance insurer money brand feud sources presser
    investigation office_procedure office_corporate office_ledger office_reorg bureaucracy
    paperwork kpi euphemism correction words terminology""".split())
# Motifs nearly every column carries. They never make a picture fit on their own:
# "an advertisement" is not yet an advertisement for fuel.
GENERIC_TOPICS = frozenset({"ads", "advertising", "congrats", "paperwork", "statement", "accounting", "irony"})
FIRSTS = frozenset({"launch_first", "orbit_first", "flyby_first", "landing_first", "mission_complete"})
FIRST_TAGS = frozenset({"jubilee", "record_soft", "first_return", "first_pilot_splash"})
RECENT_BAN = 1  # the edition right before: a picture never runs twice in a row
HISTORY = 200  # editions whose pictures count against a new pick
DECAY = 0.75


def plain(text):
    """A mission or ship name without case, spaces or punctuation: "Duna 1" is "duna1"."""
    return re.sub(r"[\W_]+", "", str(text or "").casefold())


def moods_for(kind, category, tags=()):
    """The character of a story, as the artwork tags describe it."""
    tags = set(tags)
    if kind == "summary" or category == "summary":
        return frozenset({"review"})
    if kind in ("crash", "deorbit"):
        return frozenset({"disaster"})
    if kind in ("fuel_out", "rescue"):
        return frozenset({"mishap"})
    moods = set()
    if category == "landing_hard" or "hard" in tags:
        moods.add("mishap")
    if "returned" in tags or category in ("landing_return", "splashdown_return"):
        moods.add("homecoming")
    if category in FIRSTS or tags & FIRST_TAGS:
        moods.add("triumph")
    return frozenset(moods or {"routine"})


@dataclass
class MediaRequest:
    """What an article is about, for picking its pictures.

    kind and category come from the edition, bodies from the event (or the
    evening for a summary), topics and institutions from the fragments the
    column printed. focus is "event" for a report on the flight and "satire"
    when the headline is about the agency's institutions; satire may use
    pictures that only match a topic or institution, a report may not.
    """

    kind: str
    category: str
    bodies: frozenset = frozenset()
    ship: str = ""
    moods: frozenset = frozenset()
    voice: str = ""
    topics: frozenset = frozenset()
    institutions: frozenset = frozenset()
    focus: str = "event"
    role: str = "figure"
    seed: str = ""

    def __post_init__(self):
        fold = lambda values: frozenset(str(v).casefold() for v in values if v)
        self.kind, self.category = (self.kind or "").casefold(), (self.category or "").casefold()
        self.bodies, self.topics = fold(self.bodies), fold(self.topics)
        self.institutions, self.moods = fold(self.institutions), fold(self.moods)
        if not self.moods:
            self.moods = moods_for(self.kind, self.category)

    @property
    def lead(self):
        """What a column shows first: the authentic frame or the illustration."""
        return "photo" if self.focus == "event" and self.kind in PHOTO_KINDS else "illustration"


class History:
    """Pictures printed in the latest editions, newest first."""

    def __init__(self, db):
        self.rank, self.count, self.groups = {}, {}, {}
        rows = db.execute(
            """SELECT json_extract(data,'$.media'), json_extract(data,'$.articles[0].media_id'),
            json_extract(data,'$.articles[1].media_id') FROM editions WHERE tier!='folded'
            ORDER BY issue DESC LIMIT ?""",
            (HISTORY,),
        ).fetchall()
        self.uses = []
        for listed, first, second in rows:
            ids = set(json.loads(listed)) if listed else {i for i in (first, second) if i}
            self.uses.append(ids)

    def penalty(self, asset, packs):
        recency = frequency = group = 0.0
        for rank, ids in enumerate(self.uses):
            if asset.id in ids:
                recency += DECAY ** rank
                frequency += 1
            elif asset.group and any(
                packs.get(i) is not None and packs[i].group == asset.group for i in ids
            ):
                group += DECAY ** rank
        return 6 * recency + 3 * group + 0.25 * frequency

    def banned(self, asset, packs):
        """The picture, or a variant of the same scene, ran in the edition right before."""
        return any(
            asset.id in ids or asset.group and any(packs.get(i) is not None and packs[i].group == asset.group for i in ids)
            for ids in self.uses[:RECENT_BAN]
        )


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
                pack_root = folder.resolve()
                assets = {}
                for row in raw["assets"]:
                    media = read_asset(pack_root, pack, row)
                    if public and (media.kind != "public" or not media.path.is_relative_to(pack_root)):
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

    def relevance(self, asset, req):
        """How well a picture fits an article, or None when it must not appear.

        A picture never shows another body, a mission other than the one
        flown, or a story of another character (a celebration at a crash).
        """
        # A file described as a screenshot is never picked as documentary
        # evidence for another event. The Chronicle has its own verified route.
        if asset.kind == "screenshot" or req.role not in asset.roles:
            return None
        if asset.voices and req.voice and req.voice not in asset.voices:
            return None
        if req.role == "figure" and asset.locations and not asset.locations & req.bodies:
            return None
        if asset.missions and not any(m in plain(req.ship) for m in asset.missions):
            return None
        if req.role == "figure" and asset.moods and req.moods and not asset.moods & req.moods:
            return None
        if req.role == "ad" and asset.institutions and req.institutions and not asset.institutions & req.institutions:
            return None  # an advertisement shows the brand it advertises, not a rival's
        category = req.category in asset.categories
        event = req.kind in asset.events
        topics = len(asset.topics & req.topics - GENERIC_TOPICS)
        institutions = len(asset.institutions & req.institutions)
        satire = req.focus == "satire" or req.role == "ad"
        if req.role == "ad" and not (topics or institutions):
            return None
        tagged = asset.categories or asset.events or asset.topics or asset.institutions
        if tagged and not (category or event or satire and (topics or institutions)):
            return None
        if req.role == "figure" and asset.events and not (category or event):
            return None  # it shows another kind of event: a landing is not an orbit
        score = (6 * category + (2 if satire else 4) * event
                 + (5 if satire else 1) * min(2, institutions) + (3 if satire else 1) * min(2, topics)
                 + 2 * bool(asset.locations) + bool(asset.moods & req.moods)
                 + bool(asset.voices and req.voice in asset.voices))
        return score

    def pick(self, db, req, count=1, exclude=(), history=None):
        """Up to count pictures for one article, best first, none of them repeated.

        A picture from the edition right before, or a variant of its scene, is out. Others pay for how
        recently and how often they ran, and for close variants of the same
        scene (one group); among equals the article's seed decides.
        """
        history = history or History(db)
        excluded = set(exclude)
        groups = {self.assets[i].group for i in excluded if i in self.assets and self.assets[i].group}
        ranked = []
        for asset in self.assets.values():
            if asset.id in excluded or history.banned(asset, self.assets):
                continue
            score = self.relevance(asset, req)
            if score is None:
                continue
            spin = blake2b(f"{req.seed}/{asset.id}".encode(), digest_size=4).digest()
            ranked.append((score - history.penalty(asset, self.assets), spin, asset))
        ranked.sort(key=lambda r: (-r[0], r[1]))
        chosen = []
        for _, _, asset in ranked:
            if len(chosen) == count:
                break
            if asset.group and asset.group in groups:
                continue
            chosen.append(asset)
            if asset.group:
                groups.add(asset.group)
        return chosen

    def choose(self, db, category, facts, **request):
        """The single best picture for an event, for callers without a column."""
        kind = facts.get("type") or ""
        req = MediaRequest(kind=kind, category=category, bodies={facts.get("body")},
                           ship=facts.get("ship") or facts.get("vessel_name") or "",
                           seed=str(facts.get("id") or ""), **request)
        found = self.pick(db, req)
        return found[0] if found else None
