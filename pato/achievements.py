"""Achievements: per pilot and for the whole agency, from the chronicle only.

They count from the moment this version first opened the chronicle (the
"activated" mark) and never from earlier history. An unlock keeps the event
that earned it. A reverted attempt or a sandbox save earns nothing, and an
unlock whose event is later reverted is withdrawn.

Achievements whose facts PATO has not yet seen in real play are listed as
"pending": visible as coming later, never unlocked. Move one to "active" only
after its check in guides/REAL-PLAY-TESTS.md has passed.
"""

from collections import Counter, defaultdict
from datetime import datetime, timezone
import json

try:
    from zoneinfo import ZoneInfo

    LOCAL = ZoneInfo("Europe/Warsaw")
except Exception:  # no time zone data on this machine
    LOCAL = None

PILOTS = ("p1", "p2")
SOFT_M_S = 1.0


class State:
    """What one pilot (or the agency, summing both) has done since activation."""

    def __init__(self):
        self.kinds = Counter()
        self.at = Counter()  # (kind, body)
        self.names = Counter()  # launches per vessel name
        self.sessions = Counter()  # launches per collector session
        self.hard = 0
        self.soft = 0
        self.night = 0
        self.landed = set()  # bodies with a landing or splashdown

    def add(self, e, sid):
        kind, body = e.get("type"), e.get("body")
        self.kinds[kind] += 1
        self.at[kind, body] += 1
        if kind == "launch":
            name = e.get("vessel_name")
            if name:
                self.names[name] += 1
            self.sessions[sid] += 1
            hour = local_hour(e.get("real_timestamp"))
            if hour is not None and 0 <= hour < 4:
                self.night += 1
        if kind in ("landing", "splashdown"):
            if body:
                self.landed.add(body)
            speed = e.get("touchdown_m_s")
            if e.get("hard"):
                self.hard += 1
            if kind == "landing" and speed is not None and speed <= SOFT_M_S:
                self.soft += 1


def local_hour(stamp):
    if not stamp or LOCAL is None:
        return None
    try:
        return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(LOCAL).hour
    except ValueError:
        return None


def first(kind, body=None):
    return lambda s: s.at[kind, body] if body else s.kinds[kind]


def a(id, owner, pl, en, dpl, den, metric, target=1, category="exploration", hidden=False, status="active"):
    return dict(id=id, owner=owner, name={"pl": pl, "en": en}, description={"pl": dpl, "en": den},
                metric=metric, target=target, category=category, hidden=hidden, status=status)


def both(kind, body):
    """Agency: how many pilots have done it."""
    return ("both", kind, body)


