"""Read-only Luna import and an authenticated log of locally credited KSP science."""
from datetime import datetime, timezone
import json
import math
import re
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Text = Annotated[str, StringConstraints(min_length=1, max_length=240)]
Score = Annotated[float, Field(ge=0, le=1e6, allow_inf_nan=False)]
BODIES = ("Sun", "Moho", "Eve", "Gilly", "Kerbin", "Mun", "Minmus", "Duna",
          "Ike", "Dres", "Jool", "Laythe", "Vall", "Tylo", "Bop", "Pol", "Eeloo")
SITUATIONS = ("SrfLanded", "SrfSplashed", "FlyingLow", "FlyingHigh", "InSpaceLow", "InSpaceHigh")


class Award(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: UUID
    subject: Text
    title: Text
    earned: Score
    cap: Score
    points: Annotated[float, Field(gt=0, le=1e6, allow_inf_nan=False)]
    vessel: Text | None = None
    attempt: UUID | None = None


class Body(BaseModel):
    name: Text
    biomes: list[Text] = Field(max_length=64)
    surface: bool
    ocean: bool
    atmosphere: bool


class Experiment(BaseModel):
    id: Text
    title: Text
    situations: int = Field(ge=0, le=63)
    biome_mask: int = Field(ge=0, le=63)
    atmosphere: bool


class Catalog(BaseModel):
    bodies: list[Body] = Field(max_length=128)
    experiments: list[Experiment] = Field(max_length=32)


def read_luna(source):
    """Read only the Science nodes of Luna's ResearchAndDevelopment snapshot."""
    rows = {}
    for block in re.findall(r"^\s*Science\s*\{([^{}]*)\}", source, re.MULTILINE):
        fields = dict(tuple(part.strip() for part in line.split("=", 1))
                      for line in block.splitlines() if "=" in line)
        try:
            key, title = fields["id"], fields["title"]
            earned, cap = float(fields["sci"]), float(fields["cap"])
            if not key or not title or not all(math.isfinite(x) and 0 <= x <= 1e6 for x in (earned, cap)):
                raise ValueError(f"Invalid science values for {key}")
        except KeyError as error:
            raise ValueError("Incomplete Science node in Luna snapshot") from error
        rows[key] = (key, title, earned, cap)
    return list(rows.values())


def record(db, player, award):
    with db:
        db.execute(
            "INSERT OR IGNORE INTO science_awards VALUES (?,?,?,?,?,?,?,?,?,?)",
            (player, str(award.id), award.subject, award.title, award.earned, award.cap,
             award.points, award.vessel, datetime.now(timezone.utc).isoformat(),
             str(award.attempt) if award.attempt else None),
        )


def split_subject(subject, bodies):
    experiment, _, suffix = subject.partition("@")
    body = next((name for name in sorted(bodies, key=len, reverse=True) if suffix.startswith(name)), "")
    tail = suffix[len(body):]
    situation = next((name for name in SITUATIONS if tail.startswith(name)), "")
    return experiment, body, situation, tail[len(situation):]


def view(db, body, seed_player=None):
    if db is None:
        return None
    catalog = db.execute("SELECT data FROM science_catalog WHERE id=1").fetchone()
    catalog = json.loads(catalog[0]) if catalog else {"bodies": [], "experiments": []}
    bodies = list(dict.fromkeys((*BODIES, *(row["name"] for row in catalog["bodies"]))))
    imported = db.execute("SELECT count(*) AS topics, coalesce(sum(earned),0) AS points FROM science_seed").fetchone()
    imported_ids = {row[0] for row in db.execute("SELECT subject FROM science_seed")} if seed_player else set()
    rows = {}
    for row in db.execute("""SELECT subject,title,earned,cap FROM science_seed
        UNION ALL SELECT a.subject,a.title,a.earned,a.cap FROM science_awards a
        WHERE NOT EXISTS (SELECT 1 FROM reverted_attempts r WHERE r.player=a.player AND r.attempt=a.attempt)"""):
        key, title, earned, cap = row
        _, target, situation, biome = split_subject(key, bodies)
        if target != body:
            continue
        if key in rows and rows[key]["earned"] > earned:
            continue
        rows[key] = dict(id=key, title=title, situation=situation, biome=biome,
                         earned=earned, cap=cap,
                         imported_player=seed_player if key in imported_ids else None)
    planet = next((row for row in catalog["bodies"] if row["name"] == body), None)
    if planet:
        for exp in catalog["experiments"]:
            for bit, situation in enumerate(SITUATIONS):
                mask = 1 << bit
                if not exp["situations"] & mask or (exp["atmosphere"] and not planet["atmosphere"]):
                    continue
                if (bit == 0 and not planet["surface"]) or (bit == 1 and not planet["ocean"]):
                    continue
                if bit in (2, 3) and not planet["atmosphere"]:
                    continue
                biomes = planet["biomes"] if exp["biome_mask"] & mask and planet["biomes"] else [""]
                for biome in biomes:
                    ident = f"{exp['id']}@{body}{situation}{''.join(biome.split())}"
                    if ident in rows:
                        rows[ident]["biome"] = biome
                    else:
                        rows[ident] = dict(id=ident, title=exp["title"], situation=situation,
                                           biome=biome, earned=None, cap=None)
    kept = """FROM science_awards a WHERE NOT EXISTS (
        SELECT 1 FROM reverted_attempts r WHERE r.player=a.player AND r.attempt=a.attempt)"""
    totals = [dict(row) for row in db.execute(
        f"SELECT player, sum(points) AS points, count(DISTINCT subject) AS subjects {kept} GROUP BY player"
    )]
    recent = [dict(row) for row in db.execute(
        f"SELECT player,title,vessel,ts,points {kept} ORDER BY ts DESC LIMIT 25"
    )]
    return dict(bodies=bodies, body=body, catalog=planet is not None, rows=list(rows.values()),
                imported=imported["topics"], imported_player=seed_player if imported["topics"] else None,
                imported_points=imported["points"] if seed_player else None,
                totals=totals, recent=recent)
