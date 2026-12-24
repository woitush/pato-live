
"""Comparable pilot statistics derived from the recorded Chronicle."""
from collections import Counter
from datetime import datetime, timezone
import json
import math

from . import evening, missions

PILOTS = ("p1", "p2")
DAYS = {"week": 7, "month": 30}
TOUCH = ("landing", "splashdown")


def tally(rows):
    return Counter((pilot, kind) for pilot, kind in rows)


def press_totals(db, start, end):
    rows = db.execute(
        f"""SELECT player,json_extract(data,'$.type') FROM events
            WHERE ts>? AND ts<=? AND {missions.CAREER_OR_LEGACY} AND {missions.KEPT}
            AND json_extract(data,'$.type') IN ('launch','crash')""",
        (start, end),
    )
    counts = tally(rows)
    return {p: {"launch": counts[p, "launch"], "crash": counts[p, "crash"]} for p in PILOTS}


def report(db, period, now, dockings=True):
    """Count kept events and separately count identified reverted attempts."""
    end = now
    start = now - DAYS[period] * 86400 if period in DAYS else None
    filter_sql = f"ts <= ? AND {missions.CAREER_OR_LEGACY}"
    params = [end]
    if period == "session":
        bounds = evening.latest(db, missions.CAREER_OR_LEGACY)
        if bounds:
            start, end = bounds
            for ts in evening.played(db, end, now):
                if ts > end + evening.BREAK_S:
                    break
                end = ts
            end = min(now, end + evening.BREAK_S)
        else:
            start = end
        params[0] = end
    if start is not None:
        filter_sql += " AND ts >= ?"
        params.append(start)
    events = db.execute(
        f"SELECT player,ts,data FROM events WHERE {filter_sql} ORDER BY ts,id", params)
    pilots = {p: dict(counts={}, visited=0, reverted=0, badges=0,
                      science_points=None, experiments=None, softest=None, hardest=None) for p in PILOTS}
    undone = {p: set() for p in PILOTS}
    visited = {p: set() for p in PILOTS}
    rows = []
    kept = set()
    for pilot, ts, raw in events:
        if pilot not in pilots:
            continue
        event = json.loads(raw)
        kind = event["type"]
        if event.get("reverted"):
            if event.get("attempt_id"):
                undone[pilot].add(event["attempt_id"])
            continue
        if not dockings and kind in ("docking", "undocking"):
            continue
        kept.add(event["id"])
        rows.append((pilot, kind))
        if kind in ("orbit", "flyby", *TOUCH) and event.get("body"):
            visited[pilot].add(event["body"])
        speed = event.get("touchdown_m_s")
        if kind not in TOUCH or type(speed) not in (int, float) or not math.isfinite(speed) or speed < 0:
            continue
        record = dict(speed=speed, vessel=event.get("vessel_name"), at=ts, event_id=event["id"], kind=kind)
        data = pilots[pilot]
        if data["softest"] is None or speed < data["softest"]["speed"]:
            data["softest"] = record
        if data["hardest"] is None or speed > data["hardest"]["speed"]:
            data["hardest"] = record
    counts = tally(rows)
    for (pilot, kind), n in counts.items():
        pilots[pilot]["counts"][kind] = n
    for p in PILOTS:
        pilots[p]["visited"] = len(visited[p])
        pilots[p]["reverted"] = len(undone[p])
    for owner, eid in db.execute("SELECT owner,event_id FROM achievements"):
        if owner in pilots and eid in kept:
            pilots[owner]["badges"] += 1
    # Imported totals have no timestamps or per-flight attribution.
    start_iso = "" if start is None else _iso(start)
    for pilot, points, subjects in db.execute(
        """SELECT player,sum(points),count(DISTINCT subject) FROM science_awards AS a
           WHERE julianday(a.ts)<=julianday(?) AND (?='' OR julianday(a.ts)>=julianday(?))
           AND NOT EXISTS (SELECT 1 FROM reverted_attempts r
                           WHERE r.player=a.player AND r.attempt=a.attempt)
           GROUP BY player""", (_iso(end), start_iso, start_iso)
    ):
        if pilot in pilots:
            pilots[pilot].update(science_points=points, experiments=subjects)
    return dict(period=period, start=start, end=end, pilots=pilots, dockings=dockings,
                recorded=bool(rows) or any(undone[p] or pilots[p]["experiments"] for p in PILOTS))


def _iso(ts):
    return datetime.fromtimestamp(ts, timezone.utc).isoformat()
