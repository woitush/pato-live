"""Play thousands of synthetic chronicle events through the real store and
grade the papers it prints.

    python tools/press_sim.py --events 2500 [--seed 7] [--samples out.md] [--json out.json]

Events go in the way the store records them (Store.persist), and the press
writes editions the way it does on a real server. The report covers
repetition, timing, numbers that do not come from the facts, placeholders
left in the text, words no event confirms, and whether the archive survives a
change of library untouched.
"""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
import random
import re
import shutil
import statistics
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pato.contracts import Article  # noqa: E402
from pato.press import EXPERIMENTAL, LANGS, Library, Press, clash  # noqa: E402
from pato.store import Store  # noqa: E402

NAMES = {"p1": "Riva", "p2": "Milo"}
SHIPS = [
    "Kaczor", "Kaczor 2", "Kaczor 3", "Nadzieja II", "Courier Express", "Mewa",
    "Untitled Space Craft", "Test", "Test 2", "Orzeł Biały", "Kret", "Szybki Lot",
    "Minmus Hopper", "Lander 7", "Duna Dream", "Jeb's Revenge", "Plan B",
]
NUMBER = re.compile(r"\d+(?:[.,]\d+)?")
# Low orbits a craft can really fly, in metres: above the terrain or the
# atmosphere and well inside the sphere of influence.
ORBITS = {
    "Kerbin": (71_000, 250_000), "Mun": (8_000, 500_000), "Minmus": (6_000, 400_000),
    "Duna": (42_000, 900_000), "Ike": (13_000, 300_000), "Eve": (90_000, 1_500_000),
    "Laythe": (50_000, 900_000), "Gilly": (7_000, 60_000),
}
SOI = {"Kerbin": 84_159_286, "Mun": 2_429_559, "Minmus": 2_247_428, "Duna": 47_921_949,
       "Ike": 1_049_599, "Eve": 85_109_365, "Laythe": 3_723_646, "Gilly": 126_123}


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat()


class World:
    """Two players flying evenings of plausible and implausible flights."""

    def __init__(self, store, rng, start, incidents=False):
        self.s, self.rng, self.t = store, rng, start
        self.incidents = incidents
        self.seq = defaultdict(int)
        self.sid = {}
        self.count = 0
        self.timing = []

    def record(self, player, kind, name, body, alt=None, touchdown=None, stage=None):
        self.t += self.rng.randint(20, 240)
        self.seq[player] += 1
        d = dict(
            session_id=self.sid[player], sequence=self.seq[player],
            observed_at_utc=iso(self.t), body=body, alt_m=alt, game_ut=float(self.t),
            player_id=player, source="demo", received_at=iso(self.t),
        )
        if name:
            d["vessel_name"] = name
        if stage is not None:
            d["stage"] = stage
        self.s.track[player].touchdown = None if touchdown is None else {"speed_m_s": touchdown}
        with self.s.db:
            self.s.persist(player, d, self.t, self.t, kind)
        began = time.perf_counter()
        self.s.write_press()
        self.timing.append(time.perf_counter() - began)
        self.count += 1

    def touchdown(self):
        r = self.rng.random()
        if r < 0.15:
            return None
        if r < 0.35:
            return round(self.rng.uniform(8, 22), 1)
        if r < 0.6:
            return round(self.rng.uniform(0.3, 2.0), 1)
        return round(self.rng.uniform(2.1, 7.9), 1)

    def orbit(self, body):
        return self.rng.randint(*ORBITS[body])

    def flight(self, player):
        rng = self.rng
        name = rng.choice(SHIPS) if rng.random() > 0.05 else None
        self.record(player, "launch", name, "Kerbin", alt=80)
        if rng.random() < 0.5:
            self.record(player, "staging", name, "Kerbin", stage=rng.randint(0, 5))
        roll = rng.random()
        if roll < 0.25:  # reverted at once: the same name goes up again
            return
        if roll < 0.4:  # suborbital hop
            kind = "splashdown" if rng.random() < 0.4 else "landing"
            self.record(player, kind, name, "Kerbin", alt=0, touchdown=self.touchdown())
            return
        self.record(player, "orbit", name, "Kerbin", alt=self.orbit("Kerbin"))
        if self.incidents and rng.random() < 0.15:
            # Incidents the real collector cannot detect yet: only here.
            kind = rng.choice(["crash", "deorbit", "docking", "fuel_out", "rescue"])
            self.record(player, kind, name, "Kerbin", alt=0 if kind == "crash" else self.orbit("Kerbin"))
            if kind in ("crash", "deorbit"):
                return
        if rng.random() < 0.55:
            target = rng.choice(["Mun", "Mun", "Minmus", "Duna", "Ike", "Eve", "Laythe", "Gilly"])
            self.record(player, "orbit", name, target, alt=self.orbit(target))
            if rng.random() < 0.7:
                kind = "splashdown" if target in ("Laythe", "Eve") and rng.random() < 0.5 else "landing"
                self.record(player, kind, name, target, alt=0, touchdown=self.touchdown())
                if rng.random() < 0.6:
                    self.record(player, "launch", name, target, alt=50)
                    self.record(player, "orbit", name, target, alt=self.orbit(target))
                else:
                    return
            self.record(player, "orbit", name, "Kerbin", alt=self.orbit("Kerbin"))
        if rng.random() < 0.85:
            kind = "splashdown" if rng.random() < 0.5 else "landing"
            self.record(player, kind, name, "Kerbin", alt=0, touchdown=self.touchdown())

    def evening(self):
        players = ["p1", "p2"] if self.rng.random() < 0.75 else [self.rng.choice(["p1", "p2"])]
        for p in players:
            self.sid[p] = f"{p}-{self.t}"
            self.seq[p] = 0
        if self.rng.random() < 0.3:
            with self.s.db:
                self.s.db.execute("INSERT INTO missions(started,kind) VALUES (?,?)", (self.t, "mun-landing"))
        for _ in range(self.rng.randint(2, 9)):
            self.flight(self.rng.choice(players))
        # Both collectors go quiet; the desk runs every half minute after that.
        self.t += 3600
        self.s.tick(self.t)


