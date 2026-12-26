"""Browser acceptance of the portable demo and of the live server over loopback.

The demo is checked in every view, at four widths, in both themes and both languages:
no horizontal overflow, no overlapping text, no console errors and no network requests.
Two live servers follow: one with fresh telemetry, one where both pilots went offline
hours ago, so the overview has to open with what they missed.
"""

import argparse
from base64 import b64encode
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
import re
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
from uuid import uuid4
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pato import demo
from pato.demo import fixture
from pato.store import Store

VIEWS = ("overview", "tracker", "broadcast", "missions", "history", "news")
HEIGHTS = {1920: 1080, 1440: 900, 1024: 768, 390: 844}

# Every visible piece of text on screen, as boxes. Text hidden by an overflow clip,
# covered by the top bar or the tab bar, or meant only for screen readers is left out.
# Two boxes from different text overlapping by more than a third of a line is a collision.
COLLISIONS = r"""
() => {
  const top = document.querySelector('.top').getBoundingClientRect().bottom;
  const bar = document.querySelector('.tabbar');
  const bottom = bar && getComputedStyle(bar).display !== 'none' ? bar.getBoundingClientRect().top : innerHeight;
  const clipOf = (el, chrome) => {
    let r = chrome ? { l: 0, t: 0, r: innerWidth, b: innerHeight } : { l: 0, t: top, r: innerWidth, b: bottom };
    for (let p = el.parentElement; p; p = p.parentElement) {
      const s = getComputedStyle(p);
      if (s.overflowX !== 'visible' || s.overflowY !== 'visible' || s.clipPath !== 'none') {
        if (p === document.body || p === document.documentElement) continue;
        const b = p.getBoundingClientRect();
        r = { l: Math.max(r.l, b.left), t: Math.max(r.t, b.top), r: Math.min(r.r, b.right), b: Math.min(r.b, b.bottom) };
      }
    }
    return r;
  };
  const boxes = [];
  const add = (el, rect, id, text) => {
    const chrome = !!el.closest('.top, .tabbar');
    const c = clipOf(el, chrome);
    const l = Math.max(rect.left, c.l), t = Math.max(rect.top, c.t), r = Math.min(rect.right, c.r), b = Math.min(rect.bottom, c.b);
    if (r - l > 2 && b - t > 2) boxes.push({ l, t, r, b, h: rect.height, id, text: text.trim().slice(0, 40) });
  };
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n = 0;
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const el = node.parentElement;
    if (!node.textContent.trim() || !el || el.closest('script,style,select,option,.sr,.defs,svg,[hidden]')) continue;
    const s = getComputedStyle(el);
    if (s.visibility === 'hidden' || +s.opacity === 0) continue;
    const range = document.createRange();
    range.selectNodeContents(node);
    n++;
    for (const rect of range.getClientRects()) add(el, rect, n, node.textContent);
  }
  for (const text of document.querySelectorAll('svg text')) {
    if (text.closest('[hidden],.defs') || !text.textContent.trim()) continue;
    n++;
    add(text, text.getBoundingClientRect(), n, text.textContent);
  }
  const hits = [];
  for (let i = 0; i < boxes.length; i++)
    for (let j = i + 1; j < boxes.length; j++) {
      const a = boxes[i], b = boxes[j];
      if (a.id === b.id) continue;
      const w = Math.min(a.r, b.r) - Math.max(a.l, b.l), h = Math.min(a.b, b.b) - Math.max(a.t, b.t);
      if (w > 4 && h > Math.min(a.h, b.h) * 0.34) hits.push(a.text + '  ×  ' + b.text);
    }
  return hits;
}
"""


def visit(page, view):
    page.evaluate(f"location.hash = '{view}'")
    page.wait_for_function(f"!document.getElementById('view-{view}').hidden")
    page.wait_for_timeout(450)


def check_layout(page, label):
    over = page.evaluate("document.documentElement.scrollWidth - innerWidth")
    if over > 0:
        wide = page.evaluate(
            "[...document.querySelectorAll('body *')].filter(e => e.getBoundingClientRect().right > innerWidth + 1)"
            ".slice(-4).map(e => e.tagName + '.' + e.className + ' ' + (e.textContent || '').trim().slice(0, 30))"
        )
        raise AssertionError(f"{label}: page wider than the screen by {over}px: {wide}")
    hits = page.evaluate(COLLISIONS)
    assert not hits, f"{label}: overlapping text: {hits[:6]}"
    # The demo badge and the world clock share the top bar and must not touch.
    badge = page.locator("#mode").bounding_box()
    clock = page.locator("#clock")
    if badge and clock.is_visible():
        assert clock.bounding_box()["x"] - (badge["x"] + badge["width"]) >= 8, f"{label}: badge touches the clock"


