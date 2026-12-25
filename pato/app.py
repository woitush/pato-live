import asyncio
from collections import defaultdict, deque
from contextlib import asynccontextmanager, suppress
import hmac
from html import escape
import json
import os
import re
from pathlib import Path
import tempfile
import time
import sqlite3
from typing import Literal
from uuid import UUID
from pydantic import BaseModel
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response, StreamingResponse
from fastapi.security import HTTPBasic, HTTPBearer
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from . import __version__, craft, demo, missions, scans, science, statistics
from .crash import CrashReport
from .flight_plan import FlightPlan
from .contracts import Article, Chronicle, EveningView, Live, Reading, Receipt
from .model import Sample
from .store import Ignored, PLAYERS, Store
from .luna import poll_fleet, world_snapshot
from .media import MediaPacks, external_directory
from .press import Press
from .photos import PHOTO_BYTES, PHOTO_KINDS, Photos, clean_jpeg

WEB = Path(__file__).with_name("web")
basic = HTTPBasic(auto_error=False)
bearer = HTTPBearer(auto_error=False)


class Reaction(BaseModel):
    emoji: Literal["👏", "😂", "💀", "🫡"]


class MissionChoice(BaseModel):
    kind: Literal["kerbin-orbit", "minmus-expedition", "mun-landing"]
    request_id: UUID | None = None


class MissionAbandon(BaseModel):
    id: int


class BodyLimit:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["method"] in ("POST", "PUT"):
            photo = scope["method"] == "PUT" and scope["path"].startswith("/api/v1/events/") and scope["path"].endswith("/photo")
            path = scope["path"]
            extended = path in ("/api/v1/science/catalog", "/api/v1/flight-plan", "/api/v1/scans")
            limit = PHOTO_BYTES if photo else 65536 if extended else 4096
            body = bytearray()
            while True:
                message = await receive()
                if message["type"] != "http.request":
                    return
                chunk = message.get("body", b"")
                if len(body) + len(chunk) > limit:
                    await JSONResponse({"detail": f"Limit {limit} B"}, 413)(
                        scope, receive, send
                    )
                    return
                body.extend(chunk)
                if not message.get("more_body"):
                    break
            original = receive

            async def buffered():
                nonlocal body
                if body is None:
                    return await original()
                value, body = bytes(body), None
                return {"type": "http.request", "body": value, "more_body": False}

            receive = buffered
        await self.app(scope, receive, send)


def display_names(given=None):
    """Names shown for the two player slots. They come from PATO_P1_NAME and PATO_P2_NAME."""
    result = {}
    for slot, player in enumerate(PLAYERS, 1):
        name = (given or {}).get(player) or os.getenv(f"PATO_{player.upper()}_NAME", "")
        name = " ".join(name.split())[:24]
        result[player] = name if name.isprintable() and name else f"Player {slot}"
    return result


