"""One foreground process, bounded reads, zero spool and no game controls."""

import argparse
from datetime import datetime, timezone
from getpass import getpass
import json
import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path
import random
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request
from uuid import uuid4
from flight_photos import FlightPhotos
from flight_plan import FlightPlanBridge
from identity import Identity
from version import VERSION
from scan_coverage import start_scan_coverage

from mod import (
    FIELDS,
    RESOURCES,
    batch,
    http,
    listener_check,
    mod_address,
    sample_fields,
)


def run(address, backend, token, stop_file, *, transport=None, report=None, ksp_folder=None):
    """Read the game and post to the server until stop_file appears.

    transport: an opener to reach the server with instead of the default one;
    the launcher passes one that trusts only its paired host. report: where
    status lines go instead of the console.
    """
    mod_address(address)
    u = urlsplit(backend)
    # Plain HTTP is accepted only for a server on this very computer.
    local = u.scheme == "http" and u.hostname in ("127.0.0.1", "localhost", "::1")
    if (
        not u.hostname
        or not (u.scheme == "https" or local)
        or u.username
        or u.password
        or u.path not in ("", "/")
        or u.query
        or u.fragment
    ):
        raise ValueError("Adres serwera: https://… albo http://127.0.0.1:PORT.")
    session = str(uuid4())
    photos = None
    identity = Identity(ksp_folder) if ksp_folder else None
    plan = FlightPlanBridge(ksp_folder, backend, token, transport or http) if ksp_folder else None
    if ksp_folder:
        start_scan_coverage(ksp_folder, backend, token, transport or http, stop_file)
        try:
            photos = FlightPhotos(ksp_folder, backend, token, transport or http, stop_file)
        except (OSError, ValueError) as error:
            logging.warning("PATO flight photos disabled: %s", error)
    seq = failures = 0
    check_after = heavy_after = 0
    idle = False
    slow_reads = 0
    last_status = None
    while not stop_file.exists():
        started = time.monotonic()
        try:
            if started >= check_after:
                listener_check(address)
                check_after = started + 30
            fields = {"antenna": FIELDS["antenna"]} if idle else FIELDS.copy()
            if not idle and started >= heavy_after:
                fields.update(RESOURCES)
                heavy_after = started + 3
            read_start = time.monotonic()
            raw = batch(address, fields)
            if time.monotonic() - read_start > 0.25:
                slow_reads = min(slow_reads + 1, 4)
            else:
                slow_reads = max(0, slow_reads - 1)
            reading = sample_fields(raw)
            idle = reading["quality"] == "idle"
            if fields.keys() == {"antenna"} and not idle:
                continue
            if identity:
                identity.attach(reading)
            seq += 1
            reading.update(
                schema_version=1,
                session_id=session,
                sequence=seq,
                observed_at_utc=datetime.now(timezone.utc).isoformat(),
            )
            req = Request(
                backend.rstrip("/") + "/api/v1/ingest",
                json.dumps(reading).encode(),
                {
                    "Content-Type": "application/json",
                    "Authorization": "Bearer " + token,
                },
            )
            with (transport or http).open(req, timeout=3) as resp:
                response = json.loads(resp.read(2048))
            if plan and not idle:
                plan.flush(started)
            if photos and response.get("photo_event_id"):
                photos.submit(response["photo_event_id"], reading)
            failures = 0
            status = "oczekiwanie na lot" if idle else "telemetria podlaczona"
            delay = 10 if idle else max(1, min(10, response.get("interval_s", 1)))
            if slow_reads >= 2:
                delay = max(delay, 5)
        except Exception as error:
            failures = min(failures + 1, 6)
            check_after = 0
            delay = min(60, 2**failures) + random.random()
            status = "brak polaczenia: " + type(error).__name__
            if isinstance(error, HTTPError):
                # The server answered: say with what (401 token, 409 order, 429 rate).
                status += " " + str(error.code)
        if last_status != status:
            if report:
                report(status)
            else:
                print(status, flush=True)
            logging.info(status)
            last_status = status
        while time.monotonic() < started + delay and not stop_file.exists():
            time.sleep(0.2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("config", type=Path)
    args = parser.parse_args()
    try:
        cfg = json.loads(args.config.read_text(encoding="utf-8-sig"))
        if not isinstance(cfg, dict) or not all(isinstance(cfg.get(k), str) and cfg[k] for k in ("mod", "backend")):
            raise ValueError("Both mod and backend must be nonempty URLs.")
    except FileNotFoundError:
        raise SystemExit("Collector config missing. Copy config.example.json to config.json first.")
    except (OSError, ValueError):
        raise SystemExit("Could not read the collector config. Check the JSON and its mod and backend URLs.")
    logging.basicConfig(
        handlers=[
            RotatingFileHandler(
                args.config.with_suffix(".log"), maxBytes=65536, backupCount=2
            )
        ],
        level=logging.INFO,
    )
    try:
        stop_file = args.config.with_suffix(".stop")
        stop_file.unlink(missing_ok=True)
        run(
            cfg["mod"],
            cfg["backend"],
            # PATO_TOKEN lets a script start the collector without the prompt.
            os.environ.get("PATO_TOKEN") or getpass("Token collectora (ukryty): "),
            stop_file,
            ksp_folder=cfg.get("ksp_photo_folder") or None,
        )
    except KeyboardInterrupt:
        print("Zatrzymano collector.")
    except ValueError as error:
        # A wrong address in the config: say which, without a traceback.
        raise SystemExit(str(error))
