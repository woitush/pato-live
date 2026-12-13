"""Read the public-to-players orbital inventory from a Luna Universe save."""
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import sys
from uuid import UUID


FIELDS = dict(SMA="sma_m", ECC="ecc", INC="inc_deg", LAN="lan_deg",
              LPE="argpe_deg", MNA="mean_anomaly_rad", EPH="epoch_ut")
TYPES = {"ship", "plane", "station", "relay", "satellite", "probe", "lander"}
SITUATIONS = {"ORBITING", "DOCKED"}
ORBIT = re.compile(r"^\s*ORBIT\s*\{([^{}]*)\}", re.M)


def fields(source):
    return dict([part.strip() for part in line.split("=", 1)]
                for line in source.splitlines() if "=" in line)


def vessel(path):
    with path.open(encoding="utf-8-sig") as file:
        raw = file.read(32768)
    block = ORBIT.search(raw)
    if not block:
        raise ValueError("Incomplete vessel header")
    info = fields(raw[:block.start()])
    situ = info.get("sit", "").upper()
    kind = info.get("type", "").lower()
    if situ not in SITUATIONS or kind not in TYPES:
        return None
    elements = fields(block[1])
    orbit = {name: float(elements[key]) for key, name in FIELDS.items()}
    if not all(math.isfinite(x) for x in orbit.values()) or not 0 <= orbit["ecc"] < 1:
        return None
    return dict(id=str(UUID(info["pid"])), type=kind, situation=situ, name=info.get("name", "")[:120],
                body=elements.get("body") or elements.get("IDENT", "").rsplit("/", 1)[-1],
                referencebody=int(elements["REF"]), orbit=orbit)


def snapshot(directory):
    if not directory.is_dir():
        raise ValueError("Luna Vessels directory missing")
    items, skipped, truncated = [], 0, False
    for i, file in enumerate(sorted(directory.glob("*.txt"))):
        if i >= 500:
            truncated = True
            break
        if file.is_symlink() or not file.is_file():
            continue
        try:
            row = vessel(file)
            if row:
                items.append(row)
        except (OSError, KeyError, ValueError):
            skipped += 1
    return dict(status="online", observed_at=datetime.now(timezone.utc).isoformat(),
                vessels=items, truncated=truncated, subspaces=[], skipped=skipped)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    paths = list(root.glob("*/Universe/Vessels")) if root.name != "Vessels" else [root]
    if len(paths) != 1:
        raise SystemExit("Expected exactly one Luna Universe")
    print(json.dumps(snapshot(paths[0]), ensure_ascii=True, separators=(",", ":")))