def allowed_numbers(facts):
    out = set()
    for key, value in facts.items():
        if isinstance(value, dict):
            out |= allowed_numbers(value)
            continue
        if isinstance(value, bool) or value is None:
            continue
        if isinstance(value, (int, float)):
            for v in (value, value / 1000 if key in ("alt_m", "alt_km") else None):
                if v is None:
                    continue
                for digits in (0, 1):
                    text = f"{v:.{digits}f}"
                    out |= {text, text.replace(".", ",")}
    return out


def grade(store, lib):
    rows = store.db.execute("SELECT issue, category, tier, data FROM editions ORDER BY issue").fetchall()
    frags = {f.id: f for f in lib.fragments}
    motif_count = {lang: Counter() for lang in LANGS}
    columns = Counter()
    forbidden = lib.lexicon["forbidden"]
    first_re = {lang: re.compile(lib.lexicon["first_words"][lang]) for lang in LANGS}
    record_re = {lang: re.compile(lib.lexicon["record_words"][lang]) for lang in LANGS}
    problems = []
    uses = defaultdict(list)  # (lang, voice, slot, fragment) -> issues
    texts = defaultdict(list)  # (lang, voice) headline text -> issues
    motif_clash = 0
    recent = []
    tiers, cats, status = Counter(), Counter(), Counter()
    articles = 0
    for issue, cat, tier, raw in rows:
        data = json.loads(raw)
        tiers[tier] += 1
        cats[cat] += 1
        motifs = set().union(*(set(m) for m in data.get("motifs", {}).values())) if data.get("motifs") else set()
        if motifs & set().union(*recent) if recent else False:
            motif_clash += 1
        recent = (recent + [motifs])[-3:]
        for voice, langs in data.get("picks", {}).items():
            for lang, slots in langs.items():
                for slot, frag in slots.items():
                    uses[lang, voice, slot, frag].append(issue)
        facts = data.get("context", {}).get("facts", {})
        allowed = allowed_numbers(facts)
        alt, body = facts.get("alt_m"), facts.get("body")
        if alt is not None and body in SOI and not 0 <= alt < SOI[body]:
            problems.append(f"#{issue}: altitude {alt} m is outside the sphere of {body}")
        for voice, langs in data.get("picks", {}).items():
            for lang, slots in langs.items():
                said = set()
                columns[lang] += 1
                column_motifs = set()
                for slot, frag in slots.items():
                    f = frags.get(frag)
                    if f is None:
                        continue
                    if clash(f.says, said):
                        problems.append(f"#{issue} {lang}: {slot} contradicts the column ({sorted(f.says)})")
                    hard = "hard" in data["context"].get("tags", ())
                    if hard and "congrats" in f.motifs and "hard" not in f.when:
                        problems.append(f"#{issue} {lang}: {slot} praises a hard landing")
                    said |= f.says
                    column_motifs |= f.motifs
                motif_count[lang].update(column_motifs)
        for a in data["articles"]:
            articles += 1
            status[a["status"]] += 1
            if cat not in EXPERIMENTAL:  # not in the public contract until detected
                Article.model_validate(a)
            for lang, col in (("pl", a), ("en", a["en"])):
                texts[lang, a["editorial_voice"]].append((col["satire"], issue))
                if [b["text"] for b in col["blocks"]] != col["paragraphs"]:
                    problems.append(f"#{issue} {lang}: blocks differ from paragraphs")
                full = " ".join([col["satire"], *col["paragraphs"]] + [x["title"] + " " + x["text"] for x in col["extras"]])
                clean = full
                for name in [facts.get("ship"), *NAMES.values()]:
                    if name:
                        clean = clean.replace(name, "")
                for n in NUMBER.findall(clean):
                    if n not in allowed:
                        problems.append(f"#{issue} {lang}: number {n} is not a fact ({cat})")
                if "{" in full or "}" in full:
                    problems.append(f"#{issue} {lang}: placeholder left in text")
                low = clean.lower()
                for word in forbidden[lang] if cat not in EXPERIMENTAL else ():
                    if word in low:
                        problems.append(f"#{issue} {lang}: '{word}'")
                for b in col["blocks"]:
                    if b["role"] == "quote" and any(n in b["text"] for n in NAMES.values()):
                        problems.append(f"#{issue} {lang}: a quote names a player")
                if cat.endswith("_first") and first_re[lang].search(low) and not record_re[lang].search(low):
                    problems.append(f"#{issue} {lang}: a first without 'on record'")
                if "  " in full or re.search(r" [,.;:!?]", full):
                    problems.append(f"#{issue} {lang}: spacing")
            if len(a["paragraphs"]) != len(a["en"]["paragraphs"]) or not a["paragraphs"]:
                problems.append(f"#{issue}: paragraph count differs between languages")
    gaps = defaultdict(list)
    for (lang, voice, slot, frag), issues in uses.items():
        gaps[lang, slot] += [b - a for a, b in zip(issues, issues[1:])]
    repetition = {}
    for (lang, slot), g in sorted(gaps.items()):
        n = sum(1 for k, v in uses.items() if k[0] == lang and k[2] == slot for _ in v)
        distinct = sum(1 for k in uses if k[0] == lang and k[2] == slot)
        repetition[f"{lang}.{slot}"] = dict(
            printed=n, distinct=distinct,
            min_gap=min(g) if g else None,
            p10_gap=sorted(g)[len(g) // 10] if g else None,
            median_gap=statistics.median(g) if g else None,
        )
    headline_unique = {
        f"{lang}/{voice}": round(len({t for t, _ in v}) / len(v), 3) for (lang, voice), v in texts.items()
    }
    motifs = {
        lang: {m: round(100 * n / max(1, columns[lang]), 1) for m, n in c.most_common()}
        for lang, c in motif_count.items()
    }
    return dict(
        editions=len(rows), published=sum(n for t, n in tiers.items() if t != "folded"),
        motifs_per_100_columns=motifs,
        articles=articles, tiers=dict(tiers), categories=dict(cats),
        status=dict(status), repetition=repetition, headline_unique_ratio=headline_unique,
        motif_clashes=motif_clash, problems=problems,
    )


def archive(store):
    return [tuple(r) for r in store.db.execute("SELECT issue, key, data FROM editions ORDER BY issue")]


def samples(store, path, per_category=3, seed=1):
    rng = random.Random(seed)
    rows = store.db.execute("SELECT issue, category, tier, data FROM editions WHERE tier!='folded' ORDER BY issue").fetchall()
    by_cat = defaultdict(list)
    for r in rows:
        by_cat[r[1]].append(r)
    out = ["# Przykładowe wydania z symulacji\n"]
    for cat in sorted(by_cat):
        out.append(f"\n## {cat}\n")
        for issue, _, tier, raw in rng.sample(by_cat[cat], min(per_category, len(by_cat[cat]))):
            data = json.loads(raw)
            f = data["context"]["facts"]
            facts = ", ".join(f"{k}={v}" for k, v in f.items() if v not in (None, [], {}) and k != "type")
            out.append(f"\n### Nr {issue} · {tier} · {', '.join(data['context']['tags'])}\n\n*Fakty: {facts}*\n")
            for a in data["articles"]:
                for lang, col in (("PL", a), ("EN", a["en"])):
                    out.append(f"\n**{a['editorial_voice']} · {lang} — {col['satire']}**\n")
                    for p in col["paragraphs"]:
                        out.append(f"\n{p}\n")
                    for x in col["extras"]:
                        out.append(f"\n> **{x['title']}** {x['text']}\n")
    Path(path).write_text("".join(out), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--events", type=int, default=2500)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--samples")
    ap.add_argument("--json")
    ap.add_argument("--library", help="a newsroom folder other than pato/newsroom")
    ap.add_argument("--experimental", action="store_true", help="also print incidents")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        lib = Library(args.library) if args.library else Library()
        store = Store(Path(tmp) / "sim.db", names=NAMES, press=Press(NAMES, lib, args.experimental))
        world = World(store, random.Random(args.seed), 1_700_000_000, args.experimental)
        began = time.perf_counter()
        while world.count < args.events:
            world.evening()
        wall = time.perf_counter() - began
        result = grade(store, store.press.lib)
        t = sorted(world.timing)
        result.update(
            events=world.count,
            summaries=store.db.execute("SELECT count(*) FROM editions WHERE category='summary'").fetchone()[0],
            ms_per_event=dict(
                median=round(statistics.median(t) * 1000, 2),
                p95=round(t[int(len(t) * 0.95)] * 1000, 2),
                max=round(t[-1] * 1000, 2),
            ),
            wall_s=round(wall, 1),
            library=store.press.lib.version,
            fragments=len(store.press.lib.fragments),
        )
        # Archive stability: a different library, a restart, a second pass.
        before = archive(store)
        before_history = store.history()
        store.close()
        other = Path(tmp) / "newsroom"
        shutil.copytree(lib.root, other)
        for f in (other / "pl").glob("*.toml"):
            f.write_text(f.read_text("utf-8").replace("PATO", "PATO-2"), "utf-8")
        changed = Library(other)
        store = Store(Path(tmp) / "sim.db", names=NAMES, press=Press(NAMES, changed, args.experimental))
        store.write_press()
        store.tick(world.t + 7200)
        result["archive"] = dict(
            library_changed=changed.version != result["library"],
            editions_unchanged=archive(store) == before,
            history_unchanged=store.history() == before_history,
        )
        if args.samples:
            samples(store, args.samples)
        store.close()
    kinds = Counter(re.sub(r"#\d+ |\d+(\.\d+)?|\(.*\)", "", p).strip() for p in result["problems"])
    shown = dict(result, problems=result["problems"][:40], problem_count=len(result["problems"]),
                 problem_kinds=dict(kinds.most_common()))
    text = json.dumps(shown, ensure_ascii=False, indent=1)
    print(text)
    if args.json:
        Path(args.json).write_text(text, encoding="utf-8")
    ok = not result["problems"] and all(result["archive"].values())
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
