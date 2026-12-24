"""What the two pilots did together in one sitting, from the chronicle only.

An evening is a run of play without a break longer than BREAK_S. It holds a few
moments worth replaying, one per flight at most, the counts behind them, the
course of every flight and the attempts the players took back. Nothing here is
guessed: a splashdown without a measured speed takes no part in the comparison.
"""

import json

from . import missions
from .achievements import BY_ID

BREAK_S = 2 * 3600
WINDOW_S = 12 * 3600  # an evening never reaches further back than this
QUIET_S = 600  # both collectors silent this long: nobody is playing
MOMENTS = 5
HOME = "Kerbin"
PILOTS = ("p1", "p2")
TOUCH = ("landing", "splashdown")
COUNTED = ("orbit", "splashdown", "landing", "docking", "flyby", "crash")
SCORE = {"away": 9, "return": 8, "docking": 7, "crash": 6, "flyby": 6, "orbit": 5, "home": 4}
RANK = {"skill": 0, "milestone": 2, "volume": 3}
REVERTED = "coalesce(json_extract(data,'$.reverted'),0)"


def latest(db, shown):
    """Bounds of the newest evening that has a kept event, or None."""
    row = db.execute(
        f"SELECT max(ts) FROM events WHERE {missions.KEPT} AND {shown}"
    ).fetchone()
    if row[0] is None:
        return None
    end = row[0]
    floor = end - WINDOW_S
    start = end
    for ts in reversed(played(db, floor, end)):
        if ts < start - BREAK_S:
            break
        start = ts
    return start, end


def played(db, first, last):
    """Moments somebody was flying: an event, or a reading taken in flight.

    A collector left running overnight keeps one session and sends idle readings,
    so neither the length of a session nor an idle reading says anyone played.
    """
    return [ts for (ts,) in db.execute(
        """SELECT ts FROM events WHERE ts>=? AND ts<=? UNION
           SELECT ts FROM observations WHERE ts>=? AND ts<=? AND json_extract(data,'$.quality')='flight'
           ORDER BY 1""", (first, last, first, last))]


def flights(events):
    """Group events by flight. A new launch always opens a new one.

    A crash report or a docking may carry fewer identifiers than the readings
    around it, so any shared one is enough. The name decides only when one side
    has no vessel id to compare.
    """
    out, known = [], {}
    for ts, e in events:
        pilot, vessel = e["player_id"], e.get("vessel_id")
        keys = [(pilot, k, e[k]) for k in ("attempt_id", "vessel_id", "vessel_name") if e.get(k)]
        flight = None
        if e["type"] != "launch":
            for key in keys:
                flight = known.get(key)
                if flight and (key[1] != "vessel_name" or not vessel or not any(x.get("vessel_id") for _, x in flight)):
                    break
                flight = None
        if flight is None:
            flight = []
            out.append(flight)
        flight.append((ts, e))
        for key in keys:
            known[key] = flight
    return out


def moment(flight):
    """The one thing this flight is remembered for, or None."""
    first = {}
    for ts, e in flight:
        first.setdefault(e["type"], (ts, e))
    orbit = first.get("orbit")
    touches = [(ts, e) for ts, e in flight if e["type"] in TOUCH]
    far = next(((ts, e) for ts, e in touches if e.get("body") not in (None, HOME)), None)
    if "crash" in first:
        kind, weight, (ts, e) = "crash", "crash", first["crash"]
    elif far:
        kind, weight, (ts, e) = far[1]["type"], "away", far
    elif touches and orbit and touches[-1][0] > orbit[0]:
        kind, weight, (ts, e) = "return", "return", touches[-1]
    elif "docking" in first:
        kind, weight, (ts, e) = "docking", "docking", first["docking"]
    elif "flyby" in first:
        kind, weight, (ts, e) = "flyby", "flyby", first["flyby"]
    elif orbit:
        kind, weight, (ts, e) = "orbit", "orbit", orbit
    elif touches:
        kind, weight, (ts, e) = touches[0][1]["type"], "home", touches[0]
    else:
        return None
    launch = first.get("launch")
    return dict(kind=kind, at=ts, event=e, score=SCORE[weight], comeback=False, badges=[], issue=None,
                orbit_at=orbit[0] if orbit and kind == "return" else None,
                launched_at=launch[0] if launch else None)


def choose(found):
    """The strongest moments, in the order they happened. Repeats of one kind by one pilot give way."""
    seen, ranked = {}, []
    for m in found:
        key = (m["event"]["player_id"], m["kind"])
        ranked.append((m["score"] - 3 * seen.get(key, 0), m["at"], m))
        seen[key] = seen.get(key, 0) + 1
    best = sorted(ranked, key=lambda r: (-r[0], -r[1]))[:MOMENTS]
    return [m for _, _, m in sorted(best, key=lambda r: r[1])]


