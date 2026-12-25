from datetime import datetime, timezone
from typing import Annotated, Literal
from uuid import UUID
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator

Label = Annotated[str, Field(min_length=1, max_length=120)]
Number = Annotated[float, Field(ge=-1e15, le=1e15, allow_inf_nan=False)]
Positive = Annotated[float, Field(ge=0, le=1e15, allow_inf_nan=False)]


class CraftBrief(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    plan: str | None = Field(default=None, min_length=1, max_length=600)
    family: str | None = Field(default=None, min_length=1, max_length=80)
    version: str | None = Field(default=None, min_length=1, max_length=80)
    parent: str | None = Field(default=None, min_length=1, max_length=80)


class Sample(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    schema_version: Literal[1]
    session_id: UUID
    sequence: int = Field(ge=1, le=2**53, strict=True)
    observed_at_utc: AwareDatetime
    quality: Literal["flight", "idle"]
    game_ut: Positive | None = None
    vessel_id: Label | None = None
    craft: CraftBrief | None = None
    attempt_id: UUID | None = None
    # From the KSP add-on: a hash of the save, never its name, and the game mode.
    campaign_id: Annotated[str, Field(pattern=r"^[0-9a-f]{16}$")] | None = None
    game_mode: Literal["CAREER", "SCIENCE_SANDBOX", "SANDBOX"] | None = None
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
    external_temp_k: Positive | None = None
    hot_part_temp_k: Positive | None = None
    hot_part_ratio: Positive | None = None
    g_load: Positive | None = None
    mach: Positive | None = None
    dynamic_pressure_kpa: Positive | None = None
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
    # The orbit at game_ut, for the map. Older collectors do not send it.
    # sma_m is negative on an escape trajectory.
    orbit_body: Label | None = None
    sma_m: Number | None = None
    ecc: float | None = Field(default=None, ge=0, le=1e6)
    inc_deg: float | None = Field(default=None, ge=0, le=180)
    lan_deg: float | None = Field(default=None, ge=-360, le=360)
    argpe_deg: float | None = Field(default=None, ge=-360, le=360)
    true_anomaly_deg: float | None = Field(default=None, ge=-360, le=360)
    soi_change_s: Positive | None = None

    @field_validator("observed_at_utc")
    @classmethod
    def utc(cls, value):
        return value.astimezone(timezone.utc)


def stamp(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def same_flight(a, b):
    if not a or a["quality"] != "flight" or b["quality"] != "flight":
        return False
    if not b.get("body") or not (b.get("vessel_id") or b.get("vessel_name")):
        return False
    # A missed identity can continue a flight, but conflicting known values cannot.
    fields = ("vessel_id", "campaign_id", "game_mode")
    if any(a.get(k) and b.get(k) and a[k] != b[k] for k in fields):
        return False
    return all(
        a.get(k) == b.get(k)
        for k in ("session_id", "vessel_name", "body", "subspace", "attempt_id")
    )


# A break in the readings this short is still the same flight.
BRIDGE_S = 90


def resumed(a, b):
    """Does b pick the same flight up after a break in the readings?

    A few lost samples do not undo what is known: a vessel that stood on the
    pad before the break and flies after it has launched. A revert, a
    quickload, another vessel, rails warp or a long silence do.
    """
    if not same_flight(a, b):
        return False
    elapsed = stamp(b["observed_at_utc"]) - stamp(a["observed_at_utc"])
    if not 0 < elapsed <= BRIDGE_S or b["sequence"] <= a["sequence"]:
        return False
    rates = (a.get("warp"), b.get("warp"))
    if any(type(r) not in (int, float) or not 0 < r <= PHYSICS_WARP for r in rates):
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
        and b["game_ut"] > a["game_ut"]
    )


def connected(a, b):
    return same_flight(a, b) and consecutive(a, b)


def consecutive(a, b):
    elapsed = stamp(b["observed_at_utc"]) - stamp(a["observed_at_utc"])
    if not 0 < elapsed <= 6 or b["sequence"] != a["sequence"] + 1:
        return False
    # Physics warp (up to 4x) still simulates the flight. Rails warp does not.
    rates = (a.get("warp"), b.get("warp"))
    if any(type(r) not in (int, float) or not 0 < r <= PHYSICS_WARP for r in rates):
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
        and 0 < b["game_ut"] - a["game_ut"] <= elapsed * (max(rates) + 1) + 1
    )


class Encounter:
    """A continuous, observed visit that returns to the preceding SOI on escape."""

    def __init__(self):
        self.entry = None

    def observe(self, previous, reading):
        identity = ("session_id", "vessel_id", "attempt_id", "campaign_id", "subspace")
        if (not previous or previous["quality"] != "flight" or reading["quality"] != "flight"
                or previous.get("game_mode") != "CAREER" or reading.get("game_mode") != "CAREER"
                or not all(reading.get(field) for field in ("vessel_id", "attempt_id", "campaign_id", "body"))
                or any(previous.get(field) != reading.get(field) for field in identity)
                or not previous.get("body") or not consecutive(previous, reading)):
            self.entry = None
            return None

        if previous["body"] == reading["body"]:
            if reading.get("situation") in ("ORBITING", *GROUND):
                self.entry = None
            return None

        entry = self.entry
        self.entry = None
        if entry and reading["body"] == entry[0]["body"]:
            entered = entry[1]
            if (previous["body"] == entered["body"] and previous["sequence"] > entered["sequence"]
                    and (previous.get("situation") == "ESCAPING" or (previous.get("ecc") or 0) >= 1)):
                return [*entry, previous, reading]
            return None

        if reading.get("situation") not in ("ORBITING", *GROUND):
            self.entry = (previous, reading)
        return None


GROUND = ("PRELAUNCH", "LANDED", "SPLASHED")
AIRBORNE = ("FLYING", "SUB_ORBITAL", "ORBITING", "ESCAPING")
# The game's fastest physics warp. Above it time runs on rails.
PHYSICS_WARP = 4
# Height a vessel must gain over its resting place before leaving it is a launch.
# A kerbal's jump or a rover's bounce stays below it.
LIFTOFF_CLIMB_M = 15
# A kerbal on EVA and a planted flag are active "vessels" too. They do not fly missions.
NOT_A_SHIP = ("eva", "flag")


class Detector:
    """Launches and landings of one player's vessel, each reported once.

    It follows the vessel from the ground into the air and back. Leaving the
    ground counts once the vessel has climbed LIFTOFF_CLIMB_M, however long
    that takes. Coming back counts on the second reading on the ground. After
    a landing the next one needs a launch first, so a hop on the legs, a
    kerbal's jump or a rover's bounce adds nothing.
    """

    def __init__(self):
        self.reset()

    def reset(self):
        self.state = None
        self.base = None
        self.pending = None

    def feed(self, s, linked, bridged=False):
        """Take one accepted sample. linked: it continues the previous one.
        bridged: it resumes the same flight after a short break in the readings.

        Returns "launch", "landing", "splashdown" or None.
        """
        sit, alt = s.get("situation"), s.get("alt_m")
        if (
            s.get("quality") != "flight"
            or (sit not in GROUND and sit not in AIRBORNE)
            or str(s.get("vessel_type", "")).lower() in NOT_A_SHIP
        ):
            self.reset()
            return None
        if not linked and not (bridged and self.state is not None):
            # What came before proves nothing about how the vessel got here.
            # Across a short break it does: the vessel was on the ground or in
            # the air, and that is enough to tell a launch or a landing.
            self.reset()
        down = sit in GROUND
        if not linked and not down and self.state in ("ground", "leaving"):
            # A rover may have driven uphill while the readings were lost, so
            # the resting place from before the break says nothing. Measure the
            # climb from the ground under the vessel now, when the game gives it.
            height = s.get("agl_m")
            ground = alt - height if alt is not None and height is not None else None
            self.state, self.base = "leaving", ground
        if self.state is None:
            self.state = "ground" if down else "air"
            self.base = alt if down else None
            return None
        if self.state == "ground":
            if down:
                self.base = alt if alt is not None else self.base
            else:
                self.state = "leaving"
            return None
        if self.state == "leaving":
            if down:
                self.state, self.base = "ground", alt if alt is not None else self.base
            elif alt is not None and self.base is not None and alt >= self.base + LIFTOFF_CLIMB_M:
                self.state = "air"
                return "launch"
            return None
        if self.state == "air":
            if down:
                self.state, self.pending = "arriving", sit
            return None
        # arriving: one reading on the ground so far
        if not down:
            # A bounce: still the same descent.
            self.state = "air"
            return None
        if sit != self.pending:
            self.pending = sit
            return None
        self.state, self.base = "ground", alt
        return "landing" if sit == "LANDED" else "splashdown"


class OrbitDetector:
    """Keep a confirmed orbit through brief status changes and missing readings."""

    def __init__(self):
        self.last = None
        self.in_orbit = False
        self.departing = False
        self.departed = False

    def feed(self, rows, stock, linked):
        sample = rows[-1]
        body = sample.get("body")
        if not body or sample["quality"] != "flight":
            self.departing = False
            return False
        if body == "Kerbin" and not stock:
            return False
        previous = self.last
        if previous and not self.same_track(previous, sample):
            self.in_orbit = self.departing = self.departed = False
        self.last = sample
        if not linked:
            self.departing = False
        floor = 70000 if body == "Kerbin" else 0
        situation = sample.get("situation")
        periapsis = sample.get("pe_m")
        if self.in_orbit:
            outside = situation in (*GROUND, "ESCAPING") or (
                situation in ("FLYING", "SUB_ORBITAL")
                and periapsis is not None and periapsis <= floor
            )
            if outside and self.departing:
                self.in_orbit = False
                self.departed = True
            self.departing = outside
            return False
        if len(rows) < 2:
            return False
        before = rows[-2]
        if not all(r.get("situation") == "ORBITING" and r.get("pe_m", -1) > floor
                   for r in (before, sample)):
            return False
        entry = self.departed or (
            len(rows) == 3 and rows[0].get("situation") in ("FLYING", "SUB_ORBITAL", "ESCAPING")
        )
        self.in_orbit = True
        self.departing = self.departed = False
        return entry

    @staticmethod
    def same_track(a, b):
        if a["body"] != b["body"]:
            return False
        for field in ("attempt_id", "campaign_id", "game_mode"):
            if a.get(field) and b.get(field) and a[field] != b[field]:
                return False
        if a.get("vessel_id") and b.get("vessel_id"):
            return a["vessel_id"] == b["vessel_id"]
        return a["session_id"] == b["session_id"] and a.get("vessel_name") == b.get("vessel_name")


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
