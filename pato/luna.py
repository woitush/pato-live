"""Optional, read-only snapshot of the Luna fleet."""

import asyncio
from datetime import UTC, datetime
import json
import math
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


# Luna's VesselInfo (0.28 and later) names, lower-cased, and what the map calls them.
# Angles are degrees, mean anomaly radians at epoch, epoch seconds of game time.
ORBIT = {
    "semimajoraxis": "sma_m",
    "eccentricity": "ecc",
    "inclination": "inc_deg",
    "longitudeofascendingnode": "lan_deg",
    "argumentofperiapsis": "argpe_deg",
    "meananomaly": "mean_anomaly_rad",
    "epoch": "epoch_ut",
}


def finite(value):
    return value if type(value) in (float, int) and abs(value) <= 1e15 and math.isfinite(value) else None


def read_subspaces(state):
    """Luna's subspaces: each player's own game time. Empty when not reported."""
    rows = state.get("subspaces")
    out = []
    for row in rows[:64] if isinstance(rows, list) else []:
        row = {k.lower(): v for k, v in row.items()} if isinstance(row, dict) else {}
        ident, time_s = row.get("id"), finite(row.get("time"))
        if type(ident) is int and time_s is not None:
            out.append({"id": ident, "time_s": time_s})
    return out


def read_fleet(url):
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username or parts.password:
        raise ValueError("Invalid Luna status URL")
    client = build_opener(ProxyHandler({}), NoRedirect())
    with client.open(url, timeout=4) as response:
        raw = response.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError("Luna snapshot too large")
    data = json.loads(raw)
    root = data[0] if isinstance(data, list) and data else data
    state = {k.lower(): v for k, v in root.items()}["currentstate"]
    state = {k.lower(): v for k, v in state.items()}
    vessels = state["currentvessels"]
    if not isinstance(vessels, list):
        raise ValueError("Luna vessel list missing")
    result = []
    for vessel in vessels[:500]:
        row = {k.lower(): v for k, v in vessel.items()}
        ident = row.get("id")
        if not isinstance(ident, str) or not ident:
            continue
        item = {"id": ident[:80], "name": str(row.get("name") or "")[:120],
                "type": str(row.get("type") or "")[:80],
                "situation": str(row.get("situation") or "")[:40] or None}
        for field in ("lat", "lon", "alt", "referencebody"):
            item[field] = finite(row.get(field))
        # Older Luna servers send no orbit: the map then shows the last position only.
        orbit = {name: finite(row.get(key)) for key, name in ORBIT.items()}
        item["orbit"] = orbit if orbit["sma_m"] and orbit["ecc"] is not None and orbit["epoch_ut"] is not None else None
        result.append(item)
    return result, len(vessels) > 500, read_subspaces(state)


async def poll_fleet(url, state):
    while True:
        try:
            vessels, truncated, subspaces = await asyncio.to_thread(read_fleet, url)
            state.update(status="online", observed_at=datetime.now(UTC).isoformat(),
                         vessels=vessels, truncated=truncated, subspaces=subspaces)
        except (OSError, ValueError, AttributeError, KeyError, TypeError):
            state["status"] = "stale" if state["observed_at"] else "offline"
        await asyncio.sleep(30)


def world_snapshot(path):
    """Read the optional local file exported from Luna's save, never stale tracks."""
    blank = dict(status="offline", observed_at=None, vessels=[], truncated=False, subspaces=[])
    try:
        with Path(path).open("rb") as stream:
            raw = stream.read(512_001)
        if len(raw) > 512_000:
            return blank
        data = json.loads(raw)
        age = (datetime.now(UTC) - datetime.fromisoformat(data["observed_at"])).total_seconds()
        if not -10 <= age <= 150:
            return {**blank, "status": "stale", "observed_at": data["observed_at"]}
        return data
    except (OSError, ValueError, TypeError, KeyError):
        return blank
