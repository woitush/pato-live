"""Procedural satirical press of PATO LIVE.

Two newsrooms write about each confirmed chronicle event: PATO Official, the
agency's own voice, and The Kerbin Times, which does not believe a word of it.
Texts are put together from fragments kept in pato/newsroom (guides/PRESS.md
explains how to write them). Facts come only from the chronicle. The
institutions and their spokespeople are fiction, and no quote is ever put in a
player's mouth.

An edition is written once, right after its event is recorded, and stored. A
new library never changes what the paper has already printed. A failure here
never costs an event: the chronicle commits first, and an event without an
edition is written later.
"""

from collections import Counter, defaultdict
from hashlib import blake2b
import json
import logging
from pathlib import Path
import random
import re
import tomllib

from .statistics import press_totals, tally
from .media import SATIRE_ANGLES, History, MediaRequest, moods_for
from . import craft, editorial, missions

log = logging.getLogger("pato.press")
ROOT = Path(__file__).with_name("newsroom")
LANGS = ("pl", "en")
VOICES = {"official": "PATO Official", "times": "The Kerbin Times"}
PRINTED = ("launch", "orbit", "landing", "splashdown")
# Crash reports have a confirmed source. The other incident families are
# available only to the tests and simulator through experimental=True.
EXPERIMENTAL = ("crash", "deorbit", "docking", "fuel_out", "rescue")
# A flyby is confirmed by the chronicle but has no fragments of its own. Its
# edition is folded unless a whole story is written about it (editorial.py).
STORY_ONLY = ("flyby",)
# Each category falls back on its parent's fragments.
PARENT = {
    "launch": "launch",
    "launch_first": "launch",
    "launch_repeat": "launch",
    "orbit": "orbit",
    "orbit_first": "orbit",
    "flyby": "flyby",
    "flyby_first": "flyby",
    "landing": "landing",
    "landing_first": "landing",
    "landing_hard": "landing",
    "landing_return": "landing",
    "mission_complete": "landing",
    "splashdown": "splashdown",
    "splashdown_return": "splashdown",
    "summary": "summary",
    "fallback": "fallback",
    **{k: k for k in EXPERIMENTAL},
}
# What the context may say about an event. Fragments select on these.
TAGS = frozenset(
    """ground_impact kerbin other_body first_pilot new_name repeat_session jubilee
    first_pilot_body first_agency_body hard soft normal unmeasured record_soft
    repeat_hard returned first_return mission_first mission_complete callback
    name_callback first_pilot_splash solo duo tie no_landing has_orbit has_landing
    busy quiet has_feature has_digest""".split()
)
SLOTS = ("headline", "lead", "body", "quote", "memory", "punch", "notice", "ad")
LAYOUT = {
    "brief": ("headline", "lead"),
    "news": ("headline", "lead", "body", "memory", "punch"),
    "feature": ("headline", "lead", "body", "quote", "memory", "punch"),
    "special": ("headline", "lead", "body", "quote", "memory", "punch", "notice"),
    "summary": ("headline", "lead", "body", "quote", "memory", "punch", "ad"),
}
TIERS = ("folded", "brief", "news", "feature", "special")
# Editorial policy. Every event scores its news value; the score gives the
# room it gets. Routine operations fold into the evening's summary.
TIER_AT = (("special", 85), ("feature", 55), ("news", 30), ("brief", 26))
HOUR = 3600
NEWS_PER_HOUR = 1  # routine news; milestones and crashes have their own tier
BRIEF_GAP_S = 3600  # at most one brief an hour
SAME_STORY_S = 3600  # the same category again anywhere in the agency
# Touchdown speed is the vertical speed of the reading before contact, up to a
# few seconds old at one reading a second. Only clear cases get a verdict.
HARD_M_S, SOFT_M_S = 8.0, 2.0
FRESH = 20  # editions a big story's own lead must have rested
JUBILEE = {25, 50, 100, 250, 500, 1000}
REPEAT_NEWS = {5, 10, 25, 50}
QUIET_S = 600  # both collectors silent this long: the evening is over
WINDOW_S = 12 * 3600  # a summary never reaches further back than this
MIN_SUMMARY = 3  # events an evening needs before it gets a summary
TOKEN = re.compile(r"\{(\w+)(?::(\w+))?\}")
NUMBERS = ("name_n", "hard_n", "total", "issue", "prev_issue", "hard_issue", "name_issue")
PHRASES = (
    ("s_launch", "launch"),
    ("s_orbit", "orbit"),
    ("s_landing", "landing"),
    ("s_splash", "splashdown"),
    ("lead_n", "launch"),
    ("s_minutes", "minute"),
)
FACT_KEYS = (
    "id", "type", "player_id", "vessel_name", "body", "real_timestamp", "game_ut", "alt_m",
)
OPPOSITE = {"silent": "spoke", "spoke": "silent", "shown": "hidden", "hidden": "shown"}
MOTIF_WINDOW = 6  # editions whose motifs a new column avoids
QUOTE = {"pl": ("„", "”", " – "), "en": ("“", "”", " — ")}
INNER = {"pl": str.maketrans("„”", "»«"), "en": str.maketrans("“”", "‘’")}
# Facts from the record that a column states once: a second paragraph
# repeating "the 25th hard landing" reads like a glitch, not a running joke.
STORY = {"hard_n", "hard_issue", "prev_issue", "name_n", "total", "record_prev", "name_issue"}


class Fragment:
    def __init__(self, lang, source, spec):
        self.lang, self.source = lang, source
        self.text = " ".join(str(spec["text"]).split())
        self.title = " ".join(spec["title"].split()) if spec.get("title") else None
        self.slot = spec.get("slot")
        self.voice = spec.get("voice", "any")
        self.cats = tuple(spec.get("cats", ()))
        self.angle = spec.get("angle")
        self.angles = tuple(spec.get("angles", ()))
        self.when = frozenset(spec.get("when", ()))
        self.unless = frozenset(spec.get("unless", ()))
        self.motifs = frozenset(spec.get("motifs", ()))
        self.declared = spec.get("says")
        self.says = frozenset()
        self.inst = spec.get("inst")
        self.tokens = [m.groups() for m in TOKEN.finditer(self.text + " " + (self.title or ""))]
        self.needs = {name for name, arg in self.tokens if not arg}
        self.story = {re.sub(r"_ord(_[mfn])?$", "", n) for n in self.needs} & STORY
        self.refers = {arg for name, arg in self.tokens if arg}
        self.id = lang + "." + blake2b(self.text.encode(), digest_size=5).hexdigest()


