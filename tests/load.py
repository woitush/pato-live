"""Windows staging benchmark: two real collector loops with synthetic mod HTTP, HTTPS+SSE."""

import argparse
from base64 import b64encode
from concurrent.futures import ThreadPoolExecutor
import ctypes as ct
from ctypes import wintypes as wt
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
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
from threading import Thread
import time
from urllib.parse import parse_qs, urlsplit
from urllib.request import build_opener, HTTPSHandler, ProxyHandler, Request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "collector"))
import psutil
from pato.demo import fixture
from pato.store import PLAYERS
import collect
from mod import NoRedirect


def limit_process():
    """Apply 1 GiB process commit limit, one logical CPU and job CPU hard cap."""
    size = ct.c_size_t

    class Basic(ct.Structure):
        _fields_ = [
            ("user", ct.c_int64),
            ("job", ct.c_int64),
            ("flags", wt.DWORD),
            ("min", size),
            ("max", size),
            ("active", wt.DWORD),
            ("affinity", size),
            ("priority", wt.DWORD),
            ("scheduling", wt.DWORD),
        ]

    class Extended(ct.Structure):
        _fields_ = [
            ("basic", Basic),
            ("io", ct.c_uint64 * 6),
            ("process_mem", size),
            ("job_mem", size),
            ("peak_process", size),
            ("peak_job", size),
        ]

    kernel = ct.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = wt.HANDLE
    job = wt.HANDLE(kernel.CreateJobObjectW(None, None))
    bound = Extended()
    bound.basic.flags = 0x100
    bound.process_mem = 1024**3
    rate = (wt.DWORD * 2)(5, round(5000 / os.cpu_count()))
    for level, obj in [(9, bound), (15, rate)]:
        if not kernel.SetInformationJobObject(
            job, level, ct.byref(obj), ct.sizeof(obj)
        ):
            raise ct.WinError(ct.get_last_error())
    if not kernel.AssignProcessToJobObject(job, wt.HANDLE(-1)):
        raise ct.WinError(ct.get_last_error())
    psutil.Process().cpu_affinity([psutil.Process().cpu_affinity()[0]])


def server(port, folder):
    import uvicorn
    from pato.app import make_app

    limit_process()
    uvicorn.run(
        make_app(stock=True),
        host="127.0.0.1",
        port=port,
        access_log=False,
        log_level="warning",
        ssl_keyfile=str(folder / "key.pem"),
        ssl_certfile=str(folder / "cert.pem"),
    )


def percentile(values, q):
    return round(sorted(values)[round((len(values) - 1) * q)], 3)


