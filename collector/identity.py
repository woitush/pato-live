"""Attach the vessel id and the save's fingerprint from the KSP add-on to a reading."""

from datetime import datetime, timezone
import json
from pathlib import Path
from uuid import UUID

MODES = ("CAREER", "SCIENCE_SANDBOX", "SANDBOX")
FRESH_S = 3


def identity_path(ksp_folder):
    return Path(ksp_folder) / "GameData/PatoFlightPhotos/PluginData/Identity.json"


def fresh_snapshot(path, now=None):
    """The add-on's snapshot while it is at most FRESH_S seconds old, else None."""
    try:
        snap = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        seen = datetime.fromisoformat(snap["observed_utc"].replace("Z", "+00:00"))
        age = ((now or datetime.now(timezone.utc)) - seen).total_seconds()
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return None
    return snap if -1 <= age <= FRESH_S else None


def campaign_id(snap):
    """The snapshot's campaign hash when it is one, else None."""
    campaign = (snap or {}).get("campaign_id")
    if isinstance(campaign, str) and len(campaign) == 16 and all(c in "0123456789abcdef" for c in campaign):
        return campaign
    return None


class Identity:
    def __init__(self, ksp_folder):
        self.path = identity_path(ksp_folder)
        # The vessel the last matching snapshot named.
        self.vessel = None

    def attach(self, reading, now=None):
        """Add vessel_id, campaign_id and game_mode when the add-on's snapshot
        is fresh and names the same vessel and body as this reading.

        Anything else leaves the reading as it was: the server then falls back
        to the vessel's name, as before the add-on. Right after a sphere of
        influence change the snapshot can still name the old body; the vessel
        followed until then keeps its identity.
        """
        if reading.get("quality") != "flight":
            return
        snap = fresh_snapshot(self.path, now)
        if snap is None:
            return
        try:
            vessel = str(UUID(snap["vessel_id"]))
            if snap.get("vessel_name") != reading.get("vessel_name"):
                return
            if snap.get("body") != reading.get("body") and vessel != self.vessel:
                return
            self.vessel = vessel
            reading["vessel_id"] = vessel
            campaign = campaign_id(snap)
            if campaign:
                reading["campaign_id"] = campaign
            if snap.get("game_mode") in MODES:
                reading["game_mode"] = snap["game_mode"]
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            return
