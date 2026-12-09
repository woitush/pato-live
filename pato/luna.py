"""Optional, read-only snapshot of the Luna fleet."""

import asyncio
from datetime import UTC, datetime
import json
import math
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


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
    vessels = {k.lower(): v for k, v in state.items()}["currentvessels"]
    if not isinstance(vessels, list):
        raise ValueError("Luna vessel list missing")
    result = []
    for vessel in vessels[:500]:
        row = {k.lower(): v for k, v in vessel.items()}
        ident = row.get("id")
        if not isinstance(ident, str) or not ident:
            continue
        item = {"id": ident[:80], "name": str(row.get("name") or "")[:120],
                "type": str(row.get("type") or "")[:80]}
        for field in ("lat", "lon", "alt", "referencebody"):
            value = row.get(field)
            item[field] = value if type(value) in (float, int) and abs(value) <= 1e15 and math.isfinite(value) else None
        result.append(item)
    return result, len(vessels) > 500


async def poll_fleet(url, state):
    while True:
        try:
            vessels, truncated = await asyncio.to_thread(read_fleet, url)
            state.update(status="online", observed_at=datetime.now(UTC).isoformat(),
                         vessels=vessels, truncated=truncated)
        except (OSError, ValueError, AttributeError, KeyError, TypeError):
            state["status"] = "stale" if state["observed_at"] else "offline"
        await asyncio.sleep(30)