def check_newspaper(page, *, has_image):
    spread = page.locator(".press-spread").filter(has=page.locator(".press-column.times")).first
    spread.wait_for()
    if not has_image:
        assert spread.locator("figure").count() == 0
    # On a phone the two papers of an edition are read one at a time: read each in turn.
    switch = spread.locator(".press-switch")
    buttons = switch.locator("button").all() if switch.is_visible() else [None]
    seen, pictures = set(), 0
    for button in buttons:
        if button:
            button.click()
            assert button.get_attribute("aria-pressed") == "true"
        columns = [c for c in spread.locator(".press-column").all() if c.is_visible()]
        assert len(columns) == (1 if button else spread.locator(".press-column").count())
        for column in columns:
            seen.add(column.get_attribute("class"))
            assert column.locator("h3").inner_text().strip()
            paragraphs = column.locator("p").all_text_contents()
            assert paragraphs and all(paragraph.strip() for paragraph in paragraphs)
        if has_image and spread.locator("img:visible").count():
            picture = spread.locator("img:visible").first
            picture.scroll_into_view_if_needed()
            assert picture.evaluate("img => img.decode().then(() => img.naturalWidth > 0)")
            pictures += 1
    assert len(seen) == spread.locator(".press-column").count()
    assert pictures or not has_image
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def matrix(browser, demo_file):
    """Every view at every width, both themes and both languages."""
    checked = 0
    for width in (1920, 1440, 1024, 390):
        for theme in ("control", "retro"):
            for lang in ("en", "pl"):
                ctx = browser.new_context(viewport={"width": width, "height": HEIGHTS[width]})
                ctx.add_init_script(
                    f"localStorage.setItem('pato-theme','{theme}');localStorage.setItem('pato-lang','{lang}')"
                )
                page = ctx.new_page()
                errors, network = [], []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                page.on("request", lambda r: network.append(r.url))
                page.goto(demo_file.resolve().as_uri())
                page.wait_for_selector("#ov-moments h3")
                for view in VIEWS:
                    visit(page, view)
                    check_layout(page, f"{width}px {theme} {lang} {view}")
                    checked += 1
                assert not errors, errors
                assert not [r for r in network if r.startswith(("http:", "https:"))], network
                ctx.close()
    return checked


