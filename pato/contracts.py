"""OpenAPI descriptions for the viewer's read models."""

from typing import Literal
from pydantic import AwareDatetime, BaseModel, ConfigDict
from .model import CraftBrief, Sample

Player = Literal["p1", "p2"]
Kind = Literal["launch", "landing", "splashdown", "orbit", "staging", "crash", "docking", "undocking", "flyby"]
Phase = Literal[
    "idle",
    "pad",
    "ascent",
    "coast",
    "insertion",
    "orbit",
    "landing",
    "touchdown",
    "surface",
]


class Reading(Sample):
    player_id: Player
    received_at: AwareDatetime
    source: Literal["telemachus", "demo"]


class Resources(BaseModel):
    observed_at_utc: AwareDatetime | None
    fuel_u: float | None
    fuel_max_u: float | None
    fuel_pct: float | None
    ox_u: float | None
    ox_max_u: float | None
    ox_pct: float | None
    energy_u: float | None
    energy_max_u: float | None
    energy_pct: float | None


class TracePoint(BaseModel):
    observed_at_utc: AwareDatetime
    game_ut: float | None
    alt_m: float | None
    agl_m: float | None
    vspeed_m_s: float | None
    speed_m_s: float | None = None
    pe_m: float | None
    stage: int | None = None
    throttle: float | None = None
    hot_part_temp_k: float | None = None
    hot_part_ratio: float | None = None
    break_before: bool = False


class Touchdown(BaseModel):
    kind: Literal["landed", "splashed"]
    speed_m_s: float | None
    body: str | None
    game_ut: float | None


class Note(BaseModel):
    model_config = ConfigDict(extra="allow")
    code: Literal[
        "liftoff",
        "stage",
        "separation",
        "orbit",
        "deorbit",
        "approach",
        "contact",
        "splash",
        "soi",
    ]
    game_ut: float | None
    observed_at_utc: AwareDatetime | None


class Flight(BaseModel):
    phase: Phase
    since_ut: float | None
    vspeed_m_s: float | None
    pe_rate_m_s: float | None
    touchdown: Touchdown | None
    notes: list[Note]


class Status(BaseModel):
    state: Literal["online", "stale", "offline"]
    age_s: float | None
    sample: Reading | None
    resources: Resources
    flight: Flight
    trace: list[TracePoint]


class Live(BaseModel):
    players: dict[Player, Status]
    source: Literal["telemachus", "demo"]
    problem: Literal["low_disk", "chronicle_unavailable"] | None


class Facts(BaseModel):
    id: str
    type: Kind
    player_id: Player
    vessel_name: str | None
    body: str | None
    real_timestamp: AwareDatetime
    game_ut: float | None
    alt_m: float | None
    lat_deg: float | None = None
    lon_deg: float | None = None
    craft: CraftBrief | None = None


class CrashAnalysis(BaseModel):
    cause: Literal["destroyed", "water", "terrain"]
    impact_m_s: float | None = None
    tolerance_m_s: float | None = None
    sample_count: int
    speed_m_s: float | None = None
    vspeed_m_s: float | None = None
    agl_m: float | None = None
    stage: int | None = None
    sample_at: AwareDatetime | None = None


class Event(Facts):
    session_id: str
    vessel_id: str | None
    source: str
    schema_version: Literal[1]
    dedup_key: str
    evidence_refs: list[int]
    severity: Literal["info"]
    confidence: Literal["high"]
    confirmed: bool
    reactions: dict[str, int]
    stage: int | None = None
    touchdown_m_s: float | None = None
    has_photo: bool = False
    reverted: bool = False
    analysis: CrashAnalysis | None = None
    # A landing at or above the press's hard-landing speed, fixed when recorded.
    hard: bool = False
    # Docking and undocking: the other vessel, by the name the game gave it.
    other_vessel: str | None = None
    campaign_id: str | None = None
    game_mode: str | None = None


class Block(BaseModel):
    """One paragraph of a column, with its part in the story. The same text as
    the paragraph at the same place. A quote is always a fictional speaker."""

    role: Literal["lead", "body", "quote", "memory", "punch"]
    text: str
    speaker: str | None = None


class Extra(BaseModel):
    """A notice or an advertisement printed with the column. Fiction, plain text."""

    format: Literal["notice", "ad"]
    role: Literal["facts"] | None = None  # "facts": the confirmed facts behind the column
    title: str
    text: str
    media_id: str | None = None
    media_digest: str | None = None


class MediaRef(BaseModel):
    """A further illustration of a longer edition, fixed at publication."""

    media_id: str
    media_digest: str


