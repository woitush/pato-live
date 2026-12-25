"""Short-lived flight forecasts from KSP's own unpowered orbit predictions."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from .model import Label, Number, Positive


class Reading(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Point(Reading):
    x: Number
    y: Number
    z: Number


class Craft(Reading):
    id: UUID
    name: Label
    body: Label
    situation: Label
    altitude_m: Number
    active: bool


class Change(Reading):
    id: UUID
    kind: Literal["undock", "dock", "separate"]
    first: Label
    second: Label
    ut: Positive


class Track(Reading):
    body: Literal["Kerbin", "Mun"]
    end: Label
    start_ut: Positive
    end_ut: Positive
    points: Annotated[list[Point], Field(min_length=2, max_length=61)]

    @model_validator(mode="after")
    def time_order(self):
        if self.end_ut < self.start_ut:
            raise ValueError("A trajectory segment must end after it starts")
        return self


class Route(Reading):
    outcome: Literal["unknown", "free_return", "miss", "mun_impact", "mun_orbit"]
    tracks: Annotated[list[Track], Field(min_length=1, max_length=4)]
    history: Annotated[list[Point], Field(max_length=61)] = Field(default_factory=list)
    has_flyby: bool
    flyby_ut: Positive
    flyby_alt_m: Positive
    flyby_point: Point | None = None
    mun_point: Point | None = None
    has_entry: bool
    entry_ut: Positive
    # Lowest point of the return leg over Kerbin's sea level. Older add-ons do not send it.
    return_pe_m: Number | None = None

    @model_validator(mode="after")
    def flight_order(self):
        if self.has_flyby and (self.flyby_point is None or self.mun_point is None):
            raise ValueError("A flyby needs its location and the Mun position")
        if self.has_entry != (self.outcome == "free_return"):
            raise ValueError("Free return requires a predicted atmospheric entry")
        return self


class PairTracks(Reading):
    first: Annotated[list[Point], Field(max_length=61)] | None = None
    second: Annotated[list[Point], Field(max_length=61)] | None = None


class Approach(Reading):
    ut: Positive
    horizon_ut: Positive
    separation_m: Positive
    speed_m_s: Positive
    closest_first: Point | None = None
    closest_second: Point | None = None
    first: Annotated[list[Point], Field(min_length=2, max_length=61)]
    second: Annotated[list[Point], Field(min_length=2, max_length=61)]


class Braking(Reading):
    height_m: Positive
    descent_m_s: Positive
    upward_thrust_kn: Number
    mass_t: Annotated[float, Field(gt=0, le=1e15, allow_inf_nan=False)]
    gravity_m_s2: Positive
    mode: Literal["vacuum_full", "current"]


class Maneuver(Reading):
    ut: Positive
    delta_v_m_s: Positive
    outcome: Literal["unknown", "free_return", "miss", "mun_impact", "mun_orbit"] | None = None
    return_pe_m: Number | None = None
    closest_ut: Positive | None = None
    separation_m: Positive | None = None
    relative_speed_m_s: Positive | None = None

    @model_validator(mode="after")
    def approach_fields(self):
        metrics = (self.closest_ut, self.separation_m, self.relative_speed_m_s)
        if any(value is not None for value in metrics):
            if any(value is None for value in metrics) or self.closest_ut < self.ut:
                raise ValueError("A projected encounter needs time, distance and speed after the burn")
        return self


class ContractOrbit(Reading):
    id: Annotated[str, Field(pattern=r"^[a-f0-9]{32}-[0-9]{1,6}$")]
    title: Annotated[str, Field(min_length=1, max_length=160)]
    company: Annotated[str, Field(max_length=120)]
    body: Label
    ap_m: Number
    pe_m: Number
    sma_m: Annotated[float, Field(gt=0, le=1e15)]
    ecc: Annotated[float, Field(ge=0, lt=1)]
    inc_deg: Annotated[float, Field(ge=0, le=180)]
    lan_deg: Annotated[float, Field(ge=0, lt=360)]
    argpe_deg: Annotated[float, Field(ge=0, lt=360)]

    @model_validator(mode="after")
    def ordered_apsides(self):
        if self.ap_m < self.pe_m:
            raise ValueError("Apoapsis cannot be lower than periapsis")
        return self


class FlightPlan(Reading):
    version: Literal[1]
    observed_utc: AwareDatetime
    ut: Positive
    active: Craft
    lander: Craft | None = None
    orbiter: Craft | None = None
    route: Route | None = None
    approach: Approach | None = None
    pair_tracks: PairTracks | None = None
    events: Annotated[list[Change], Field(max_length=8)]
    braking: Braking | None = None
    maneuver: Maneuver | None = None
    contracts: Annotated[list[ContractOrbit], Field(max_length=24)] | None = None

    @model_validator(mode="after")
    def approach_bounds(self):
        if self.maneuver and (self.maneuver.ut < self.ut or (
            self.maneuver.closest_ut is not None and (
                self.lander is None or self.orbiter is None or self.lander.id == self.orbiter.id
            )
        )):
            raise ValueError("The maneuver must be ahead of the forecast and needs a pair for an approach")
        if self.approach and (
            self.lander is None or self.orbiter is None
            or self.lander.id == self.orbiter.id
            or self.lander.body != self.orbiter.body
            or not self.ut <= self.approach.ut <= self.approach.horizon_ut
        ):
            raise ValueError("A common time range and two vessels around one body are required")
        return self
