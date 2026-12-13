"""Request one frame from the local KSP add-on and upload off the sampling loop."""

from datetime import datetime
import json
import logging
from pathlib import Path
from queue import Full, Queue
import time
from threading import Thread
from urllib.parse import quote
from urllib.request import Request
from uuid import UUID, uuid4


PLUGIN = Path("GameData/PatoFlightPhotos")
MAX_BYTES = 300_000
PHOTO_WAIT_S = 20  # as long as the add-on keeps a request (RequestLife)
DOTNET_EPOCH = 621355968000000000


class FlightPhotos:
    def __init__(self, ksp_folder, backend, token, transport, stop_file):
        plugin = Path(ksp_folder) / PLUGIN
        if not (plugin / "Plugins/PatoFlightPhotos.dll").is_file():
            raise ValueError("PATO Flight Photos is missing from this KSP folder")
        self.folder = plugin / "PluginData/Queue"
        self.crashes = plugin / "PluginData/Crash"
        self.folder.mkdir(parents=True, exist_ok=True)
        self.backend = backend.rstrip("/")
        self.transport, self.token, self.stop_file = transport, token, stop_file
        self.pending = Queue(maxsize=3)
        Thread(target=self._work, daemon=True).start()

    def submit(self, event_id, reading):
        if not all(key in reading for key in ("game_ut", "body", "vessel_name")):
            return
        try:
            # The add-on holds the request while the map view or the pause menu is open.
            self.pending.put_nowait((event_id, reading, time.monotonic() + PHOTO_WAIT_S))
        except Full:
            logging.info("PATO photo skipped: queue full")

    def submit_crash(self, event_id, vessel_id, at):
        try:
            when = datetime.fromisoformat(at).timestamp()
            self.pending.put_nowait((event_id, {"crash": UUID(vessel_id).hex, "at": when}, time.monotonic() + 14))
        except (Full, ValueError):
            logging.info("PATO crash photo skipped")

    def _upload(self, event_id, frame):
        with frame.open("rb") as stream:
            data = stream.read(MAX_BYTES + 1)
        if 0 < len(data) <= MAX_BYTES:
            url = f"{self.backend}/api/v1/events/{quote(event_id, safe='')}/photo"
            request = Request(url, data=data, method="PUT",
                              headers={"Content-Type": "image/jpeg", "Authorization": "Bearer " + self.token})
            with self.transport.open(request, timeout=6):
                pass

    def _send_crash(self, event_id, reading, deadline):
        vessel, at = reading["crash"], reading["at"]
        while time.monotonic() < deadline and not self.stop_file.exists():
            candidates = []
            for frame in self.crashes.glob(f"{vessel}-*.jpg"):
                ticks = frame.stem.removeprefix(vessel + "-")
                if ticks.isascii() and len(ticks) <= 19 and ticks.isdigit():
                    seconds = (int(ticks) - DOTNET_EPOCH) / 10_000_000
                    delta = abs(seconds - at)
                    if delta <= 3:
                        candidates.append((delta, frame))
            if candidates:
                _, frame = min(candidates)
                self._upload(event_id, frame)
                frame.unlink(missing_ok=True)
                return
            time.sleep(0.1)

    def _clean_crash_frames(self):
        for frame in self.crashes.glob("*.jpg"):
            guid, _, tick = frame.stem.partition("-")
            if len(guid) != 32 or not tick.isascii() or not tick.isdigit():
                continue
            try:
                UUID(hex=guid)
                if time.time() - frame.stat().st_mtime > 180:
                    frame.unlink(missing_ok=True)
            except (OSError, ValueError):
                continue

    def _work(self):
        from queue import Empty

        next_cleanup = 0
        while not self.stop_file.exists():
            if time.monotonic() >= next_cleanup:
                self._clean_crash_frames()
                next_cleanup = time.monotonic() + 60
            try:
                event_id, reading, deadline = self.pending.get(timeout=0.5)
            except Empty:
                continue
            if time.monotonic() >= deadline:
                continue
            try:
                if "crash" in reading:
                    self._send_crash(event_id, reading, deadline)
                else:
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
                    self._upload(event_id, frame)
                    return
                time.sleep(0.1)
        finally:
            for path in (request, frame, temp):
                path.unlink(missing_ok=True)
