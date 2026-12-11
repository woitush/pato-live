"""Read a bounded snapshot from the KSP add-on and upload it independently."""

from datetime import datetime, timezone
import json
import logging
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request


class FlightPlanBridge:
    def __init__(self, ksp_folder, backend, token, transport):
        self.path = Path(ksp_folder) / "GameData/PatoFlightPhotos/PluginData/FlightPlan.json"
        self.url = backend.rstrip("/") + "/api/v1/flight-plan"
        self.transport = transport
        self.headers = {"Content-Type": "application/json", "Authorization": "Bearer " + token}
        self.next_check = 0
        self.last = None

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
            with self.transport.open(Request(self.url, body, self.headers), timeout=1.5):
                self.last = stamp
        except FileNotFoundError:
            pass
        except (OSError, URLError, ValueError, KeyError, TypeError) as error:
            logging.debug("PATO flight plan unavailable: %s", type(error).__name__)
