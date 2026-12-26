"""Build the portable, self-contained fictional demo via the production engine."""

import base64
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from html import escape
from pato import __version__
from pato.demo import LOOP, NAMES, WARMUP, frame
from pato.press import QUIET_S
from pato.store import Store
from pato.media import MediaPacks, check_public_web
from pato.press import Press
from pato import craft, missions, scans, science, statistics


def demo_contracts():
    return {
        "p1": [dict(id="0" * 31 + "1-0", title="Kaczor navigation relay", company="Duck Signal Works",
                    body="Kerbin", sma_m=770000, ecc=.065, inc_deg=12, lan_deg=28, argpe_deg=35,
                    ap_m=220050, pe_m=119950)],
        "p2": [dict(id="0" * 31 + "2-0", title="Munar mapping relay", company="Feather Cartography",
                    body="Mun", sma_m=247000, ecc=.04, inc_deg=32, lan_deg=38, argpe_deg=70,
                    ap_m=56880, pe_m=37120)],
    }


def demo_science(store):
    bodies = [
        science.Body(name="Kerbin", biomes=["Shores", "Grasslands"], surface=True, ocean=True, atmosphere=True),
        science.Body(name="Mun", biomes=["Midlands", "East Crater"], surface=True, ocean=False, atmosphere=False),
        science.Body(name="Minmus", biomes=["Greater Flats", "Slopes"], surface=True, ocean=False, atmosphere=False),
    ]
    experiments = [
        science.Experiment(id="temperatureScan", title="Temperature Scan", situations=17, biome_mask=1, atmosphere=False),
        science.Experiment(id="crewReport", title="Crew Report", situations=17, biome_mask=1, atmosphere=False),
    ]
    catalog = science.Catalog(bodies=bodies, experiments=experiments)
    with store.db:
        store.db.execute("INSERT INTO science_catalog VALUES (1,?)", (catalog.model_dump_json(),))
        store.db.executemany("INSERT INTO science_awards VALUES (?,?,?,?,?,?,?,?,?,?)", [
            ("p1", "demo-kerbin-temperature", "temperatureScan@KerbinSrfLandedShores", "Temperature Scan",
             2, 4, 2, "Kaczor I", "2026-12-08T16:05:00Z", None),
            ("p2", "demo-mun-report", "crewReport@MunSrfLandedEastCrater", "Crew Report",
             5, 5, 5, "Perkoz 02", "2026-12-08T16:09:00Z", None),
        ])
    names = [body.name for body in bodies]
    return {body: {**science.view(store.db, body), "bodies": names} for body in names}


