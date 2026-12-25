"""Flight phase of one player's vessel.

The game's own situation decides most of it. Successive samples decide the rest:
whether the vessel is climbing, raising its periapsis or coming down to the ground.
A phase that depends on a trend has to hold for a few samples before the panel
follows it, so a reading at a boundary does not flip the view every second.
"""

from collections import deque
from .model import separated

AIR = ("FLYING", "SUB_ORBITAL")
SPACE = ("ORBITING", "ESCAPING", "DOCKED")
GROUND = ("LANDED", "SPLASHED")
# Samples a new phase must hold. Leaving a landing or an insertion takes longer.
HOLD = {
    ("landing", "ascent"): 5,
    ("landing", "coast"): 5,
    ("insertion", "orbit"): 5,
    ("insertion", "coast"): 5,
}
SIGNAL_GAP_S = 15
RATE_WINDOW_S = 10
CONTACT_WINDOW_S = 3.5


class Tracker:
    def __init__(self):
        self.reset()

    def reset(self):
        self.key = None
        self.phase = "idle"
        self.since = None
        self.want = None
        self.count = 0
        self.rows = deque(maxlen=6)
        self.touchdown = None
        self.notes = deque(maxlen=6)
        self.vs = None
        self.pe_rate = None
        self.idle = True

    def note(self, code, s, **detail):
        self.notes.append(
            dict(
                code=code,
                game_ut=s.get("game_ut"),
                observed_at_utc=s.get("observed_at_utc"),
                **detail,
            )
        )

    def feed(self, s, ts):
        """Take one accepted sample, observed at real time ts."""
        if s.get("quality") != "flight" or not s.get("situation"):
            # Pause or a scene without telemetry: keep the picture for the return.
            self.idle = True
            return
        self.idle = False
        key = s.get("vessel_id") or s.get("vessel_name")
        prev = self.rows[-1] if self.rows else None
        if key != self.key or (
            prev
            and s.get("met_s") is not None
            and prev.get("met_s") is not None
            and s["met_s"] < prev["met_s"] - 1
        ):
            # Another vessel, or the same one reverted to an earlier moment.
            self.reset()
            self.idle = False
            self.key = key
            prev = None
        ut = s.get("game_ut")
        gap = (
            ut - prev["game_ut"]
            if prev and ut is not None and prev.get("game_ut") is not None
            else None
        )
        if prev and (ts - prev["ts"] > SIGNAL_GAP_S or gap is None or gap <= 0):
            # Signal loss or a jump back in game time. What came before proves nothing.
            self.rows.clear()
            prev = gap = None
        if prev and prev.get("body") != s.get("body"):
            if prev["situation"] not in GROUND:
                self.note("soi", s, body=s.get("body"))
            # Heights and apsides now refer to another body.
            self.rows.clear()
            before, prev, gap = prev, None, None
        else:
            before = prev
        sit = s["situation"]
        self.vs = s.get("vspeed_m_s")
        if (
            self.vs is None
            and prev
            and gap <= RATE_WINDOW_S
            and s.get("alt_m") is not None
            and prev.get("alt_m") is not None
        ):
            self.vs = (s["alt_m"] - prev["alt_m"]) / gap
        self.pe_rate = None
        if s.get("pe_m") is not None and ut is not None:
            for old in self.rows:
                if (
                    old.get("pe_m") is not None
                    and 0 < ut - old["game_ut"] <= RATE_WINDOW_S
                ):
                    self.pe_rate = (s["pe_m"] - old["pe_m"]) / (ut - old["game_ut"])
                    break
        if prev:
            was = prev["situation"]
            if was == "PRELAUNCH" and sit in AIR:
                self.note("liftoff", s)
            parted = separated(prev, s)
            if parted is not None and was != "PRELAUNCH":
                self.note(
                    "separation" if parted else "stage",
                    s,
                    stage=s["stage"],
                    was=prev["stage"],
                )
            if was in AIR and sit == "ORBITING":
                self.note("orbit", s)
            if was in SPACE and sit in AIR:
                self.note("deorbit", s)
            # A bounce on the legs is still the same landing: the first contact counts.
            if was in AIR + SPACE and sit in GROUND and not self.touchdown:
                speed = None
                # The last airborne reading can be taken after an unobserved
                # bounce. Only a measured descent supports a touchdown speed.
                if gap <= CONTACT_WINDOW_S and prev.get("vs") is not None and prev["vs"] < 0:
                    speed = -prev["vs"]
                self.touchdown = dict(
                    kind="splashed" if sit == "SPLASHED" else "landed",
                    speed_m_s=speed,
                    body=s.get("body"),
                    game_ut=ut,
                )
                self.note(
                    "splash" if sit == "SPLASHED" else "contact", s, speed_m_s=speed
                )
        want = self.target(s)
        if want == self.phase:
            self.want, self.count = None, 0
        elif (
            before is None
            or want in ("idle", "pad", "touchdown", "surface")
            or self.phase in ("idle", "pad")
        ):
            # The game itself reports these states, so there is no trend to wait for.
            self.enter(want, s)
        else:
            self.count = self.count + 1 if want == self.want else 1
            self.want = want
            if self.count >= HOLD.get((self.phase, want), 3):
                self.enter(want, s)
        self.rows.append(
            {
                "ts": ts,
                "vs": self.vs,
                **{
                    k: s.get(k)
                    for k in (
                        "game_ut",
                        "met_s",
                        "situation",
                        "body",
                        "alt_m",
                        "pe_m",
                        "stage",
                        "mass_t",
                    )
                },
            }
        )

    def enter(self, phase, s):
        if phase == "landing":
            self.note("approach", s)
        if phase not in ("touchdown", "surface"):
            self.touchdown = None
        self.phase, self.want, self.count = phase, None, 0
        self.since = s.get("game_ut")

    def target(self, s):
        sit, now = s["situation"], self.phase
        if sit == "PRELAUNCH":
            return "pad"
        if sit in GROUND:
            return "touchdown" if self.touchdown else "surface"
        throttle = s.get("throttle")
        burning = None if throttle is None else throttle > 0.01
        vs, rate = self.vs, self.pe_rate
        if sit in SPACE:
            arriving = now in ("pad", "ascent", "coast", "insertion")
            if arriving and (burning or (rate is not None and abs(rate) > 5)):
                return "insertion"
            return "orbit"
        if sit not in AIR:
            return "idle"
        height = s.get("agl_m", s.get("alt_m"))
        down = vs is not None and vs < -1 and height is not None
        close = down and (height < 30000 or height / -vs < 180)
        if now == "landing":
            # A hover or a short hop is still part of the landing.
            if not (vs is not None and vs > 2 and (height is None or height > 200)):
                return "landing"
        elif close:
            return "landing"
        rising = rate is not None and rate > 20
        speed = s.get("orbit_speed_m_s") or s.get("speed_m_s")
        level = vs is not None and speed is not None and abs(vs) <= 0.3 * speed
        if sit == "SUB_ORBITAL" and rising and burning is not False and level:
            return "insertion"
        if now == "insertion" and (burning or rising):
            return "insertion"
        if vs is None:
            return now if now in ("ascent", "coast") else "ascent"
        if vs > 1:
            return "coast" if burning is False else "ascent"
        if now == "ascent" and vs > -1 and burning is not False:
            return "ascent"
        return "coast"

    def view(self):
        return dict(
            phase="idle" if self.idle else self.phase,
            since_ut=self.since,
            vspeed_m_s=self.vs,
            pe_rate_m_s=self.pe_rate,
            touchdown=self.touchdown,
            notes=list(self.notes),
        )