def with_reactions(db, event):
    event["reactions"] = dict(tuple(r) for r in db.execute(
        "SELECT emoji,count(*) FROM reactions WHERE eid=? GROUP BY emoji", (event["id"],)))
    return event


def softest(kept):
    speeds = {}
    for _, e in kept:
        v = e.get("touchdown_m_s")
        if e["type"] == "splashdown" and v is not None:
            speeds[e["player_id"]] = min(v, speeds.get(e["player_id"], v))
    if set(speeds) != set(PILOTS):
        return None
    # The page prints one decimal. A difference it would not show is a draw.
    a, b = (round(speeds[p], 1) for p in PILOTS)
    return dict(winner=None if a == b else "p1" if a < b else "p2", speeds=speeds)


def view(db, now, seen=None, dockings=True):
    """The newest evening. seen: when a collector last sent anything."""
    hidden = "'staging'" if dockings else "'staging','docking','undocking'"
    shown = missions.CAREER_OR_LEGACY + f" AND json_extract(data,'$.type') NOT IN ({hidden})"
    bounds = latest(db, shown)
    last = max((x for x in (seen, db.execute("SELECT max(last) FROM sessions").fetchone()[0]) if x), default=None)
    active = last is not None and now - last < QUIET_S
    result = dict(start=None, end=None, active=active, waiting=active, moments=[], flights=[],
                  tally={}, badges=0, softest=None, reverted=[], last={p: None for p in PILOTS})
    # The newest event of each pilot, however long ago: one busy pilot must not hide the other's history.
    for pilot in PILOTS:
        row = db.execute(
            f"SELECT data FROM events WHERE player=? AND {missions.KEPT} AND {shown} ORDER BY ts DESC,id DESC LIMIT 1", (pilot,)
        ).fetchone()
        if row:
            result["last"][pilot] = with_reactions(db, json.loads(row[0]))
    if not bounds:
        return result
    start, end = bounds
    kept, undone = [], {}
    for ts, reverted, data in db.execute(
        f"SELECT ts,{REVERTED},data FROM events WHERE ts>=? AND ts<=? AND {shown} ORDER BY ts,id", (start, end + BREAK_S)
    ):
        e = json.loads(data)
        if reverted:
            undone.setdefault((e["player_id"], e.get("attempt_id") or e["id"]), dict(
                player_id=e["player_id"], vessel_name=e.get("vessel_name"), at=ts))
        else:
            kept.append((ts, e))

    grouped = flights(kept)
    found = [m for m in map(moment, grouped) if m]
    found.sort(key=lambda m: m["at"])
    badges, unlocked = {}, 0
    for id, owner, eid in db.execute("SELECT id,owner,event_id FROM achievements WHERE unlocked>=? ORDER BY unlocked,id", (start,)):
        if id in BY_ID:
            badges.setdefault(eid, []).append(dict(id=id, owner=owner, name=BY_ID[id]["name"]))
            unlocked += 1
    crashed = set()
    for m in found:
        e = m["event"]
        # A badge for skill names the moment better than a first time does.
        m["badges"] = sorted(badges.get(e["id"], []), key=lambda b: RANK.get(BY_ID[b["id"]]["category"], 1))
        m["score"] += 3 if m["badges"] else 0
        if m["kind"] == "crash":
            crashed.add(e["player_id"])
        elif e["type"] in TOUCH and e["player_id"] in crashed and e.get("body") in (None, HOME) and not e.get("hard"):
            m["comeback"] = True
            m["score"] += 2
            crashed.discard(e["player_id"])
    chosen = choose(found)
    for m in chosen:
        row = db.execute("SELECT issue FROM editions WHERE event_id=? AND tier!='folded'", (m["event"]["id"],)).fetchone()
        m["issue"] = row[0] if row else None
        with_reactions(db, m["event"])
        del m["score"]

    # The evening goes on through a quiet cruise, event or not.
    reached = end
    for ts in played(db, end, now):
        if ts - reached > BREAK_S:
            break
        reached = ts

    tally = {}
    for _, e in kept:
        if e["type"] in COUNTED:
            tally[e["type"]] = tally.get(e["type"], 0) + 1
    result.update(
        start=min([ts for ts, _ in kept] + [r["at"] for r in undone.values()]), end=kept[-1][0],
        # Someone is playing again, but this evening ended before they sat down.
        waiting=active and now - reached > BREAK_S,
        moments=chosen, tally=tally, badges=unlocked, softest=softest(kept), reverted=list(undone.values()),
        flights=[dict(
            player_id=f[0][1]["player_id"], vessel_name=f[0][1].get("vessel_name"),
            vessel_id=f[0][1].get("vessel_id"), points=[dict(kind=e["type"], at=ts) for ts, e in f],
        ) for f in grouped],
    )
    return result
