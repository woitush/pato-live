"""Attach the vessel id and the save's fingerprint from the KSP add-on to a reading."""

from datetime import datetime, timezone
import json
from pathlib import Path
from uuid import UUID

MODES = ("CAREER", "SCIENCE_SANDBOX", "SANDBOX")
FRESH_S = 3


class Identity:
    def __init__(self, ksp_folder):
        self.path = Path(ksp_folder) / "GameData/PatoFlightPhotos/PluginData/Identity.json"

    def attach(self, reading, now=None):
        """Add vessel_id, campaign_id and game_mode when the add-on's snapshot
        is fresh and names the same vessel and body as this reading.

        Anything else leaves the reading as it was: the server then falls back
        to the vessel's name, as before the add-on.
        """
        if reading.get("quality") != "flight":
            return
        try:
            snap = json.loads(self.path.read_text(encoding="utf-8-sig"))
            seen = datetime.fromisoformat(snap["observed_utc"].replace("Z", "+00:00"))
            age = ((now or datetime.now(timezone.utc)) - seen).total_seconds()
            if not -1 <= age <= FRESH_S:
                return
            if snap.get("vessel_name") != reading.get("vessel_name") or snap.get("body") != reading.get("body"):
                return
            reading["vessel_id"] = str(UUID(snap["vessel_id"]))
            campaign = snap.get("campaign_id")
            if isinstance(campaign, str) and len(campaign) == 16 and all(c in "0123456789abcdef" for c in campaign):
                reading["campaign_id"] = campaign
            if snap.get("game_mode") in MODES:
                reading["game_mode"] = snap["game_mode"]
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            return
