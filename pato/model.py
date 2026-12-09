from datetime import datetime, timezone
from typing import Annotated, Literal
from uuid import UUID
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator

Label = Annotated[str, Field(min_length=1, max_length=120)]
Number = Annotated[float, Field(ge=-1e15, le=1e15, allow_inf_nan=False)]
Positive = Annotated[float, Field(ge=0, le=1e15, allow_inf_nan=False)]


class Sample(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    schema_version: Literal[1]
    session_id: UUID
    sequence: int = Field(ge=1, le=2**53, strict=True)
    observed_at_utc: AwareDatetime
    quality: Literal["flight", "idle"]
    game_ut: Positive | None = None
    vessel_id: Label | None = None
    vessel_name: Label | None = None
    vessel_type: Label | None = None
    body: Label | None = None
    situation: Label | None = None
    subspace: Label | None = None
    warp: Positive | None = None
    met_s: Positive | None = None
    alt_m: Number | None = None
    ap_m: Number | None = None
    pe_m: Number | None = None
    speed_m_s: Positive | None = None
    fuel_u: Positive | None = None
    energy_u: Positive | None = None
    # Flight-phase readings. Older collectors do not send them.
    vspeed_m_s: Number | None = None
    agl_m: Number | None = None
    orbit_speed_m_s: Positive | None = None
    time_to_ap_s: Number | None = None
    time_to_pe_s: Number | None = None
    stage: int | None = Field(default=None, ge=0, le=1000)
    throttle: float | None = Field(default=None, ge=0, le=1)
    mass_t: Positive | None = None
    fuel_max_u: Positive | None = None
    ox_u: Positive | None = None
    ox_max_u: Positive | None = None
    energy_max_u: Positive | None = None
    lat_deg: float | None = Field(default=None, ge=-90, le=90)
    lon_deg: float | None = Field(default=None, ge=-180, le=180)

    @field_validator("observed_at_utc")
    @classmethod
    def utc(cls, value):
        return value.astimezone(timezone.utc)


def stamp(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def connected(a, b):
    if not a or a["quality"] != "flight" or b["quality"] != "flight":
        return False
    if not b.get("body") or not (b.get("vessel_id") or b.get("vessel_name")):
        return False
    if any(
        a.get(k) != b.get(k)
        for k in ("session_id", "vessel_id", "vessel_name", "body", "subspace")
    ):
        return False
    elapsed = stamp(b["observed_at_utc"]) - stamp(a["observed_at_utc"])
    if not 0 < elapsed <= 6 or b["sequence"] != a["sequence"] + 1:
        return False
    if a.get("warp") != 1 or b.get("warp") != 1:
        return False
    if (
        a.get("met_s") is not None
        and b.get("met_s") is not None
        and b["met_s"] < a["met_s"]
    ):
        return False
    return (
        a.get("game_ut") is not None
        and b.get("game_ut") is not None
        and 0 < b["game_ut"] - a["game_ut"] <= elapsed * 2 + 1
    )


def event_type(rows):
    if len(rows) < 3:
        return None
    before, first, last = rows[-3:]
    old, new = before.get("situation"), last.get("situation")
    if not old or new != first.get("situation") or old == new:
        return None
    if old == "PRELAUNCH" and new == "FLYING":
        if (
            before.get("alt_m") is not None
            and last.get("alt_m") is not None
            and last["alt_m"] > before["alt_m"] + 3
        ):
            return "launch"
    if old in ("FLYING", "SUB_ORBITAL") and new in ("LANDED", "SPLASHED"):
        return "landing" if new == "LANDED" else "splashdown"
    return None


AIRBORNE = ("FLYING", "SUB_ORBITAL", "ORBITING", "ESCAPING")


def separated(a, b):
    """Did the stage counter go down and take part of the vessel with it?

    None means the two samples cannot tell: no counter, no change or no mass.
    """
    if type(a.get("stage")) is not int or type(b.get("stage")) is not int:
        return None
    if b["stage"] >= a["stage"] or not a.get("mass_t") or b.get("mass_t") is None:
        return None
    return (a["mass_t"] - b["mass_t"]) / a["mass_t"] > 0.05


def staging(rows):
    if len(rows) < 2:
        return None
    a, b = rows[-2:]
    if a.get("situation") in AIRBORNE and b.get("situation") in AIRBORNE:
        return "staging" if separated(a, b) else None
    return None
