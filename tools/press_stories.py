"""Play whole fictional campaigns through the real store and print a sample
of the columns the paper actually wrote, for a human to judge.

    python tools/press_stories.py --out sample.md [--campaigns 6] [--count 30]

Every campaign is two pilots flying evenings over several weeks: random
flights, plus the habits that make running stories (one pilot who lands
hard, a lander left on another world, a joint Mun mission, a name used over
and over). Events go in the way the server records them: the event, then the
achievements, then the paper. Nothing in the sample is edited by hand.
"""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
import random
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pato.media import MediaPacks  # noqa: E402
from pato.press import Press  # noqa: E402
from pato.store import Store  # noqa: E402

PILOTS = [("Lena", "Oskar"), ("Riva", "Milo"), ("Jebediah", "Valentina"), ("Zenek", "Halina"),
          ("Kora", "Brat"), ("Ala", "Olek")]
SHIPS = ["Kaczor", "Kaczor 2", "Mewa", "Test 2", "Orzeł Biały", "Kret", "Plan B", "Minmus Hopper",
         "Duna Dream", "Szybki Lot", "Nadzieja II", "Lander 7", "Courier Express"]
ORBIT = {"Kerbin": (72_000, 180_000), "Mun": (9_000, 60_000), "Minmus": (7_000, 40_000),
         "Duna": (45_000, 120_000), "Ike": (14_000, 50_000), "Eve": (95_000, 200_000)}
DAY = 86400


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat()


# A stand-in picture library: blank images whose names say what they would
# show, tagged the way a real pack is. It shows which picture the desk picks
# for each column; none of it is published.
SAMPLE_PICTURES = [
    # name, events, topics, institutions, roles
    ("start-rakiety", ["launch"], [], [], []),
    ("ladownik-na-powierzchni", ["landing"], [], [], []),
    ("statek-na-orbicie", ["orbit"], [], [], []),
    ("kapsula-w-oceanie", ["splashdown"], ["splashdown", "return"], ["marine"], []),
    ("biuro-ubezpieczyciela", [], ["insurance", "scandal", "investigation"], ["insurer"], []),
    ("aktuariusz-z-segregatorem", [], ["insurance", "accounting", "resignation"], ["insurer"], []),
    ("rejestr-nazw", [], ["registry", "naming", "bureaucracy"], ["naming"], []),
    ("tablica-wyscigu", [], ["race", "rivalry", "feud", "first"], [], []),
    ("kolonia-na-obcym-swiecie", [], ["colony", "settlement", "monument"], ["surface"], []),
    ("mownica-biura-prasowego", [], ["presser", "spokesperson", "versions"], ["press"], []),
    ("ceremonia-odznaczen", [], ["ceremony", "achievement", "congrats", "record"], [], []),
    ("hala-montazowa", [], ["engineering", "labour", "union", "night"], [], []),
    ("wspolna-misja", [], ["mission", "orbit"], [], []),
    ("rada-nadzoru", [], ["regulation", "investigation"], ["oversight"], []),
    ("przeciek-w-kopercie", [], ["scandal"], ["leaks"], []),
    ("cysterna-paliwa", [], [], ["fuel"], []),
    ("reklama-pato-travel", [], ["travel", "tourism", "ads"], [], ["ad"]),
    ("reklama-ubezpieczenia", [], ["insurance", "ads"], ["insurer"], ["ad"]),
]


def sample_pictures(root):
    from PIL import Image
    folder = root / "redakcja"
    folder.mkdir(parents=True)
    assets = []
    for name, events, topics, insts, roles in SAMPLE_PICTURES:
        Image.new("RGB", (32, 18), "gray").save(folder / f"{name}.png", "PNG")
        assets.append(dict(id=name, file=f"{name}.png", kind="public", distribution="approved",
                           events=events, categories=[], characters=[], locations=[], topics=topics,
                           institutions=insts, roles=roles or ["figure"],
                           provenance=dict(source="sample", credit="press_stories", permission="sample")))
    (folder / "manifest.json").write_text(json.dumps(dict(version=1, id="redakcja", assets=assets)), encoding="utf-8")
    return MediaPacks(root)


