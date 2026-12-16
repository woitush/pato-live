"""Expedition goals evaluated against the same evidence in Missions and the press."""

import json

from . import scans, science

PILOTS = ("p1", "p2")
KINDS = ("kerbin-orbit", "minmus-expedition", "mun-landing")
VISITS = ("orbit", "landing", "splashdown", "crash", "flyby")
CAREER_OR_LEGACY = """coalesce(json_extract(data,'$.game_mode'),'CAREER')='CAREER'"""
KEPT = """coalesce(json_extract(data,'$.reverted'),0)=0"""
VERIFIED = """coalesce(json_extract(data,'$.game_mode')='CAREER'
   AND json_extract(data,'$.campaign_id') IS NOT NULL, 0)"""


def steps(kind, owner):
    if kind == "kerbin-orbit":
        return [(owner, "orbit", "Kerbin")]
    if kind == "minmus-expedition":
        return [("p1", "orbit", "Minmus"), ("p2", "landing", "Minmus")]
    return [(player, "landing", "Mun") for player in PILOTS]


def stop_time(db, mission):
    next_start = db.execute(
        "SELECT started FROM missions WHERE id>? ORDER BY id LIMIT 1", (mission["id"],)
    ).fetchone()
    limits = [value for value in (mission["abandoned"], next_start[0] if next_start else None) if value is not None]
    return min(limits, default=float("inf"))


def evidence(db, mission, before=None):
    """Select the first confirmed event for each step, in one campaign."""
    criteria = steps(mission["kind"], mission["owner"] or "p1")
    candidates = []
    end = stop_time(db, mission)
    for player, kind, body in criteria:
        rows = db.execute(
            f"""SELECT id,ts,data FROM events WHERE player=? AND ts>=? AND ts<?
                AND json_extract(data,'$.type')=? AND json_extract(data,'$.body')=?
                AND {CAREER_OR_LEGACY} ORDER BY ts,id""",
            (player, mission["started"], end, kind, body),
        )
        events = []
        for event_id, ts, data in rows:
            if before is not None and (ts, event_id) > before:
                break
            event = json.loads(data)
            if mission["strict"] and (event.get("game_mode") != "CAREER" or not event.get("campaign_id")):
                continue
            events.append((ts, event_id, event))
        candidates.append(events)

    campaign = mission["campaign"]
    if campaign is None:
        # Keep the original campaign even if its first qualifying attempt is reverted.
        identified = (
            row for events in candidates for row in events if row[2].get("campaign_id")
        )
        first = min(identified, key=lambda row: row[:2], default=None)
        campaign = first[2]["campaign_id"] if first else None

    progress = []
    for (player, kind, body), events in zip(criteria, candidates):
        matching = [row for row in events if row[2].get("campaign_id") in (None, campaign)]
        kept = next((row for row in matching if not row[2].get("reverted")), None)
        progress.append({
            "player": player, "type": kind, "body": body,
            "event": kept[2] if kept else None,
            "reverted": kept is None and bool(matching),
        })
    return progress, "bound" if campaign else "waiting" if mission["strict"] else "legacy"


def describe(db, row):
    progress, campaign_state = evidence(db, row)
    return {
        "id": row["id"], "started": row["started"], "kind": row["kind"],
        "complete": all(step["event"] for step in progress), "abandoned": row["abandoned"] is not None,
        "campaign_state": campaign_state, "steps": progress,
        "landings": {player: next((s["event"] for s in progress if s["player"] == player and s["type"] == "landing"), None)
                     for player in PILOTS},
    }


def current(db):
    row = db.execute("SELECT * FROM missions ORDER BY id DESC LIMIT 1").fetchone()
    if row and row["abandoned"] is None:
        return describe(db, row)
    return None


def may_abandon(row, player):
    return player == "p1" or player == row["owner"]


def board(db, player, *, kerbin_orbits=True):
    mission = current(db)
    busy = bool(mission and not mission["complete"])
    if mission:
        owner = db.execute("SELECT owner FROM missions WHERE id=?", (mission["id"],)).fetchone()
        mission["can_abandon"] = busy and may_abandon(owner, player)
    catalog = []
    for kind in KINDS:
        stock_required = kind == "kerbin-orbit" and not kerbin_orbits
        catalog.append({
            "kind": kind,
            "steps": [{"player": p, "type": event, "body": body} for p, event, body in steps(kind, player)],
            "can_start": not (busy or stock_required) and (kind == "kerbin-orbit" or player == "p1"),
            "stock_required": stock_required,
        })
    recent = []
    for row in db.execute("SELECT * FROM missions WHERE abandoned IS NULL ORDER BY id DESC LIMIT 12"):
        if mission and row["id"] == mission["id"]:
            continue
        past = describe(db, row)
        if past["complete"]:
            recent.append(past)
        if len(recent) == 5:
            break
    return {"mission": mission, "can_start": player == "p1", "catalog": catalog,
            "recent": recent, "opportunities": opportunities(db)}


def opportunities(db):
    suggestion = None
    for body in ("Kerbin", "Mun", "Minmus"):
        catalog = science.view(db, body)
        if not catalog["catalog"]:
            continue
        remaining = (row for row in catalog["rows"] if row["earned"] is None or row["cap"] - row["earned"] > .005)
        candidate = min(remaining, key=lambda row: (row["situation"] != "SrfLanded",
                        row["id"].partition("@")[0] not in ("crewReport", "temperatureScan"),
                        row["earned"] is None, row["id"]), default=None)
        if candidate:
            suggestion = {field: candidate[field] for field in ("biome", "title", "situation")}
            suggestion["body"] = body
            break
    # The first SCANsat layer is the biome grid. Only already stored cells count.
    rows = db.execute("SELECT mask FROM scans WHERE body='Mun'").fetchall()
    covered = scans.shared_cells((mask for (mask,) in rows), "biomes")
    size = scans.WIDTH * scans.HEIGHT
    surface = {"body": "Mun", "layer": scans.LAYERS.index("biomes"), "coverage": round(100 * covered / size, 1) if rows else None}
    return {"science": suggestion, "scans": surface if covered < size else None}


def article_status(db, event, ts):
    row = db.execute(
        "SELECT * FROM missions WHERE started<=? ORDER BY id DESC LIMIT 1", (ts,)
    ).fetchone()
    if not row:
        return None
    if (event["player_id"], event["type"], event.get("body")) not in steps(row["kind"], row["owner"] or "p1"):
        return None
    progress, _ = evidence(db, row, (ts, event["id"]))
    done = [step["event"] for step in progress if step["event"]]
    if any(witness["id"] == event["id"] for witness in done):
        return row["kind"], len(done) == len(progress), [witness["id"] for witness in done]


def passport(db):
    slots = ",".join("?" for _ in VISITS)
    return [{**dict(row), "verified": bool(row["verified"])} for row in db.execute(
        f"""SELECT body,kind,player,event_id,ts,vessel,verified FROM (
            SELECT json_extract(data,'$.body') AS body, json_extract(data,'$.type') AS kind,
                   player, id AS event_id, ts, json_extract(data,'$.vessel_name') AS vessel,
                   {VERIFIED} AS verified,
                   row_number() OVER (PARTITION BY player,json_extract(data,'$.body'),json_extract(data,'$.type'),{VERIFIED}
                                     ORDER BY ts,id) AS position
            FROM events WHERE {KEPT} AND {CAREER_OR_LEGACY} AND player IN ('p1','p2')
              AND json_extract(data,'$.body') IS NOT NULL
              AND json_extract(data,'$.type') IN ({slots})
        ) WHERE position=1 ORDER BY ts,event_id""", VISITS,
    )]