class Series(BaseModel):
    """A running story: its title, this episode's part and earlier editions."""

    id: str
    title: dict[Literal["pl", "en"], str]
    part: int
    refs: list[int] = []
    closed: bool = False


class Translation(BaseModel):
    satire: str
    paragraphs: list[str]
    blocks: list[Block] = []
    extras: list[Extra] = []


class SummaryFacts(BaseModel):
    """What an evening summary covers: real times and counts from the chronicle."""

    id: str
    type: Literal["summary"]
    start: float
    end: float
    counts: dict[str, int]
    players: list[str]


Tier = Literal["brief", "news", "feature", "special", "summary"]
Format = Literal[
    "article", "breaking", "investigation", "press_conference", "report",
    "notice", "ad", "interview", "flashback", "agency_review",
]


class Article(BaseModel):
    """One paper's column, written once when its event was recorded.

    satire and paragraphs are Polish, en is English. Both languages state the
    same facts but tell different jokes. Old editions keep the text they were
    printed with, whatever the library says today.
    """

    event_id: str | None
    editorial_voice: Literal["PATO Official", "The Kerbin Times"]
    facts: Facts | SummaryFacts
    satire: str
    paragraphs: list[str]
    blocks: list[Block] = []
    extras: list[Extra] = []
    en: Translation | None = None
    issue: int | None = None
    tier: Tier = "news"
    category: str | None = None
    format: Format = "article"
    refs: list[int] = []
    series: Series | None = None
    library: str | None = None
    status: Literal["generated", "fallback", "legacy"]
    media_id: str | None = None
    media_digest: str | None = None
    media_more: list[MediaRef] = []
    media_lead: Literal["photo", "illustration"] | None = None
    cover_step: Literal["flyby", "orbit", "landing"] | None = None


class Session(BaseModel):
    player: Player
    sid: str
    first: float
    last: float
    seq: int


class Count(BaseModel):
    player: Player
    kind: Kind
    n: int


class SessionCount(Count):
    sid: str


class BodyCount(BaseModel):
    body: str
    kind: Kind
    n: int
    first_ts: float
    first_player: Player
    first_vessel: str | None


class Place(BaseModel):
    id: str
    player_id: Player
    type: Literal["landing", "splashdown"]
    body: str | None
    vessel_name: str | None
    real_timestamp: AwareDatetime
    lat_deg: float
    lon_deg: float


class PassportStamp(BaseModel):
    body: str
    kind: Kind
    player: Player
    event_id: str
    ts: float
    vessel: str | None
    verified: bool


class Chronicle(BaseModel):
    events: list[Event]
    last_crash: Event | None = None
    reverted_count: int = 0
    has_more: bool = False
    sessions: list[Session]
    vessels: list[Reading]
    records: list[SessionCount]
    totals: list[Count]
    bodies: list[BodyCount] = []
    passport: list[PassportStamp] = []
    places: list[Place] = []
    articles: list[Article]
    summaries: list[Article] = []


class Badge(BaseModel):
    id: str
    owner: Literal["p1", "p2", "agency"]
    name: dict[Literal["pl", "en"], str]


class Moment(BaseModel):
    """What one flight of the evening is remembered for."""

    kind: Literal["crash", "return", "landing", "splashdown", "docking", "flyby", "orbit"]
    at: float
    event: Event
    orbit_at: float | None  # only for a return: when the same flight reached orbit
    launched_at: float | None
    comeback: bool  # the pilot's first touchdown after a crash the same evening
    badges: list[Badge]
    issue: int | None


class CoursePoint(BaseModel):
    kind: Kind
    at: float


class Course(BaseModel):
    player_id: Player
    vessel_name: str | None
    vessel_id: str | None
    points: list[CoursePoint]


class Softest(BaseModel):
    """Each pilot's gentlest measured splashdown. No winner when the page would show the same speed."""

    winner: Player | None
    speeds: dict[Player, float]


class Undone(BaseModel):
    player_id: Player
    vessel_name: str | None
    at: float


class EveningView(BaseModel):
    """The newest run of play without a long break. Times are Unix seconds."""

    start: float | None
    end: float | None
    active: bool  # a collector has reported lately
    waiting: bool  # someone is playing again, and this evening is the previous one
    moments: list[Moment]
    flights: list[Course]
    tally: dict[Kind, int]
    badges: int
    softest: Softest | None
    reverted: list[Undone]
    last: dict[Player, Event | None]  # each pilot's newest event, however long ago


class Receipt(BaseModel):
    archived: bool
    interval_s: int
    photo_event_id: str | None = None