class Campaign:
    def __init__(self, path, seed, names, media=None):
        self.rng = random.Random(seed)
        self.names = dict(zip(("p1", "p2"), names))
        self.s = Store(path, names=self.names, press=Press(self.names, media=media))
        self.t = 1_765_000_000 + seed * 1000  # a December evening, 19:00 or so
        with self.s.db:
            self.s.db.execute("UPDATE progression SET value=? WHERE key='activated'", (repr(float(self.t - 60)),))
        self.seq = defaultdict(int)
        self.sid = {}
        self.evening_no = 0
        self.evening_of = {}  # issue -> evening
        # Each campaign has its habits: who lands hard, who leaves landers behind.
        self.heavy = self.rng.choice(["p1", "p2"])
        self.favourite = {p: self.rng.choice(SHIPS) for p in ("p1", "p2")}

    def record(self, player, kind, name, body, alt=None, touchdown=None):
        self.t += self.rng.randint(90, 420)
        self.seq[player] += 1
        d = dict(session_id=self.sid[player], sequence=self.seq[player], observed_at_utc=iso(self.t),
                 body=body, alt_m=alt, game_ut=float(self.t), player_id=player, source="demo",
                 received_at=iso(self.t), vessel_name=name)
        self.s.track[player].touchdown = None if touchdown is None else {"speed_m_s": touchdown}
        with self.s.db:
            self.s.persist(player, d, self.t, self.t, kind)
        self.s.update_achievements(self.t)
        before = self.s.db.execute("SELECT coalesce(max(issue),0) FROM editions").fetchone()[0]
        self.s.write_press()
        for (issue,) in self.s.db.execute("SELECT issue FROM editions WHERE issue>?", (before,)):
            self.evening_of[issue] = self.evening_no

    def speed(self, player):
        r = self.rng.random()
        hard = 0.3 if player == self.heavy else 0.1
        if r < hard:
            return round(self.rng.uniform(8.5, 19.5), 1)
        if r < hard + 0.2:
            return round(self.rng.uniform(0.4, 1.9), 1)
        if r < hard + 0.3:
            return None
        return round(self.rng.uniform(2.2, 7.5), 1)

    def flight(self, p, target=None, stay=False):
        rng = self.rng
        name = self.favourite[p] if rng.random() < 0.45 else rng.choice(SHIPS)
        self.record(p, "launch", name, "Kerbin", alt=90)
        if rng.random() < 0.12:
            return  # reverted at once in a real game: here it simply ends
        if rng.random() < 0.15:
            self.record(p, rng.choice(["landing", "splashdown"]), name, "Kerbin", alt=0, touchdown=self.speed(p))
            return
        self.record(p, "orbit", name, "Kerbin", alt=rng.randint(*ORBIT["Kerbin"]))
        target = target or (rng.choice(["Mun", "Mun", "Minmus", "Duna", "Ike", "Eve"]) if rng.random() < 0.6 else None)
        if target:
            self.record(p, "orbit", name, target, alt=rng.randint(*ORBIT[target]))
            if rng.random() < 0.8:
                self.record(p, "landing", name, target, alt=0, touchdown=self.speed(p))
                if stay:
                    return name, target
                if rng.random() < 0.25:
                    return  # left behind: a candidate for the colonisation office
                self.record(p, "launch", name, target, alt=60)
                self.record(p, "orbit", name, target, alt=rng.randint(*ORBIT[target]))
            self.record(p, "orbit", name, "Kerbin", alt=rng.randint(*ORBIT["Kerbin"]))
        if rng.random() < 0.85:
            kind = "splashdown" if rng.random() < 0.5 else "landing"
            self.record(p, kind, name, "Kerbin", alt=0, touchdown=self.speed(p))

    def evening(self, mission=False, colony=None):
        self.evening_no += 1
        rng = self.rng
        players = ["p1", "p2"] if rng.random() < 0.8 else [rng.choice(["p1", "p2"])]
        for p in players:
            self.sid[p] = f"{p}-{self.t}"
            self.seq[p] = 0
        if mission:
            with self.s.db:
                self.s.db.execute("INSERT INTO missions(started,kind) VALUES (?,?)", (self.t, "mun-landing"))
            for p in ("p1", "p2"):
                self.sid.setdefault(p, f"{p}-{self.t}")
                self.flight(p, target="Mun")
        if colony:
            left = self.flight(colony, target="Duna", stay=True)
            if left:
                self.left = (colony, *left)
        for _ in range(rng.randint(2, 6)):
            self.flight(rng.choice(players))
        self.t += 3600
        self.s.tick(self.t)

    def comeback(self):
        """The lander left on another world takes off again, weeks later."""
        if not getattr(self, "left", None):
            return
        p, name, body = self.left
        self.evening_no += 1
        self.sid[p] = f"{p}-{self.t}"
        self.seq[p] = 0
        self.record(p, "launch", name, body, alt=60)
        self.record(p, "orbit", name, body, alt=self.rng.randint(*ORBIT[body]))
        self.t += 3600
        self.s.tick(self.t)
        self.left = None

    def play(self, evenings):
        rng = self.rng
        mission_at = rng.randint(2, evenings - 2)
        colony_at = rng.randint(1, 3)
        comeback_at = colony_at + rng.randint(3, 5)
        for n in range(evenings):
            self.evening(mission=n == mission_at, colony=rng.choice(["p1", "p2"]) if n == colony_at else None)
            if n == comeback_at:
                self.comeback()
            # Between evenings: a day or several.
            self.t += rng.choice([1, 1, 2, 3, 4]) * DAY - 3 * 3600


