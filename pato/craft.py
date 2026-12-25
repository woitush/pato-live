"""Version families and editorial context derived from recorded flights."""

import json
import re
from collections import defaultdict

from . import missions

VERSIONED = re.compile(r"^(.+?)(?:[ -]*(\d+(?:\.\d+)*)|[ -]+(V?I{1,3}|IV|VI{0,3}|IX|X))$", re.I)
EVENTS = "'launch','orbit','flyby','landing','splashdown','crash','docking'"
SATELLITE = re.compile(r"\b(?:satelit\w*|satellite\w*)\b", re.I)
ROMAN = {name: n for n, name in enumerate(
    ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"), 1
)}


def version_number(label):
    if re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,6})*", label):
        return tuple(map(int, label.split(".")))
    number = ROMAN.get(label.upper())
    return (number,) if number else None


def versioned_name(event):
    """Return the labelled family and version, without claiming physical ancestry."""
    name = event.get("vessel_name")
    if not name:
        return None
    brief = event.get("craft") or {}
    match = VERSIONED.fullmatch(name)
    if not (brief.get("family") or match):
        return None
    family = brief.get("family") or match[1].strip()
    version = brief.get("version") or ((match[2] or match[3]) if match else name)
    return family, version


def connect_versions(versions):
    order = sorted(versions.values(), key=lambda v: (
        version_number(v["version"]) is None, version_number(v["version"]) or (),
    ))
    by_number = {}
    previous_major = None
    for node in order:
        number = version_number(node["version"])
        if not node["declared_parent"] and number:
            suggested = previous_major if len(number) == 1 and number not in by_number else by_number.get(number[:-1])
            if suggested and suggested != node["key"]:
                node.update(parent=suggested, parent_inferred=True)
        if number:
            if len(number) == 1 and number not in by_number:
                previous_major = node["key"]
            by_number.setdefault(number, node["key"])

    for node in order:
        declared = (node["declared_parent"] or "").casefold()
        parent = versions.get(declared)
        while parent and parent is not node:
            parent = versions.get(parent["parent"])
        if declared in versions and parent is not node:
            node["parent"] = declared
    return order


def families(db):
    """Keep naming suggestions separate from the author's declared parent."""
    groups = {}
    events = [json.loads(raw) for (raw,) in db.execute(
        f"""SELECT data FROM events WHERE {missions.CAREER_OR_LEGACY}
        AND json_extract(data,'$.type') IN ({EVENTS}) ORDER BY ts,id"""
    )]
    campaigns = defaultdict(set)
    for event in events:
        if event.get("vessel_id") and event.get("campaign_id"):
            campaigns[(event["player_id"], event["vessel_id"])].add(event["campaign_id"])
    for event in events:
        name = event.get("vessel_name")
        if not name:
            continue
        brief = event.get("craft") or {}
        labelled = versioned_name(event)
        explicit = bool(brief.get("family"))
        if not labelled:
            continue
        family, version = labelled
        pilot = event["player_id"]
        campaign = event.get("campaign_id")
        known = campaigns.get((pilot, event.get("vessel_id")), ())
        if not campaign and len(known) == 1:
            campaign, = known
        group = groups.setdefault(
            (pilot, campaign, family.casefold()),
            dict(player_id=pilot, family=family, versions={}),
        )
        key = version.casefold()
        node = group["versions"].setdefault(key, dict(
            key=key, version=version, name=name, inferred=not explicit, parent=None,
            declared_parent=brief.get("parent"), parent_inferred=False, plan=None,
            launches=0, trial_only=True, last_kind=None, last_body=None,
        ))
        if event.get("reverted"):
            continue
        node["trial_only"] = False
        node["launches"] += event["type"] == "launch"
        node.update(last_kind=event["type"], last_body=event.get("body"))
        if brief.get("plan"):
            node["plan"] = brief["plan"]
    for group in groups.values():
        group["versions"] = connect_versions(group["versions"])
    return list(groups.values())


def press_result(facts, lang, plan):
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
    text = result[0 if pl else 1] if result else ""
    if kind == "orbit" and SATELLITE.search(plan):
        text += (" Wypuszczenie satelity wymaga osobnego potwierdzenia." if pl
                 else " Satellite deployment needs separate confirmation.")
    return text


def press_note(facts, lang):
    """Quote intent as supplied. The event proves only its own outcome."""
    plan = (facts.get("craft") or {}).get("plan")
    if not plan:
        return None
    result = press_result(facts, lang, plan)
    text = f"{plan} — {result}" if result else plan
    return dict(format="notice", role="facts", title="Plan z projektu statku" if lang == "pl" else "Plan from the craft",
                text=text)


def press_copy(facts, lang):
    """Put the documented intent by the result, without interpreting the plan as telemetry."""
    plan = (facts.get("craft") or {}).get("plan")
    if not plan:
        return None
    result = press_result(facts, lang, plan)
    if not result:
        return None
    return (f"W projekcie statku zapisano: „{plan}”. Wynik tego etapu: {result}" if lang == "pl"
            else f"The craft brief reads ‘{plan}’. The result of this step: {result}")
