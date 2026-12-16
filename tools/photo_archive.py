"""PATO Press Photo Archive: a rights-aware bank of press photos for the papers.

    python tools/photo_archive.py scan    --input DIR --archive DIR
    python tools/photo_archive.py build   --archive DIR
    python tools/photo_archive.py select  --archive DIR --category launch --voice official [--body Mun]
    python tools/photo_archive.py export  --archive DIR --to DIR      (PUBLIC_APPROVED only)

`scan` copies every new image from the input folder into the archive (the
input is never changed), gives it a permanent id from its content, makes a
WebP photo (up to 1600 px wide) and a thumbnail (up to 800 px), finds exact
and near duplicates, then rebuilds the manifest, the gallery and the reports.
Images already in the archive are recognised by size, time and hash and are
not processed again.

What an image shows, and what may be done with it, is written by a person
(or Claude) in catalog/catalog.json, keyed by id. The tool never guesses it:
a new image stays "pending" with status RIGHTS_UNVERIFIED until described.
guides/PHOTOS.md is the contract with the press engine.

Needs Pillow (tools/photo-requirements.txt). The server does not.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
import sys
import tempfile
import unicodedata

SCHEMA = "pato-photo-archive/1"
ENCODE = {"version": 1, "web_width": 1600, "web_quality": 82, "thumb_width": 800, "thumb_quality": 76}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff", ".avif"}
NEAR = 10  # dHash bits that may differ between near duplicates

CATEGORIES = """headquarters mission_control press_conference crew_portraits rocket_assembly
launch orbital_flight docking landing splashdown exploration planetary_base mining refinery
space_station satellite telescope rover reentry deorbit crash technical_failure rescue
investigation corporate_satire advertisements insurance newsroom historical_archive""".split()
STATUSES = ["PUBLIC_APPROVED", "PRIVATE_ONLY", "RIGHTS_UNVERIFIED", "REFERENCE_ONLY"]
KINDS = {
    "game_screenshot": "Zrzut z gry",
    "fan_render": "Render fanowski",
    "ai_illustration": "Ilustracja poglądowa (AI)",
    "satire": "Materiał satyryczny",
    "photo_reference": "Fotografia archiwalna",
}
MOODS = ["triumphant", "proud", "calm", "documentary", "tense", "awkward", "chaotic", "grim", "absurd"]

# Which pictures may illustrate which press category (pato/press.py). An
# incident picture never illustrates an ordinary event.
PRESS = {
    "launch": ["launch"], "launch_first": ["launch", "crew_portraits"],
    "launch_repeat": ["launch", "rocket_assembly"],
    "orbit": ["orbital_flight", "space_station", "satellite"], "orbit_first": ["orbital_flight"],
    "landing": ["landing", "exploration", "planetary_base", "rover"],
    "landing_first": ["landing", "exploration"], "landing_hard": ["landing"],
    "landing_return": ["landing", "reentry"], "mission_complete": ["landing", "exploration"],
    "splashdown": ["splashdown"], "splashdown_return": ["splashdown", "reentry"],
    "summary": ["headquarters", "mission_control", "press_conference", "newsroom"],
    "crash": ["crash", "technical_failure", "investigation"],
    "deorbit": ["deorbit", "reentry"], "docking": ["docking", "space_station"],
    "fuel_out": ["technical_failure"], "rescue": ["rescue"],
}
INCIDENTS = {"crash", "deorbit", "fuel_out"}


def now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def slugify(text, limit=48):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text[:limit].strip("-") or "obraz"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def dhash(img):
    from PIL import Image

    g = img.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
    px = g.tobytes()
    bits = 0
    for row in range(8):
        for col in range(8):
            bits = bits << 1 | (px[row * 9 + col] > px[row * 9 + col + 1])
    return f"{bits:016x}"


def distance(a, b):
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def load(path, default):
    try:
        return json.loads(Path(path).read_text("utf-8"))
    except FileNotFoundError:
        return default


def save(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
    os.replace(tmp, path)


class Archive:
    def __init__(self, root):
        self.root = Path(root)
        self.state = load(self.root / "state" / "assets.json", {})  # id -> technical record
        self.seen = load(self.root / "state" / "seen.json", {})  # source path -> size, mtime, sha
        self.catalog = load(self.root / "catalog" / "catalog.json", {})
        self.external = load(self.root / "catalog" / "external.json", [])

    # ------------------------------------------------------------ ingest
    def scan(self, src):
        src = Path(src)
        added, known, failed = [], 0, []
        for path in sorted(p for p in src.rglob("*") if p.is_file()):
            if path.suffix.lower() not in IMAGE_EXT:
                continue
            rel = path.relative_to(src).as_posix()
            st = path.stat()
            mark = self.seen.get(rel)
            if mark and mark["size"] == st.st_size and mark["mtime_ns"] == st.st_mtime_ns:
                digest = mark["sha256"]
            else:
                digest = sha256(path)
                self.seen[rel] = {"size": st.st_size, "mtime_ns": st.st_mtime_ns, "sha256": digest}
            aid = "pato-" + digest[:12]
            rec = self.state.get(aid)
            if rec:
                if rel not in rec["sources"]:
                    rec["sources"].append(rel)  # exact duplicate under another name
                known += 1
                continue
            try:
                self.state[aid] = self.ingest(aid, path, rel, digest)
                added.append(aid)
            except Exception as exc:  # unreadable or unsupported image
                failed.append(f"{rel}: {exc}")
        present = set(self.seen)
        for rec in self.state.values():
            rec["source_missing"] = not any(s in present and (src / s).exists() for s in rec["sources"])
        save(self.root / "state" / "seen.json", self.seen)
        save(self.root / "state" / "assets.json", self.state)
        return added, known, failed

    def ingest(self, aid, path, rel, digest):
        from PIL import Image, ImageOps

        slug = slugify(path.stem)
        ext = path.suffix.lower()
        original = self.root / "originals" / f"{aid}--{slug}{ext}"
        original.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, original)  # a byte copy; the input stays untouched
        with Image.open(original) as img:
            fmt, width, height = img.format, img.width, img.height
            frames = getattr(img, "n_frames", 1)
            img.seek(0)
            pic = ImageOps.exif_transpose(img)
            alpha = pic.mode in ("RGBA", "LA") or (pic.mode == "P" and "transparency" in pic.info)
            pic = pic.convert("RGBA" if alpha else "RGB")
            rec = {
                "id": aid, "slug": slug, "sha256": digest, "dhash": dhash(pic),
                "sources": [rel], "ingested_at": now(), "source_missing": False,
                "original": {"path": original.relative_to(self.root).as_posix(), "format": fmt,
                             "width": width, "height": height, "bytes": original.stat().st_size,
                             "frames": frames},
            }
            rec.update(self.derive(aid, slug, pic))
        return rec

    def derive(self, aid, slug, pic):
        from PIL import Image

        out = {}
        for name, width, quality in (("web", ENCODE["web_width"], ENCODE["web_quality"]),
                                     ("thumb", ENCODE["thumb_width"], ENCODE["thumb_quality"])):
            im = pic
            if im.width > width:
                im = im.resize((width, round(im.height * width / im.width)), Image.Resampling.LANCZOS)
            dest = self.root / name / f"{aid}--{slug}.webp"
            dest.parent.mkdir(parents=True, exist_ok=True)
            im.save(dest, "WEBP", quality=quality, method=6)
            out[name] = {"path": dest.relative_to(self.root).as_posix(), "width": im.width,
                         "height": im.height, "bytes": dest.stat().st_size}
        out["encode_version"] = ENCODE["version"]
        return out

    def rename(self):
        """Apply a slug chosen in the catalog. Ids never change; file names may."""
        for aid, rec in self.state.items():
            want = self.catalog.get(aid, {}).get("slug")
            if not want or want == rec["slug"]:
                continue
            want = slugify(want)
            for key in ("original", "web", "thumb"):
                old = self.root / rec[key]["path"]
                new = old.with_name(old.name.replace(f"--{rec['slug']}", f"--{want}", 1))
                if old.exists():
                    os.replace(old, new)
                rec[key]["path"] = new.relative_to(self.root).as_posix()
            rec["slug"] = want
        save(self.root / "state" / "assets.json", self.state)

    # ------------------------------------------------------------ manifest
    def asset(self, rec):
        c = self.catalog.get(rec["id"], {})
        origin = {
            "type": "ai_generated", "tool": "ChatGPT",
            "statement": "Folder wejściowy jest przeznaczony na grafiki z ChatGPT (deklaracja właściciela). Nie potwierdzono dla tego pliku.",
            "source_url": None, "author": None, "license": None, "attribution": None,
        }
        origin.update(c.get("origin", {}))
        rights = {"status": "RIGHTS_UNVERIFIED", "reason": "Nowy plik, jeszcze nieopisany.",
                  "ksp_ip": [], "third_party_marks": [], "watermark": False}
        rights.update(c.get("rights", {}))
        a = {
            "id": rec["id"], "slug": rec["slug"],
            "review": "described" if c.get("description") else "pending",
            "title": c.get("title", rec["slug"].replace("-", " ")),
            "description": c.get("description", ""),
            "alt": c.get("alt", {}),
            "categories": c.get("categories", []), "tags": c.get("tags", []),
            "vehicle_types": c.get("vehicle_types", []), "bodies": c.get("bodies", []),
            "characters": c.get("characters", []),
            "humor": c.get("humor"), "mood": c.get("mood"), "fit": c.get("fit", {}),
            "kind": c.get("kind", "ai_illustration"),
            "depicts_incident": bool(c.get("depicts_incident", False)),
            "incident": c.get("incident"),
            "best": bool(c.get("best", False)),
            "variant_of": c.get("variant_of"), "notes": c.get("notes", ""),
            "origin": dict(origin, source_files=rec["sources"], ingested_at=rec["ingested_at"],
                           source_missing=rec.get("source_missing", False)),
            "rights": dict(rights, public_ok=rights["status"] == "PUBLIC_APPROVED"),
            "files": {k: rec[k] for k in ("original", "web", "thumb")},
            "sha256": rec["sha256"], "dhash": rec["dhash"], "encode_version": rec["encode_version"],
        }
        a["kind_label"] = KINDS.get(a["kind"], a["kind"])
        return a

    def problems(self, assets):
        out = []
        for a in assets:
            where = f"{a['id']} ({a['slug']})"
            if a["review"] == "pending":
                out.append(f"{where}: czeka na opis")
            for cat in a["categories"]:
                if cat not in CATEGORIES:
                    out.append(f"{where}: nieznana kategoria {cat}")
            if a["rights"]["status"] not in STATUSES:
                out.append(f"{where}: nieznany status {a['rights']['status']}")
            if a["kind"] not in KINDS:
                out.append(f"{where}: nieznany rodzaj {a['kind']}")
            if a["depicts_incident"] and a["incident"] not in INCIDENTS:
                out.append(f"{where}: incydent bez rodzaju (incident: {', '.join(sorted(INCIDENTS))})")
            if a["mood"] and a["mood"] not in MOODS:
                out.append(f"{where}: nieznany nastrój {a['mood']}")
            if a["rights"]["status"] == "PUBLIC_APPROVED":
                if a["rights"]["ksp_ip"]:
                    out.append(f"{where}: PUBLIC_APPROVED, a zawiera elementy KSP")
                if a["origin"]["type"] != "ai_generated" and not a["origin"].get("license"):
                    out.append(f"{where}: PUBLIC_APPROVED bez licencji źródła")
        for e in self.external:
            if e.get("status") not in STATUSES:
                out.append(f"zewnętrzny {e.get('id')}: nieznany status {e.get('status')}")
        return out

    def build(self):
        self.rename()
        assets = sorted((self.asset(r) for r in self.state.values()), key=lambda a: a["id"])
        for a in assets:  # near duplicates, by picture, whatever the bytes
            a["similar_to"] = [b["id"] for b in assets
                               if b is not a and distance(a["dhash"], b["dhash"]) <= NEAR]
            a["duplicate_files"] = len(a["origin"]["source_files"]) > 1
        manifest = {
            "schema": SCHEMA, "generated_at": now(), "encode": ENCODE,
            "categories": CATEGORIES, "statuses": STATUSES, "kinds": KINDS, "moods": MOODS,
            "press_map": PRESS, "assets": assets, "external": self.external,
            "problems": self.problems(assets),
        }
        save(self.root / "manifest.json", manifest)
        (self.root / "galeria.html").write_text(gallery(manifest), "utf-8")
        reports(self.root, manifest)
        return manifest


# ---------------------------------------------------------------- selection
def select(manifest, category, voice, body=None, allow=("PUBLIC_APPROVED",), used=None, seed="",
           experimental=False):
    """The reference choice of a picture for one column (guides/PHOTOS.md).

    used: {asset id: last issue it was printed in}. Returns an asset or None.
    """
    if category in INCIDENTS and not experimental:
        return None
    wanted = set(PRESS.get(category, []))
    used = used or {}
    pool = []
    for a in manifest["assets"]:
        if a["review"] != "described" or a["rights"]["status"] not in allow:
            continue
        if not wanted & set(a["categories"]):
            continue
        if a["depicts_incident"] and a.get("incident") != category:
            continue  # a wreck only for its own kind of incident, never an ordinary landing
        if (a.get("fit") or {}).get(voice) == 0:
            continue  # the paper would not print it
        if a["bodies"] and body and body not in a["bodies"]:
            continue
        if a["variant_of"] and any(b["id"] == a["variant_of"] for b in pool):
            continue  # one variant of a scene per pool
        pool.append(a)
    if not pool:
        return None

    def score(a):
        fit = (a.get("fit") or {}).get(voice, 1)
        return (used.get(a["id"], -1), -fit, -a["best"])

    pool.sort(key=score)
    top = pool[: max(1, (len(pool) + 1) // 2)]
    return random.Random(f"{seed}/{voice}/{category}").choice(top)


# ---------------------------------------------------------------- reports
def coverage(manifest):
    rows = []
    for cat in CATEGORIES:
        hits = [a for a in manifest["assets"] if cat in a["categories"]]
        by = {s: sum(1 for a in hits if a["rights"]["status"] == s) for s in STATUSES}
        ext = sum(1 for e in manifest["external"] if cat in e.get("categories", []))
        rows.append((cat, len(hits), by, ext))
    return rows


def press_coverage(manifest):
    out = []
    for cat in PRESS:
        row = [cat]
        for allow in (("PUBLIC_APPROVED",), ("PUBLIC_APPROVED", "PRIVATE_ONLY")):
            for voice in ("official", "times"):
                pick = select(manifest, cat, voice, allow=allow, experimental=True)
                row.append(pick["id"] if pick else "—")
        out.append(row)
    return out


RIGHTS_POLICY = """# ASSET_RIGHTS — prawa do grafik PATO Press Photo Archive

