"""Browser acceptance of the portable demo, plus authenticated live UI over loopback."""

import argparse
from base64 import b64encode
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import sysconfig
import tempfile
import time
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pato.demo import fixture


def check_newspaper(page):
    spread = page.locator(".press-spread").first
    picture = spread.locator("img")
    picture.scroll_into_view_if_needed()
    assert picture.evaluate("img => img.decode().then(() => img.naturalWidth > 0)")
    assert spread.locator(".press-column").count() == 2
    for column in spread.locator(".press-column").all():
        paragraphs = column.locator("p").all_text_contents()
        assert len(paragraphs) == 2 and len(" ".join(paragraphs).split()) >= 55
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def run(args):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=args.channel, headless=True)
        for width in (1440, 390):
            page = browser.new_page(viewport={"width": width, "height": 920})
            errors = []
            network = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("request", lambda r: network.append(r.url))
            page.goto(args.demo.resolve().as_uri())
            page.get_by_text("DEMO · dane fikcyjne", exact=True).wait_for()
            page.get_by_role("button", name="Śledź: Bocian").click()
            page.get_by_role("heading", name="Telemetria · Bocian").wait_for()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if args.preview and width == 1440:
                page.screenshot(path=str(args.preview))
            page.get_by_role("button", name="Misje", exact=True).click()
            mission = page.locator(".agency-mission")
            for preview in (False, True):
                if preview:
                    mission.locator("#mission-start").click()
                pilots = mission.locator("#mission-pilots")
                assert pilots.locator("p").count() == 2
                assert pilots.bounding_box()["width"] > mission.bounding_box()["width"] / 2
                assert mission.bounding_box()["height"] < 500
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.get_by_role("button", name="Kronika", exact=True).click()
            page.locator("#who").select_option("p1")
            page.locator("#timeline button").first.click()
            assert page.locator("#scrub").is_visible()
            page.locator("#scrub").fill("0")
            page.get_by_role("button", name="Gazeta").click()
            check_newspaper(page)
            assert page.get_by_role(
                "heading", name="The Kerbin Times", exact=True
            ).first.is_visible()
            assert page.get_by_role(
                "heading", name="PATO Official", exact=True
            ).first.is_visible()
            assert not errors, errors
            assert not [r for r in network if r.startswith(("http:", "https:"))]
            page.close()
        with tempfile.TemporaryDirectory() as tmp:
            keys = {
                f"PATO_{p}_{r}": secrets.token_urlsafe(34)
                for p in ("P1", "P2")
                for r in ("VIEW", "INGEST")
            }
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            url = f"http://127.0.0.1:{port}"
            proc = subprocess.Popen(
                [sys._base_executable, str(ROOT / "run.py"), "--port", str(port)],
                cwd=ROOT,
                env={
                    **os.environ,
                    **keys,
                    "PYTHONPATH": sysconfig.get_path("purelib"),
                    "PATO_DB": str(Path(tmp) / "test.db"),
                },
            )
            try:
                for _ in range(60):
                    try:
                        with urlopen(url + "/readyz", timeout=1):
                            break
                    except OSError:
                        time.sleep(0.1)
                else:
                    raise RuntimeError("Backend unavailable")
                marker = "<em data-pato-test>Pomiar</em>"
                epoch = int(time.time()) - 10
                for tick in (7, 8, 9):
                    s = fixture("p1", tick, epoch).model_dump(mode="json")
                    s["vessel_name"] = marker
                    req = Request(
                        url + "/api/v1/ingest",
                        json.dumps(s).encode(),
                        {
                            "Authorization": "Bearer " + keys["PATO_P1_INGEST"],
                            "Content-Type": "application/json",
                        },
                    )
                    with urlopen(req, timeout=3):
                        pass
                ctx = browser.new_context(
                    http_credentials={
                        "username": "p1",
                        "password": keys["PATO_P1_VIEW"],
                    }
                )
                page = ctx.new_page()
                page.goto(url, wait_until="domcontentloaded")
                page.locator(".craft").get_by_text(marker, exact=True).wait_for()
                assert not page.locator("[data-pato-test]").count()
                page.get_by_role("button", name="Kronika", exact=True).click()
                page.get_by_role("button", name="👏 0").click()
                page.get_by_role("button", name="👏 1").wait_for()
                page.get_by_role("button", name="Gazeta").click()
                check_newspaper(page)
                page.locator("#press").get_by_text(marker, exact=False).first.wait_for()
                assert not page.locator("#press [data-pato-test]").count()
                ctx.close()
                auth = b64encode(("p1:" + keys["PATO_P1_VIEW"]).encode()).decode()
                request = Request(
                    url + "/api/v1/stream", headers={"Authorization": "Basic " + auth}
                )
                streams = []
                try:
                    for _ in range(8):
                        streams.append(urlopen(request, timeout=4))
                    try:
                        with urlopen(request, timeout=4):
                            raise AssertionError("Expected bounded SSE")
                    except HTTPError as e:
                        assert e.code == 429
                finally:
                    for client in streams:
                        client.close()
            finally:
                proc.terminate()
                proc.wait(timeout=8)
        browser.close()
    print(
        "PASS: offline desktop/mobile, zero external requests, follow, filters, replay, press, authenticated SSE, reaction, HTML treated as text"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("demo", type=Path)
    p.add_argument("--channel", default="msedge")
    p.add_argument("--preview", type=Path)
    run(p.parse_args())