def flows(browser, demo_file):
    for width in (1440, 390):
        page = browser.new_page(viewport={"width": width, "height": HEIGHTS[width]}, locale="en-US")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(demo_file.resolve().as_uri())
        # The public demo opens in English, as a fictional scene.
        page.get_by_text("DEMO · fictional data", exact=True).wait_for()
        assert page.evaluate("document.documentElement.lang") == "en"
        missing = page.evaluate("""() => [...document.querySelectorAll("*")]
            .flatMap(el => [...el.attributes].filter(attr => attr.name.startsWith("data-i18n")))
            .map(attr => attr.value).filter(key => !Object.hasOwn(L, key))""")
        assert not missing, sorted(set(missing))
        # The overview leads with both pilots, then tells their evening in moments that can be replayed.
        bocian = page.locator("#ov-crew .pilot.p2")
        bocian.get_by_role("heading", name="Perkoz 02").wait_for()
        assert bocian.locator(".phase").inner_text().strip() == "Landing"
        assert page.locator("#ov-crew").bounding_box()["y"] < page.locator("#ov-session").bounding_box()["y"]
        moments = page.locator("#ov-moments .mom")
        moments.first.wait_for()
        assert 1 <= moments.count() <= 5
        assert page.locator("#ov-curve svg .course").count() >= 2
        moments.first.get_by_role("button", name="Replay").click()
        page.wait_for_function("!document.getElementById('view-history').hidden")
        visit(page, "overview")
        moments.first.get_by_role("button", name="Paper no.").click()
        page.wait_for_function("!document.getElementById('view-news').hidden")
        visit(page, "overview")
        # The mission card opens a working Missions panel.
        page.locator("#ov-mission").get_by_role("button", name="Open missions").click()
        page.wait_for_function("!document.getElementById('view-missions').hidden")
        page.get_by_role("heading", name="What are we flying today?").wait_for()
        solo, duo = page.locator("#mission-solo"), page.locator("#mission-duo")
        solo.get_by_role("button", name="Bocian").click()
        assert solo.get_by_role("button", name="Bocian").get_attribute("aria-pressed") == "true"
        assert "Bocian" in solo.locator(".mission-pilot").inner_text()
        assert page.locator("#mission-ideas [data-tab=science]").is_visible()
        duo.get_by_role("button", name="Show a sample mission").click()
        confirmed = duo.locator(".mission-pilot[data-landed=true]")
        assert "Bocian" in confirmed.inner_text()
        assert "Mewa" in duo.locator(".mission-pilot[data-landed=false]").inner_text()
        assert confirmed.get_by_role("button", name="Replay").count() == 1
        check_layout(page, f"{width}px daily mission board")
        pilots = duo.locator(".mission-pilot")
        assert pilots.count() == 2
        # Broadcast and map follow whoever is picked.
        visit(page, "broadcast")
        assert page.locator("#bc-name").inner_text() == "Bocian"
        # A double tap on the card must not switch there and straight back.
        page.locator("#bc-who .other").dblclick()
        page.locator("#bc-title").get_by_text("Kaczor I", exact=False).wait_for()
        for mode in ("surface", "orbit", "system"):
            page.locator("#bc-map-mode").select_option(mode)
            page.locator("#bc-map .mark.p1").wait_for()
            assert not page.locator("#bc-map .mark.p2, #bc-map .orbit.p2, #bc-map .ghost").count()
        page.locator("#bc-map-mode").select_option("phase")
        assert page.locator("#bc-gauges .m").count() == 4
        assert page.locator("#bc-instruments .m").count() >= 6
        page.locator("#bc-chart-mode").select_option("speed")
        assert "speed" in page.locator("#bc-chart-name").text_content().lower()
        assert page.locator("#bc-chart svg").count() == 1
        page.wait_for_function("Number(document.querySelector('#bc-cursor').max) > 1")
        page.locator("#bc-cursor").fill("0")
        assert page.locator("#bc-review-live").is_visible()
        assert page.locator("#bc-chart .review-marker").count() == 1
        review = page.locator("#bc-review-readout").inner_text()
        assert "before freeze" in review
        page.wait_for_timeout(300)
        assert page.locator("#bc-review-readout").inner_text() == review
        page.locator("#bc-review-live").click()
        assert not page.locator("#bc-review-live").is_visible()
        for mode, caption in (("orbit", "Orbital schematic"), ("surface", "Kerbin"), ("system", "System")):
            page.locator("#bc-map-mode").select_option(mode)
            assert caption in page.locator("#bc-map-note").inner_text()
            assert page.locator("#bc-map svg").count() == 1
        assert not page.get_by_text("To the surface").count()
        operator = page.locator("#bc-operator")
        operator.click()
        assert operator.get_attribute("aria-pressed") == "true"
        assert page.locator("#bc-auto").is_hidden()
        assert operator.inner_text().strip() == "Unpin Mewa" or width == 390
        assert page.locator("#bc-back").is_hidden()
        # Looking at the other pilot is a glance: the kept one stays kept.
        page.wait_for_timeout(550)
        page.locator("#bc-who .other").click()
        page.locator("#bc-gauges").get_by_text("Above terrain", exact=True).wait_for()
        assert "Bocian" in page.locator("#clock-ut").inner_text()
        assert page.locator("#bc-gauges").get_by_text("Height margin", exact=True).count() == 1
        check_layout(page, f"{width}px Operator landing")
        page.locator("#bc-back").get_by_role("button", name="Back to Mewa").wait_for()
        visit(page, "overview")
        visit(page, "broadcast")
        assert page.locator("#bc-name").inner_text() == "Mewa"
        page.reload()
        page.locator("#bc-title").get_by_text("Kaczor I").wait_for()
        assert operator.get_attribute("aria-pressed") == "true"
        operator.click()
        assert operator.get_attribute("aria-pressed") == "false"
        assert page.locator("#bc-auto").is_visible()
        visit(page, "tracker")
        page.locator("#tr-zoom").get_by_role("button", name="Orbit").click()
        page.locator("#tr-legend").get_by_text("true scale").wait_for()
        page.locator("#atlas-scans").click()
        page.locator("#scan-legend .scan-overlap").wait_for()
        assert "Mewa" in page.locator("#scan-legend .p1").inner_text()
        assert "Bocian" in page.locator("#scan-legend .p2").inner_text()
        assert page.locator("#scan-legend .scan-overlap").inner_text() != "Both pilots · 0%"
        page.locator("#scan-layer").select_option("1")
        check_layout(page, f"{width}px scan coverage")
        page.locator("#atlas-map").click()
        # Chronicle: filter, replay, scrub.
        visit(page, "history")
        page.locator("#who").select_option("p1")
        page.locator("#timeline").get_by_role("button", name="Replay").first.click()
        assert page.locator("#scrub").is_visible()
        assert page.locator("#replayscene").is_visible()
        page.locator("#replayground").click()
        assert page.locator("#replayground").get_attribute("aria-pressed") == "true"
        page.locator("#replaymetric").select_option("speed")
        page.locator("#scrub").fill("0")
        # A network gap and a later event are not filled with invented samples.
        assert page.evaluate("""() => {
            const iso = ms => new Date(ms).toISOString();
            const rows = [0, 1000, 9000].map((ms, i) => ({
                observed_at_utc: iso(ms), session_id: 'test', stage: i === 2 ? 1 : 2,
            }));
            const clip = PatoReplay.track(rows, { real_timestamp: iso(12000) });
            return PatoReplay.at(clip, 1000)?.time === 1000
                && PatoReplay.at(clip, 5000) === null
                && PatoReplay.at(clip, 9000)?.time === 9000
                && PatoReplay.at(clip, 12000) === null
                && clip.marks.some(m => m.kind === 'gap' && m.end === 9000)
                && clip.eventTime === 12000;
        }""")
        check_layout(page, f"{width}px chronicle replay")
        # The newspapers print in English, and switch to Polish with the rest of the page.
        visit(page, "news")
        # Before a reader chooses, every edition with a picture shows one, on a phone too.
        unseen = page.evaluate("""() => [...document.querySelectorAll('.press-spread')]
            .filter(s => s.querySelector('.press-columns figure')
                && ![...s.querySelectorAll('.press-columns figure')].some(f => f.getClientRects().length))
            .map(s => s.id)""")
        assert not unseen, f"{width}px: editions without a visible picture: {unseen}"
        check_newspaper(page, has_image=True)
        english = page.locator(".times h3").first.inner_text()
        page.get_by_role("button", name="PL", exact=True).click()
        page.get_by_text("DEMO · dane fikcyjne", exact=True).wait_for()
        assert page.evaluate("document.documentElement.lang") == "pl"
        assert page.locator(".times h3").first.inner_text() != english
        assert page.locator("#nav").get_by_text("Przegląd").count() == 1
        # The theme switch keeps every view working.
        page.locator("#theme").click()
        assert page.evaluate("document.documentElement.dataset.theme") == "retro"
        assert not errors, errors
        page.close()