Ten plik jest generowany przez `tools/photo_archive.py` z manifestu. Zasady
na górze są stałe, tabela poniżej odzwierciedla bieżący stan biblioteki.

## Statusy

| Status | Znaczenie | Gdzie wolno użyć |
|---|---|---|
| PUBLIC_APPROVED | Prawo do publicznej dystrybucji potwierdzone (licencja albo własność) | wszędzie, z wymaganym attribution |
| PRIVATE_ONLY | Do prywatnej instancji PATO LIVE; nie jest to nabycie praw | tylko serwer prywatny, nigdy demo, repozytorium ani paczki |
| RIGHTS_UNVERIFIED | Prawa nieustalone | nigdzie, do czasu weryfikacji |
| REFERENCE_ONLY | Wyłącznie inspiracja wizualna | nigdzie w aplikacji |

## Zasady

- Grafiki z archiwum nie są objęte licencją MIT projektu. Licencja MIT dotyczy kodu PATO LIVE.
- Publiczna dostępność obrazu w sieci nie daje prawa do jego redystrybucji.
- Do publicznego demo, repozytorium i paczek instalacyjnych trafia wyłącznie PUBLIC_APPROVED, i tylko przez `photo_archive.py export`.
- Grafika zawierająca postacie, części, logo lub nazwy z Kerbal Space Program (własność Take-Two Interactive) nie dostaje PUBLIC_APPROVED automatycznie, nawet jeśli wygenerowało ją AI. Domyślnie jest PRIVATE_ONLY.
- Grafika AI bez elementów KSP może dostać PUBLIC_APPROVED dopiero po potwierdzeniu przez właściciela, że ją wygenerował i może ją rozpowszechniać na warunkach narzędzia.
- Znaków wodnych ani podpisów autorów się nie usuwa. Oryginały są przechowywane bez zmian w `originals/`.
- Dla materiałów zewnętrznych zapisujemy adres źródła, autora, licencję i wymagane attribution. Archiwum nie pobiera ich bez osobnej decyzji: są wpisane jako odnośniki.
"""


def table(rows, head):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in rows:
        out.append("| " + " | ".join(str(x).replace("|", "/") for x in r) + " |")
    return "\n".join(out)


def reports(root, m):
    root = Path(root)
    (root / "reports").mkdir(exist_ok=True)
    A = m["assets"]
    stamp = f"\n\nWygenerowano: {m['generated_at']} · obrazów w archiwum: {len(A)} · odnośników zewnętrznych: {len(m['external'])}\n"

    rights = [RIGHTS_POLICY, stamp, "\n## Obrazy w archiwum\n\n"]
    rights.append(table(
        [(a["id"], a["title"], a["kind_label"], a["rights"]["status"],
          ", ".join(a["rights"]["ksp_ip"]) or "—", a["origin"]["type"], a["origin"].get("author") or "—",
          a["origin"].get("license") or "—", a["rights"]["reason"]) for a in A],
        ["id", "tytuł", "rodzaj", "status", "elementy KSP", "pochodzenie", "autor", "licencja", "uzasadnienie"]))
    rights.append("\n\n## Materiały zewnętrzne (tylko odnośniki, niepobrane)\n\n")
    rights.append(table(
        [(e.get("id"), e.get("title"), e.get("platform"), e.get("author") or "—", e.get("license") or "—",
          e.get("status"), e.get("attribution") or "—") for e in m["external"]],
        ["id", "tytuł", "platforma", "autor", "licencja", "status", "attribution"]))
    (root / "ASSET_RIGHTS.md").write_text("".join(rights) + "\n", "utf-8")

    cov = ["# Pokrycie kategorii", stamp, "\n## Kategorie redakcyjne\n\n"]
    cov.append(table([(c, n, by["PUBLIC_APPROVED"], by["PRIVATE_ONLY"], by["RIGHTS_UNVERIFIED"],
                       by["REFERENCE_ONLY"], ext) for c, n, by, ext in coverage(m)],
                     ["kategoria", "obrazy", "public", "private", "unverified", "reference", "odnośniki"]))
    empty = [c for c, n, by, ext in coverage(m) if n == 0]
    cov.append(f"\n\nBez żadnego obrazu: {len(empty)} z {len(CATEGORIES)} kategorii: {', '.join(empty) or '—'}.\n")
    cov.append("\n## Co silnik prasowy mógłby dziś wydrukować\n\n"
               "Wybór według `select()` dla każdej kategorii wydania. Incydenty liczone tak, jakby były włączone.\n\n")
    cov.append(table(press_coverage(m), ["kategoria wydania", "public · Official", "public · Times",
                                          "prywatna · Official", "prywatna · Times"]))
    if m["problems"]:
        cov.append("\n\n## Do zrobienia\n\n" + "\n".join(f"- {p}" for p in m["problems"]))
    (root / "reports" / "POKRYCIE.md").write_text("".join(cov) + "\n", "utf-8")

    src = ["# Źródła i licencje", stamp, "\n## Obrazy w archiwum\n\n"]
    src.append(table([(a["id"], "; ".join(a["origin"]["source_files"]), a["origin"]["type"],
                       a["origin"].get("tool") or "—", a["origin"].get("source_url") or "—",
                       a["origin"].get("license") or "—", a["rights"]["status"]) for a in A],
                     ["id", "plik źródłowy", "pochodzenie", "narzędzie", "adres", "licencja", "status"]))
    src.append("\n\n## Odnośniki zewnętrzne\n\n")
    src.append(table([(e.get("id"), e.get("title"), e.get("platform"), e.get("url"), e.get("author") or "—",
                       e.get("license") or "—", e.get("status"), e.get("reason") or "—")
                      for e in m["external"]],
                     ["id", "tytuł", "platforma", "adres", "autor", "licencja", "status", "uzasadnienie"]))
    (root / "reports" / "ZRODLA.md").write_text("".join(src) + "\n", "utf-8")


# ---------------------------------------------------------------- gallery
def gallery(m):
    data = json.dumps(m, ensure_ascii=False).replace("</", "<\\/")
    return GALLERY.replace("/*DATA*/null", data)


GALLERY = r"""<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PATO Press Photo Archive</title>
<style>
:root{--bg:#f6f4ef;--ink:#1b1d22;--muted:#5f6470;--line:#d9d5cc;--card:#fff;--navy:#1c2a4a;--gold:#e5a823;
--pub:#1f7a4d;--priv:#2f5fa8;--unv:#a8681f;--ref:#6b6f78}
*{box-sizing:border-box}body{margin:0;font:15px/1.45 system-ui,Segoe UI,sans-serif;background:var(--bg);color:var(--ink)}
header{background:var(--navy);color:#fff;padding:18px 24px}header h1{margin:0;font-size:20px;letter-spacing:.02em}
header p{margin:4px 0 0;color:#c9d1e3;font-size:13px}
.bar{display:flex;flex-wrap:wrap;gap:8px;padding:14px 24px;border-bottom:1px solid var(--line);background:#fff;position:sticky;top:0;z-index:2}
.bar input,.bar select{font:inherit;padding:7px 10px;border:1px solid var(--line);border-radius:6px;background:#fff}
.bar input[type=search]{flex:1 1 240px}.bar label{display:flex;align-items:center;gap:6px;font-size:14px}
main{padding:18px 24px;display:grid;grid-template-columns:1fr 300px;gap:24px}
@media(max-width:900px){main{grid-template-columns:1fr}}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:14px;align-content:start}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;overflow:hidden;cursor:pointer;display:flex;flex-direction:column}
.card:focus-visible{outline:3px solid var(--gold)}
.card img{width:100%;height:auto;aspect-ratio:16/10;object-fit:cover;background:#e8e4da;display:block}
.card .ph{aspect-ratio:16/10;display:grid;place-items:center;background:#ece8df;color:var(--muted);font-size:13px;padding:10px;text-align:center}
.card .b{padding:10px 12px}.card h3{margin:0 0 6px;font-size:14px}
.badges{display:flex;flex-wrap:wrap;gap:4px}.badge{font-size:11px;padding:2px 6px;border-radius:4px;background:#eee;color:#333}
.s-PUBLIC_APPROVED{background:var(--pub);color:#fff}.s-PRIVATE_ONLY{background:var(--priv);color:#fff}
.s-RIGHTS_UNVERIFIED{background:var(--unv);color:#fff}.s-REFERENCE_ONLY{background:var(--ref);color:#fff}
.star{color:var(--gold);font-weight:700}
aside section{background:#fff;border:1px solid var(--line);border-radius:8px;padding:12px 14px;margin-bottom:14px}
aside h2{font-size:14px;margin:0 0 8px}aside ul{margin:0;padding-left:18px;font-size:13px}aside li{margin:2px 0}
.count{color:var(--muted);font-size:13px;margin:0 0 10px}
dialog{max-width:min(1100px,96vw);width:100%;border:none;border-radius:10px;padding:0}
dialog::backdrop{background:rgba(10,14,25,.7)}
.dlg{display:grid;grid-template-columns:3fr 2fr}@media(max-width:800px){.dlg{grid-template-columns:1fr}}
.dlg img{width:100%;display:block;background:#111}.meta{padding:16px 18px;font-size:13px;max-height:85vh;overflow:auto}
.meta h2{margin:0 0 8px;font-size:17px}.meta dt{font-weight:600;margin-top:8px}.meta dd{margin:2px 0 0}
.close{position:absolute;right:10px;top:8px;font:inherit;font-size:20px;background:#fff;border:1px solid var(--line);border-radius:6px;cursor:pointer;padding:0 10px}
.warn{background:#fff6e5;border:1px solid #f0d49a;border-radius:6px;padding:8px 10px;margin-top:10px}
a{color:#2f5fa8}
</style>
</head>
<body>
<header><h1>PATO Press Photo Archive</h1>
<p>Getty Images of questionable space exploration · <span id="gen"></span></p></header>
<div class="bar" role="search">
<input type="search" id="q" placeholder="Szukaj: tytuł, opis, tagi, postacie…" aria-label="Szukaj">
<select id="cat" aria-label="Kategoria"><option value="">Wszystkie kategorie</option></select>
<select id="st" aria-label="Status praw"><option value="">Każdy status praw</option></select>
<select id="kind" aria-label="Rodzaj"><option value="">Każdy rodzaj</option></select>
<select id="src" aria-label="Zbiór"><option value="all">Archiwum i odnośniki</option><option value="assets">Tylko archiwum</option><option value="external">Tylko odnośniki zewnętrzne</option></select>
<label><input type="checkbox" id="best"> Najlepsze</label>
<label><input type="checkbox" id="pend"> Do opisu</label>
</div>
<main>
<div><p class="count" id="count"></p><div class="grid" id="grid"></div></div>
<aside>
<section><h2>Brakujące kategorie (bez obrazu w archiwum)</h2><ul id="missing"></ul></section>
<section><h2>Statusy praw</h2><ul id="stats"></ul></section>
<section><h2>Do zrobienia</h2><ul id="todo"></ul></section>
</aside>
</main>
<dialog id="dlg"><button class="close" id="x" aria-label="Zamknij">×</button><div class="dlg" id="body"></div></dialog>
<script>
const M = /*DATA*/null;
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
$("gen").textContent = "manifest " + M.generated_at;
for (const c of M.categories) $("cat").add(new Option(c, c));
for (const s of M.statuses) $("st").add(new Option(s, s));
for (const [k, v] of Object.entries(M.kinds)) $("kind").add(new Option(v, k));
const items = [
  ...M.assets.map(a => ({...a, _t: "asset", status: a.rights.status})),
  ...M.external.map(e => ({...e, _t: "external", kind_label: "Odnośnik zewnętrzny", categories: e.categories || [], tags: e.tags || []})),
];
function text(i) { return [i.id, i.title, i.description, i.notes, (i.tags||[]).join(" "), (i.characters||[]).join(" "),
  (i.bodies||[]).join(" "), (i.vehicle_types||[]).join(" "), i.author, i.platform].join(" ").toLowerCase(); }
function render() {
  const q = $("q").value.trim().toLowerCase(), cat = $("cat").value, st = $("st").value, kind = $("kind").value, src = $("src").value;
  const shown = items.filter(i => (src === "all" || (src === "assets") === (i._t === "asset"))
    && (!cat || i.categories.includes(cat)) && (!st || i.status === st) && (!kind || i.kind === kind)
    && (!$("best").checked || i.best) && (!$("pend").checked || i.review === "pending")
    && (!q || q.split(/\s+/).every(w => text(i).includes(w.length > 4 ? w.slice(0, Math.max(4, w.length - 2)) : w))));
  $("count").textContent = `${shown.length} z ${items.length}`;
  $("grid").innerHTML = shown.map((i, n) => `<article class="card" tabindex="0" data-n="${items.indexOf(i)}">
    ${i._t === "asset" ? `<img loading="lazy" decoding="async" src="${esc(i.files.thumb.path)}?v=${i.encode_version}" alt="${esc((i.alt||{}).pl || i.title)}" width="${i.files.thumb.width}" height="${i.files.thumb.height}">`
      : `<div class="ph">Odnośnik zewnętrzny, niepobrany<br>${esc(i.platform || "")}</div>`}
    <div class="b"><h3>${i.best ? '<span class="star">★</span> ' : ""}${esc(i.title)}</h3><div class="badges">
    <span class="badge s-${esc(i.status)}">${esc(i.status)}</span><span class="badge">${esc(i.kind_label)}</span>
    ${i.review === "pending" ? '<span class="badge">do opisu</span>' : ""}
    ${i.depicts_incident ? '<span class="badge">incydent</span>' : ""}
    ${i.categories.slice(0, 4).map(c => `<span class="badge">${esc(c)}</span>`).join("")}</div></div></article>`).join("");
}
function row(k, v) { return v === undefined || v === null || v === "" || (Array.isArray(v) && !v.length) ? "" : `<dt>${esc(k)}</dt><dd>${Array.isArray(v) ? esc(v.join(", ")) : v}</dd>`; }
function open(i) {
  let img = "", meta = `<h2>${esc(i.title)}</h2>`;
  if (i._t === "asset") {
    img = `<a href="${esc(i.files.original.path)}" target="_blank" rel="noopener"><img src="${esc(i.files.web.path)}?v=${i.encode_version}" alt="${esc((i.alt||{}).pl || i.title)}"></a>`;
    const o = i.origin, r = i.rights;
    meta += "<dl>" + row("Id", esc(i.id)) + row("Opis", esc(i.description)) + row("Rodzaj", esc(i.kind_label))
      + row("Kategorie", i.categories) + row("Tagi", i.tags) + row("Pojazdy", i.vehicle_types) + row("Ciała niebieskie", i.bodies)
      + row("Postacie", i.characters) + row("Humor (0–3)", esc(i.humor ?? "")) + row("Nastrój", esc(i.mood))
      + row("Przydatność", i.fit && Object.keys(i.fit).length ? esc(`PATO Official ${i.fit.official ?? "?"}/3 · The Kerbin Times ${i.fit.times ?? "?"}/3`) : "")
      + row("Incydent na obrazie", i.depicts_incident ? "tak: nie ilustruje zwykłych zdarzeń" : "")
      + row("Status praw", `<span class="badge s-${esc(r.status)}">${esc(r.status)}</span> ${esc(r.reason)}`)
      + row("Elementy KSP", r.ksp_ip) + row("Cudze oznaczenia", r.third_party_marks)
      + row("Pochodzenie", esc(`${o.type}${o.tool ? " · " + o.tool : ""}`)) + row("Deklaracja", esc(o.statement))
      + row("Pliki źródłowe", o.source_files) + row("Źródło", o.source_url ? `<a href="${esc(o.source_url)}" target="_blank" rel="noopener">${esc(o.source_url)}</a>` : "")
      + row("Autor", esc(o.author)) + row("Licencja", esc(o.license)) + row("Attribution", esc(o.attribution))
      + row("Wariant", esc(i.variant_of)) + row("Podobne", i.similar_to) + row("Uwagi", esc(i.notes))
      + row("Oryginał", esc(`${i.files.original.width}×${i.files.original.height} ${i.files.original.format}, ${(i.files.original.bytes/1024).toFixed(0)} KB`))
      + row("WebP", esc(`${i.files.web.width}×${i.files.web.height}, ${(i.files.web.bytes/1024).toFixed(0)} KB`)) + "</dl>";
    if (i.review === "pending") meta += `<div class="warn">Obraz czeka na opis i weryfikację praw.</div>`;
  } else {
    meta += "<dl>" + row("Id", esc(i.id)) + row("Platforma", esc(i.platform)) + row("Adres", `<a href="${esc(i.url)}" target="_blank" rel="noopener">${esc(i.url)}</a>`)
      + row("Autor", esc(i.author)) + row("Licencja", esc(i.license)) + row("Attribution", esc(i.attribution))
      + row("Opis", esc(i.description)) + row("Kategorie", i.categories) + row("Elementy KSP", i.ksp_ip ? "tak" : "")
      + row("Status", `<span class="badge s-${esc(i.status)}">${esc(i.status)}</span> ${esc(i.reason)}`) + "</dl>"
      + `<div class="warn">Odnośnik. Plik nie został pobrany do archiwum.</div>`;
  }
  $("body").innerHTML = img + `<div class="meta">${meta}</div>`;
  $("dlg").showModal();
}
$("grid").addEventListener("click", e => { const c = e.target.closest(".card"); if (c) open(items[+c.dataset.n]); });
$("grid").addEventListener("keydown", e => { const c = e.target.closest(".card"); if (c && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); open(items[+c.dataset.n]); } });
$("x").onclick = () => $("dlg").close();
$("dlg").addEventListener("click", e => { if (e.target === $("dlg")) $("dlg").close(); });
for (const id of ["q", "cat", "st", "kind", "src", "best", "pend"]) $(id).addEventListener("input", render);
const used = new Set(M.assets.flatMap(i => i.categories));
$("missing").innerHTML = M.categories.filter(c => !used.has(c)).map(c => `<li>${esc(c)}</li>`).join("") || "<li>brak</li>";
$("stats").innerHTML = M.statuses.map(s => `<li>${esc(s)}: ${items.filter(i => i.status === s).length}</li>`).join("");
$("todo").innerHTML = (M.problems.length ? M.problems : ["nic"]).map(p => `<li>${esc(p)}</li>`).join("");
render();
</script>
</body>
</html>
"""


# ---------------------------------------------------------------- export
ASSET_ID = re.compile(r"pato-[0-9a-f]{12}")
EXPORTED_FILE = re.compile(r"(web|thumb)/(pato-[0-9a-f]{12})--[a-z0-9][a-z0-9-]{0,47}\.webp")
# What a public manifest may say about a picture: what the press engine and
# select() read, and what attribution needs. Never source file names, notes,
# the reasoning behind a rights decision or ids of pictures left out.
PUBLIC_ASSET = ("id", "slug", "review", "title", "description", "alt", "categories", "tags",
                "vehicle_types", "bodies", "characters", "humor", "mood", "fit", "kind", "kind_label",
                "depicts_incident", "incident", "best", "sha256", "encode_version")
PUBLIC_ORIGIN = ("type", "tool", "source_url", "author", "license", "attribution")
PUBLIC_RIGHTS = ("status", "ksp_ip", "third_party_marks", "watermark", "public_ok")
PUBLIC_FILE = ("path", "width", "height", "bytes")


def contained(base, rel, key, aid):
    """base/rel when rel is the expected name of the picture's file and stays inside base."""
    match = EXPORTED_FILE.fullmatch(rel) if isinstance(rel, str) else None
    if not match or match.group(1) != key or match.group(2) != aid:
        raise ValueError(f"{aid}: unexpected {key} path {rel!r}")
    base = Path(base).resolve()
    path = (base / rel).resolve()
    if not path.is_relative_to(base):
        raise ValueError(f"{aid}: {key} path leaves {base}")
    return path


def public_asset(a, exported, files):
    out = {k: a.get(k) for k in PUBLIC_ASSET}
    out["origin"] = {k: a["origin"].get(k) for k in PUBLIC_ORIGIN}
    out["rights"] = {k: a["rights"].get(k) for k in PUBLIC_RIGHTS}
    out["variant_of"] = a.get("variant_of") if a.get("variant_of") in exported else None
    out["similar_to"] = [i for i in a.get("similar_to") or [] if i in exported and i != a["id"]]
    out["files"] = files
    return out


def earlier_export(dest):
    """Whether dest holds nothing but what export writes, so it may be replaced."""
    if not dest.is_dir():
        return False
    for path in dest.rglob("*"):
        rel = path.relative_to(dest).as_posix()
        if path.is_symlink():
            return False
        if path.is_dir():
            if rel not in ("web", "thumb"):
                return False
        elif rel != "manifest.json" and not EXPORTED_FILE.fullmatch(rel):
            return False
    manifest = dest / "manifest.json"
    if manifest.exists():
        try:
            return json.loads(manifest.read_text("utf-8")).get("schema") == SCHEMA
        except (ValueError, AttributeError):
            return False
    return True


def export(manifest, root, dest):
    """Copy only PUBLIC_APPROVED pictures and a manifest of them, for public use.

    The export is built in a new folder beside dest and then takes its place,
    so a picture no longer approved disappears from it. dest must be empty, new
    or an earlier export, and outside the archive.
    """
    root, dest = Path(root).resolve(), Path(dest).resolve()
    if dest == root or root in dest.parents or dest in root.parents:
        raise ValueError("--to must be outside the archive")
    if dest.exists() and not earlier_export(dest):
        raise ValueError(f"{dest} holds files that export did not write; choose a new or empty folder")
    keep = [a for a in manifest["assets"] if a["rights"]["status"] == "PUBLIC_APPROVED" and not a["rights"]["ksp_ip"]]
    for a in keep:
        if not isinstance(a.get("id"), str) or not ASSET_ID.fullmatch(a["id"]):
            raise ValueError(f"unexpected asset id {a.get('id')!r}")
    exported = {a["id"] for a in keep}
    dest.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=f".{dest.name}.export-", dir=dest.parent))
    try:
        assets = []
        for a in keep:
            files = {}
            for key in ("web", "thumb"):
                info = a["files"][key]
                source = contained(root, info["path"], key, a["id"])
                target = contained(stage, info["path"], key, a["id"])
                target.parent.mkdir(exist_ok=True)
                shutil.copy2(source, target)
                files[key] = {k: info.get(k) for k in PUBLIC_FILE}
            assets.append(public_asset(a, exported, files))
        public = {k: manifest.get(k) for k in ("schema", "generated_at", "encode", "categories", "statuses",
                                                "kinds", "moods", "press_map")}
        public.update(assets=assets, external=[], problems=[])
        save(stage / "manifest.json", public)
        replace_folder(stage, dest)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    return len(keep)


def replace_folder(new, dest):
    """Put the folder new in place of dest; dest is left as it was if that fails."""
    if not dest.exists():
        os.replace(new, dest)
        return
    old = dest.with_name(f".{dest.name}.old-{os.getpid()}-{random.randrange(1 << 32):08x}")
    os.replace(dest, old)
    try:
        os.replace(new, dest)
    except BaseException:
        os.replace(old, dest)
        raise
    shutil.rmtree(old, ignore_errors=True)
    if old.exists():
        print(f"uwaga: nie udało się usunąć {old}; usuń go ręcznie", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["scan", "build", "select", "export"])
    ap.add_argument("--input", default=os.environ.get("PATO_PHOTO_INPUT"))
    ap.add_argument("--archive", default=os.environ.get("PATO_PHOTO_ARCHIVE"))
    ap.add_argument("--to")
    ap.add_argument("--category")
    ap.add_argument("--voice", choices=["official", "times"], default="official")
    ap.add_argument("--body")
    ap.add_argument("--private", action="store_true", help="select from PRIVATE_ONLY too")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if not args.archive:
        ap.error("--archive (or PATO_PHOTO_ARCHIVE) is required")
    arch = Archive(args.archive)
    if args.command == "scan":
        if not args.input:
            ap.error("--input (or PATO_PHOTO_INPUT) is required")
        added, known, failed = arch.scan(args.input)
        m = arch.build()
        print(f"nowe: {len(added)}, znane: {known}, błędy: {len(failed)}, w archiwum: {len(m['assets'])}")
        for a in added:
            print("  +", a)
        for f in failed:
            print("  !", f)
        pending = [a["id"] for a in m["assets"] if a["review"] == "pending"]
        if pending:
            print(f"czeka na opis: {len(pending)} (catalog/catalog.json)")
    elif args.command == "build":
        m = arch.build()
        print(f"w archiwum: {len(m['assets'])}, problemy: {len(m['problems'])}")
    elif args.command == "select":
        m = load(Path(args.archive) / "manifest.json", None)
        allow = ("PUBLIC_APPROVED", "PRIVATE_ONLY") if args.private else ("PUBLIC_APPROVED",)
        pick = select(m, args.category, args.voice, args.body, allow, experimental=True)
        print(pick["id"] + "  " + pick["title"] if pick else "brak pasującej grafiki")
    elif args.command == "export":
        if not args.to:
            ap.error("--to is required")
        m = load(Path(args.archive) / "manifest.json", None)
        try:
            print("wyeksportowano:", export(m, args.archive, args.to))
        except ValueError as error:
            sys.exit(f"eksport przerwany: {error}")


if __name__ == "__main__":
    main()