def columns(campaign, cno):
    out = []
    for issue, tier, category, raw in campaign.s.db.execute(
        "SELECT issue, tier, category, data FROM editions WHERE tier NOT IN ('folded') ORDER BY issue"
    ):
        data = json.loads(raw)
        for a in data.get("articles", []):
            # The story this very column tells: the other paper may have used the library.
            voice = "official" if a["editorial_voice"] == "PATO Official" else "times"
            told = data.get("picks", {}).get(voice, {}).get("pl", {}).get("scenario")
            out.append(dict(campaign=cno, issue=issue, tier=tier, category=category, story=told,
                            series=a.get("series"), voice=a["editorial_voice"], article=a,
                            evening=campaign.evening_of.get(issue, 0), pilots=campaign.names))
    return out


def words(a, lang):
    t = a if lang == "pl" else a["en"]
    return sum(len(p.split()) for p in t["paragraphs"]) + len(t["satire"].split())


def render(n, c, lang="pl"):
    a = c["article"]
    t = a if lang == "pl" else a["en"]
    kind = c["story"] or "biblioteka fragmentów"
    series = c["series"]
    part = f" · {series['title'][lang]}, część {series['part']}" if series else ""
    lines = [f"### {n:02d}. {t['satire']}", "",
             f"*{c['voice']} · kampania {c['campaign']} · wieczór {c['evening']} · wydanie {c['issue']} · "
             f"{c['category']} · {c['tier']} · scenariusz: {kind}{part} · {words(a, lang)} słów · {lang.upper()}*", ""]
    for p in t["paragraphs"]:
        lines += [p.replace("\n", "  \n"), ""]
    shown = [a.get("media_id")] + [m["media_id"] for m in a.get("media_more", [])]
    shown = [m.split(":", 1)[-1] for m in shown if m]
    lines += [f"*Obraz: {', '.join(shown) if shown else 'brak (tekst bez ilustracji)'}*", ""]
    for x in t.get("extras", []):
        tag = "Ramka faktów" if x.get("role") == "facts" else ("Reklama" if x["format"] == "ad" else "Ramka")
        art = f" (obraz: {x['media_id'].split(':', 1)[-1]})" if x.get("media_id") else ""
        lines += [f"> **{tag} · {x['title']}**{art}  ", f"> {x['text']}", ""]
    return "\n".join(lines)