KEPLER = """() => {
  const K = Atlas.kepler, gm = 3.5316e12;
  let worst = 0;
  for (const e of [0, 0.001, 0.2, 0.55, 0.9]) for (let nu = -179; nu <= 180; nu += 7) for (const inc of [0, 28, 120]) {
    const o = K.fromSample({sma_m: 900000, ecc: e, inc_deg: inc, lan_deg: 40, argpe_deg: 75, true_anomaly_deg: nu, game_ut: 5000});
    const a = K.at(o, nu), b = K.position(o, gm, 5000);
    worst = Math.max(worst, Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z));
  }
  return { worst, period: K.period({ sma: 700000, ecc: 0 }, gm), mun: Atlas.catalog('stock').name(2) };
}"""


def atlas(browser, demo_file):
    """The atlas map: its geometry, its levels, its atlas page, and the SVG map without the atlas."""
    page = browser.new_page(viewport={"width": 1440, "height": 900}, locale="en-US")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(demo_file.resolve().as_uri())
    page.wait_for_selector("#ov-moments h3")
    visit(page, "tracker")
    page.wait_for_function("(Atlas.stats.frames || []).length > 0")
    # The vessel's place from its true anomaly and from the propagated mean anomaly agree,
    # and a 100 km orbit around Kerbin takes the game's 32 minutes.
    k = page.evaluate(KEPLER)
    assert k["worst"] < 1e-3, k
    assert abs(k["period"] / 60 - 32.6) < 0.1, k
    assert k["mun"] == "Mun"
    zoom = page.locator("#tr-zoom")
    zoom.get_by_role("button", name="Planet").click()
    page.locator("#tr-crumbs").get_by_role("button", name="Kerbin").wait_for()
    page.locator('.at-overlay [data-at="body"][data-id="Mun"]').click()
    card = page.locator(".at-card")
    card.get_by_text("Agency record").wait_for()
    assert card.get_by_role("heading", name="Mun").count() == 1
    card.get_by_role("button", name="Close").click()
    zoom.get_by_role("button", name="Surface").click()
    page.locator("#tr-legend").get_by_text("not terrain data", exact=False).wait_for()
    page.locator("#tr-plot").focus()
    page.keyboard.press("Escape")
    page.wait_for_function("document.querySelector('#tr-zoom [aria-pressed=true]').textContent === 'Orbit'")
    profile = page.locator(".at-tools").get_by_role("button", name="Graphics profile", exact=False)
    before = profile.inner_text()
    profile.click()
    # The tools are redrawn with the next frame.
    page.wait_for_function(
        "b => document.querySelector('.at-tools [data-at=profile]').textContent !== b", arg=before
    )
    # After the atlas the Missions panel still follows the chosen goal.
    visit(page, "missions")
    goals = page.locator("#mission-goals .mission-goal")
    assert goals.count() > 1
    for i in reversed(range(goals.count())):
        goal = goals.nth(i)
        name = goal.locator("strong").text_content().strip()
        card = page.locator("#" + goal.get_attribute("aria-controls"))
        goal.click()
        assert card.get_by_role("heading", name=name).is_visible()
        assert card.evaluate("(el) => document.activeElement === el")
    assert not errors, errors
    page.close()
    # The atlas modules did not load (here: they cannot add to a frozen namespace): the SVG map.
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="en-US")
    ctx.add_init_script("Object.defineProperty(window, 'Atlas', { value: Object.freeze({}) })")
    page = ctx.new_page()
    page.goto(demo_file.resolve().as_uri())
    page.wait_for_selector("#ov-moments h3")
    visit(page, "tracker")
    page.wait_for_selector("#tr-plot svg")
    assert page.locator("#tr-plot canvas").count() == 0
    ctx.close()


@contextmanager
def server(db, names={}):
    keys = {f"PATO_{p}_{r}": secrets.token_urlsafe(34) for p in ("P1", "P2") for r in ("VIEW", "INGEST")}
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    proc = subprocess.Popen(
        [sys._base_executable, str(ROOT / "run.py"), "--port", str(port)],
        cwd=ROOT,
        env={**os.environ, **keys, "PYTHONPATH": sysconfig.get_path("purelib"), "PATO_DB": str(db), **names},
    )
    try:
        for _ in range(80):
            try:
                with urlopen(url + "/readyz", timeout=1):
                    break
            except OSError:
                time.sleep(0.1)
        else:
            raise RuntimeError("Backend unavailable")
        yield url, keys
    finally:
        proc.terminate()
        proc.wait(timeout=8)


