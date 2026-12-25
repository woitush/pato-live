"""Version families and editorial context derived from recorded flights."""

import json
import re

from . import missions

VERSIONED = re.compile(r"^(.+?)(?:[ -]*(\d+(?:\.\d+)*)|[ -]+(V?I{1,3}|IV|VI{0,3}|IX|X))$", re.I)
EVENTS = "'launch','orbit','flyby','landing','splashdown','crash','docking'"
SATELLITE = re.compile(r"\b(?:satelit\w*|satellite\w*)\b", re.I)


def families(db):
    """Keep naming suggestions separate from the author's declared parent."""
    groups = {}
    for (raw,) in db.execute(
        f"""SELECT data FROM events WHERE {missions.CAREER_OR_LEGACY} AND {missions.KEPT}
        AND json_extract(data,'$.type') IN ({EVENTS}) ORDER BY ts,id"""
    ):
        event = json.loads(raw)
        name = event.get("vessel_name")
        if not name:
            continue
        brief = event.get("craft") or {}
        match = VERSIONED.fullmatch(name)
        explicit = bool(brief.get("family"))
        if not (explicit or match):
            continue
        family = brief["family"] if explicit else match[1].strip()
        version = brief.get("version") or ((match[2] or match[3]) if match else name)
        pilot = event["player_id"]
        campaign = event.get("campaign_id")
        group = groups.setdefault(
            (pilot, campaign, family.casefold()),
            dict(player_id=pilot, family=family, versions={}),
        )
        key = version.casefold()
        node = group["versions"].setdefault(key, dict(
            key=key, version=version, name=name, inferred=not explicit, parent=None,
            declared_parent=brief.get("parent"), plan=None, launches=0,
        ))
        node["launches"] += event["type"] == "launch"
        node.update(last_kind=event["type"], last_body=event.get("body"))
        if brief.get("plan"):
            node["plan"] = brief["plan"]
    for group in groups.values():
        versions = group["versions"]
        earlier = set()
        for node in versions.values():
            parent = (node["declared_parent"] or "").casefold()
            if parent in earlier:
                node["parent"] = parent
            earlier.add(node["key"])
        group["versions"] = list(versions.values())
    return list(groups.values())


def press_note(facts, lang):
    """Quote intent as supplied. The event proves only its own outcome."""
    plan = (facts.get("craft") or {}).get("plan")
    if not plan:
        return None
    pl = lang == "pl"
    body = facts.get("body")
    body_gen = {"Kerbin": "Kerbinu", "Mun": "Muna", "Minmus": "Minmusa"}.get(body, f"ciała {body}")
    kind = facts["type"]
    result = {
        "launch": ("Zapisano start.", "Liftoff recorded."),
        "orbit": (f"Potwierdzono orbitę wokół {body_gen}.", f"Orbit around {body} confirmed."),
        "flyby": (f"Potwierdzono przelot obok {body_gen}.", f"Flyby of {body} confirmed."),
        "landing": ("Potwierdzono lądowanie.", "Landing confirmed."),
        "splashdown": ("Potwierdzono wodowanie.", "Splashdown confirmed."),
        "crash": ("Potwierdzono katastrofę.", "Vehicle loss confirmed."),
    }.get(kind)
    if kind in ("orbit", "flyby") and not body:
        result = None
    text = f"{plan} — {result[0 if pl else 1]}" if result else plan
    if kind == "orbit" and SATELLITE.search(plan):
        text += (" Wypuszczenie satelity wymaga osobnego potwierdzenia." if pl
                 else " Satellite deployment needs separate confirmation.")
    return dict(format="notice", role="facts", title="Plan z projektu statku" if pl else "Plan from the craft",
                text=text)
