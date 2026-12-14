"""Send bounded SCANsat snapshots independently of the telemetry cadence."""
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request
import time

MAX_BYTES = 33_000


def start_scan_coverage(ksp_folder, backend, token, transport, stop_file):
    directory = Path(ksp_folder) / "GameData/PatoFlightPhotos/PluginData/ScanCoverage"

    def send():
        uploaded = {}
        while not stop_file.exists():
            try:
                files = sorted(directory.glob("*.json"))[:32]
                for file in files:
                    if stop_file.exists():
                        return
                    try:
                        stamp = file.stat().st_mtime_ns
                        if uploaded.get(file) == stamp:
                            continue
                        with file.open("rb") as stream:
                            data = stream.read(MAX_BYTES + 1)
                        if not data or len(data) > MAX_BYTES:
                            continue
                        request = Request(
                            backend.rstrip("/") + "/api/v1/scans", data=data, method="PUT",
                            headers={"Content-Type": "application/json", "Authorization": "Bearer " + token},
                        )
                        with transport.open(request, timeout=3) as response:
                            if response.status == 204:
                                uploaded[file] = stamp
                    except HTTPError as error:
                        if error.code == 422:
                            uploaded[file] = stamp
                            continue
                        break
                    except OSError:
                        break
            except OSError:
                pass
            for _ in range(30):
                if stop_file.exists():
                    return
                time.sleep(1)

    Thread(target=send, name="pato-scans", daemon=True).start()