CATALOG = [
    # Pilot: first steps
    a("first_launch", "pilot", "Mały krok dla Kerbala", "One Small Step for a Kerbal",
      "Wykonaj pierwszy zarejestrowany start.", "Make your first recorded launch.", first("launch"), category="milestone"),
    a("first_orbit", "pilot", "Grawitacja pokonana", "Gravity Defeated",
      "Osiągnij pierwszą orbitę.", "Reach your first orbit.", first("orbit"), category="milestone"),
    a("first_splash", "pilot", "Marynarka kosmiczna", "Space Navy",
      "Zakończ lot wodowaniem.", "End a flight with a splashdown.", first("splashdown"), category="milestone"),
    a("first_landing", "pilot", "Twardy grunt", "Solid Ground",
      "Wyląduj na lądzie.", "Land on solid ground.", first("landing"), category="milestone"),
    # Pilot: worlds
    a("mun_orbit", "pilot", "Księżycowa karuzela", "Lunar Carousel",
      "Wejdź na orbitę Muna.", "Enter orbit around the Mun.", first("orbit", "Mun")),
    a("mun_landing", "pilot", "Polak na Munie", "A Pole on the Mun",
      "Wyląduj na Munie.", "Land on the Mun.", first("landing", "Mun")),
    a("minmus_orbit", "pilot", "Miętowa orbita", "Mint Orbit",
      "Wejdź na orbitę Minmusa.", "Enter orbit around Minmus.", first("orbit", "Minmus")),
    a("minmus_landing", "pilot", "Zielona gospodarka", "Green Economy",
      "Wyląduj na Minmusie.", "Land on Minmus.", first("landing", "Minmus")),
    a("duna_landing", "pilot", "Duna czy później", "Duna or Later",
      "Wyląduj na Dunie.", "Land on Duna.", first("landing", "Duna")),
    a("eve_landing", "pilot", "Fioletowa pułapka", "The Purple Trap",
      "Wyląduj na Eve.", "Land on Eve.", first("landing", "Eve")),
    a("ike_landing", "pilot", "Ike, czyli obok", "Ike, Next Door",
      "Wyląduj na Ike.", "Land on Ike.", first("landing", "Ike")),
    a("bodies_3", "pilot", "Turysta układu", "System Tourist",
      "Wyląduj lub woduj na trzech różnych ciałach.", "Land or splash down on three different bodies.",
      lambda s: len(s.landed), 3),
    a("bodies_5", "pilot", "Grand Tour, odcinek pierwszy", "Grand Tour, Part One",
      "Wyląduj lub woduj na pięciu różnych ciałach.", "Land or splash down on five different bodies.",
      lambda s: len(s.landed), 5),
    # Pilot: volume
    a("launches_10", "pilot", "Duży Młotek I", "Big Hammer I",
      "Wykonaj 10 startów.", "Make 10 launches.", first("launch"), 10, "volume"),
    a("launches_50", "pilot", "Duży Młotek II", "Big Hammer II",
      "Wykonaj 50 startów.", "Make 50 launches.", first("launch"), 50, "volume"),
    a("launches_100", "pilot", "Duży Młotek III", "Big Hammer III",
      "Wykonaj 100 startów.", "Make 100 launches.", first("launch"), 100, "volume"),
    a("orbits_10", "pilot", "Stały bywalec orbity", "Orbit Regular",
      "Osiągnij orbitę 10 razy.", "Reach orbit 10 times.", first("orbit"), 10, "volume"),
    a("landings_10", "pilot", "Lądowanie to nawyk", "Landing Is a Habit",
      "Wyląduj 10 razy.", "Land 10 times.", first("landing"), 10, "volume"),
    a("session_5", "pilot", "Taśma produkcyjna", "Assembly Line",
      "Wykonaj 5 startów w jednej sesji.", "Make 5 launches in one session.",
      lambda s: max(s.sessions.values(), default=0), 5, "volume"),
    a("same_name_10", "pilot", "Test 2 final FINAL", "Test 2 final FINAL",
      "Wystartuj 10 razy pod tą samą nazwą statku.", "Launch 10 times under the same vessel name.",
      lambda s: max(s.names.values(), default=0), 10, "humour"),
    # Pilot: landings
    a("soft_landing", "pilot", "Aksamitna rękawica", "Velvet Glove",
      "Wyląduj z prędkością najwyżej 1 m/s według pomiaru.", "Touch down at 1 m/s or less, as measured.",
      lambda s: s.soft, 1, "skill"),
    a("hard_1", "pilot", "Stanowcze przyziemienie", "A Decisive Touchdown",
      "Zarejestruj twarde lądowanie (co najmniej 8 m/s).", "Record a hard landing (8 m/s or more).",
      lambda s: s.hard, 1, "humour", hidden=True),
    a("hard_5", "pilot", "Księgowy złożył wypowiedzenie", "The Accountant Resigned",
      "Zarejestruj 5 twardych lądowań.", "Record 5 hard landings.", lambda s: s.hard, 5, "humour", hidden=True),
    a("night_shift", "pilot", "Nocna zmiana", "Night Shift",
      "Wystartuj między północą a czwartą rano.", "Launch between midnight and 4 a.m.",
      lambda s: s.night, 1, "humour", hidden=True, status="active" if LOCAL else "pending"),
    # Pilot: waiting for real-play confirmation
    a("first_docking", "pilot", "Kosmiczny uścisk dłoni", "Space Handshake",
      "Zadokuj dwa statki.", "Dock two vessels.", first("docking"), category="engineering", status="pending"),
    a("first_crash", "pilot", "Powrotu nie przewidziano", "Return Not Included",
      "Strać statek w katastrofie.", "Lose a vessel in a crash.", first("crash"), category="humour",
      hidden=True, status="pending"),
    # Agency
    a("duo_orbit", "agency", "Wspólna orbita", "Shared Orbit",
      "Obaj piloci osiągają orbitę.", "Both pilots reach orbit.", both("orbit", None), 2, "agency"),
    a("duo_mun", "agency", "Dwóch graczy, jedna kaczka", "Two Players, One Duck",
      "Obaj piloci lądują na Munie.", "Both pilots land on the Mun.", both("landing", "Mun"), 2, "agency"),
    a("duo_minmus", "agency", "Zdobywcy Minmusa", "Minmus Conquerors",
      "Obaj piloci lądują na Minmusie.", "Both pilots land on Minmus.", both("landing", "Minmus"), 2, "agency"),
    a("agency_launches_25", "agency", "Program kosmiczny pełną gębą", "A Proper Space Programme",
      "Agencja wykonuje 25 startów.", "The agency makes 25 launches.", first("launch"), 25, "agency"),
    a("agency_launches_100", "agency", "Rozkład jazdy", "A Timetable",
      "Agencja wykonuje 100 startów.", "The agency makes 100 launches.", first("launch"), 100, "agency"),
    a("agency_bodies_4", "agency", "Atlas się zapełnia", "The Atlas Fills Up",
      "Agencja ląduje lub woduje na czterech różnych ciałach.", "The agency lands or splashes down on four bodies.",
      lambda s: len(s.landed), 4, "agency"),
    a("agency_docking", "agency", "ISS-PATO, moduł pierwszy", "ISS-PATO, Module One",
      "Pierwsze dokowanie w agencji.", "The agency's first docking.", first("docking"), category="agency",
      status="pending"),
]

