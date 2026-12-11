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

    @model_validator(mode="after")
    def approach_bounds(self):
        if self.approach and (
            self.lander is None or self.orbiter is None
            or self.lander.id == self.orbiter.id
            or self.lander.body != self.orbiter.body
            or not self.ut <= self.approach.ut <= self.approach.horizon_ut
        ):
            raise ValueError("A common time range and two vessels around one body are required")
        return self
