"""Read a bounded snapshot from the KSP add-on and upload it independently."""

from datetime import datetime, timezone
import json
import logging
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request


# Parts of a plan that stand on their own, and the fields in each that may be empty.
SECTIONS = {
    "route": ("flyby_point", "mun_point", "return_pe_m"),
    "approach": ("closest_first", "closest_second"),
    "pair_tracks": ("first", "second"),
    "braking": (),
    "maneuver": ("outcome", "return_pe_m", "closest_ut", "separation_m", "relative_speed_m_s"),
    "contracts": (),
}


def broken(value, optional=()):
    """Is a number missing somewhere? The add-on writes null for NaN and infinity."""
    if value is None or isinstance(value, float) and (value != value or abs(value) == float("inf")):
        return True
    if isinstance(value, dict):
        return any(broken(item) for key, item in value.items() if not (item is None and key in optional))
    if isinstance(value, list):
        return any(broken(item) for item in value)
    return False


def sound(plan):
    """The plan without the sections the server would refuse, and their names.

    The server rejects a whole plan for one bad number. An orbit the game
    cannot evaluate for a moment then costs only its own section, not the
    pair of vessels or the route next to it.
    """
    dropped = [name for name, optional in SECTIONS.items()
               if plan.get(name) is not None and broken(plan[name], optional)]
    for name in dropped:
        plan[name] = None
    return dropped


class FlightPlanBridge:
    def __init__(self, ksp_folder, backend, token, transport):
        self.path = Path(ksp_folder) / "GameData/PatoFlightPhotos/PluginData/FlightPlan.json"
        self.url = backend.rstrip("/") + "/api/v1/flight-plan"
        self.transport = transport
        self.headers = {"Content-Type": "application/json", "Authorization": "Bearer " + token}
        self.next_check = 0
        self.last = None
        self.problem = None

    def flush(self, now):
        if now < self.next_check:
            return
        self.next_check = now + 3
        try:
            with self.path.open("rb") as stream:
                body = stream.read(65537)
            if len(body) > 65536:
                return
            plan = json.loads(body)
            stamp = plan["observed_utc"]
            if stamp == self.last or not -1 <= (
                datetime.now(timezone.utc) - datetime.fromisoformat(stamp)
            ).total_seconds() <= 10:
                return
            dropped = sound(plan)
            if dropped:
                body = json.dumps(plan).encode()
            with self.transport.open(Request(self.url, body, self.headers), timeout=1.5):
                self.last = stamp
            # Only after the outcome: a note cleared before each upload made every refusal new.
            self.report("pominięte części planu: " + ", ".join(dropped) if dropped else None)
        except FileNotFoundError:
            pass
        except HTTPError as error:
            # The server answered and refused: say so once, or the forecast vanishes without a trace.
            self.last = stamp if error.code in (400, 413, 422) else self.last
            if error.code != 429:
                self.report(f"serwer odrzucił plan lotu ({error.code})")
        except (OSError, URLError, ValueError, KeyError, TypeError, AttributeError) as error:
            logging.debug("PATO flight plan unavailable: %s", type(error).__name__)

    def report(self, problem):
        if problem and problem != self.problem:
            logging.warning("PATO flight plan: %s", problem)
        self.problem = problem