def make_app(*, demo_mode=False, db_path=None, secrets=None, stock=False, names=None, luna_url=None, photo_dir=None, media_dir=None):
    names = display_names(demo.NAMES if demo_mode else names)
    if not demo_mode:
        secrets = secrets or {
            k: os.getenv("PATO_" + k.upper(), "")
            for k in ("p1_view", "p2_view", "p1_ingest", "p2_ingest")
        }
        if len(set(secrets.values())) != 4 or any(
            len(v) < 32 or not v.isascii() for v in secrets.values()
        ):
            raise RuntimeError(
                "PATO_P1_VIEW, PATO_P2_VIEW, PATO_P1_INGEST and PATO_P2_INGEST must be "
                "four different ASCII secrets of at least 32 characters. "
                "Create them with: python ops.py init-env .env"
            )
    scan_fixture = scans.demo_coverage('Mun') if demo_mode else None
    mission_campaign = None if demo_mode else os.getenv("PATO_MISSION_CAMPAIGN") or None
    if mission_campaign and not re.fullmatch(r"[0-9a-f]{16}", mission_campaign):
        raise RuntimeError("PATO_MISSION_CAMPAIGN requires a 16-character campaign hash")
    quota = defaultdict(deque)
    flight_plans = {}
    viewers = 0

    @asynccontextmanager
    async def life(app):
        with tempfile.TemporaryDirectory() as tmp:
            media = MediaPacks(
                None if demo_mode else media_dir or os.getenv("PATO_MEDIA_DIR"), web=WEB
            )
            app.state.media = media
            store = Store(
                Path(tmp) / "fiction.db"
                if demo_mode
                else db_path or os.getenv("PATO_DB") or "pato.db",
                source="demo" if demo_mode else "telemachus",
                stock=demo_mode or stock,
                dockings=not demo_mode and os.getenv("PATO_SHOW_DOCKING") == "1",
                names=names,
                press=Press(names, media=media),
            )
            app.state.store = store
            directory = photo_dir or os.getenv("PATO_PHOTO_DIR")
            app.state.photos = Photos(external_directory(directory)) if directory and not demo_mode else None
            job = None

            async def press_desk():
                # Late editions, and the summary once both collectors are quiet.
                while True:
                    await asyncio.sleep(30)
                    store.tick(time.time())

            desk_job = asyncio.create_task(press_desk())
            fleet_url = "" if demo_mode else (
                luna_url if luna_url is not None else os.getenv("PATO_LUNA_URL", "")
            ).strip()
            app.state.fleet = dict(status="connecting" if fleet_url else "disabled",
                                   observed_at=None, vessels=[], truncated=False, subspaces=[])
            fleet_job = asyncio.create_task(poll_fleet(fleet_url, app.state.fleet)) if fleet_url else None
            if demo_mode:
                epoch = int(time.time()) - demo.WARMUP
                for tick in range(demo.WARMUP + 1):
                    demo.frame(store, tick, epoch)

                async def advance():
                    tick = demo.WARMUP
                    while True:
                        await asyncio.sleep(1)
                        tick = max(tick + 1, int(time.time()) - epoch)
                        demo.frame(store, tick, epoch)

                job = asyncio.create_task(advance())
            try:
                yield
            finally:
                desk_job.cancel()
                with suppress(asyncio.CancelledError):
                    await desk_job
                if fleet_job:
                    fleet_job.cancel()
                    with suppress(asyncio.CancelledError):
                        await fleet_job
                if job:
                    job.cancel()
                    with suppress(asyncio.CancelledError):
                        await job
                store.close()

    app = FastAPI(
        title="PATO LIVE",
        version=__version__,
        lifespan=life,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.add_middleware(BodyLimit)

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request, exc):
        return JSONResponse(
            {
                "detail": [
                    {"loc": e["loc"], "type": e["type"]} for e in exc.errors()[:12]
                ]
            },
            422,
        )

    if demo_mode:
        app.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=["127.0.0.1", "localhost", "testserver"],
        )

    @app.middleware("http")
    async def headers(req, call_next):
        resp = await call_next(req)
        resp.headers["Cache-Control"] = "no-store"
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'"
        )
        return resp

    def viewer(auth=Depends(basic)):
        if demo_mode:
            return "demo"
        if (
            auth
            and auth.username in PLAYERS
            and hmac.compare_digest(
                auth.password.encode(), secrets[auth.username + "_view"].encode()
            )
        ):
            return auth.username
        raise HTTPException(
            401, headers={"WWW-Authenticate": 'Basic realm="PATO LIVE"'}
        )

    def collector(auth=Depends(bearer)):
        if not demo_mode and auth:
            for p in PLAYERS:
                if hmac.compare_digest(
                    auth.credentials.encode(), secrets[p + "_ingest"].encode()
                ):
                    return p
        raise HTTPException(401)

    @app.get("/healthz")
    async def health():
        return {"ok": True, "version": __version__}

    @app.get("/readyz")
    async def ready():
        s = app.state.store
        s.select("SELECT 1")
        ok = s.db is not None and s.reserve
        return JSONResponse({"ready": ok}, 200 if ok else 503)

    @app.get("/", dependencies=[Depends(viewer)], include_in_schema=False)
    async def index():
        # The page learns the players' names from attributes of its root element.
        attrs = " ".join(f'data-{p}="{escape(names[p], quote=True)}"' for p in PLAYERS)
        page = (WEB / "index.html").read_text(encoding="utf-8").replace("__PATO_VERSION__", __version__)
        return HTMLResponse(
            page.replace('<html lang="en">', f'<html lang="en" {attrs}>', 1)
        )

    @app.get("/api/v1/schema", dependencies=[Depends(viewer)], include_in_schema=False)
    async def schema():
        return app.openapi()

    @app.post("/api/v1/ingest", response_model=Receipt)
    async def ingest(sample: Sample, player=Depends(collector)):
        now = time.time()
        q = quota[player]
        while q and q[0] <= now - 2:
            q.popleft()
        if len(q) >= 5:
            raise HTTPException(429)
        q.append(now)
        try:
            receipt = app.state.store.ingest(player, sample, now)
            event_id = receipt["photo_event_id"]
            if not app.state.photos or not event_id or event_id.rsplit(".", 1)[-1] not in PHOTO_KINDS:
                receipt["photo_event_id"] = None
            return receipt
        except Ignored as e:
            raise HTTPException(409, str(e)) from e

    @app.post("/api/v1/crashes", status_code=204, responses={
        204: {"headers": {"X-Pato-Event-Id": {"schema": {"type": "string"}}}}
    })
    async def crash(incident: CrashReport, player=Depends(collector)):
        store = app.state.store
        if store.db is None:
            raise HTTPException(503)
        # Checked on the server's clock: a PC clock running fast is not a reason to lose the crash.
        age = time.time() - store.crash_time(player, incident)
        if not -60 <= age <= 86400:
            raise HTTPException(422, "Crash timestamp is outside the accepted window")
        eid = store.crash(player, incident)
        headers = {"X-Pato-Event-Id": eid} if app.state.photos else None
        return Response(status_code=204, headers=headers)

    @app.post("/api/v1/reverts/{attempt}", status_code=204)
    async def revert_attempt(attempt: UUID, player=Depends(collector)):
        if not app.state.store.revert(player, str(attempt)):
            raise HTTPException(503)
        return Response(status_code=204)

    @app.get(
        "/api/v1/live", dependencies=[Depends(viewer)], responses={200: {"model": Live}}
    )
    async def live():
        return app.state.store.live(time.time())

    @app.post("/api/v1/flight-plan", status_code=204)
    async def put_flight_plan(plan: FlightPlan, player=Depends(collector)):
        now = time.monotonic()
        previous = flight_plans.get(player)
        if previous and now - previous[0] < 2:
            raise HTTPException(429)
        flight_plans[player] = (now, plan)
        store = app.state.store
        added = [store.coupling(player, change, time.time(), refresh=False) for change in plan.events]
        if any(added):
            store.update_achievements(time.time())
        return Response(status_code=204)

    @app.get("/api/v1/flight-plan", dependencies=[Depends(viewer)])
    async def get_flight_plan(player: Literal["p1", "p2"]) -> FlightPlan | None:
        entry = flight_plans.get(player)
        if entry and time.monotonic() - entry[0] < 14:
            return entry[1]
        return None

    @app.get(
        "/api/v1/events",
        dependencies=[Depends(viewer)],
        responses={200: {"model": Chronicle}},
    )
    async def history(
        page: int = Query(0, ge=0, le=1000000),
        player: Literal["", "p1", "p2"] = "",
        kind: Literal["", "launch", "landing", "splashdown", "orbit", "staging", "crash", "docking", "undocking", "flyby"] = "",
        vessel: str = Query("", max_length=120),
        scope: Literal["all", "career", "reverted"] = "all",
    ):
        history = app.state.store.history(page, player, kind, vessel, scope)
        if app.state.photos:
            for event in history["events"]:
                event["has_photo"] = app.state.photos.path(event["id"]).is_file()
        return history

    @app.put("/api/v1/events/{eid}/photo", status_code=204)
    async def upload_photo(eid: str, request: Request, player=Depends(collector)):
        photos = app.state.photos
        if not photos or len(eid) > 128 or eid.rsplit(".", 1)[-1] not in PHOTO_KINDS:
            raise HTTPException(404)
        rows = app.state.store.select("SELECT ts FROM events WHERE id=? AND player=?", (eid, player))
        if not rows or abs(time.time() - rows[0][0]) > 120:
            raise HTTPException(404)
        if request.headers.get("content-type") != "image/jpeg":
            raise HTTPException(415)
        if photos.path(eid).is_file():
            return Response(status_code=204)
        try:
            data = await asyncio.to_thread(clean_jpeg, await request.body())
            photos.save(eid, data)
        except ValueError as exc:
            raise HTTPException(422, "Invalid JPEG") from exc
        except OSError as exc:
            raise HTTPException(507, "Photo storage unavailable") from exc
        return Response(status_code=204)

    @app.get("/api/v1/events/{eid}/photo", dependencies=[Depends(viewer)])
    async def event_photo(eid: str):
        photos = app.state.photos
        if not photos or len(eid) > 128:
            raise HTTPException(404)
        try:
            data = photos.path(eid).read_bytes()
        except OSError as exc:
            raise HTTPException(404) from exc
        return Response(data, media_type="image/jpeg")

    @app.get(
        "/api/v1/press/summaries",
        dependencies=[Depends(viewer)],
        responses={200: {"model": list[Article]}},
    )
    async def summaries(
        before: int | None = Query(None, ge=1),
        limit: int = Query(20, ge=1, le=50),
    ):
        """Evening summaries, newest first, older than edition number before."""
        return app.state.store.summaries(before, limit)

    @app.get("/api/v1/science", dependencies=[Depends(viewer)])
    async def science_view(body: str = Query("Kerbin", max_length=120)):
        seed_player = os.getenv("PATO_SCIENCE_SEED_PLAYER") if not demo_mode else None
        result = science.view(app.state.store.db, body, seed_player if seed_player in PLAYERS else None)
        if result is None:
            raise HTTPException(503)
        return result

    @app.post("/api/v1/science", status_code=204)
    async def science_award(award: science.Award, player=Depends(collector)):
        if not app.state.store.db:
            raise HTTPException(503)
        science.record(app.state.store.db, player, award)

    @app.put("/api/v1/science/catalog", status_code=204)
    async def science_catalog(catalog: science.Catalog, player=Depends(collector)):
        db = app.state.store.db
        if not db:
            raise HTTPException(503)
        with db:
            db.execute("INSERT OR REPLACE INTO science_catalog VALUES (1,?)", (catalog.model_dump_json(),))

    @app.get("/api/v1/scans", dependencies=[Depends(viewer)])
    async def scan_coverage(body: str = Query("Mun", pattern=scans.BODY_PATTERN)):
        if demo_mode:
            return scan_fixture
        db = app.state.store.db
        if db is None:
            raise HTTPException(503, "Chronicle unavailable")
        return scans.coverage(db, body)

    @app.put("/api/v1/scans", status_code=204)
    async def scan_upload(data: scans.ScanUpload, player=Depends(collector)):
        db = app.state.store.db
        if db is None:
            raise HTTPException(503, "Chronicle unavailable")
        try:
            scans.record(db, player, data, time.time())
        except ValueError as error:
            raise HTTPException(422, str(error)) from error

    @app.get("/api/v1/fleet", dependencies=[Depends(viewer)])
    async def fleet():
        path = os.getenv("PATO_LUNA_SNAPSHOT") if not demo_mode else None
        return await asyncio.to_thread(world_snapshot, path) if path else app.state.fleet

    @app.get("/api/v1/pilot-statistics", dependencies=[Depends(viewer)], include_in_schema=False)
    async def pilot_statistics(period: Literal["session", "week", "month", "career"] = "session"):
        store = app.state.store
        if not store.db:
            raise HTTPException(503)
        return statistics.report(store.db, period, time.time(), store.dockings)

    @app.get("/api/v1/craft-lineage", dependencies=[Depends(viewer)], include_in_schema=False)
    async def craft_lineage():
        db = app.state.store.db
        if db is None:
            raise HTTPException(503)
        return craft.families(db)

    @app.get("/api/v1/evening", dependencies=[Depends(viewer)], responses={200: {"model": EveningView}})
    async def evening():
        """What the pilots did together in their newest run of play."""
        data = app.state.store.evening(time.time())
        if data is None:
            raise HTTPException(503)
        if app.state.photos:
            for event in [m["event"] for m in data["moments"]] + [e for e in data["last"].values() if e]:
                event["has_photo"] = app.state.photos.path(event["id"]).is_file()
        return data

    @app.get("/api/v1/achievements", dependencies=[Depends(viewer)])
    async def achievements():
        """Each pilot's and the agency's achievements, counted from activation."""
        data = app.state.store.achievements(time.time())
        if data is None:
            raise HTTPException(503)
        return data

    @app.get("/api/v1/mission")
    async def mission(player=Depends(viewer)):
        store = app.state.store
        if not store.db:
            raise HTTPException(503)
        return missions.board(store.db, player, kerbin_orbits=store.stock)

    @app.post("/api/v1/mission")
    async def choose_mission(request: Request, choice: MissionChoice, player=Depends(viewer)):
        # A demo visitor is no pilot: the fictional agency's missions stay as they are.
        if demo_mode or (player != "p1" and choice.kind != "kerbin-orbit") or request.headers.get("X-Pato-Intent") != "mission":
            raise HTTPException(403)
        store = app.state.store
        if not store.db or not store.reserve:
            raise HTTPException(503)
        if choice.kind == "kerbin-orbit" and not store.stock:
            raise HTTPException(422, "Kerbin orbit events are disabled")
        current = store.start_mission(choice.kind, time.time(), player, mission_campaign, choice.request_id)
        if current["kind"] != choice.kind:
            raise HTTPException(409, "Another expedition is active")
        return missions.board(store.db, player, kerbin_orbits=store.stock)

    @app.post("/api/v1/mission/abandon")
    async def abandon_mission(request: Request, choice: MissionAbandon, player=Depends(viewer)):
        if demo_mode or request.headers.get("X-Pato-Intent") != "mission":
            raise HTTPException(403)
        store = app.state.store
        if not store.db or not store.reserve:
            raise HTTPException(503)
        result = store.abandon_mission(time.time(), player, choice.id)
        if result == "forbidden":
            raise HTTPException(403)
        if result == "stale":
            raise HTTPException(409, "This expedition is no longer active")
        return missions.board(store.db, player, kerbin_orbits=store.stock)

    @app.post("/api/v1/events/{eid}/reaction")
    async def reaction(
        request: Request, eid: str, body: Reaction, player=Depends(viewer)
    ):
        if demo_mode or request.headers.get("X-Pato-Intent") != "react":
            raise HTTPException(403)
        s = app.state.store
        if not s.db:
            raise HTTPException(503)
        try:
            with s.db:
                if not s.db.execute(
                    "SELECT 1 FROM events WHERE id=?", (eid,)
                ).fetchone():
                    raise HTTPException(404)
                s.db.execute(
                    "INSERT OR REPLACE INTO reactions VALUES(?,?,?)",
                    (eid, player, body.emoji),
                )
        except sqlite3.Error:
            s.fail()
            raise HTTPException(503)
        return {"ok": True}

    @app.get(
        "/api/v1/events/{eid}/replay",
        dependencies=[Depends(viewer)],
        responses={200: {"model": list[Reading]}},
    )
    async def replay(eid: str):
        rows = app.state.store.select("SELECT replay FROM events WHERE id=?", (eid,))
        if not rows:
            raise HTTPException(404)
        return json.loads(rows[0][0])

    @app.get(
        "/api/v1/stream",
        dependencies=[Depends(viewer)],
        response_class=StreamingResponse,
        responses={
            200: {
                "content": {"text/event-stream": {"schema": {"type": "string"}}},
                "description": "SSE data frames containing Live",
            }
        },
    )
    async def stream(request: Request):
        nonlocal viewers
        if viewers >= 8:
            raise HTTPException(429)
        viewers += 1

        async def generate():
            nonlocal viewers
            try:
                while not await request.is_disconnected():
                    data = app.state.store.live(time.time())
                    yield "data: " + json.dumps(data, separators=(",", ":")) + "\n\n"
                    await asyncio.sleep(2)
            finally:
                viewers -= 1

        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={"X-Accel-Buffering": "no"},
        )

    @app.get("/api/v1/press/media/{id}/{digest}", response_class=Response)
    def press_media(id: str, digest: str, _=Depends(viewer)):
        asset = app.state.media.assets.get(id)
        if not asset or asset.kind == "screenshot" or digest != asset.digest:
            raise HTTPException(404)
        image = asset.bytes()
        if image is None:
            raise HTTPException(404)
        return Response(image, media_type=asset.mime)

    update_dir = Path(db_path or os.getenv("PATO_DB") or "pato.db").resolve().parent / "launcher-updates"

    @app.get("/api/v1/launcher-update/manifest", include_in_schema=False)
    def launcher_update_manifest(player=Depends(viewer)):
        path = update_dir / "manifest.json"
        if player not in PLAYERS or not path.is_file():
            raise HTTPException(404)
        return FileResponse(path, media_type="application/json", headers={"Cache-Control": "private, no-store"})

    @app.get("/api/v1/launcher-update/{digest}.exe", include_in_schema=False)
    def launcher_update_binary(digest: str, player=Depends(viewer)):
        if player not in PLAYERS or not re.fullmatch(r"[a-f0-9]{64}", digest):
            raise HTTPException(404)
        path = update_dir / (digest + ".exe")
        if not path.is_file():
            raise HTTPException(404)
        return FileResponse(path, media_type="application/octet-stream", headers={"Cache-Control": "private, no-store"})

    app.mount("/assets", StaticFiles(directory=WEB), name="assets")
    return app