def build(out):
    web = ROOT / "pato/web"
    check_public_web(web)
    media = MediaPacks(web=web)
    with tempfile.TemporaryDirectory() as tmp:
        store = Store(
            Path(tmp) / "fiction.db", "demo", True, names=NAMES, press=Press(NAMES, media=media)
        )
        frames = []
        archives = []
        series = {}
        replays = {}
        epoch = 1796745600
        # The portable demo replays a fixed fictional week on every machine.
        with store.db:
            store.db.execute("UPDATE progression SET value=? WHERE key='activated'", (str(epoch),))
        # One finished loop fills the chronicle. The next one is what the file plays.
        for t in range(WARMUP + LOOP):
            frame(store, t, epoch)
            if t == WARMUP - 1:
                # The warm-up stands for an earlier evening: the paper sums it up.
                store.tick(epoch + t + QUIET_S)
            if t >= WARMUP and (t - WARMUP) % 2 == 0:
                history = store.history()
                # Sessions and vessels tick with every sample. The rest of the
                # chronicle changes only with an event, so it is stored once.
                moving = {k: history.pop(k) for k in ("sessions", "vessels")}
                previous = archives[-1] if archives else None
                if previous is None or any(previous.get(k) != v for k, v in history.items()):
                    history["achievements"] = store.achievements(epoch + t)
                    history["evening"] = store.evening(epoch + t)
                    history["craft_families"] = craft.families(store.db)
                    history["pilot_statistics"] = {
                        period: statistics.report(store.db, period, epoch + t, store.dockings)
                        for period in ("session", "week", "month", "career")
                    }
                    archives.append(history)
                live = store.live(epoch + t)
                for player, row in live["players"].items():
                    # A trace is a window sliding over one series per player.
                    points = series.setdefault(player, {})
                    for point in row["trace"]:
                        points.setdefault(point["observed_at_utc"], point)
                    keys = list(points)
                    row["trace"] = (
                        [
                            keys.index(row["trace"][0]["observed_at_utc"]),
                            keys.index(row["trace"][-1]["observed_at_utc"]) + 1,
                        ]
                        if row["trace"]
                        else [0, 0]
                    )
                frames.append(dict(live=live, archive=len(archives) - 1, **moving))
                for e in history["events"]:
                    if e["id"] not in replays:
                        replays[e["id"]] = json.loads(
                            store.select(
                                "SELECT replay FROM events WHERE id=?", (e["id"],)
                            )[0][0]
                        )
        science_sample = demo_science(store)
        mission_sample = missions.board(store.db, "p1")
        mission_sample["opportunities"]["scans"]["coverage"] = round(
            100 * scans.shared_cells(
                (base64.b64decode(player["mask"]) for player in scans.demo_coverage("Mun")["players"].values()), "biomes"
            ) / (scans.WIDTH * scans.HEIGHT), 1
        )
        store.close()
    html = (
        (web / "index.html")
        .read_text(encoding="utf-8")
        .replace(
            '<link rel="stylesheet" href="/assets/style.css" />',
            "<style>" + (web / "style.css").read_text(encoding="utf-8") + "</style>",
        )
    )
    names = " ".join(f'data-{p}="{escape(n, quote=True)}"' for p, n in NAMES.items())
    html = html.replace("__PATO_VERSION__", __version__)
    html = html.replace('<html lang="en">', f'<html lang="en" {names}>', 1)
    icon = base64.b64encode((web / "duck.svg").read_bytes()).decode("ascii")
    html = html.replace(
        'href="/assets/duck.svg"', 'href="data:image/svg+xml;base64,' + icon + '"'
    )
    html = html.replace(
        'src="/assets/duck.svg"', 'src="data:image/svg+xml;base64,' + icon + '"'
    )
    illustration = base64.b64encode((web / "press" / "kerbin.jpg").read_bytes()).decode(
        "ascii"
    )
    # Three decimals are plenty for a picture of a flight and keep the file small.
    slim = json.loads(
        json.dumps(
            dict(
                frames=frames,
                archives=archives,
                series={p: list(points.values()) for p, points in series.items()},
                replays=replays,
            )
        ),
        parse_float=lambda text: round(float(text), 3),
    )
    used = {
        article["media_id"]
        for archive in archives for article in archive["articles"] + archive["summaries"]
        if article.get("media_id")
    }
    artwork = {}
    for key in sorted(used):
        asset = media.assets[key]
        contents = asset.bytes()
        if contents:
            artwork[key] = "data:" + asset.mime + ";base64," + base64.b64encode(contents).decode("ascii")
    data = json.dumps(
        dict(slim, missions=mission_sample, science=science_sample, scans=scans.demo_coverage('Mun'),
             contracts=demo_contracts(), artwork=artwork, illustration="data:image/jpeg;base64," + illustration),
        separators=(",", ":"),
    ).replace("<", "\\u003c")
    script = (
        "<script>window.PATO_FIXTURE="
        + data
        + ";</script><script>"
        + (web / "app.js").read_text(encoding="utf-8")
        + "</script>"
    )
    html = html.replace('<script src="/assets/app.js" defer></script>', script)
    html = html.replace(
        '<script src="/assets/replay.js" defer></script>',
        "<script>" + (web / "replay.js").read_text(encoding="utf-8") + "</script>",
    )
    # The atlas goes in whole. Its textures are worked out in the browser from the same
    # recipes the baked files come from, so the file stays one file.
    atlas = web / "atlas"
    html = html.replace(
        '<link rel="stylesheet" href="/assets/atlas/atlas.css" />',
        "<style>" + (atlas / "atlas.css").read_text(encoding="utf-8") + "</style>",
    )
    html = html.replace('<script src="/assets/atlas/tex/manifest.js" defer></script>', "")
    for name in ("i18n.js", "catalog.js", "kepler.js", "textures.js", "map.js"):
        html = html.replace(
            f'<script src="/assets/atlas/{name}" defer></script>',
            "<script>" + (atlas / name).read_text(encoding="utf-8") + "</script>",
        )
    if 'href="/assets/' in html or 'src="/assets/' in html:
        raise ValueError("Demo wciąż odwołuje się do zewnętrznego pliku")
    out.write_text(html, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