def live(browser, tmp):
    with server(Path(tmp) / "live.db") as (url, keys):
        marker = "<em data-pato-test>Pomiar</em>"
        epoch = int(time.time()) - 10
        for tick in (7, 8, 9):
            s = fixture("p1", tick, epoch).model_dump(mode="json")
            s["vessel_name"] = marker
            req = Request(
                url + "/api/v1/ingest",
                json.dumps(s).encode(),
                {"Authorization": "Bearer " + keys["PATO_P1_INGEST"], "Content-Type": "application/json"},
            )
            with urlopen(req, timeout=3):
                pass
        auth = {"username": "p1", "password": keys["PATO_P1_VIEW"]}
        with browser.new_context(http_credentials=auth, locale="pl-PL") as polish:
            page = polish.new_page()
            page.goto(url, wait_until="domcontentloaded")
            assert page.evaluate("document.documentElement.lang") == "pl"
        ctx = browser.new_context(http_credentials=auth, locale="en-US")
        page = ctx.new_page()
        errors = []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.goto(url, wait_until="domcontentloaded")
        # The local server respects the browser language and shows the active flight.
        page.locator("#ov-crew").get_by_text(marker, exact=True).wait_for()
        assert page.evaluate("document.documentElement.lang") == "en"
        assert not page.locator("[data-pato-test]").count()
        assert page.locator("#away").is_hidden()
        visit(page, "history")
        page.get_by_role("button", name="👏 0").click()
        page.get_by_role("button", name="👏 1").wait_for()
        visit(page, "news")
        check_newspaper(page, has_image=False)
        page.locator("#press").get_by_text(marker, exact=False).first.wait_for()
        assert not page.locator("#press [data-pato-test]").count()
        visit(page, "tracker")
        visit(page, "broadcast")
        page.wait_for_timeout(500)
        assert not errors, errors
        ctx.close()
        auth = b64encode(("p1:" + keys["PATO_P1_VIEW"]).encode()).decode()
        request = Request(url + "/api/v1/stream", headers={"Authorization": "Basic " + auth})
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


def missions(browser, tmp):
    with server(Path(tmp) / "missions.db") as (url, keys):
        auth = {"username": "p1", "password": keys["PATO_P1_VIEW"]}
        with browser.new_context(http_credentials=auth, locale="en-US") as ctx:
            page = ctx.new_page()
            page.goto(url + "/#missions")
            solo = page.locator("#mission-solo")
            duo = page.locator("#mission-duo")
            duo.get_by_role("button", name="Start the mission").wait_for()
            # The other pilot's solo card is a preview and cannot start their mission.
            solo.locator('[data-p="p2"]').click()
            solo.get_by_text("Goal preview.", exact=False).wait_for()
            assert not solo.locator("[data-act=mission-start]").count()
            page.route("**/api/v1/mission", lambda route: route.fulfill(status=403)
                       if route.request.method == "POST" else route.continue_())
            duo.get_by_role("button", name="Start the mission").click()
            page.locator("#mission-status").get_by_text("Could not start the mission.").wait_for()
            page.unroute("**/api/v1/mission")

            def drop_confirmation(route):
                if route.request.method != "POST":
                    return route.continue_()
                assert route.fetch().ok
                route.abort()

            page.route("**/api/v1/mission", drop_confirmation)
            duo.get_by_role("button", name="Start the mission").click()
            page.locator("#mission-status").get_by_text("The save could not be confirmed.", exact=False).wait_for()
            page.get_by_role("button", name="Check mission status").click()
            duo.get_by_text("Mission in progress", exact=True).wait_for()
            assert duo.locator(".mission-pilot[data-landed=false]").count() == 2
            page.once("dialog", lambda dialog: dialog.accept())
            duo.get_by_role("button", name="End this attempt").click()
            duo.get_by_role("button", name="Start the mission").wait_for()

        auth = {"username": "p2", "password": keys["PATO_P2_VIEW"]}
        with browser.new_context(http_credentials=auth, locale="en-US") as ctx:
            page = ctx.new_page()
            page.goto(url + "/#missions")
            duo = page.locator("#mission-duo")
            duo.get_by_text("The host starts the mission.", exact=False).wait_for()
            assert not duo.locator("[data-act=mission-start]").count()


