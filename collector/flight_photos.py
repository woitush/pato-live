"""Request one frame from the local KSP add-on and upload off the sampling loop."""

import json
import logging
from pathlib import Path
from queue import Full, Queue
import time
from threading import Thread
from urllib.parse import quote
from urllib.request import Request
from uuid import uuid4


PLUGIN = Path("GameData/PatoFlightPhotos")
MAX_BYTES = 300_000


class FlightPhotos:
    def __init__(self, ksp_folder, backend, token, transport, stop_file):
        plugin = Path(ksp_folder) / PLUGIN
        if not (plugin / "Plugins/PatoFlightPhotos.dll").is_file():
            raise ValueError("PATO Flight Photos is missing from this KSP folder")
        self.folder = plugin / "PluginData/Queue"
        self.folder.mkdir(parents=True, exist_ok=True)
        self.backend = backend.rstrip("/")
        self.transport, self.token, self.stop_file = transport, token, stop_file
        self.pending = Queue(maxsize=3)
        Thread(target=self._work, daemon=True).start()

    def submit(self, event_id, reading):
        if not all(key in reading for key in ("game_ut", "body", "vessel_name")):
            return
        try:
            self.pending.put_nowait((event_id, reading, time.monotonic() + 5))
        except Full:
            logging.info("PATO photo skipped: queue full")

    def _work(self):
        from queue import Empty

        while not self.stop_file.exists():
            try:
                event_id, reading, deadline = self.pending.get(timeout=0.5)
            except Empty:
                continue
            if time.monotonic() >= deadline:
                continue
            try:
                self._send(event_id, reading, deadline)
            except OSError as exc:
                logging.info("PATO photo skipped: %s", type(exc).__name__)

    def _send(self, event_id, reading, deadline):
        stem = self.folder / uuid4().hex
        request = stem.with_suffix(".request")
        frame = stem.with_suffix(".jpg")
        temp = stem.with_suffix(".tmp")
        try:
            temp.write_text(json.dumps({
                "vessel": reading["vessel_name"], "body": reading["body"],
                "ut": reading["game_ut"],
            }), encoding="utf-8")
            temp.replace(request)
            while time.monotonic() < deadline and not self.stop_file.exists():
                if frame.is_file():
                    with frame.open("rb") as stream:
                        data = stream.read(MAX_BYTES + 1)
                    if 0 < len(data) <= MAX_BYTES:
                        url = f"{self.backend}/api/v1/events/{quote(event_id, safe='')}/photo"
                        upload = Request(url, data=data, method="PUT", headers={
                            "Content-Type": "image/jpeg",
                            "Authorization": "Bearer " + self.token,
                        })
                        with self.transport.open(upload, timeout=6):
                            pass
                    return
                time.sleep(0.1)
        finally:
            for path in (request, frame, temp):
                path.unlink(missing_ok=True)
