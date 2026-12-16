"""Send bounded SCANsat snapshots independently of the telemetry cadence.

The add-on keeps one file per body in ScanCoverage/<campaign hash>/, holding
only what the pilot observed during the current Luna connection. The server
merges masks for good, so only files that belong to the game being played may
go out: those in the folder named by a fresh Identity.json, written since this
collector started. Files of an earlier session, another server or the flat
layout of older add-ons stay on the PC.
"""
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request
import time

if __package__:
    from .identity import campaign_id, fresh_snapshot, identity_path
else:
    from identity import campaign_id, fresh_snapshot, identity_path

MAX_BYTES = 33_000
MAX_FILES = 32
# The game and the collector read the same clock, but file times can be coarse.
CLOCK_SLACK_S = 2
PAUSE_S = 30


class ScanUploader:
    def __init__(self, ksp_folder, backend, token, transport, started=None):
        self.directory = Path(ksp_folder) / "GameData/PatoFlightPhotos/PluginData/ScanCoverage"
        self.identity = identity_path(ksp_folder)
        self.url = backend.rstrip("/") + "/api/v1/scans"
        self.token = token
        self.transport = transport
        self.started = time.time() if started is None else started
        # The campaign a fresh Identity.json named during this run. Kept after
        # the flight ends, so the masks written on leaving the flight still go out.
        self.scope = None
        self.uploaded = {}

    def notice(self, now=None):
        """Follow the campaign a fresh Identity.json names."""
        snapshot = fresh_snapshot(self.identity, now)
        if snapshot is not None:
            self.scope = campaign_id(snapshot)

    def files(self, now=None):
        """The coverage files that may be uploaded now."""
        self.notice(now)
        if not self.scope:
            return []
        since = (self.started - CLOCK_SLACK_S) * 1e9
        out = []
        for file in sorted((self.directory / self.scope).glob("*.json")):
            try:
                stamp = file.stat().st_mtime_ns
            except OSError:
                continue
            if file.is_file() and stamp >= since and self.uploaded.get(file) != stamp:
                out.append((file, stamp))
            if len(out) >= MAX_FILES:
                break
        return out

    def run_once(self, stop=lambda: False, now=None):
        for file, stamp in self.files(now):
            if stop():
                return
            try:
                with file.open("rb") as stream:
                    data = stream.read(MAX_BYTES + 1)
                if not data or len(data) > MAX_BYTES:
                    continue
                request = Request(
                    self.url, data=data, method="PUT",
                    headers={"Content-Type": "application/json", "Authorization": "Bearer " + self.token},
                )
                with self.transport.open(request, timeout=3) as response:
                    if 200 <= response.status < 300:
                        self.uploaded[file] = stamp
            except HTTPError as error:
                if error.code == 422:
                    self.uploaded[file] = stamp
                    continue
                break
            except OSError:
                break


def start_scan_coverage(ksp_folder, backend, token, transport, stop_file):
    uploader = ScanUploader(ksp_folder, backend, token, transport)

    def send():
        while not stop_file.exists():
            try:
                uploader.run_once(stop_file.exists)
            except OSError:
                pass
            for _ in range(PAUSE_S):
                if stop_file.exists():
                    return
                time.sleep(1)
                uploader.notice()  # a short flight between two uploads still names its campaign

    Thread(target=send, name="pato-scans", daemon=True).start()