def flight_plan(browser, tmp):
    with server(Path(tmp) / "flight-plan.db") as (url, keys):
        bearer = {"Authorization": "Bearer " + keys["PATO_P1_INGEST"], "Content-Type": "application/json"}
        s = fixture("p1", 29, int(time.time()) - 29).model_dump(mode="json")
        vessel_id = uuid4().hex
        s["vessel_id"] = vessel_id

        def post(path, payload):
            with urlopen(Request(url + path, json.dumps(payload).encode(), bearer), timeout=3) as reply:
                return reply.status

        assert post("/api/v1/ingest", s) == 200
        ut = s["game_ut"]
        second = uuid4().hex
        a = dict(id=vessel_id, name=s["vessel_name"], body="Kerbin", situation="ORBITING", altitude_m=90000, active=True)
        lander = dict(a, id=second, name="Pato Lander", active=False)
        def point(x, y):
            return dict(x=x, y=y, z=0)

        start, approach, flyby, home = point(600000, 90000), point(11000000, 3000000), point(12100000, 100000), point(670000, -3000)
        def segment(body, start_ut, end_ut, end, points):
            return dict(body=body, start_ut=start_ut, end_ut=end_ut, end=end, points=points)

        route = dict(outcome="free_return", tracks=[
            segment("Kerbin", ut, ut + 2400, "ENCOUNTER", [start, approach]),
            segment("Mun", ut + 2400, ut + 3800, "ESCAPE", [approach, flyby, point(12000000, -700000)]),
            segment("Kerbin", ut + 3800, ut + 12000, "ENTRY", [point(12000000, -700000), home]),
        ], has_flyby=True, flyby_ut=ut + 3000, flyby_alt_m=34000, flyby_point=flyby,
            mun_point=point(12000000, 0), has_entry=True, entry_ut=ut + 12000)
        plan = dict(version=1, observed_utc=datetime.now(timezone.utc).isoformat(), ut=ut, active=a, lander=lander,
                    orbiter=a, route=route,
                    approach=dict(ut=ut + 720, horizon_ut=ut + 6000, separation_m=2400, speed_m_s=38,
                                  first=[point(600000, 200000), point(10000, 650000), point(-620000, 100000)],
                                  second=[start, point(10000, 680000), point(-690000, 180000)]),
                    events=[dict(id=uuid4().hex, ut=ut - 3, kind="undock", first=a["name"], second=lander["name"])])
        endpoint = "/api/v1/flight-plan"
        assert post(endpoint, plan) == 204
        try:
            urlopen(url + endpoint + "?player=p1", timeout=3)
            raise AssertionError("Flight data must require a viewer password")
        except HTTPError as error:
            assert error.code == 401
        contexts = []
        try:
            for width in (1440, 390):
                ctx = browser.new_context(
                    viewport={"width": width, "height": HEIGHTS[width]},
                    locale="pl-PL",
                    http_credentials={"username": "p2", "password": keys["PATO_P2_VIEW"]},
                )
                contexts.append(ctx)
                page = ctx.new_page()
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(url + "/#broadcast")
                panel = page.locator("#bc-flight-plan")
                panel.get_by_text("Swobodny powrót", exact=True).wait_for()
                assert panel.locator("#plan-route-map polyline").count() == 3
                assert panel.locator("#plan-approach-map polyline").count() == 2
                for label in ("Najbliższe podejście", "Odległość przy minięciu", "Prędkość względna", "Rozłączenie"):
                    assert panel.get_by_text(label, exact=True).count() == 1
                assert page.locator("#bc-name").inner_text() == "Player 1"
                page.locator("#bc-operator").click()
                gauges = page.locator("#bc-gauges")
                gauges.get_by_text("Najbliższe podejście", exact=True).wait_for()
                assert gauges.locator(".m").count() == 4
                page.locator("#bc-who [data-p=p2]").click()
                # Nothing ever came from the other pilot: the page says so and offers the live flight.
                page.locator("#bc-title").get_by_text("Player 2: brak nadawania").wait_for()
                assert panel.is_hidden() and gauges.is_hidden()
                page.wait_for_timeout(550)
                page.locator("#bc-invite").get_by_role("button", name="Zobacz lot: Player 1").click()
                panel.scroll_into_view_if_needed()
                check_layout(page, f"{width}px flight forecast")
                assert not errors, errors
            # A forecast needs a fresh reading, and the steps above may have taken longer than one stays fresh.
            s.update(sequence=s["sequence"] + 1, game_ut=ut + 1, observed_at_utc=datetime.now(timezone.utc).isoformat())
            assert post("/api/v1/ingest", s) == 200
            plan.update(approach=None, lander=None, orbiter=None)
            route.update(outcome="miss", has_entry=False, entry_ut=0)
            plan["events"].append(dict(id=uuid4().hex, ut=ut, kind="dock", first=a["name"], second=lander["name"]))
            post(endpoint, plan)
            for ctx in contexts:
                panel = ctx.pages[0].locator("#bc-flight-plan")
                panel.get_by_text("Powrót wymaga korekty", exact=True).wait_for(timeout=7000)
                assert panel.get_by_text("Dokowanie", exact=True).count() == 1
                assert panel.locator("#plan-approach-map").count() == 0
        finally:
            for ctx in contexts:
                ctx.close()