class Library:
    """Every fragment of both languages, plus the shared lexicon."""

    def __init__(self, root=ROOT):
        self.root = Path(root)
        lexicon = (self.root / "lexicon.toml").read_bytes()
        self.lexicon = tomllib.loads(lexicon.decode("utf-8"))
        self.institutions = {i["id"]: i for i in self.lexicon["institution"]}
        digest = blake2b(lexicon, digest_size=6)
        self.fragments = []
        for lang in LANGS:
            for path in sorted((self.root / lang).glob("*.toml")):
                raw = path.read_bytes()
                digest.update(path.name.encode() + raw)
                for group in tomllib.loads(raw.decode("utf-8")).get("group", []):
                    for item in group.get("texts", ()):
                        spec = {k: v for k, v in group.items() if k != "texts"}
                        spec.update(item if isinstance(item, dict) else {"text": item})
                        self.fragments.append(Fragment(lang, f"{lang}/{path.name}", spec))
        self.version = digest.hexdigest()
        self.by_slot = defaultdict(list)
        self.agency = set(self.lexicon.get("agency", {}).get("units", ()))
        for f in self.fragments:
            self.read(f)
            self.by_slot[f.lang, f.slot].append(f)

    def read(self, f):
        """States and motifs a fragment carries, from its words."""
        lex, lang = self.lexicon, f.lang
        text = (f.text + " " + (f.title or "")).lower()
        f.motifs = f.motifs | {
            m for m, rx in lex.get("motifs", {}).get(lang, {}).items() if re.search(rx, text)
        }
        if f.declared is not None:
            f.says = frozenset(f.declared)
            return
        says = {
            st for st, rx in lex.get("states", {}).get(lang, {}).items()
            if re.search(rx, text) and not (f.slot == "quote" and st.startswith("silent:"))
        }
        named = f.refers | ({f.inst} if f.inst else set()) | {
            i for i, inst in self.institutions.items() if inst[lang]["name"].lower() in text
        }
        if f.slot == "quote" and f.inst:
            says.add("spoke:" + ("agency" if f.inst in self.agency else f.inst))
        silence = lex.get("states", {}).get("silence", {}).get(lang)
        if silence and f.slot != "quote" and re.search(silence, text):
            # A quote that refuses to comment is still the speaker speaking.
            says |= {"silent:" + ("agency" if i in self.agency else i) for i in named}
        f.says = frozenset(says)


def clash(says, said):
    """Whether a paragraph contradicts what the column has already said."""
    for state in says:
        kind, _, who = state.partition(":")
        if kind in OPPOSITE and f"{OPPOSITE[kind]}:{who}" in said:
            return True
    return False


def plural(n, forms, lang):
    if lang == "en":
        return forms[0] if n == 1 else forms[1]
    if n == 1:
        return forms[0]
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return forms[1]
    return forms[2]


def number(x, lang, digits=1):
    text = f"{x:.{digits}f}"
    return text.replace(".", ",") if lang == "pl" else text