def pick(all_cols, count, rng):
    """A sample a reader can judge: the required stories first, then variety."""
    chosen, seen = [], set()

    heads = set()

    def take(c):
        key = (c["campaign"], c["issue"], c["voice"])
        head = c["article"]["satire"].split(":")[-1].split(".")[-1]
        if key not in seen and head not in heads:
            heads.add(head)
            seen.add(key)
            chosen.append(c)

    # One affair in three consecutive episodes, Times column, from one campaign.
    by_series = defaultdict(list)
    for c in all_cols:
        if c["series"] and c["series"]["id"].startswith("insurance") and c["voice"] == "The Kerbin Times":
            by_series[(c["campaign"], c["series"]["id"])].append(c)
    # Three consecutive episodes ending in the escalating third one, from the
    # start of an affair when a campaign has that.
    runs = []
    for cols in by_series.values():
        for i, c in enumerate(cols):
            if c["story"] == "insurance_3" and i >= 2:
                runs.append(cols[i - 2:i + 1])
    runs.sort(key=lambda r: r[0]["story"] != "insurance_1")
    best = runs[0] if runs else max(by_series.values(), key=len, default=[])[:3]
    for c in best:
        take(c)
    # The agency's answer to the third episode, in its own paper.
    if len(best) >= 3:
        for c in all_cols:
            if c["campaign"] == best[2]["campaign"] and c["issue"] == best[2]["issue"] and c["voice"] == "PATO Official":
                take(c)
    must = ["mission", "accountant", "hammer", "badge", "union_night", "colony", "colony_end", "insurance_soft", "registry",
            "race_catchup_orbit", "race_catchup_landing", "race_lead", "first_world", "record_soft",
            "mun_orbit", "mun_landing",
            "orbit_debut", "conference", "insurance_interview", "insurance_return", "insurance_n"]
    for key in must:
        found = [c for c in all_cols if c["story"] == key]
        rng.shuffle(found)
        voices = sorted({c["voice"] for c in found})
        for v in voices[:2 if key in ("mission", "orbit_debut", "race_catchup_orbit") else 1]:
            take(next(c for c in found if c["voice"] == v))
    # The ordinary library still writes most columns: show some for comparison.
    plain = [c for c in all_cols if not c["story"] and c["tier"] in ("news", "feature", "special")]
    rng.shuffle(plain)
    for c in plain:
        if len(chosen) >= count:
            break
        take(c)
    return chosen[:count]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--campaigns", type=int, default=6)
    ap.add_argument("--evenings", type=int, default=12)
    ap.add_argument("--count", type=int, default=30)
    ap.add_argument("--seed", type=int, default=11)
    args = ap.parse_args()
    all_cols, stats = [], Counter()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        media = sample_pictures(Path(tmp) / "media")
        for n in range(args.campaigns):
            camp = Campaign(Path(tmp) / f"c{n}.db", args.seed * 100 + n, PILOTS[n % len(PILOTS)], media)
            camp.play(args.evenings)
            cols = columns(camp, n + 1)
            all_cols += cols
            for c in cols:
                stats[c["story"] or "-"] += 1
            camp.s.close()
    rng = random.Random(args.seed)
    chosen = pick(all_cols, args.count, rng)
    chosen.sort(key=lambda c: (c["campaign"], c["issue"], c["voice"]))
    out = [
        "# PATO LIVE: 30 artykułów z reformy redakcyjnej",
        "",
        f"Wygenerowane przez silnik z gałęzi feature/editorial-scenarios: {args.campaigns} fikcyjnych kampanii, po "
        f"{args.evenings} wieczorów lotów, dwóch pilotów w każdej. Telemetria jest zmyślona, ale przechodzi przez "
        "prawdziwy serwer: zdarzenie, osiągnięcia, gazeta. Teksty nie były poprawiane ręcznie.",
        "",
        "Nad każdym tekstem jest metryczka: redakcja, kampania, wieczór, numer wydania, scenariusz i długość. "
        "„Biblioteka fragmentów” oznacza kolumnę złożoną starym sposobem, dla porównania. "
        "Linia „Obraz” podaje ilustrację wybraną przez redakcję z zastępczej paczki: puste obrazki, których nazwy "
        "mówią, co przedstawiałyby, otagowane jak prawdziwe. Zdjęć z gry tu nie ma, bo fikcyjne loty ich nie robią.",
        "",
        "Kolumny wszystkich kampanii według scenariusza: "
        + ", ".join(f"{k} {v}" for k, v in stats.most_common()),
        "",
    ]
    # A few columns in English, to show that desk too: never the affair's own episodes.
    english, library = set(), [c for c in chosen if not c["story"]]
    english |= {id(c) for c in chosen if c["story"] == "colony_end"}
    english |= {id(c) for c in chosen if c["story"] == "race_catchup_orbit" and c["voice"] == "PATO Official"}
    english |= {id(c) for c in library[:1]}
    camp = None
    for i, c in enumerate(chosen, 1):
        if c["campaign"] != camp:
            camp = c["campaign"]
            p = c["pilots"]
            out += [f"## Kampania {camp} · piloci: {p['p1']} i {p['p2']}", ""]
        lang = "en" if id(c) in english else "pl"
        out += [render(i, c, lang), "---", ""]
    Path(args.out).write_text("\n".join(out), encoding="utf-8", newline="\n")
    print(f"{len(chosen)} articles written to {args.out}")
    print(dict(stats))


if __name__ == "__main__":
    main()
