"""Whole stories instead of loose sentences.

A scenario is one story told from start to punchline: a trigger in the
chronicle, a conflict, the institutions that react, an escalation and an
ending. Its steps may have several wordings, but every wording tells the same
story. A running story (a "series") remembers its earlier episodes through the
editions already printed: the next fact from a flight decides how it goes on,
and a calm fact can end it.

Only the chronicle supplies facts: names, bodies, speeds, counts, dates and
issue numbers. Everything else is open fiction about fictional institutions,
and the players never speak. Each column ends with a box of the confirmed
facts it used, so a reader always knows where the satire starts.
"""

from hashlib import blake2b
import json
from string import Formatter

from . import achievements, craft, editorial_cover
from .editorial_stories import SERIES, STORIES

HARD_M_S, SOFT_M_S = 8.0, 2.0
DAY = 86400
TOO_SOON_S = 3 * 3600  # one episode an evening: a second hard landing is ordinary news
FADE_S = 14 * DAY  # a running story quiet this long has to be reintroduced
COLONY_S = 3 * DAY  # a lander silent this long becomes a settlement
ONCE_PER_S = 72 * 3600  # one-off premises rest across both desks and both pilots
CONFERENCE_S = 30 * DAY  # a press conference about a return is an occasion, not a habit
REGISTRY_AT = (25, 100)
# A pilot's first expedition to the Mun: three milestones, three separate stories.
MUN = "Mun"
MUN_STEPS = {"flyby": "mun_flyby", "orbit": "mun_orbit", "landing": "mun_landing"}
ROMAN = "I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVII XVIII XIX XX".split()
TIER_ORDER = ("folded", "brief", "news", "feature", "special")
NOT_REVERTED = "coalesce(json_extract({t}data,'$.reverted'),0)=0"
INCIDENT_SERIES = "crash_desk:agency"
# Achievements the paper writes a column about when nothing bigger happened.
# Firsts already have their own stories in the ordinary library.
BADGE_STORY = {"hard_5": "accountant", "night_shift": "union_night", "launches_10": "hammer", "launches_50": "hammer",
               "launches_100": "hammer", "agency_launches_25": "hammer", "agency_launches_100": "hammer"}
BADGE_KEYS = frozenset({"badge", *BADGE_STORY.values()})


def _episodes(db, series, ts):
    """Earlier printed episodes of a running story, oldest first."""
    return db.execute(
        f"""SELECT d.issue, d.ts, json_extract(d.data,'$.context.story.phase'),
               json_extract(d.data,'$.context.story.part')
           FROM editions d JOIN events e ON e.id=d.event_id
           WHERE json_extract(d.data,'$.context.story.series')=? AND d.ts<?
             AND {NOT_REVERTED.format(t='e.')} ORDER BY d.issue""",
        (series, ts),
    ).fetchall()


def _ran_lately(db, key, ts, window=ONCE_PER_S, player=None):
    return db.execute(
        """SELECT 1 FROM editions WHERE ts<=? AND ts>? AND tier!='folded'
           AND (? IS NULL OR player=?) AND json_extract(data,'$.context.story.key')=? LIMIT 1""",
        (ts, ts - window, player, player, key),
    ).fetchone() is not None


def _edition_of(db, event_id):
    row = db.execute("SELECT issue FROM editions WHERE key=? AND tier!='folded'", (event_id,)).fetchone()
    return row[0] if row else None


def _crash_story(db, ts, tags):
    """One incident story, then an insurer's response after another actual loss."""
    episodes = _episodes(db, INCIDENT_SERIES, ts)
    latest = db.execute(
        f"""SELECT max(ts) FROM events WHERE ts<? AND json_extract(data,'$.type')='crash'
            AND {NOT_REVERTED.format(t='')}""",
        (ts,),
    ).fetchone()[0]
    part = len(episodes) + 1
    if latest is not None and ts - latest < ONCE_PER_S:
        if not episodes or episodes[-1][2] != "open" or ts - episodes[-1][1] >= ONCE_PER_S:
            return None
        return dict(key="crash_insurer", series=INCIDENT_SERIES, part=part, phase="closed",
                    refs=[episodes[-1][0]])
    key = "crash_terrain" if "ground_impact" in tags else "crash_inquiry"
    return dict(key=key, series=INCIDENT_SERIES, part=part, phase="open", refs=[])