BY_ID = {x["id"]: x for x in CATALOG}


def value(item, owner, states):
    metric = item["metric"]
    if isinstance(metric, tuple):  # both pilots
        _, kind, body = metric
        return sum(1 for p in PILOTS if (states[p].at[kind, body] if body else states[p].kinds[kind]))
    return metric(states[owner])


def owners(item):
    return PILOTS if item["owner"] == "pilot" else ("agency",)


def activated(db, now):
    """The moment achievements started counting, set once."""
    row = db.execute("SELECT value FROM progression WHERE key='activated'").fetchone()
    if row:
        return float(row[0])
    db.execute("INSERT INTO progression VALUES('activated', ?)", (repr(float(now)),))
    return float(now)


def evaluate(db, since):
    """Replay the chronicle since activation. Returns (unlocks, states).

    unlocks: {(id, owner): (ts, event_id)} for every active achievement reached.
    """
    states = defaultdict(State)
    unlocks = {}
    rows = db.execute(
        "SELECT id, player, sid, ts, data FROM events WHERE ts >= ? ORDER BY ts, id", (since,)
    ).fetchall()
    for eid, player, sid, ts, data in rows:
        e = json.loads(data)
        if e.get("reverted") or e.get("game_mode") == "SANDBOX" or player not in PILOTS:
            continue
        if e.get("type") in (None, "staging"):
            continue
        states[player].add(e, sid)
        states["agency"].add(e, f"{player}:{sid}")
        for item in CATALOG:
            if item["status"] != "active":
                continue
            for owner in owners(item):
                if owner not in (player, "agency") or (item["id"], owner) in unlocks:
                    continue
                if value(item, owner, states) >= item["target"]:
                    unlocks[item["id"], owner] = (ts, eid)
    return unlocks, states


def refresh(db, now):
    """Bring the stored unlocks in line with the chronicle. Returns the new ones."""
    since = activated(db, now)
    unlocks, _ = evaluate(db, since)
    stored = {(i, o): (t, e) for i, o, t, e in db.execute("SELECT id, owner, unlocked, event_id FROM achievements")}
    for key in stored.keys() - unlocks.keys():
        db.execute("DELETE FROM achievements WHERE id=? AND owner=?", key)
    fresh = []
    for key in unlocks.keys() - stored.keys():
        ts, eid = unlocks[key]
        db.execute("INSERT INTO achievements VALUES(?,?,?,?)", (*key, ts, eid))
        fresh.append((*key, ts, eid))
    for key in unlocks.keys() & stored.keys():
        if unlocks[key] != stored[key]:
            db.execute("UPDATE achievements SET unlocked=?, event_id=? WHERE id=? AND owner=?", (*unlocks[key], *key))
    return fresh


def collection(db, now):
    """The whole catalog with each owner's progress, for the page."""
    since = activated(db, now)
    _, states = evaluate(db, since)
    stored = {(i, o): (t, e) for i, o, t, e in db.execute("SELECT id, owner, unlocked, event_id FROM achievements")}
    items = []
    for item in CATALOG:
        progress = {}
        for owner in owners(item):
            got = stored.get((item["id"], owner))
            progress[owner] = dict(
                value=min(value(item, owner, states), item["target"]) if item["status"] == "active" else 0,
                unlocked=datetime.fromtimestamp(got[0], timezone.utc).isoformat() if got else None,
                event_id=got[1] if got else None,
            )
        secret = item["hidden"] and not any(p["unlocked"] for p in progress.values())
        items.append(dict(
            id=item["id"], owner=item["owner"], category=item["category"], hidden=item["hidden"],
            status=item["status"], target=item["target"],
            name=None if secret else item["name"], description=None if secret else item["description"],
            progress=progress,
        ))
    return dict(activated=datetime.fromtimestamp(since, timezone.utc).isoformat(), items=items)