class Press:
    def __init__(self, names, library=None, experimental=False, media=None):
        self.media = media
        self.names = names
        self.lib = library or Library()
        self.failed = set()
        self.kinds = PRINTED + STORY_ONLY + (EXPERIMENTAL if experimental else ("crash",))
        # Events before this moment all have editions (or failed, and wait for
        # a restart). The first pass after a start looks at the whole chronicle.
        self.since = None

    # ---------- what the chronicle says ----------

    def prior(self, db, ts, player=None, sid=None, exists=False, **fields):
        """Events recorded before ts that match: how many, or whether any.

        The conditions use the expressions of the events_kind indexes
        (migration 004), so the cost follows the matching events, not the
        whole chronicle; `exists` stops at the first one.
        """
        sql, args = ["coalesce(json_extract(data,'$.reverted'),0)=0"], []
        if "type" in fields:
            sql.append("json_extract(data,'$.type')=?")
            args.append(fields.pop("type"))
        sql.append("ts < ?")
        args.append(ts)
        if player:
            sql.append("player=?")
            args.append(player)
        if sid:
            sql.append("sid=?")
            args.append(sid)
        for key, value in fields.items():
            sql.append(f"json_extract(data,'$.{key}')=?")
            args.append(value)
        where = " AND ".join(sql)
        # Within one session the session index is the short way; the planner
        # would otherwise walk every launch of the name in the whole history.
        table = "events INDEXED BY event_session" if sid else "events"
        if exists:
            return db.execute(f"SELECT EXISTS(SELECT 1 FROM {table} WHERE {where})", args).fetchone()[0]
        return db.execute(f"SELECT count(*) FROM {table} WHERE {where}", args).fetchone()[0]

    def same_vessel(self, db, ts, p, e):
        """SQL that picks earlier events of this very vessel, or None.

        With a vessel id that is the id. Without one, a name alone proves
        nothing across flights: the same vessel is the same name in the same
        session since its latest launch from Kerbin. Before such a launch is
        on record, the chronicle cannot tell, and the paper does not guess.
        """
        vid, name = e.get("vessel_id"), e.get("vessel_name")
        if vid:
            return "{t}player=? AND json_extract({t}data,'$.vessel_id')=?", [p, vid]
        if not name or not e.get("session_id"):
            return None
        start = db.execute(
            """SELECT max(ts) FROM events WHERE player=? AND sid=? AND ts<=?
            AND json_extract(data,'$.type')='launch' AND json_extract(data,'$.body')='Kerbin'
            AND json_extract(data,'$.vessel_name')=?
            AND coalesce(json_extract(data,'$.reverted'),0)=0""",
            (p, e["session_id"], ts, name),
        ).fetchone()[0]
        if start is None:
            return None
        return (
            "{t}player=? AND {t}sid=? AND {t}ts>=? AND json_extract({t}data,'$.vessel_name')=?",
            [p, e["session_id"], start, name],
        )

    def launches(self, db, ts):
        """The agency's launches before ts that still count in the career."""
        return self.prior(db, ts, type="launch")

    def vessel_prior(self, db, ts, vessel, **fields):
        """Whether this vessel has an earlier event that matches."""
        if not vessel:
            return 0
        sql = [vessel[0].format(t=""), "ts < ?", "coalesce(json_extract(data,'$.reverted'),0)=0"]
        args = [*vessel[1], ts]
        for key, value in fields.items():
            sql.append(f"json_extract(data,'$.{key}')=?")
            args.append(value)
        return db.execute("SELECT EXISTS(SELECT 1 FROM events WHERE " + " AND ".join(sql) + ")", args).fetchone()[0]

    def context(self, db, e, ts):
        """Facts and tags of one event, read from the chronicle up to its moment."""
        kind, p, name, body = e["type"], e["player_id"], e.get("vessel_name"), e.get("body")
        other = "p2" if p == "p1" else "p1"
        facts = dict(
            type=kind, pilot=self.names.get(p), other_pilot=self.names.get(other),
            ship=name, body=body,
        )
        tags = set()
        if kind == "crash" and e.get("analysis", {}).get("cause") == "terrain":
            tags.add("ground_impact")
        if body:
            tags.add("kerbin" if body == "Kerbin" else "other_body")
        vessel = self.same_vessel(db, ts, p, e)
        if vessel:
            row = db.execute(
                "SELECT d.issue FROM editions d JOIN events ev ON ev.id=d.key WHERE "
                + vessel[0].format(t="ev.")
                + " AND ev.ts<? AND coalesce(json_extract(ev.data,'$.reverted'),0)=0 AND d.tier!='folded' ORDER BY d.issue DESC LIMIT 1",
                [*vessel[1], ts],
            ).fetchone()
            if row:
                facts["prev_issue"] = row[0]
                tags.add("callback")
        if name and "callback" not in tags:
            # The same name earlier, but nothing says it is the same vessel.
            row = db.execute(
                """SELECT d.issue FROM editions d JOIN events e ON e.id=d.event_id
                WHERE d.player=? AND d.ship=? AND d.ts<?
                AND coalesce(json_extract(e.data,'$.reverted'),0)=0
                AND d.tier NOT IN ('folded','summary') ORDER BY d.ts DESC LIMIT 1""",
                (p, name, ts),
            ).fetchone()
            if row:
                facts["name_issue"] = row[0]
                tags.add("name_callback")
        if kind == "launch":
            facts["total"] = self.launches(db, ts) + 1
            if facts["total"] in JUBILEE:
                tags.add("jubilee")
            if not self.prior(db, ts, p, exists=True, type="launch"):
                tags.add("first_pilot")
            if name:
                if not self.prior(db, ts, p, exists=True, type="launch", vessel_name=name):
                    tags.add("new_name")
                facts["name_n"] = self.prior(db, ts, p, e["session_id"], type="launch", vessel_name=name) + 1
                if facts["name_n"] > 1:
                    tags.add("repeat_session")
        if kind == "orbit" and body:
            facts["alt_m"] = e.get("alt_m")
            if not self.prior(db, ts, p, exists=True, type="orbit", body=body):
                tags.add("first_pilot_body")
            if not self.prior(db, ts, exists=True, type="orbit", body=body):
                tags.add("first_agency_body")
            if self.vessel_prior(db, ts, vessel, type="orbit", body=body):
                # The way back passes the same orbit again: it only counts.
                tags.add("repeat_session")
        if kind == "flyby" and body and not self.prior(db, ts, p, exists=True, type="flyby", body=body):
            # Passing a body is its own first: it says nothing about an orbit or a landing.
            tags.add("first_pilot_body")
            if not self.prior(db, ts, exists=True, type="flyby", body=body):
                tags.add("first_agency_body")
        if kind in ("landing", "splashdown"):
            speed = e.get("touchdown_m_s")
            facts["touchdown"] = speed
            if speed is None:
                tags.add("unmeasured")
            else:
                tags.add("hard" if speed >= HARD_M_S else "soft" if speed <= SOFT_M_S else "normal")
            if body == "Kerbin" and self.vessel_prior(db, ts, vessel, type="orbit"):
                tags.add("returned")
                if not db.execute(
                    """SELECT 1 FROM editions WHERE player=? AND ts<?
                    AND category IN ('landing_return','splashdown_return') LIMIT 1""",
                    (p, ts),
                ).fetchone():
                    tags.add("first_return")
        if kind == "splashdown" and not self.prior(db, ts, p, exists=True, type="splashdown"):
            tags.add("first_pilot_splash")
        if kind == "landing" and body:
            if body != "Kerbin" and not self.prior(db, ts, p, exists=True, type="landing", body=body):
                tags.add("first_pilot_body")
                if not self.prior(db, ts, exists=True, type="landing", body=body):
                    tags.add("first_agency_body")
            hard = """SELECT e.id, d.issue FROM events e INDEXED BY events_hard LEFT JOIN editions d ON d.key=e.id
                WHERE json_extract(e.data,'$.type')='landing' AND e.player=? AND e.ts<?
                AND json_extract(e.data,'$.touchdown_m_s')>=?
                AND coalesce(json_extract(e.data,'$.reverted'),0)=0 ORDER BY e.ts DESC"""
            before = db.execute(hard, (p, ts, HARD_M_S)).fetchall()
            if "hard" in tags:
                facts["hard_n"] = len(before) + 1
                if before:
                    tags.add("repeat_hard")
                    if before[0][1]:
                        facts["hard_issue"] = before[0][1]
            if speed is not None:
                # Softest landing on this body so far, read in index order:
                # the cost does not grow with the number of landings.
                where = """json_extract(data,'$.type')='landing' AND json_extract(data,'$.body')=?
                    AND json_extract(data,'$.touchdown_m_s') IS NOT NULL AND ts<?
                    AND coalesce(json_extract(data,'$.reverted'),0)=0"""
                low = db.execute(
                    f"""SELECT json_extract(data,'$.touchdown_m_s') FROM events INDEXED BY events_touchdown WHERE {where}
                    ORDER BY json_extract(data,'$.touchdown_m_s') LIMIT 1""",
                    (body, ts),
                ).fetchone()
                n = db.execute(
                    f"SELECT count(*) FROM (SELECT 1 FROM events INDEXED BY events_touchdown WHERE {where} LIMIT 2)",
                    (body, ts),
                ).fetchone()[0]
                best = (low[0] if low else None, n)
                if best[1] >= 2 and speed < best[0] and "soft" in tags:
                    tags.add("record_soft")
                    facts["record_prev"] = best[0]
        if kind in ("landing", "orbit") and (status := missions.article_status(db, e, ts)):
            mission_kind, complete, evidence = status
            if mission_kind == "mun-landing":
                tags.add("mission_complete" if complete else "mission_first")
            elif mission_kind == "minmus-expedition" and complete:
                tags.add("minmus_complete")
            if complete and mission_kind != "kerbin-orbit":
                facts["mission_evidence"] = evidence
        category, score = self.classify(kind, tags, facts)
        tier = self.policy(db, ts, category, score)
        # A whole story when the chronicle supports one: a running affair, a
        # race between the pilots, an achievement. It never shrinks a column.
        unlocks = editorial.unlocks_of(db, e["id"])
        story = editorial.assignment(db, e, ts, tags, facts, unlocks)
        if story:
            tier = editorial.raise_tier(tier, story)
        if tier in ("brief", "news") and random.Random(e["id"]).random() < 0.5:
            # A callback in every column stops being one. Big stories keep it.
            tags -= {"callback", "name_callback"}
        return dict(facts=facts, tags=tags, category=category, tier=tier, score=score, story=story, unlocks=unlocks)

    @staticmethod
    def policy(db, ts, category, score):
        """How much room the paper gives a story, given what it printed lately.

        Big stories always run. News and briefs share a small hourly budget,
        the same kind of story steps down when it comes again,
        and whatever is left folds into the evening's summary.
        """
        tier = next((t for t, at in TIER_AT if score >= at), "folded")
        if tier not in ("news", "brief"):
            return tier
        again = db.execute(
            """SELECT 1 FROM editions d JOIN events e ON e.id=d.event_id
            WHERE d.category=? AND d.ts>? AND d.ts<=?
            AND coalesce(json_extract(e.data,'$.reverted'),0)=0
            AND d.tier NOT IN ('folded','summary') LIMIT 1""",
            (category, ts - SAME_STORY_S, ts),
        ).fetchone()
        if again:
            tier = "brief" if tier == "news" else "folded"
        lately = db.execute(
            """SELECT count(*), max(CASE WHEN d.tier='brief' THEN d.ts END)
            FROM editions d JOIN events e ON e.id=d.event_id
            WHERE d.ts>? AND d.ts<=? AND d.tier IN ('news','brief')
            AND coalesce(json_extract(e.data,'$.reverted'),0)=0""",
            (ts - HOUR, ts),
        ).fetchone()
        if lately[0] >= NEWS_PER_HOUR:
            return "folded"
        if tier == "brief" and lately[1] is not None and lately[1] > ts - BRIEF_GAP_S:
            return "folded"
        return tier

    @staticmethod
    def classify(kind, tags, facts):
        """Category of an event and its news value, 0 to 100.

        Firsts on record, shared successes and records lead; confirmed
        incidents and returns follow; routine traffic scores low and folds.
        """
        if kind in EXPERIMENTAL:
            return kind, 80
        if kind == "flyby":
            # No room of its own: only a whole story can raise it (editorial.py).
            return ("flyby_first" if "first_pilot_body" in tags else "flyby"), 0
        if kind == "launch":
            if "first_pilot" in tags:
                return "launch_first", 70
            if "jubilee" in tags:
                return ("launch_repeat" if "repeat_session" in tags else "launch"), 60
            if "repeat_session" in tags:
                return "launch_repeat", 0
            return "launch", 12 if "new_name" in tags else 8
        if kind == "orbit":
            if "first_pilot_body" in tags:
                special = "first_agency_body" in tags and "other_body" in tags
                return "orbit_first", 90 if special else 65
            if "repeat_session" in tags:
                return "orbit", 0
            return "orbit", 20 if "other_body" in tags else 5
        if kind == "splashdown":
            if "returned" in tags:
                return "splashdown_return", 60 if "first_return" in tags else 25
            return "splashdown", 30 if "first_pilot_splash" in tags else 10
        if "mission_complete" in tags:
            return "mission_complete", 95
        if "first_pilot_body" in tags:
            return "landing_first", 90 if "first_agency_body" in tags else 70
        if "mission_first" in tags:
            return ("landing_hard" if "hard" in tags else "landing"), 60
        if "returned" in tags:
            return "landing_return", 60 if "first_return" in tags else 25
        if "hard" in tags:
            return "landing_hard", 45 if facts.get("hard_n") in REPEAT_NEWS else 40
        if "record_soft" in tags:
            return "landing", 45
        return "landing", 12 if "kerbin" in tags else 20

    def summary_context(self, db, start, end):
        entries = db.execute(
            """SELECT player, json_extract(data,'$.type'), json_extract(data,'$.reverted')
            FROM events WHERE ts>? AND ts<=? AND json_extract(data,'$.type') NOT IN ('staging','crash','docking','undocking','flyby')""",
            (start, end),
        ).fetchall()
        rows = [(player, kind) for player, kind, reverted in entries if not reverted]
        by_pilot = tally(rows)
        counts = {k: sum(by_pilot[p, k] for p in self.names) for k in PRINTED}
        per = {p: sum(n for (pilot, _), n in by_pilot.items() if pilot == p) for p in self.names}
        launches = {p: by_pilot[p, "launch"] for p in self.names}
        first = db.execute(
            "SELECT min(first) FROM sessions WHERE last>? AND first<=?", (start, end)
        ).fetchone()[0]
        facts = dict(
            type="summary",
            reverted_events=len(entries) - len(rows),
            s_launch=counts["launch"],
            s_orbit=counts["orbit"],
            s_landing=counts["landing"],
            s_splash=counts["splashdown"],
            s_minutes=max(1, round((end - max(first or end, start)) / 60)) if first else None,
            players=[self.names[p] for p in self.names if per[p]],
            pilot_stats=press_totals(db, start, end),
        )
        duo = sum(1 for n in per.values() if n) == 2
        tags = {"duo" if duo else "solo"}
        top = sorted(launches.items(), key=lambda kv: -kv[1])
        if duo and len(top) > 1 and top[1][1] and top[0][1] == top[1][1]:
            # A tie needs a launch on both sides: nought all is no contest.
            tags.add("tie")
        elif top and top[0][1] and (len(top) < 2 or top[0][1] > top[1][1]):
            facts["lead_pilot"] = self.names[top[0][0]]
            facts["lead_n"] = top[0][1]
        if counts["launch"] and not (counts["landing"] or counts["splashdown"]):
            tags.add("no_landing")
        if counts["orbit"]:
            tags.add("has_orbit")
        if counts["landing"] or counts["splashdown"]:
            tags.add("has_landing")
        tags.add("busy" if len(rows) >= 10 else "quiet" if len(rows) <= 4 else "normal")
        tags.discard("normal")
        best = db.execute(
            """SELECT d.issue, e.data FROM editions d JOIN events e ON e.id=d.event_id
            WHERE d.ts>? AND d.ts<=? AND d.tier IN ('feature','special')
            AND coalesce(json_extract(e.data,'$.reverted'),0)=0
            AND json_extract(e.data,'$.type') IN ('launch','orbit','flyby','landing','splashdown')
            AND (json_extract(e.data,'$.type') NOT IN ('landing','splashdown')
                 OR coalesce(json_extract(e.data,'$.touchdown_m_s'),0) < ?)
            AND coalesce(json_extract(d.data,'$.context.story.key'),'') NOT LIKE 'colony%'
            AND coalesce(json_extract(d.data,'$.context.story.key'),'') NOT LIKE 'insurance%'
            AND coalesce(json_extract(d.data,'$.context.story.key'),'') != 'accountant'
            ORDER BY d.score DESC, d.issue LIMIT 1""",
            (start, end, HARD_M_S),
        ).fetchone()
        if best:
            # Use the highest-scoring eligible success for the evening highlight.
            tags.add("has_feature")
            facts["prev_issue"] = best[0]
            moment = (best[1],)
        else:
            moment = db.execute(
                """SELECT data FROM events WHERE ts>? AND ts<=?
                AND coalesce(json_extract(data,'$.reverted'),0)=0
                AND json_extract(data,'$.type') IN ('orbit','landing','splashdown')
                AND coalesce(json_extract(data,'$.touchdown_m_s'),0) < ?
                ORDER BY CASE json_extract(data,'$.type') WHEN 'orbit' THEN 0
                    WHEN 'splashdown' THEN 1 ELSE 2 END, ts DESC, id LIMIT 1""",
                (start, end, HARD_M_S),
            ).fetchone()
        if moment:
            event = json.loads(moment[0])
            facts["highlight"] = {key: event[key] for key in
                                  ("type", "player_id", "vessel_name", "body", "touchdown_m_s") if key in event}
        folded = Counter(
            PARENT.get(c, c)
            for (c,) in db.execute(
                """SELECT d.category FROM editions d JOIN events e ON e.id=d.event_id
                WHERE d.ts>? AND d.ts<=? AND d.tier='folded'
                AND coalesce(json_extract(e.data,'$.reverted'),0)=0""", (start, end)
            )
        )
        digest = {k: folded[k] for k in PRINTED if folded[k]}
        # Bodies the evening's flights reached: a summary's picture shows one of them.
        bodies = {
            b for (b,) in db.execute(
                """SELECT DISTINCT json_extract(data,'$.body') FROM events WHERE ts>? AND ts<=?
                AND coalesce(json_extract(data,'$.reverted'),0)=0""", (start, end)
            ) if b
        }
        if digest:
            tags.add("has_digest")
            facts["digest"] = digest
        return dict(
            facts=facts, tags=tags, category="summary", tier="summary", score=0,
            total=len(rows), counts=counts, digest=digest, bodies=bodies,
        )

    def digest(self, lang, counts):
        """The evening's routine in one factual line: telemetry, not satire."""
        nouns = self.lib.lexicon["nouns"][lang]
        parts = [f"{n} {plural(n, nouns[k], lang)}" for k, n in counts.items()]
        if lang == "pl":
            text = "Bez osobnego wydania zostały w kronice: " + ", ".join(parts) + "."
            return dict(format="notice", title="Z kroniki wieczoru", text=text)
        text = "Logged in the chronicle without an edition of their own: " + ", ".join(parts) + "."
        return dict(format="notice", title="Also in the Chronicle", text=text)

    # ---------- words ----------

    def values(self, lang, facts):
        """Everything a fragment may print, already in the paper's language."""
        lex, v = self.lib.lexicon, {}
        for key in ("ship", "pilot", "other_pilot", "lead_pilot", "body"):
            if facts.get(key):
                v[key] = facts[key]
        body = facts.get("body")
        if body and lang == "en":
            v["the_body"] = lex["bodies"]["en"].get(body, body)
        if body and lang == "pl":
            forms = lex["bodies"]["pl"].get(body)
            if forms:
                v["body_gen"], v["body_loc"], v["body_ins"] = forms[1:4]
            else:
                v["body_gen"] = f"ciała niebieskiego {body}"
                v["body_loc"] = f"ciele niebieskim {body}"
                v["body_ins"] = f"ciałem niebieskim {body}"
        if facts.get("touchdown") is not None:
            v["touchdown"] = number(facts["touchdown"], lang)
        if facts.get("record_prev") is not None:
            v["record_prev"] = number(facts["record_prev"], lang)
        if facts.get("alt_m") is not None:
            v["alt_km"] = number(facts["alt_m"] / 1000, lang, 0)
        ordinals = lex["ordinals"][lang]
        for key in (*NUMBERS, "series_issue", "name_career_n"):
            n = facts.get(key)
            if n is None:
                continue
            v[key] = str(n)
            if lang == "pl":
                for g in ("m", "f", "n"):
                    v[f"{key}_ord_{g}"] = ordinals[g][n - 1] if n <= len(ordinals[g]) else f"{n}."
            else:
                suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
                v[f"{key}_ord"] = ordinals["words"][n - 1] if n <= len(ordinals["words"]) else f"{n}{suffix}"
        nouns = lex["nouns"][lang]
        for key, noun in PHRASES:
            n = facts.get(key)
            if n is not None:
                v[key] = f"{n} {plural(n, nouns[noun], lang)}"
        return v

    def render(self, text, v, lang):
        def put(m):
            name, arg = m.groups()
            if arg:
                inst = self.lib.institutions[arg][lang]
                return inst["gen"] if name == "inst_gen" else inst["name"]
            return v[name]

        return self.sentence_case(TOKEN.sub(put, text), lang)

    @staticmethod
    def sentence_case(text, lang):
        if lang == "en":
            # "the Mun" opens a sentence with a capital letter.
            text = re.sub(r"(^|[.!?]\s)the ", lambda m: m.group(1) + "The ", text)
        return text

    # ---------- choosing fragments ----------

    def pick(self, lang, voice, slot, cat, tags, v, angle, mentioned, used, motifs, seed,
             spent=frozenset(), strict=False, issue=0, said=frozenset(), column=frozenset(), avoid=frozenset()):
        def fits(f, c):
            return (
                c in f.cats
                and f.id not in avoid
                and not f.story & spent
                and not clash(f.says, said)
                # Praise without a word about the speed never meets a hard landing.
                and not ("congrats" in f.motifs and "hard" in tags and "hard" not in f.when)
                and f.voice in (voice, "any")
                and f.when <= tags
                and not f.unless & tags
                and all(v.get(n) is not None for n in f.needs)
                and (not f.angles or angle in f.angles)
                and (slot != "punch" or f.refers <= mentioned)
            )

        frags = self.lib.by_slot[lang, slot]
        pool = [f for f in frags if fits(f, cat)]
        parent = PARENT.get(cat, cat)
        if slot == "headline":
            pool = pool or [f for f in frags if fits(f, parent)]
        elif strict and pool and min(used.get(f.id, (-1, 0))[0] for f in pool) < issue - FRESH:
            # The lead of a big story opens with the story itself, while the
            # category still has a lead that was not printed lately.
            pass
        elif parent != cat:
            pool += [f for f in frags if fits(f, parent) and f not in pool]
        if not pool:
            return None
        # Freshness first: only the half of the pool that waited longest. Then
        # no motif of the last few editions, if any is left. Then chance among
        # the oldest third, so there is no fixed rotation either.
        pool.sort(key=lambda f: used.get(f.id, (-1, 0)))
        pool = pool[: max(1, (len(pool) + 1) // 2)]
        # Then the motifs: none twice in a column, and the least printed lately.
        def load(f):
            return 100 * len(f.motifs & column) + sum(motifs.get(m, 0) for m in f.motifs)

        least = min(load(f) for f in pool)
        pool = [f for f in pool if load(f) == least]
        rng = random.Random(f"{seed}/{lang}/{voice}/{slot}")
        return rng.choice(pool[: max(1, (len(pool) + 1) // 3)])

    def write(self, lang, voice, ctx, layout, used, motifs, seed, avoid=frozenset()):
        v = self.values(lang, ctx["facts"])
        cat, tags = ctx["category"], ctx["tags"]
        picked, mentioned, angle, fallback, spent = {}, set(), None, False, set()
        said, column = set(), set()
        strict = ctx["tier"] in ("feature", "special")
        for slot in layout:
            f = self.pick(
                lang, voice, slot, cat, tags, v, angle, mentioned, used, motifs, seed,
                spent, strict and slot == "lead", ctx["facts"]["issue"], said, column,
                avoid if slot != "lead" else frozenset(),
            )
            if f is None and slot in ("headline", "lead"):
                fallback = True
                f = self.pick(
                    lang, voice, slot, "fallback", tags, v, None, set(), used, {}, seed,
                    said=said, avoid=avoid if slot == "headline" else frozenset(),
                )
            if f is None:
                continue
            if slot == "headline":
                angle = f.angle
            mentioned |= f.refers | ({f.inst} if f.inst else set())
            if slot != "headline":
                spent |= f.story
            said |= f.says
            column |= f.motifs
            picked[slot] = f
        open_, close, dash = QUOTE[lang]
        blocks, extras, refs, ads = [], [], set(), []
        for slot, f in picked.items():
            text = self.render(f.text, v, lang)
            for key in ("prev_issue", "hard_issue", "name_issue"):
                if key in f.needs:
                    refs.add(ctx["facts"][key])
            if slot in ("notice", "ad"):
                extras.append(dict(format=slot, title=self.render(f.title or "", v, lang), text=text))
                if slot == "ad":
                    ads.append((extras[-1], self.subject(f, lang, extras[-1]["title"] + " " + text)))
            elif slot == "quote":
                text = text.translate(INNER[lang])
                speaker = self.lib.institutions[f.inst][lang]["speaker"]
                blocks.append(dict(role="quote", text=f"{open_}{text}{close}{dash}{speaker}", speaker=speaker))
            elif slot != "headline":
                blocks.append(dict(role=slot, text=text))
        headline = picked.get("headline")
        topics, insts = set(), set()
        for f in picked.values():
            if f.slot not in ("notice", "ad"):
                t, i = self.subject(f, lang)
                topics |= t
                insts |= i
        return dict(
            topics=topics,
            insts=insts,
            angle=headline.angle if headline else None,
            head_insts=self.subject(headline, lang)[1] if headline else set(),
            ads=ads,
            satire=self.render(headline.text, v, lang) if headline else
            (({"launch": "Start", "orbit": "Orbita", "landing": "Lądowanie", "crash": "Katastrofa",
               "splashdown": "Wodowanie"}.get(ctx["facts"]["type"], "Depesza") if lang == "pl" else
              ctx["facts"]["type"].replace("_", " ").capitalize()) + " · " + (v.get("ship") or "PATO")),
            paragraphs=[b["text"] for b in blocks],
            blocks=blocks,
            extras=extras,
            used=[f.id for f in picked.values()],
            picks={slot: f.id for slot, f in picked.items()},
            motifs=sorted(set().union(*(f.motifs for f in picked.values()))),
            refs=refs,
            fallback=fallback,
        )

    def summary_column(self, lang, facts):
        pl = lang == "pl"
        highlight = facts.get("highlight")
        title = "Wieczór w Kronice" if pl else "The evening in the Chronicle"
        phrases = self.values(lang, facts)
        line = ", ".join(phrases[key] for key, _ in PHRASES[:4] if facts[key])
        paragraphs = [("Bilans wieczoru. " if pl else "The evening’s tally. ") + line + "."]
        if highlight and highlight.get("vessel_name"):
            ship = highlight["vessel_name"]
            pilot = self.names[highlight["player_id"]]
            body = highlight.get("body")
            kind = highlight["type"]
            moment = self.values(lang, {"body": body})
            if kind in ("orbit", "flyby"):
                place = moment.get("body_gen" if pl else "the_body")
                if kind == "orbit":
                    title = f"{ship} na orbicie" if pl else f"{ship} reaches orbit"
                    detail = (f"„{ship}” na orbicie wokół {place}. Za sterami: {pilot}." if pl
                              else f"{pilot} flew {ship} into orbit around {place}.") if place else title + "."
                else:
                    title = f"Przelot · {ship}" if pl else f"{ship} flies by"
                    detail = (f"„{ship}” przeleciał obok {place}. Za sterami: {pilot}." if pl
                              else f"{pilot} flew {ship} past {place}.") if place else title + "."
            else:
                captions = {"launch": ("Start", "lifts off"), "splashdown": ("Wodowanie", "splashes down"),
                            "landing": ("Lądowanie", "lands")}
                label_pl, label_en = captions[kind]
                title = f"{label_pl} · {ship}" if pl else f"{ship} {label_en}"
                detail = f"Pilot: {pilot}."
                if body:
                    detail += (" Miejsce: " if pl else " Location: ") + body + "."
                if (speed := highlight.get("touchdown_m_s")) is not None and speed > 0:
                    detail += (" Opadanie przed kontaktem: " if pl else " Descent before contact: ") + number(speed, lang) + " m/s."
            paragraphs.insert(0, detail)
        return dict(satire=title, paragraphs=paragraphs,
                    blocks=[dict(role="lead" if i == 0 else "body", text=p) for i, p in enumerate(paragraphs)],
                    topics=set(), insts=set(), angle=None, head_insts=set(), ads=[], extras=[],
                    used=[], picks={"scenario": "evening_recap"}, motifs=[],
                    refs={facts["prev_issue"]} if highlight and facts.get("prev_issue") else set(), fallback=False)

    def subject(self, f, lang, text=None):
        """Topics and institutions a fragment is about: its motifs and angle,
        and every institution it names or quotes."""
        text = (text or f.text + " " + (f.title or "")).lower()
        insts = f.refers | ({f.inst} if f.inst else set()) | {
            i for i, inst in self.lib.institutions.items() if inst[lang]["name"].lower() in text
        }
        return set(f.motifs) | ({f.angle} if f.angle else set()), insts

    def illustrate(self, db, ctx, facts, key, voice, text, taken, history):
        """Pictures of one column, and whether it leads with the game's own frame.

        A report on a flight, a success or an incident leads with the authentic
        photo when the add-on sent one; a column about the agency's
        institutions, a scandal or an interview leads with an illustration.
        """
        pl, en = text["pl"], text["en"]
        satire = bool(pl["head_insts"] or en["head_insts"]) or bool({pl["angle"], en["angle"]} & SATIRE_ANGLES)
        kind = facts.get("type") or ctx["category"]
        req = MediaRequest(
            kind=kind, category=ctx["category"], bodies=ctx.get("bodies") or {facts.get("body")},
            ship=facts.get("vessel_name") or "", moods=moods_for(kind, ctx["category"], ctx["tags"]),
            voice=voice, topics=pl["topics"] | en["topics"], institutions=pl["insts"] | en["insts"],
            focus="satire" if satire else "event", seed=f"{key}/{voice}",
        )
        fields = dict(media_lead=req.lead)
        if not self.media:
            return fields
        long = ctx["tier"] in ("feature", "special", "summary") and voice == "times"
        found = self.media.pick(db, req, 2 if long else 1, taken, history)
        if found:
            fields.update(media_id=found[0].id, media_digest=found[0].digest)
        if found[1:]:
            fields["media_more"] = [dict(media_id=m.id, media_digest=m.digest) for m in found[1:]]
        taken.extend(m.id for m in found)
        figures = list(taken)  # the two languages may print the same advertisement
        for lang in LANGS:
            for extra, (topics, insts) in text[lang]["ads"]:
                ad = MediaRequest(kind=kind, category=ctx["category"], voice=voice, topics=topics,
                                  institutions=insts, role="ad", moods=req.moods, seed=f"{key}/{lang}/ad")
                art = self.media.pick(db, ad, 1, figures, history)
                if art:
                    extra.update(media_id=art[0].id, media_digest=art[0].digest)
                    if art[0].id not in taken:
                        taken.append(art[0].id)
        return fields

    # ---------- editions ----------

    def recent(self, db):
        used = {r[0]: (r[1], r[2]) for r in db.execute("SELECT frag,last,uses FROM press_usage")}
        motifs = {lang: Counter() for lang in LANGS}
        fragments = set()
        for (data,) in db.execute(
            "SELECT data FROM editions WHERE tier!='folded' ORDER BY issue DESC LIMIT ?",
            (MOTIF_WINDOW,),
        ):
            edition = json.loads(data)
            fragments.update(edition.get("used", ()))
            for lang, names in edition.get("motifs", {}).items():
                motifs.setdefault(lang, Counter()).update(names)
        return used, motifs, fragments

    def brief_voice(self, db):
        row = db.execute(
            "SELECT data FROM editions WHERE tier='brief' ORDER BY issue DESC LIMIT 1"
        ).fetchone()
        last = json.loads(row[0])["articles"][0]["editorial_voice"] if row else VOICES["times"]
        return "official" if last == VOICES["times"] else "times"

    def compose(self, db, key, ctx, facts, event_id, player, ship, ts):
        """Write one edition and store it. Returns its number."""
        issue = (db.execute("SELECT max(issue) FROM editions").fetchone()[0] or 0) + 1
        ctx["facts"]["issue"] = issue
        tier = ctx["tier"]
        data = dict(
            context=dict(
                category=ctx["category"], tags=sorted(ctx["tags"]), facts=ctx["facts"],
                score=ctx.get("score", 0), story=ctx.get("story"),
            ),
            articles=[],
            picks={},
        )
        if tier != "folded":
            used, motifs, recent_fragments = self.recent(db)
            history = History(db) if self.media else None
            taken = []
            voices = ("times",) if tier == "summary" else (self.brief_voice(db),) if tier == "brief" else tuple(VOICES)
            layout = LAYOUT["summary" if ctx["category"] == "summary" else tier]
            all_used, all_motifs = [], {lang: [] for lang in LANGS}
            for voice in voices:
                text = {}
                for lang in LANGS:
                    story = ctx.get("story")
                    column = editorial.column(self, story, lang, voice, ctx["facts"], used, key, recent_fragments) if story else None
                    text[lang] = (self.summary_column(lang, ctx["facts"]) if tier == "summary"
                                  else column or self.write(lang, voice, ctx, layout, used, motifs.get(lang, Counter()),
                                                            key, recent_fragments))
                    if ctx.get("unlocks") and text[lang]["picks"].get("scenario") not in editorial.BADGE_KEYS:
                        title = "Odblokowane osiągnięcia" if lang == "pl" else "Achievements unlocked"
                        names = ", ".join(dict.fromkeys(item["name"][lang] for item in ctx["unlocks"]))
                        text[lang]["extras"].append(dict(format="notice", title=title, text=names))
                    if voice == "times" and (pilot_stats := ctx["facts"].get("pilot_stats")):
                        lines = []
                        nouns = self.lib.lexicon["nouns"][lang]
                        for p, counts in pilot_stats.items():
                            if any(counts.values()):
                                parts = [f"{n} {plural(n, nouns[kind], lang)}" for kind, n in counts.items()]
                                lines.append(f"{self.names[p]} — " + ", ".join(parts))
                        if lines:
                            text[lang]["extras"].append(dict(
                                format="notice", role="facts",
                                title="Bilans pilotów" if lang == "pl" else "Pilot tally",
                                text=" · ".join(lines),
                            ))
                    if ctx.get("digest") and voice == "times":
                        text[lang]["extras"].insert(0, self.digest(lang, ctx["digest"]))
                    if note := craft.press_note(facts, lang):
                        if voice == voices[0] and facts["type"] != "launch" and (line := craft.press_copy(facts, lang)):
                            text[lang]["paragraphs"].insert(1, line)
                            text[lang]["blocks"].insert(1, dict(role="body", text=line))
                        else:
                            text[lang]["extras"].insert(0, note)
                    if voice == voices[0] and (analysis := facts.get("analysis")):
                        impact = analysis.get("impact_m_s")
                        reading = analysis.get("speed_m_s")
                        if impact is not None:
                            label = "Pomiar uderzenia" if lang == "pl" else "Recorded impact speed"
                            value = impact
                        else:
                            label = "Prędkość z ostatniej próbki lotu" if lang == "pl" else "Speed in the last flight sample"
                            value = reading
                        if value is not None:
                            line = f"{label}: {number(value, lang, 2)} m/s."
                            text[lang]["paragraphs"].insert(1, line)
                            text[lang]["blocks"].insert(1, dict(role="body", text=line))
                    all_used += text[lang]["used"]
                    all_motifs[lang] += text[lang]["motifs"]
                    for frag in text[lang]["used"]:
                        used[frag] = (issue, used.get(frag, (0, 0))[1] + 1)
                pl, en = text["pl"], text["en"]
                data["picks"][voice] = {lang: text[lang]["picks"] for lang in LANGS}
                if len(pl["blocks"]) != len(en["blocks"]):
                    # Both languages print the same structure: trim the longer one.
                    n = min(len(pl["blocks"]), len(en["blocks"]))
                    for t in (pl, en):
                        t["blocks"] = t["blocks"][:n]
                        t["paragraphs"] = t["paragraphs"][:n]
                if not pl["paragraphs"] or not en["paragraphs"]:
                    raise RuntimeError(f"Empty column for {key}")
                refs = sorted(pl["refs"] | en["refs"])
                media_fields = self.illustrate(db, ctx, facts, key, voice, text, taken, history)
                cover = (ctx.get("story") or {}).get("cover")
                if cover and pl["picks"].get("scenario"):
                    media_fields["cover_step"] = cover["step"]
                    if "event_frame" in cover["sources"]:
                        media_fields["media_lead"] = "photo"
                data["articles"].append(
                    dict(
                        **media_fields,
                        event_id=event_id,
                        editorial_voice=VOICES[voice],
                        facts=facts,
                        satire=pl["satire"],
                        paragraphs=pl["paragraphs"],
                        blocks=pl["blocks"],
                        extras=pl["extras"],
                        en=dict(
                            satire=en["satire"], paragraphs=en["paragraphs"],
                            blocks=en["blocks"], extras=en["extras"],
                        ),
                        issue=issue,
                        tier=tier,
                        category=ctx["category"],
                        format=pl.get("format", "article") if pl.get("format") == en.get("format") else "article",
                        refs=refs,
                        series=editorial.series_info(ctx.get("story"), ctx["facts"]) if pl["picks"].get("scenario") else None,
                        library=self.lib.version,
                        status="fallback" if pl["fallback"] or en["fallback"] else "generated",
                    )
                )
            data["used"] = all_used
            data["motifs"] = {lang: sorted(m) for lang, m in all_motifs.items()}
            if taken:
                data["media"] = taken
            for frag in set(all_used):
                db.execute(
                    """INSERT INTO press_usage VALUES(?,?,1) ON CONFLICT(frag)
                    DO UPDATE SET last=excluded.last, uses=uses+1""",
                    (frag, issue),
                )
        db.execute(
            "INSERT INTO editions VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (issue, key, event_id, player, ship, ts, tier, ctx["category"], self.lib.version,
             json.dumps(data), ctx.get("score", 0)),
        )
        return issue

    def pending(self, db, limit=50):
        """Write the editions of recorded events that have none yet, oldest first."""
        kinds = ",".join(f"'{k}'" for k in self.kinds)
        since = -1.0 if self.since is None else self.since - HOUR
        rows = db.execute(
            f"""SELECT e.id, e.ts, e.data FROM events e LEFT JOIN editions d ON d.key=e.id
            WHERE e.ts>? AND d.key IS NULL AND json_extract(e.data,'$.type') IN ({kinds})
            AND coalesce(json_extract(e.data,'$.reverted'),0)=0
            ORDER BY e.ts, e.id LIMIT ?""",
            (since, limit),
        ).fetchall()
        if len(rows) < limit:
            # Everything older is written; an hour of slack covers late clocks.
            last = db.execute("SELECT max(ts) FROM events").fetchone()[0]
            self.since = last if last is not None else self.since
        done = 0
        for eid, ts, raw in rows:
            if eid in self.failed:
                continue
            e = json.loads(raw)
            try:
                with db:
                    ctx = self.context(db, e, ts)
                    facts = {k: e.get(k) for k in FACT_KEYS}
                    if e.get("craft"):
                        facts["craft"] = e["craft"]
                    if e.get("analysis") and e["type"] == "crash":
                        facts["analysis"] = e["analysis"]
                    self.compose(db, eid, ctx, facts, eid, e["player_id"], e.get("vessel_name"), ts)
                done += 1
            except Exception:
                # The event stays in the chronicle. Its edition is tried again
                # after the next start of the server.
                log.exception("No edition for %s", eid)
                self.failed.add(eid)
        return done

    def legacy(self, db):
        """Editions for events recorded before the paper kept an archive.

        They get the columns they were always shown with, picked the same way
        as before, so an upgrade does not rewrite old news.
        """
        old = json.loads((self.lib.root / "legacy.json").read_text("utf-8"))
        rows = db.execute(
            """SELECT e.id, e.ts, e.data FROM events e LEFT JOIN editions d ON d.key=e.id
            WHERE d.key IS NULL ORDER BY e.ts, e.id"""
        ).fetchall()
        for eid, ts, raw in rows:
            e = json.loads(raw)
            variants = old["pl"].get(e["type"])
            if not variants:
                continue
            pick = int.from_bytes(blake2b(eid.encode(), digest_size=2).digest(), "big") % len(variants)
            name = e.get("vessel_name")
            issue = (db.execute("SELECT max(issue) FROM editions").fetchone()[0] or 0) + 1
            articles = []
            for voice, pl, en in zip(VOICES.values(), variants[pick], old["en"][e["type"]][pick]):
                columns = {}
                for lang, text, ship in (
                    ("pl", pl, name or "pojazd z dziennika lotów"),
                    ("en", en, name or "a vessel from the flight log"),
                ):
                    paragraphs = [p.format(ship=ship) for p in text[1:]]
                    columns[lang] = dict(
                        satire=text[0],
                        paragraphs=paragraphs,
                        blocks=[dict(role=r, text=p) for r, p in zip(("lead", "body"), paragraphs)],
                        extras=[],
                    )
                articles.append(
                    dict(
                        event_id=eid, editorial_voice=voice,
                        facts={k: e.get(k) for k in FACT_KEYS},
                        **columns["pl"], en=columns["en"],
                        issue=issue, tier="news", category=e["type"], format="article",
                        refs=[], library="legacy", status="legacy",
                    )
                )
            db.execute(
                "INSERT INTO editions VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (issue, eid, eid, e["player_id"], name, ts, "news", e["type"], "legacy",
                 json.dumps(dict(context={}, articles=articles)), 0),
            )

    def summary(self, db, now):
        """Sum up the evening once both collectors have gone quiet."""
        last = db.execute("SELECT max(last) FROM sessions").fetchone()[0]
        if last is None or now - last < QUIET_S:
            return None
        prev = db.execute(
            "SELECT max(ts) FROM editions WHERE category='summary'"
        ).fetchone()[0]
        start = max(prev or 0, last - WINDOW_S)
        if prev is not None and prev >= last:
            return None
        ctx = self.summary_context(db, start, last)
        if ctx["total"] < MIN_SUMMARY:
            return None
        key = f"summary:{last:.0f}"
        facts = dict(
            id=key, type="summary", start=start, end=last, counts=ctx["counts"],
            players=ctx["facts"]["players"],
        )
        with db:
            return self.compose(db, key, ctx, facts, None, None, None, last)


def check(lib):
    """Problems in a library: anything that could print a wrong or broken text."""
    problems = []
    known = {
        "ship", "pilot", "other_pilot", "lead_pilot", "body", "body_gen", "body_loc",
        "body_ins", "touchdown", "record_prev", "alt_km", "the_body",
    } | {k for k, _ in PHRASES}
    for key in NUMBERS:
        known |= {key, key + "_ord", key + "_ord_m", key + "_ord_f", key + "_ord_n"}
    forbidden = lib.lexicon["forbidden"]
    seen = {}
    for f in lib.fragments:
        where = f"{f.source}: {f.text[:60]}"
        if f.slot not in SLOTS:
            problems.append(f"{where}: unknown slot {f.slot}")
        if f.voice not in ("any", *VOICES):
            problems.append(f"{where}: unknown voice {f.voice}")
        if not f.cats or any(c not in PARENT for c in f.cats):
            problems.append(f"{where}: unknown category {f.cats}")
        if (f.when | f.unless) - TAGS:
            problems.append(f"{where}: unknown tag {sorted((f.when | f.unless) - TAGS)}")
        for name, arg in f.tokens:
            if arg and (name not in ("inst", "inst_gen") or arg not in lib.institutions):
                problems.append(f"{where}: unknown institution {{{name}:{arg}}}")
            if not arg and name not in known:
                problems.append(f"{where}: unknown placeholder {{{name}}}")
            polish = name in ("body_gen", "body_loc", "body_ins") or name.endswith(("_ord_m", "_ord_f", "_ord_n"))
            english = name.endswith("_ord") or name == "the_body"
            if (f.lang == "en" and polish) or (f.lang == "pl" and english):
                problems.append(f"{where}: {{{name}}} belongs to the other language")
        bare = TOKEN.sub("", f.text + " " + (f.title or ""))
        if re.search(r"\d", bare):
            problems.append(f"{where}: digits outside placeholders")
        if "{" in bare or "}" in bare:
            problems.append(f"{where}: broken placeholder")
        if f.lang == "pl" and '"' in bare:
            problems.append(f"{where}: straight quotes in Polish")
        if f.slot == "quote":
            if f.inst not in lib.institutions:
                problems.append(f"{where}: quote without a known institution")
            if f.needs & {"pilot", "other_pilot", "lead_pilot"}:
                problems.append(f"{where}: a quote must not speak about or for a player")
        if f.slot in ("notice", "ad") and not f.title:
            problems.append(f"{where}: {f.slot} without a title")
        low = bare.lower()
        for word in forbidden[f.lang] if not set(f.cats) <= set(EXPERIMENTAL) else ():
            if word in low:
                problems.append(f"{where}: says '{word}', which no event confirms")
        firsts = any(c.endswith("_first") for c in f.cats) or any(t.startswith("first_") for t in f.when)
        if firsts and re.search(lib.lexicon["first_words"][f.lang], low) and not re.search(
            lib.lexicon["record_words"][f.lang], low
        ):
            problems.append(f"{where}: a 'first' must say it is the first on PATO LIVE's record")
        for state in f.says:
            kind, _, who = state.partition(":")
            if kind not in OPPOSITE or not who:
                problems.append(f"{where}: unknown state {state}")
        if clash(f.says, f.says):
            problems.append(f"{where}: says one thing and its opposite")
        if (f.lang, f.slot, f.text) in seen:
            problems.append(f"{where}: duplicate of {seen[f.lang, f.slot, f.text]}")
        seen[f.lang, f.slot, f.text] = f.source
    # Every family must be able to write about a vessel without a name.
    plain = {"pilot", "other_pilot", "issue", "body", "body_gen", "body_loc", "body_ins", "the_body"}
    for lang in LANGS:
        for family in PRINTED:
            for voice in VOICES:
                for slot in ("headline", "lead"):
                    n = sum(
                        1
                        for f in lib.by_slot[lang, slot]
                        if any(PARENT.get(c) == family for c in f.cats)
                        and f.voice in (voice, "any") and not f.when and f.needs <= plain
                    )
                    if n < 4:
                        problems.append(f"{lang}/{family}/{voice}: only {n} {slot}s without a vessel name")
    for lang in LANGS:
        for voice in VOICES:
            for slot in ("headline", "lead"):
                if not any(
                    "fallback" in f.cats and not f.needs and f.voice in (voice, "any")
                    for f in lib.by_slot[lang, slot]
                ):
                    problems.append(f"{lang}/{voice}: no fallback {slot} without placeholders")
    return problems


def stats(lib):
    """Fragments per language, category, voice and slot."""
    out = defaultdict(int)
    for f in lib.fragments:
        for c in f.cats:
            out[f.lang, c, f.voice, f.slot] += 1
    return dict(out)


if __name__ == "__main__":
    import sys

    sys.stdout.reconfigure(encoding="utf-8")
    library = Library()
    found = check(library)
    print("\n".join(found) or "Library OK")
    if "--stats" in sys.argv:
        table = stats(library)
        for key in sorted(table):
            print(*key, table[key], sep="\t")
    print(len(library.fragments), "fragments, version", library.version)
    sys.exit(1 if found else 0)