def bench(duration):
    latencies = []
    ages = []
    frames = []
    started = time.monotonic()
    epoch = time.time()

    class Mod(BaseHTTPRequestHandler):
        def do_GET(me):
            tick = int(time.monotonic() - started)
            d = fixture(PLAYERS[me.server.index], tick, epoch).model_dump()
            d["antenna"] = 0
            raw = {alias: d.get(alias) for alias in parse_qs(urlsplit(me.path).query)}
            me.send_response(200)
            me.end_headers()
            me.wfile.write(json.dumps(raw).encode())

        def log_message(me, *args):
            pass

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
            f"PATO_{p.upper()}_{r}": secrets.token_urlsafe(34)
            for p in PLAYERS
            for r in ("VIEW", "INGEST")
        }
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        proc = subprocess.Popen(
            [sys._base_executable, __file__, "--server", str(port), str(folder)],
            env={
                **os.environ,
                **keys,
                "PYTHONPATH": sysconfig.get_path("purelib"),
                "PATO_DB": str(folder / "pato.db"),
            },
        )
        url = f"https://127.0.0.1:{port}"
        mods = []
        stop = folder / "stop"
        try:
            for _ in range(80):
                if proc.poll() is not None:
                    raise RuntimeError("Backend exited")
                try:
                    with client.open(url + "/readyz", timeout=1):
                        break
                except OSError:
                    time.sleep(0.15)
            else:
                raise RuntimeError("Backend unavailable")

            class Timed:
                def open(self, *args, **kw):
                    begin = time.perf_counter()
                    response = client.open(*args, **kw)
                    latencies.append(1000 * (time.perf_counter() - begin))
                    return response

            collect.http = Timed()
            collect.listener_check = lambda addr: (
                None
            )  # synthetic mod is a Python listener
            for index in range(2):
                mod = ThreadingHTTPServer(("127.0.0.1", 0), Mod)
                mod.index = index
                mods.append(mod)
                Thread(target=mod.serve_forever, daemon=True).start()
            auth = (
                "Basic " + b64encode(("p1:" + keys["PATO_P1_VIEW"]).encode()).decode()
            )

            def watch():
                seen = {}
                count = 0
                req = Request(url + "/api/v1/stream", headers={"Authorization": auth})
                with client.open(req, timeout=6) as stream:
                    for line in stream:
                        if stop.exists():
                            break
                        if not line.startswith(b"data: "):
                            continue
                        count += 1
                        for p, row in json.loads(line[6:])["players"].items():
                            s = row["sample"]
                            if s and s["sequence"] != seen.get(p):
                                seen[p] = s["sequence"]
                                ages.append(
                                    1000
                                    * (
                                        time.time()
                                        - datetime.fromisoformat(
                                            s["observed_at_utc"]
                                        ).timestamp()
                                    )
                                )
                frames.append(count)

            process = psutil.Process(proc.pid)

            def cpu():
                c = process.cpu_times()
                return c.user + c.system

            rss = []
            base_cpu = cpu()
            io = process.io_counters()
            base = time.monotonic()
            with ThreadPoolExecutor(max_workers=6) as pool:
                tasks = [pool.submit(watch) for _ in range(4)]
                for p, mod in zip(PLAYERS, mods):
                    tasks.append(
                        pool.submit(
                            collect.run,
                            f"http://127.0.0.1:{mod.server_port}",
                            url,
                            keys[f"PATO_{p.upper()}_INGEST"],
                            stop,
                        )
                    )
                try:
                    while time.monotonic() - base < duration:
                        rss.append(process.memory_info().rss)
                        time.sleep(0.25)
                finally:
                    stop.touch()
                elapsed = time.monotonic() - base
                cpu_pct = 100 * (cpu() - base_cpu) / elapsed
                endio = process.io_counters()
                for task in tasks:
                    task.result(timeout=12)
            assert (
                len(latencies) >= duration * 1.6
                and len(frames) == 4
                and min(frames) >= duration * 0.4
                and ages
            )
            return dict(
                duration_s=round(elapsed, 2),
                collectors=2,
                viewers=4,
                posts=len(latencies),
                sse_frames=frames,
                peak_sampled_rss_mib=round(max(rss) / 1024**2, 2),
                cpu_pct_one_core=round(cpu_pct, 2),
                process_io_read_bytes=endio.read_bytes - io.read_bytes,
                process_io_write_bytes=endio.write_bytes - io.write_bytes,
                post_ms_p50=percentile(latencies, 0.5),
                post_ms_p95=percentile(latencies, 0.95),
                observed_to_view_ms_p95=percentile(ages, 0.95),
                logical_cpus=os.cpu_count(),
                job_cpu_rate_10000=round(5000 / os.cpu_count()),
                memory_commit_limit_mib=1024,
                affinity=process.cpu_affinity(),
            )
        finally:
            stop.touch(exist_ok=True)
            for mod in mods:
                mod.shutdown()
                mod.server_close()
            proc.terminate()
            proc.wait(timeout=10)


if __name__ == "__main__":
    if "--server" in sys.argv:
        server(int(sys.argv[2]), Path(sys.argv[3]))
    else:
        p = argparse.ArgumentParser()
        p.add_argument("--seconds", type=int, default=60)
        p.add_argument("--out", type=Path)
        a = p.parse_args()
        result = json.dumps(bench(a.seconds), indent=2)
        print(result)
        if a.out:
            a.out.write_text(result, encoding="utf-8")
