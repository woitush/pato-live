"""Non-invasive one-Hz validation. Summary contains no vessel, target or player names."""

import argparse
import json
from statistics import median
import time
from mod import FIELDS, RESOURCES, batch, listener_check, sample_fields

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--mod", default="http://127.0.0.1:8085")
    p.add_argument(
        "--seconds", type=int, choices=range(5, 601), metavar="5..600", default=30
    )
    a = p.parse_args()
    listener_check(a.mod)
    present = {k: 0 for k in FIELDS | RESOURCES}
    times = []
    ut = []
    situations = set()
    errors = 0
    for i in range(a.seconds):
        start = time.monotonic()
        if i and i % 30 == 0:
            listener_check(a.mod)
        try:
            readings = batch(a.mod, FIELDS | RESOURCES if i % 10 == 0 else FIELDS)
            times.append((time.monotonic() - start) * 1000)
            s = sample_fields(readings)
            for k in present:
                if s.get(k) is not None:
                    present[k] += 1
            if s.get("game_ut") is not None:
                ut.append(s["game_ut"])
            if s.get("situation"):
                situations.add(s["situation"])
        except (OSError, ValueError):
            errors += 1
        time.sleep(max(0, 1 - (time.monotonic() - start)))
    present.pop("antenna")
    print(
        json.dumps(
            dict(
                samples=a.seconds,
                errors=errors,
                fields_present=present,
                situations=sorted(situations),
                ut_advanced=len(ut) > 1 and ut[-1] > ut[0],
                read_ms_median=round(median(times), 2) if times else None,
            ),
            indent=2,
        )
    )
    raise SystemExit(0 if not errors and len(ut) == a.seconds and ut[-1] > ut[0] else 2)