def away(browser, tmp):
    """Both pilots flew three hours ago. The overview opens with what the visitor missed."""
    db = Path(tmp) / "away.db"
    store = Store(db, stock=True)
    epoch = int(time.time()) - 3 * 3600
    for tick in range(demo.WARMUP + 1):
        demo.frame(store, tick, epoch)
    store.close()
    with server(db) as (url, keys):
        for width in (1440, 390):
            ctx = browser.new_context(
                viewport={"width": width, "height": HEIGHTS[width]},
                locale="pl-PL",
                http_credentials={"username": "p2", "password": keys["PATO_P2_VIEW"]},
            )
            # The last visit was before the flights.
            ctx.add_init_script(f"localStorage.setItem('pato-seen', '{(epoch - 600) * 1000}')")
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            # The server's CSP refuses inline styles. A refusal shows up here as a console error.
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.goto(url, wait_until="domcontentloaded")
            band = page.locator("#away")
            band.get_by_role("heading", name="Podczas Twojej nieobecności").wait_for()
            # Nobody flies: the evening leads, then what is next, then the pilots.
            page.locator("#ov-moments .mom").first.wait_for()
            tops = [page.locator(s).bounding_box()["y"] for s in ("#ov-session", "#ov-next", "#ov-crew", "#away")]
            assert tops == sorted(tops), tops
            assert re.match("Tak minął wieczór|Tak minęła sesja", page.locator("#ov-session-title").inner_text())
            assert band.locator(".ev").count() == 2
            # Each tally chip names a kind the Chronicle filter can show.
            assert page.evaluate("""() => [...document.querySelectorAll('#away [data-act=kind-history]')]
                .every(b => [...document.getElementById('kind').options].some(o => o.value === b.dataset.kind))""")
            assert page.locator("#kind option[value=docking]").count() == 1
            assert page.locator("#ov-crew .tag.offline").count() == 2
            check_layout(page, f"{width}px away")
            band.get_by_role("button", name="Misje").click()
            page.wait_for_function("!document.getElementById('view-missions').hidden")
            page.locator("#mission-cards .mission-pilot").first.wait_for()
            visit(page, "overview")
            band.get_by_role("button", name="Powtórka").first.click()
            page.wait_for_function("!document.getElementById('view-history').hidden")
            page.locator("#scrub").wait_for(state="visible")
            visit(page, "overview")
            band.get_by_role("button", name="Kronika i powtórki").click()
            page.wait_for_function("!document.getElementById('view-history').hidden")
            visit(page, "overview")
            page.evaluate("""() => {
                for (const hidden of [true, false]) {
                    Object.defineProperty(document, 'hidden', { value: hidden, configurable: true });
                    document.dispatchEvent(new Event('visibilitychange'));
                }
                delete document.hidden;
            }""")
            band.get_by_text("Od Twojej ostatniej wizyty", exact=False).wait_for()
            assert not errors, errors
            ctx.close()
        # A first visit has no earlier one to compare with.
        ctx = browser.new_context(
            viewport={"width": 1440, "height": HEIGHTS[1440]},
            locale="pl-PL",
            http_credentials={"username": "p2", "password": keys["PATO_P2_VIEW"]},
        )
        page = ctx.new_page()
        page.goto(url, wait_until="domcontentloaded")
        band = page.locator("#away")
        band.get_by_role("heading", name="Ostatnio w agencji").wait_for()
        band.get_by_text("Pierwsza wizyta w kronice", exact=False).wait_for()
        assert not band.get_by_text("Od Twojej ostatniej wizyty", exact=False).count()
        ctx.close()