def _newer_craft_lands(db, event, ts, facts):
    """A later-numbered ship landed after a published loss in the same family."""
    if event["type"] not in ("landing", "splashdown") or "touchdown" not in facts:
        return None
    if not 0 < (facts["touchdown"] or 0) < HARD_M_S:
        return None
    current = craft.versioned_name(event)
    if not current or not (version := craft.version_number(current[1])):
        return None
    for issue, raw in db.execute(
        f"""SELECT d.issue,e.data FROM editions d JOIN events e ON e.id=d.event_id
            WHERE d.player=? AND d.ts<? AND d.ts>? AND d.category='crash'
            AND d.tier!='folded' AND {NOT_REVERTED.format(t='e.')}
            AND coalesce(json_extract(e.data,'$.game_mode'),'CAREER')='CAREER'
            AND NOT EXISTS (
                SELECT 1 FROM editions follow, json_each(follow.data,'$.context.story.refs') ref
                WHERE follow.ts<=? AND json_extract(follow.data,'$.context.story.key')='crash_next_version'
                  AND ref.value=d.issue
            )
            ORDER BY d.ts DESC,d.issue DESC""",
        (event["player_id"], ts, ts - FADE_S, ts),
    ):
        previous = json.loads(raw)
        label = craft.versioned_name(previous)
        if previous.get("campaign_id") != event.get("campaign_id") or not label or current[0].casefold() != label[0].casefold():
            continue
        old_version = craft.version_number(label[1])
        if old_version and old_version < version:
            facts["crash_ship"] = previous["vessel_name"]
            return dict(key="crash_next_version", refs=[issue])
    return None


def _count(db, ts, player=None, **fields):
    sql, args = [NOT_REVERTED.format(t=""), "ts<?"], [ts]
    if player:
        sql.append("player=?")
        args.append(player)
    for key, value in fields.items():
        sql.append(f"json_extract(data,'$.{key}')=?")
        args.append(value)
    return db.execute("SELECT count(*) FROM events WHERE " + " AND ".join(sql), args).fetchone()[0]


def _profile(db, e, ts, facts):
    """What the chronicle says about the pilot, for the personal touches."""
    p = e["player_id"]
    other = "p2" if p == "p1" else "p1"
    facts["pilot_launches"] = _count(db, ts, p, type="launch") + (e["type"] == "launch")
    recent = db.execute(
        f"""SELECT count(*) FROM events WHERE player=? AND ts<? AND ts>?
            AND json_extract(data,'$.type')='launch' AND {NOT_REVERTED.format(t='')}""",
        (other, ts, ts - 4 * 3600),
    ).fetchone()[0]
    if recent:
        facts["other_recent"] = recent
    bodies = {b for (b,) in db.execute(
        f"""SELECT DISTINCT json_extract(data,'$.body') FROM events WHERE player=? AND ts<=?
            AND json_extract(data,'$.type') IN ('landing','splashdown') AND {NOT_REVERTED.format(t='')}""",
        (p, ts),
    ) if b}
    if len(bodies) >= 2:
        facts["pilot_bodies"] = len(bodies)
    eps = _episodes(db, f"insurance:{p}", ts)
    if eps and eps[-1][2] != "closed":
        facts["insurance_part"] = len(eps)


