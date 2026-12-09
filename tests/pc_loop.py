"""Single-player acceptance on an already running approved Windows test profile."""

import argparse
from base64 import b64encode
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import ssl
import subprocess
import sys
import sysconfig
import tempfile
import time
from urllib.request import build_opener, HTTPSHandler, ProxyHandler, Request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "collector"))
import collect
from mod import listener_check, batch, NoRedirect


def verify(mod):
    listener_check(mod)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        openssl = shutil.which("openssl") or r"C:\Program Files\Git\usr\bin\openssl.exe"
        subprocess.run(
            [
                openssl,
                "req",
                "-x509",
                "-newkey",
                "rsa:2048",
                "-nodes",
                "-days",
                "1",
                "-subj",
                "/CN=localhost",
                "-addext",
                "subjectAltName=IP:127.0.0.1",
                "-keyout",
                str(folder / "key.pem"),
                "-out",
                str(folder / "cert.pem"),
            ],
            check=True,
            capture_output=True,
        )
        client = build_opener(
            ProxyHandler({}),
            NoRedirect(),
            HTTPSHandler(
                context=ssl.create_default_context(cafile=str(folder / "cert.pem"))
            ),
        )
        keys = {
            f"PATO_{p}_{r}": secrets.token_urlsafe(34)
            for p in ("P1", "P2")
            for r in ("VIEW", "INGEST")
        }
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        proc = subprocess.Popen(
            [
                sys._base_executable,
                str(ROOT / "tests/load.py"),
                "--server",
                str(port),
                str(folder),
            ],
            env={
                **os.environ,
                **keys,
                "PYTHONPATH": sysconfig.get_path("purelib"),
                "PATO_DB": str(folder / "spike.db"),
            },
        )
        url = f"https://127.0.0.1:{port}"
        stop = folder / "stop"
        try:
            for _ in range(60):
                if proc.poll() is not None:
                    raise RuntimeError("Backend exited")
                try:
                    with client.open(url + "/readyz", timeout=1):
                        break
                except OSError:
                    time.sleep(0.2)
            else:
                raise RuntimeError("Backend unavailable")
            auth = b64encode(("p1:" + keys["PATO_P1_VIEW"]).encode()).decode()
            req = Request(
                url + "/api/v1/live", headers={"Authorization": "Basic " + auth}
            )
            collect.http = client
            with ThreadPoolExecutor(max_workers=1) as pool:
                worker = pool.submit(
                    collect.run, mod, url, keys["PATO_P1_INGEST"], stop
                )
                try:
                    for _ in range(25):
                        time.sleep(1)
                        with client.open(req, timeout=3) as r:
                            row = json.load(r)["players"]["p1"]
                        s = row["sample"]
                        if (
                            s
                            and s["sequence"] >= 8
                            and s["quality"] == "flight"
                            and s.get("game_ut") is not None
                        ):
                            break
                    else:
                        raise RuntimeError("Brak 8 kolejnych odczytów aktywnego statku")
                finally:
                    stop.touch()
                worker.result(timeout=12)
        finally:
            proc.terminate()
            proc.wait(timeout=8)
        time.sleep(2)

        def read():
            return batch(mod, {"ut": "t.universalTime", "status": "p.paused"})

        with ThreadPoolExecutor(max_workers=2) as pool:
            after = list(pool.map(lambda _: read(), range(2)))
        assert all(r["status"] == 0 and r["ut"] > s["game_ut"] for r in after)
        return dict(
            samples=s["sequence"],
            state=row["state"],
            quality=s["quality"],
            body=s.get("body"),
            situation=s.get("situation"),
            source=s["source"],
            ut_before_stop=s["game_ut"],
            ut_after_stop=[r["ut"] for r in after],
            concurrent_readers=2,
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--mod", default="http://127.0.0.1:8085")
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    result = json.dumps(verify(a.mod), indent=2)
    if a.out:
        a.out.write_text(result, encoding="utf-8")
    print(result)