def signal(browser, tmp):
    """Connected without a flight, flying, stale, lost and silent are five different things to say."""
    names = {"PATO_P1_NAME": "Suchy", "PATO_P2_NAME": "Buła"}
    with server(Path(tmp) / "signal.db", names) as (url, keys):
        def post(player, tick, **change):
            s = fixture(player, tick, int(time.time()) - tick).model_dump(mode="json")
            s.update(change)
            if change.get("quality") == "idle":
                s = {k: s[k] for k in ("schema_version", "session_id", "sequence", "observed_at_utc", "quality")}
            token = keys[f"PATO_{player.upper()}_INGEST"]
            with urlopen(Request(url + "/api/v1/ingest", json.dumps(s).encode(),
                                 {"Authorization": "Bearer " + token, "Content-Type": "application/json"}), timeout=3):
                pass

        post("p1", 1, quality="idle")
        post("p2", 9, vessel_name="BLZK-2")
        for width in (1440, 390):
            ctx = browser.new_context(viewport={"width": width, "height": HEIGHTS[width]}, locale="pl-PL",
                                      http_credentials={"username": "p1", "password": keys["PATO_P1_VIEW"]})
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.goto(url, wait_until="domcontentloaded")
            crew = page.locator("#ov-crew")
            crew.locator(".p1").get_by_text("Połączone, bez danych lotu").wait_for()
            crew.locator(".p2").get_by_text("Lot na żywo", exact=False).wait_for()
            visit(page, "broadcast")
            page.locator("#bc-title").get_by_text("BLZK-2").wait_for()
            page.locator("#bc-who").get_by_role("button", name="Pokaż Suchego").click()
            page.locator("#bc-title").get_by_text("Czekamy na lot Suchego").wait_for()
            assert page.locator("#bc-way li.ok").count() == 2 and page.locator("#bc-way li.wait").count() == 1
            for gone in ("#bc-gauges", "#bc-stage", "#bc-map-panel", "#bc-instruments", "#bc-log-panel"):
                assert page.locator(gone).is_hidden(), gone
            check_layout(page, f"{width}px waiting for a flight")
            page.locator("#bc-invite").get_by_role("button", name="Zobacz lot Buły").press("Enter")
            assert page.evaluate("document.activeElement.id") == "bc-operator"
            page.locator("#bc-title").get_by_text("BLZK-2").wait_for()
            # The same readings, seen later: only the age changes what the page may claim.
            page.evaluate("() => { stream.close(); stream = null; }")
            def aged(seconds):
                page.evaluate("s => { nowData.players.p2.age_s = s; lastReceive = performance.now(); connected = true; drawView(); }", seconds)

            aged(22)
            assert "Sygnał nieaktualny od" in page.locator("#bc-fresh").inner_text()
            assert "Ostatnia znana pozycja" in page.locator("#bc-map-title").text_content()
            aged(120)
            assert page.locator("#bc-title").inner_text() == "Straciliśmy sygnał: BLZK-2"
            assert "Nie wiemy, jak skończył się lot" in page.locator("#bc-watch").inner_text()
            assert page.locator("#bc-way li.ok").count() == 0
            check_layout(page, f"{width}px lost signal")
            # The page's own lost connection says nothing about the pilot's signal.
            for seconds in (5, 60, 300):
                page.evaluate("s => { nowData.players.p2.age_s = s; lastReceive = performance.now(); connected = false; drawView(); }", seconds)
                assert page.locator("#bc-fresh").inner_text() == "Brak połączenia z PATO"
                assert page.locator("#bc-title").inner_text() == "BLZK-2"
                assert "Ta strona straciła połączenie" in page.locator("#bc-watch").inner_text()
            # The game was closed after the flight ended: nothing was lost.
            page.evaluate("() => { nowData.players.p2.flight.phase = 'touchdown'; nowData.players.p2.age_s = 120; connected = true; drawView(); }")
            assert page.locator("#bc-title").inner_text() == "Buła: brak nadawania"
            # A launch is announced also while this pilot has no chart to show it on.
            page.evaluate("() => { launchQueue.push({ id: 'x', type: 'launch', player_id: 'p1', vessel_name: 'Kaczor' }); nextLaunch(); }")
            assert page.locator("#bc-launch-ship").is_visible()
            page.evaluate("clearLaunch()")
            aged(4000)
            assert page.locator("#bc-title").inner_text() == "Buła: brak nadawania"
            page.evaluate("() => { nowData.players.p1.age_s = 4000; lastReceive = performance.now(); drawView(); }")
            assert page.locator("#bc-title").inner_text() == "Nikt teraz nie nadaje"
            assert page.locator("#bc-way").is_hidden()
            assert not errors, errors
            ctx.close()


def inflection(browser, demo_file):
    page = browser.new_page()
    page.goto(demo_file.resolve().as_uri())
    got = page.evaluate("list => list.map(name => { names.p1 = name; return inflect('p1'); })",
                        ["Suchy", "Buła", "Mewa", "Ola", "Kasia", "Maja", "Olga", "Bocian", "Player 1", "Jerry", "X"])
    forms = [g and (g["gen"], g["acc"]) for g in got]
    assert forms == [("Suchego", "Suchego"), ("Buły", "Bułę"), ("Mewy", "Mewę"), ("Oli", "Olę"), ("Kasi", "Kasię"),
                     ("Mai", "Maję"), ("Olgi", "Olgę"), None, None, None, None], forms
    page.close()


def run(args):
    parts = {
        "matrix": lambda browser, tmp: matrix(browser, args.demo),
        "flows": lambda browser, tmp: flows(browser, args.demo),
        "atlas": lambda browser, tmp: atlas(browser, args.demo),
        "live": live, "missions": missions, "away": away, "plan": flight_plan, "signal": signal,
        "inflection": lambda browser, tmp: inflection(browser, args.demo),
    }
    chosen = args.only or list(parts)
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        browser = pw.chromium.launch(channel=args.channel, headless=True)
        results = {name: parts[name](browser, tmp) for name in chosen}
        browser.close()
    if args.only:
        return print("PASS:", ", ".join(chosen))
    print(
        f"PASS: {results['matrix']} view checks (1920/1440/1024/390 px, both themes, EN/PL) without overflow or "
        "overlapping text, zero external requests, English demo with PL/EN switch, the evening's moments with replay "
        "and paper, mission card to Missions, broadcast and map follow, a kept pilot who stays kept, replay, press in both "
        "languages, atlas geometry, levels, atlas page and SVG fallback, mission goals after the atlas, a picture in every "
        "illustrated edition on a phone, the evening first when nobody flies, a waiting, stale, lost and silent signal, "
        "authenticated SSE, reaction, HTML treated as text"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("demo", type=Path)
    p.add_argument("--channel", default="msedge")
    p.add_argument("--only", nargs="+", help="run some parts, to look into one of them")
    run(p.parse_args())