def _insurance(db, e, ts, tags, facts):
    p, speed = e["player_id"], e.get("touchdown_m_s")
    if e["type"] != "landing" or speed is None:
        return None
    series = f"insurance:{p}"
    eps = _episodes(db, series, ts)
    closed = max((i for i, ep in enumerate(eps) if ep[2] == "closed"), default=-1)
    current = eps[closed + 1:]
    part = len(eps) + 1
    if speed >= HARD_M_S:
        if eps and ts - eps[-1][1] < TOO_SOON_S:
            return None
        if (eps and not current) or (current and ts - current[-1][1] > FADE_S):
            key = "insurance_return"
            if ts - eps[-1][1] >= 2 * DAY:
                facts["series_days"] = int((ts - eps[-1][1]) // DAY)
        elif len(current) >= 4:
            key = "insurance_n"
        else:
            key = ("insurance_1", "insurance_2", "insurance_3", "insurance_interview")[len(current)]
        phase = "open"
    elif speed <= SOFT_M_S and len(current) >= 2:
        key, phase = "insurance_soft", "closed"
    else:
        return None
    facts.pop("insurance_part", None)
    shown = current or eps[-2:]
    return dict(key=key, series=series, part=part, phase=phase, refs=[ep[0] for ep in shown][-4:])


def _expedition(db, e, ts, tags, facts):
    """A pilot's first flyby, orbit and landing at the Mun, each its own story.

    Passing by is not orbiting and orbiting is not landing: every milestone is
    told once, on its own evidence, and says what the chronicle does not hold.
    A flyby recorded when the pilot's log already has an orbit or a landing
    there is no milestone; neither is a first orbit after a landing. Whether a
    vessel stays in orbit is never known here, so no story says it does.
    """
    kind, p = e["type"], e["player_id"]
    if e.get("body") != MUN or kind not in MUN_STEPS or "first_pilot_body" not in tags or not facts.get("ship"):
        return None
    first = {}
    for step in MUN_STEPS:
        row = db.execute(
            f"""SELECT ts FROM events WHERE player=? AND json_extract(data,'$.type')=?
                AND json_extract(data,'$.body')=? AND id!=? AND {NOT_REVERTED.format(t='')}
                ORDER BY ts LIMIT 1""",
            (p, step, MUN, e["id"]),
        ).fetchone()
        if row:
            first[step] = row[0]
    before = {step for step, at in first.items() if at < ts}
    # A flyby written late (after a restart) must not trail a later orbit or landing.
    if kind == "flyby" and first.keys() & {"orbit", "landing"}:
        return None
    if kind == "orbit" and "landing" in before:
        return None
    if kind == "landing":
        facts["mun_orbit_before" if "orbit" in before else "mun_no_orbit"] = 1
    facts["agency_first" if "first_agency_body" in tags else "other_before"] = 1
    series = f"mun:{p}"
    eps = _episodes(db, series, ts)
    pick = dict(key=MUN_STEPS[kind], series=series, part=len(eps) + 1,
                phase="closed" if kind == "landing" else "open", refs=[ep[0] for ep in eps])
    cover = editorial_cover.brief(pick["key"], facts)
    if cover:
        pick["cover"] = cover
    return pick


def _colony(db, e, ts, facts):
    """A lander nobody has heard from, or one that finally took off again."""
    p, name, body = e["player_id"], e.get("vessel_name"), e.get("body")
    if e["type"] != "launch":
        return None
    if body and body != "Kerbin" and name:
        row = db.execute(
            """SELECT json_extract(data,'$.context.story.series') FROM editions WHERE player=? AND ts<?
               AND json_extract(data,'$.context.story.key')='colony'
               AND json_extract(data,'$.context.facts.colony_ship')=?
               AND json_extract(data,'$.context.facts.colony_body')=? ORDER BY issue DESC LIMIT 1""",
            (p, ts, name, body),
        ).fetchone()
        if row:
            eps = _episodes(db, row[0], ts)
            if len(eps) == 1:
                landed = db.execute("SELECT ts FROM events WHERE id=?", (row[0].split(":", 1)[1],)).fetchone()
                facts.update(colony_ship=name, colony_body=body)
                if landed:
                    facts["colony_days"] = max(1, int((ts - landed[0]) // DAY))
                return dict(key="colony_end", series=row[0], part=2, phase="closed", refs=[ep[0] for ep in eps])
        return None
    if body != "Kerbin":
        return None
    rows = db.execute(
        f"""SELECT id, ts, data FROM events WHERE player=? AND ts<? AND ts>?
            AND json_extract(data,'$.type')='landing' AND json_extract(data,'$.body')!='Kerbin'
            AND {NOT_REVERTED.format(t='')} ORDER BY ts DESC LIMIT 20""",
        (p, ts - COLONY_S, ts - 60 * DAY),
    ).fetchall()
    for eid, landed, raw in rows:
        d = json.loads(raw)
        vid, vname = d.get("vessel_id"), d.get("vessel_name")
        if not vname:
            continue
        # A later event of that lander may lack the add-on's id: its name still counts.
        later = db.execute(
            f"""SELECT 1 FROM events WHERE player=? AND ts>? AND (
                    json_extract(data,'$.vessel_id')=?
                    OR (json_extract(data,'$.vessel_id') IS NULL AND json_extract(data,'$.vessel_name')=?)
                    OR (? IS NULL AND json_extract(data,'$.vessel_name')=?))
                AND {NOT_REVERTED.format(t='')} LIMIT 1""",
            (p, landed, vid, vname, vid, vname),
        ).fetchone()
        series = f"colony:{eid}"
        if later or _episodes(db, series, ts + 1):
            continue
        facts.update(colony_ship=vname, colony_body=d.get("body"), colony_days=int((ts - landed) // DAY))
        issue = _edition_of(db, eid)
        if issue:
            facts["colony_issue"] = issue
        return dict(key="colony", series=series, part=1, phase="open", refs=[issue] if issue else [])
    return None


def _race(db, e, ts, tags, facts):
    """Both pilots heading for the same worlds: who got there, and who followed."""
    kind, body, p = e["type"], e.get("body"), e["player_id"]
    if kind not in ("orbit", "landing") or not body or body == "Kerbin" or "first_pilot_body" not in tags:
        return None
    other = "p2" if p == "p1" else "p1"
    theirs = db.execute(
        f"""SELECT id, ts FROM events WHERE player=? AND ts<? AND json_extract(data,'$.type')=?
            AND json_extract(data,'$.body')=? AND {NOT_REVERTED.format(t='')} ORDER BY ts LIMIT 1""",
        (other, ts, kind, body),
    ).fetchone()
    eps = _episodes(db, "race", ts)
    refs = [ep[0] for ep in eps][-2:]
    if theirs:
        facts["other_days"] = int((ts - theirs[1]) // DAY)
        issue = _edition_of(db, theirs[0])
        if issue:
            facts["other_issue"] = issue
            refs = sorted(set(refs) | {issue})
        return dict(key=f"race_catchup_{kind}", series="race", part=len(eps) + 1, phase="open", refs=refs)
    active = db.execute(
        "SELECT 1 FROM events WHERE player=? AND ts<? AND ts>? LIMIT 1", (other, ts, ts - 3 * 3600)
    ).fetchone()
    if active and kind == "orbit":
        return dict(key="race_lead", series="race", part=len(eps) + 1, phase="open", refs=refs)
    return None


def _registry(db, e, ts, facts):
    p, name = e["player_id"], e.get("vessel_name")
    if e["type"] != "launch" or not name:
        return None
    n = _count(db, ts, p, type="launch", vessel_name=name) + 1
    if n not in REGISTRY_AT:
        return None
    facts["name_career_n"] = n
    series = f"registry:{p}:{name}"
    eps = _episodes(db, series, ts)
    return dict(key="registry", series=series, part=len(eps) + 1, phase="open", refs=[ep[0] for ep in eps][-3:])


def _badge(db, ts, facts, unlocks):
    for u in unlocks:
        story = BADGE_STORY.get(u["id"])
        if story and not _ran_lately(db, story, ts):
            facts.update(badge_id=u["id"], badge_owner=u["owner"])
            return dict(key=story)
    return None


def unlocks_of(db, event_id):
    """Achievements this very event earned, as stored by the progression."""
    return [
        {"id": ident, "owner": owner, "name": item["name"]}
        for ident, owner in db.execute(
            "SELECT id, owner FROM achievements WHERE event_id=? ORDER BY id, owner", (event_id,)
        )
        if (item := achievements.BY_ID.get(ident)) is not None
    ]


def assignment(db, e, ts, tags, facts, unlocks):
    """Choose one story for both languages from confirmed history, or None.

    The order is the order of importance. The first scenario whose trigger
    holds gets the column; facts it needs are added to `facts`.
    """
    p, kind = e["player_id"], e["type"]
    _profile(db, e, ts, facts)
    named = bool(facts.get("ship"))
    if kind == "crash" and named and e.get("body"):
        return _crash_story(db, ts, tags)
    pick = None
    if "mission_complete" in tags and named:
        pick = dict(key="mission")
    elif "minmus_complete" in tags and named:
        pick = dict(key="minmus_mission")
    if pick is None:
        pick = _expedition(db, e, ts, tags, facts)
    if pick is None and named and any(u["id"] == "hard_5" for u in unlocks):
        pick = _badge(db, ts, facts, [u for u in unlocks if u["id"] == "hard_5"])
    if pick is None and named:
        pick = _insurance(db, e, ts, tags, facts)
    if pick is None and kind == "landing" and "first_agency_body" in tags and facts.get("body") != "Kerbin" and named:
        pick = dict(key="first_world")
    if pick is None and named:
        pick = _race(db, e, ts, tags, facts)
    if pick is None:
        pick = _colony(db, e, ts, facts)
    if pick is None and "record_soft" in tags and named:
        pick = dict(key="record_soft")
    if pick is None and named and e.get("game_mode", "CAREER") == "CAREER":
        pick = _newer_craft_lands(db, e, ts, facts)
    if pick is None and kind == "orbit" and facts.get("body") == "Kerbin" and "first_pilot_body" in tags and named:
        key = "orbit_debut" if "first_agency_body" in tags else "orbit_followup"
        pick = dict(key=key)
    if pick is None:
        pick = _registry(db, e, ts, facts)
    if pick is None and unlocks and named:
        pick = _badge(db, ts, facts, unlocks)
    if pick is None and kind == "splashdown" and "returned" in tags and named \
            and ("first_return" in tags or not _ran_lately(db, "conference", ts, CONFERENCE_S, player=p)):
        pick = dict(key="conference")
    if pick is None:
        return None
    if pick["key"] not in ("mission", "minmus_mission") and "series" not in pick and _ran_lately(db, pick["key"], ts):
        return None
    pick.setdefault("refs", [])
    return pick


def raise_tier(tier, story):
    want = STORIES[story["key"]]["tier"]
    return max(tier, want, key=TIER_ORDER.index)


# ---------- words ----------

def _issues(numbers, lang):
    nums = [str(n) for n in numbers]
    if not nums:
        return None
    if lang == "pl":
        joined = nums[0] if len(nums) == 1 else ", ".join(nums[:-1]) + " i " + nums[-1]
        return "nr " + joined
    if len(nums) == 1:
        return "issue " + nums[0]
    return "issues " + ", ".join(nums[:-1]) + " and " + nums[-1]


def values(press, lang, facts, story):
    """Everything a story may print, in the paper's language."""
    v = press.values(lang, facts)
    if facts.get("touchdown") is None:
        v["touchdown_unmeasured"] = True
    else:
        v["touchdown_hard" if facts["touchdown"] >= HARD_M_S else "touchdown_calm"] = "1"
    if facts.get("type") == "orbit" and facts.get("alt_m") is None:
        v["alt_unknown"] = "1"
    for key in ("agency_first", "other_before", "mun_orbit_before", "mun_no_orbit"):
        if facts.get(key):
            v[key] = "1"
    n = facts.get("pilot_launches")
    if n:
        v["pilot_launches"] = _launches(n, lang)
        if n >= 3:
            v["pilot_launches_many"] = "1"
    for key in ("other_recent", "pilot_bodies", "series_days", "colony_days", "crash_ship",
                "other_days", "colony_issue", "other_issue", "insurance_part", "name_career_n"):
        if facts.get(key) is not None:
            v[key] = str(facts[key])
    days = facts.get("other_days")
    if days is not None and days < 2:
        v.pop("other_days")
        v["other_today" if days == 0 else "other_yesterday"] = "1"
    if facts.get("insurance_part"):
        v["insurance_roman"] = ROMAN[min(facts["insurance_part"], len(ROMAN)) - 1]
    if facts.get("colony_body"):
        other = press.values(lang, {"body": facts["colony_body"]})
        for key in ("body", "body_gen", "body_loc", "body_ins", "the_body"):
            if key in other:
                v["colony_" + key] = other[key]
    if facts.get("colony_ship"):
        v["colony_ship"] = facts["colony_ship"]
    if facts.get("badge_id"):
        item = achievements.BY_ID[facts["badge_id"]]
        v["badge_name"] = item["name"][lang]
        desc = item["description"][lang].rstrip(".")
        v["badge_desc"] = desc[:1].lower() + desc[1:]
        if facts.get("badge_owner") == "agency":
            v["badge_agency"] = "1"
    part = story.get("part")
    if part:
        v["part"] = str(part)
        v["part_roman"] = ROMAN[min(part, len(ROMAN)) - 1]
    refs = [r for r in story.get("refs", []) if r]
    if refs:
        v["prev_list"] = _issues(refs, lang)
        v["first_ref"] = str(refs[0])
        v["last_ref"] = str(refs[-1])
    return v


def _launches(n, lang):
    if lang == "en":
        return f"{n} launch" if n == 1 else f"{n} launches"
    if n == 1:
        return "1 start"
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return f"{n} starty"
    return f"{n} startów"


def _needs(text):
    """Facts a wording prints, plus those it only requires: "?a,b|text"."""
    need = set()
    if text.startswith("?"):
        head, text = text[1:].split("|", 1)
        need = set(head.split(","))
    return need | {name for _, name, _, _ in Formatter().parse(text) if name}, text


def _choose(variants, v, seed, used, tag, avoid=frozenset()):
    """The least recently used wording whose facts are all known, or None."""
    if isinstance(variants, str):
        variants = [variants]
    fit = []
    for i, t in enumerate(variants):
        need, text = _needs(t)
        if need <= v.keys() and f"{tag}:{i}" not in avoid:
            fit.append((i, text))
    if not fit:
        return None, None

    def order(item):
        i, _ = item
        last = used.get(f"{tag}:{i}", (0, 0))[0]
        return last, blake2b(f"{seed}/{tag}/{i}".encode(), digest_size=4).digest()

    i, text = min(fit, key=order)
    return text.format_map(v), f"{tag}:{i}"


# What a milestone does not prove, printed with the facts it does.
NOT_ON_RECORD = {
    "mun_flyby": ("orbity ani lądowania przy tym przelocie", "an orbit or a landing on this pass"),
    "mun_orbit": ("lądowania ani tego, czy statek pozostał na orbicie",
                  "a landing, or whether the vessel stayed in orbit"),
    "mun_landing": ("ponownego startu z powierzchni", "a take-off from the surface"),
}


def facts_box(lang, facts, story):
    """The confirmed facts behind a column, set apart from the satire."""
    pl = lang == "pl"
    rows = []
    if facts.get("pilot"):
        rows.append(("Pilot", facts["pilot"]))
    if facts.get("ship"):
        rows.append(("Statek" if pl else "Vessel", facts["ship"]))
    kind = facts.get("type")
    names = {"launch": ("start", "launch"), "orbit": ("orbita", "orbit"), "flyby": ("przelot", "flyby"),
             "landing": ("lądowanie", "landing"), "splashdown": ("wodowanie", "splashdown"),
             "crash": ("katastrofa", "crash")}
    if kind in names:
        place = f" · {facts['body']}" if facts.get("body") else ""
        rows.append(("Zdarzenie" if pl else "Event", names[kind][0 if pl else 1] + place))
    if facts.get("touchdown") is not None:
        rows.append(("Przyziemienie" if pl else "Touchdown",
                     f"{facts['touchdown']:.1f} m/s".replace(".", "," if pl else ".")))
    elif kind in ("landing", "splashdown"):
        rows.append(("Przyziemienie" if pl else "Touchdown", "niezmierzone" if pl else "not measured"))
    if facts.get("crash_ship"):
        rows.append(("Wcześniejsza utrata w tej serii nazw" if pl else "Earlier loss in this naming family", facts["crash_ship"]))
    if kind == "orbit" and facts.get("alt_m") is not None:
        km = f"{facts['alt_m'] / 1000:.0f} km"
        rows.append(("Wysokość przy potwierdzeniu orbity" if pl else "Altitude when orbit was confirmed", km))
    if facts.get("hard_n") and story["key"].startswith("insurance"):
        rows.append(("Twarde lądowania pilota w kronice" if pl else "Pilot's hard landings on record", str(facts["hard_n"])))
    if facts.get("name_career_n"):
        rows.append(("Starty pilota pod tą nazwą" if pl else "Pilot's launches under this name", str(facts["name_career_n"])))
    if facts.get("colony_ship"):
        where = facts.get("colony_body") or ""
        days = facts.get("colony_days")
        extra = ""
        if days and story["key"] == "colony":
            extra = f" · lądowanie {days} dni temu, później brak zapisów" if pl else f" · landed {days} days ago, nothing recorded since"
        rows.append(("Lądownik" if pl else "Lander", f"{facts['colony_ship']} · {where}{extra}"))
    if facts.get("badge_id"):
        rows.append(("Osiągnięcie" if pl else "Achievement", achievements.BY_ID[facts["badge_id"]]["name"]["pl" if pl else "en"]))
    unconfirmed = NOT_ON_RECORD.get(story["key"])
    if unconfirmed:
        rows.append(("Kronika nie potwierdza" if pl else "Not confirmed by the chronicle", unconfirmed[0 if pl else 1]))
    refs = [r for r in story.get("refs", []) if r]
    if refs:
        rows.append(("Wcześniej w gazecie" if pl else "Earlier in the paper", _issues(refs, lang)))
    text = " · ".join(f"{k}: {v}" for k, v in rows)
    return dict(format="notice", role="facts", title="Z kroniki" if pl else "From the chronicle", text=text)


def column(press, story, lang, voice, facts, used, seed, avoid=frozenset()):
    """A whole column for one voice, or None when the story has none for it."""
    spec = STORIES[story["key"]]
    by_part = spec.get(voice + "_by_part")
    if by_part:
        # The agency's answers follow the affair: denial, a reply, a subsidiary, its life.
        spec = dict(spec, **{voice: by_part[min(story.get("part") or 1, len(by_part)) - 1]})
        spec["aligned"] = dict(spec.get("aligned", {}), **{voice: spec[voice].get("aligned")})
    steps = spec.get(voice, {}).get(lang)
    if not steps:
        return None
    v = values(press, lang, facts, story)
    texts, picked = [], []
    # Steps with the same number of wordings as the story's "aligned" count tell
    # one version of the story together: the headline and the body must agree.
    aligned = spec.get("aligned", {}).get(voice)
    if aligned:
        tag = f"s:{story['key']}:{voice}:{lang}:aligned"
        k = min(range(aligned), key=lambda i: (used.get(f"{tag}:{i}", (0, 0))[0],
                                              blake2b(f"{seed}/{tag}/{i}".encode(), digest_size=4).digest()))
        picked.append(f"{tag}:{k}")
    for n, step in enumerate(steps):
        tag = f"s:{story['key']}:{voice}:{lang}:{n}"
        if aligned and isinstance(step, list) and len(step) == aligned:
            need, line = _needs(step[k])
            ident = f"{tag}:{k}"
            text = line.format_map(v) if need <= v.keys() and (n < 2 or ident not in avoid) else None
        else:
            text, ident = _choose(step, v, seed, used, tag, avoid if n >= 2 else frozenset())
        if text is None:
            if n == 0:
                return None
            continue
        texts.append(press.sentence_case(text, lang))
        picked.append(ident)
    if len(texts) < (2 if avoid else 3):
        return None
    headline, *paragraphs = texts
    picked = [p for p in picked if p]
    blocks = [
        {"role": "lead" if i == 0 else "punch" if i == len(paragraphs) - 1 else "body", "text": t}
        for i, t in enumerate(paragraphs)
    ]
    extras = [facts_box(lang, facts, story)]
    ads = []
    ad = spec.get("ad", {}).get(voice, {}).get(lang)
    if ad:
        extras.insert(0, dict(format="ad", title=ad[0].format_map(v), text=ad[1].format_map(v)))
        ads.append((extras[0], (set(spec.get("ad_topics", ())), set())))
    topics = set(spec.get("topics", ()))
    insts = set(spec.get("institutions", ()))
    return dict(
        satire=headline, blocks=blocks, paragraphs=[b["text"] for b in blocks], extras=extras,
        used=picked, picks={"scenario": story["key"]}, motifs=sorted(topics), refs=set(story.get("refs", [])),
        fallback=False, angle=spec.get("angle"), topics=topics, insts=insts,
        head_insts=insts if spec.get("angle") else set(), ads=ads,
        format=spec.get("format", {}).get(voice, "article"),
    )


def series_info(story, facts):
    """What the page needs to link a running story's episodes."""
    if not story or not story.get("series"):
        return None
    family = story["series"].split(":", 1)[0]
    title = SERIES.get(family)
    if not title:
        return None
    names = {k: facts.get(k) or "" for k in ("pilot", "ship", "colony_ship")}
    return dict(id=story["series"], title={lang: t.format_map(names) for lang, t in title.items()},
                part=story["part"], refs=[r for r in story.get("refs", []) if r],
                closed=story.get("phase") == "closed")
