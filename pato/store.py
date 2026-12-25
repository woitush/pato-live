from collections import deque
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import shutil
import sqlite3
import time
from .model import Detector, Encounter, OrbitDetector, connected, resumed, same_flight, staging, stamp
from .phase import Tracker
from . import achievements, evening, missions
from .press import HARD_M_S, PRINTED, Press

log = logging.getLogger("pato.store")

PLAYERS = ("p1", "p2")
TANKS = {"fuel": "LiquidFuel", "ox": "Oxidizer", "energy": "ElectricCharge"}
TRACE = ("observed_at_utc", "game_ut", "alt_m", "agl_m", "vspeed_m_s", "speed_m_s", "pe_m",
         "stage", "throttle", "hot_part_temp_k", "hot_part_ratio")


def percent(amount, capacity):
    """Share of a tank that is full. None when either reading is missing."""
    if amount is None or not capacity:
        return None
    return max(0.0, min(100.0, 100 * amount / capacity))


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat()


class Ignored(ValueError):
    pass


class Store:
    def __init__(self, path, source="telemachus", stock=False, names=None, press=None, dockings=False):
        self.path = Path(path)
        # Dockings are recorded but stay out of the chronicle until real play confirms them.
        self.dockings = dockings
        self.press = press or Press(names or {"p1": "Player 1", "p2": "Player 2"})
        self.source = source
        self.stock = stock
        self.db = None
        self.problem = None
        self.latest = {}
        self.samples = {p: deque(maxlen=245) for p in PLAYERS}
        self.review_trace = {p: deque(maxlen=245) for p in PLAYERS}
        # The last readings of one flight, short breaks included. Reaching orbit is read from them.
        self.arc = {p: deque(maxlen=3) for p in PLAYERS}
        self.orbits = {p: OrbitDetector() for p in PLAYERS}
        self.crash_tail = {p: deque(maxlen=45) for p in PLAYERS}
        self.track = {p: Tracker() for p in PLAYERS}
        self.detect = {p: Detector() for p in PLAYERS}
        self.encounters = {p: Encounter() for p in PLAYERS}
        self.clock = {}
        self.tanks = {}
        self.next_history = {}
        self.next_cleanup = 0
        self.reserve = True
        self.retry_at = 0
        self.open()

    def open(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.db = sqlite3.connect(self.path, timeout=0.15)
            self.db.row_factory = sqlite3.Row
            # SQLite's lower() knows only ASCII: "łabędź" would not find "Łabędź 1".
            self.db.create_function("fold", 1, lambda s: s.casefold() if isinstance(s, str) else s,
                                    deterministic=True)
            version = self.db.execute("PRAGMA user_version").fetchone()[0]
            if version not in range(10):
                raise RuntimeError("Nieobsługiwana wersja schematu")
            self.db.execute("PRAGMA journal_mode=WAL")
            if version == 0:
                self.db.executescript(
                    Path(__file__)
                    .with_name("migrations")
                    .joinpath("001.sql")
                    .read_text()
                )
            if version < 2:
                self.db.executescript(
                    Path(__file__)
                    .with_name("migrations")
                    .joinpath("002.sql")
                    .read_text()
                )
            if version < 3:
                self.db.executescript(
                    Path(__file__).with_name("migrations").joinpath("003.sql").read_text()
                )
            if version < 4:
                self.db.executescript(
                    Path(__file__).with_name("migrations").joinpath("004.sql").read_text()
                )
                if version:
                    # Events from before the archive keep the columns they had.
                    with self.db:
                        self.press.legacy(self.db)
            if version < 5:
                self.db.executescript(
                    Path(__file__).with_name("migrations").joinpath("005.sql").read_text()
                )
            if version < 6:
                self.db.executescript(
                    Path(__file__).with_name("migrations").joinpath("006.sql").read_text()
                )
            if version < 7:
                self.db.executescript(
                    Path(__file__).with_name("migrations").joinpath("007.sql").read_text()
                )
                with self.db:
                    # Achievements count from now on, never from older history.
                    achievements.activated(self.db, time.time())
            if version < 8:
                self.db.executescript(
                    Path(__file__).with_name("migrations").joinpath("008.sql").read_text()
                )
            if version < 9:
                self.db.executescript(
                    Path(__file__).with_name("migrations").joinpath("009.sql").read_text()
                )
            self.problem = None
            self.write_press()
        except (sqlite3.Error, OSError):
            self.fail()

    def fail(self):
        if self.db:
            self.db.close()
        self.db = None
        self.problem = "chronicle_unavailable"
        self.retry_at = time.monotonic() + 10

    def close(self):
        if self.db:
            self.db.close()

    def ingest(self, player, sample, now):
        data = sample.model_dump(mode="json", exclude_none=True)
        sid, seq = data["session_id"], data["sequence"]
        ts = self.server_time(player, sid, stamp(data["observed_at_utc"]), now)
        data["observed_at_utc"] = iso(ts)
        prev = self.latest.get(player)
        if prev and (
            ts < stamp(prev["observed_at_utc"])
            or (sid == prev["session_id"] and seq <= prev["sequence"])
        ):
            raise Ignored("Powtórka lub spóźniona próbka")
        data.update(received_at=iso(now), player_id=player, source=self.source)
        if (prev and prev.get("craft") and prev.get("vessel_id")
                and prev.get("attempt_id") == data.get("attempt_id")
                and sid == prev["session_id"]
                and (data.get("situation") != "PRELAUNCH" or prev.get("situation") == "PRELAUNCH")
                and (prev["vessel_id"] == data.get("vessel_id")
                     or (not data.get("vessel_id") and same_flight(prev, data)))):
            data["craft"] = prev["craft"]
        if data['quality'] == 'flight':
            self.crash_tail[player].append(data)
        buf = self.samples[player]
        if self.db is None and time.monotonic() >= self.retry_at:
            self.open()
            buf.clear()
        if self.db:
            try:
                head = self.db.execute(
                    "SELECT sid,seq,last FROM sessions WHERE player=? ORDER BY last DESC LIMIT 1",
                    (player,),
                ).fetchone()
                if head and (
                    head["last"] > ts or (head["sid"] == sid and seq <= head["seq"])
                ):
                    raise Ignored("Wcześniejszy stan sesji")
                if (
                    head
                    and head["sid"] != sid
                    and self.db.execute(
                        "SELECT 1 FROM sessions WHERE player=? AND sid=?", (player, sid)
                    ).fetchone()
                ):
                    raise Ignored("Zakończona sesja")
            except sqlite3.Error:
                self.fail()
        if same_flight(prev, data):
            # The add-on's identity can miss a reading. The flight it continues keeps its own.
            # A reported mode without a campaign is an explicit unknown, for
            # example when Luna's connected endpoint is temporarily unavailable.
            fields = ("vessel_id",) if data.get("game_mode") else ("vessel_id", "game_mode", "campaign_id")
            for key in fields:
                if prev.get(key) and not data.get(key):
                    data[key] = prev[key]
        linked = connected(prev, data)
        self.trace_sample(player, prev, data, linked)
        bridged = not linked and resumed(prev, data)
        if not linked:
            buf.clear()
        buf.append(data)
        arc = self.arc[player]
        if not (linked or bridged):
            arc.clear()
        arc.append(data)
        while buf and now - stamp(buf[0]["received_at"]) > 120:
            buf.popleft()
        self.latest[player] = data
        self.track[player].feed(data, ts)
        if any(k + "_u" in data for k in TANKS):
            self.tanks[player] = data
        kind = self.detect[player].feed(data, len(buf) > 1, bridged)
        reached_orbit = self.orbits[player].feed(arc, self.stock, linked)
        if not kind and reached_orbit:
            kind = "orbit"
        visit = self.encounters[player].observe(prev, data)
        kind = kind or ("flyby" if visit else staging(list(buf)[-2:]))
        event_id = None
        if self.db:
            try:
                with self.db:
                    event_id = self.persist(player, data, ts, now, kind, visit=visit if kind == "flyby" else None)
                self.problem = None
            except (sqlite3.Error, OSError):
                self.fail()
                buf.clear()
            # The event is committed. The paper writes about it separately, so
            # a failure there never loses it.
            if kind and kind != "staging" and self.db:
                self.update_achievements(now)
            if kind in PRINTED and self.db:
                self.write_press()
        return {
            "archived": self.db is not None,
            "interval_s": 1 if self.reserve and self.db else 5,
            "photo_event_id": event_id if self.db else None,
        }

    def trace_sample(self, player, previous, reading, linked):
        review = self.review_trace[player]
        if not same_flight(previous, reading) or any(
            previous.get(key) is not None and reading.get(key) is not None and reading[key] < previous[key]
            for key in ("game_ut", "met_s")
        ):
            review.clear()
        if reading["quality"] == "flight":
            review.append((reading, not linked))

    def update_achievements(self, now):
        """Store unlocks the chronicle now supports, withdraw reverted ones."""
        try:
            if self.db:
                with self.db:
                    return achievements.refresh(self.db, now)
        except Exception:
            log.exception("Achievements could not be updated")
        return []

    def achievements(self, now):
        if not self.db:
            return None
        try:
            with self.db:
                return achievements.collection(self.db, now)
        except sqlite3.Error:
            self.fail()
            return None

    def evening(self, now):
        """The newest evening of play, for the overview."""
        if not self.db:
            return None
        seen = [stamp(s["received_at"]) for s in self.latest.values() if s]
        try:
            return evening.view(self.db, now, max(seen, default=None), self.dockings)
        except sqlite3.Error:
            self.fail()
            return None

    def write_press(self):
        """Editions for recorded events that have none yet."""
        try:
            if self.db:
                self.press.pending(self.db)
        except Exception:
            log.exception("The press could not write")

    def tick(self, now):
        """Run every half a minute: late editions and the evening's summary."""
        if self.db is None:
            return
        self.update_achievements(now)
        self.write_press()
        try:
            self.press.summary(self.db, now)
        except Exception:
            log.exception("The press could not write a summary")

    def server_time(self, player, sid, ts, now):
        """Moment of a reading on the server's clock.

        The player's PC stamps each reading, and its clock may be wrong by
        seconds or hours. The first reading of a session that does not fit the
        server's clock sets a correction, and the rest of the session keeps it,
        so the spacing between readings stays the player's own.
        """
        known, offset = self.clock.get(player, (None, 0.0))
        if known != sid:
            offset = 0.0
        if not now - 20 <= ts + offset <= now + 3:
            offset = now - ts
        self.clock[player] = (sid, offset)
        return ts + offset

    def persist(self, player, d, ts, now, kind, *, visit=None):
        if now >= self.next_cleanup:
            self.reserve = shutil.disk_usage(self.path.parent).free > 128 * 1024**2
            self.db.execute(
                "DELETE FROM observations WHERE ts < ?", (now - 30 * 86400,)
            )
            self.next_cleanup = now + 60
        sid, seq = d["session_id"], d["sequence"]
        self.db.execute(
            """INSERT INTO sessions VALUES(?,?,?,?,?)
            ON CONFLICT(player,sid) DO UPDATE SET last=excluded.last,seq=excluded.seq""",
            (player, sid, ts, ts, seq),
        )
        if self.reserve and (kind or now >= self.next_history.get(player, 0)):
            self.db.execute(
                "INSERT INTO observations VALUES(?,?,?,?,?)",
                (player, sid, seq, ts, json.dumps(d)),
            )
            self.next_history[player] = now + 20
        ident = d.get("vessel_id") or d.get("vessel_name")
        if ident and (
            kind
            or seq == 1
            or self.next_history.get(player) == now + 20
            or len(self.samples[player]) == 1
        ):
            self.db.execute(
                "INSERT OR REPLACE INTO vessels VALUES(?,?,?,?)",
                (player, ident, ts, json.dumps(d)),
            )
        if not kind:
            return
        eid = f"{player}.{sid}.{seq}.{kind}"
        event = {
            k: d.get(k)
            for k in (
                "player_id",
                "vessel_id",
                "vessel_name",
                "body",
                "game_ut",
                "alt_m",
                "session_id",
                "source",
                "campaign_id",
                "game_mode",
            )
            if k not in ("campaign_id", "game_mode") or d.get(k)
        }
        if attempt := d.get("attempt_id"):
            event["attempt_id"] = attempt
            if self.db.execute(
                "SELECT 1 FROM reverted_attempts WHERE player=? AND attempt=?", (player, attempt)
            ).fetchone():
                event["reverted"] = True
        if d.get("craft"):
            event["craft"] = d["craft"]
        replay = list(self.samples[player]) if visit is None else visit
        if visit:
            event.update(body=visit[1]["body"], alt_m=visit[-2].get("alt_m"))
        else:
            # The map marks landing sites using their actual coordinates.
            event.update({k: d[k] for k in ("lat_deg", "lon_deg") if d.get(k) is not None})
        event.update(
            id=eid,
            schema_version=1,
            type=kind,
            real_timestamp=d["observed_at_utc"],
            dedup_key=eid,
            **self.detail(player, d, kind),
            evidence_refs=[x["sequence"] for x in (visit or replay[-3:])],
            severity="info",
            confidence="high",
            confirmed=True,
        )
        self.db.execute(
            "INSERT INTO events VALUES(?,?,?,?,?,?)",
            (
                eid,
                player,
                sid,
                ts,
                json.dumps(event),
                json.dumps(replay),
            ),
        )
        return eid

    def detail(self, player, d, kind):
        """Facts that only some kinds of event carry."""
        if kind == "staging":
            return {"stage": d.get("stage")}
        touchdown = self.track[player].touchdown
        if kind in ("landing", "splashdown") and touchdown:
            speed = touchdown["speed_m_s"]
            return {"touchdown_m_s": speed, "hard": speed is not None and speed >= HARD_M_S}
        return {}

    def coupling(self, player, change, now, refresh=True):
        """Record a docking or an undocking the KSP add-on saw, once per change.

        The add-on names both vessels; the chronicle keeps the change's own id,
        so the same change sent in several forecasts is one event. Decoupling a
        stage is staging's business, not this. With refresh off the caller
        updates achievements itself; the result then says whether the change
        was new.
        """
        kinds = {"dock": "docking", "undock": "undocking"}
        if change.kind not in kinds or not self.db:
            return None
        eid = f"{player}.{kinds[change.kind]}.{change.id.hex}"
        row = self.select("SELECT sid FROM sessions WHERE player=? ORDER BY last DESC LIMIT 1", (player,))
        sample = self.samples[player][-1] if self.samples[player] else {}
        event = dict(
            id=eid, schema_version=1, type=kinds[change.kind], player_id=player,
            vessel_id=None, vessel_name=change.first, other_vessel=change.second,
            body=sample.get("body"), game_ut=change.ut, alt_m=sample.get("alt_m"),
            session_id=row[0][0] if row else "", source="ksp-addon",
            real_timestamp=datetime.fromtimestamp(now, timezone.utc).isoformat(),
            dedup_key=eid, evidence_refs=[], severity="info", confidence="high", confirmed=True,
        )
        for key in ("campaign_id", "game_mode", "attempt_id"):
            if sample.get(key):
                event[key] = sample[key]
        try:
            with self.db:
                added = self.db.execute("INSERT OR IGNORE INTO events VALUES(?,?,?,?,?,?)",
                                        (eid, player, event["session_id"], now, json.dumps(event), "[]")).rowcount
        except sqlite3.Error:
            self.fail()
            return None
        # Every forecast repeats the flight's recent changes. Only a new one can unlock anything.
        if not refresh:
            return eid if added else None
        if added:
            self.update_achievements(now)
        return eid

    def tank(self, player, sample, now):
        """Latest resource reading of the vessel now flown, with tank percentages."""
        r = self.tanks.get(player)
        same = ("session_id", "vessel_id", "vessel_name")
        if (
            not r
            or not sample
            or now - stamp(r["received_at"]) > 15
            or any(r.get(k) != sample.get(k) for k in same)
        ):
            r = {}
        out = {"observed_at_utc": r.get("observed_at_utc")}
        for key in TANKS:
            amount, capacity = r.get(key + "_u"), r.get(key + "_max_u")
            out[key + "_u"] = amount
            out[key + "_max_u"] = capacity
            out[key + "_pct"] = percent(amount, capacity)
        return out

    def select(self, sql, args=()):
        if self.db:
            try:
                return self.db.execute(sql, args).fetchall()
            except sqlite3.Error:
                self.fail()
        return []

    def live(self, now):
        result = {}
        for p in PLAYERS:
            s = self.latest.get(p)
            # Age is counted from the server's own receipt. The collector sends
            # each reading at once, so an older stamp from the PC only means its
            # clock is slow: counted in, it left such a pilot stale for good.
            age = max(0, now - stamp(s["received_at"])) if s else None
            state = (
                "offline"
                if age is None or age >= 45
                else "stale"
                if age >= 15
                else "online"
            )
            result[p] = dict(
                state=state,
                age_s=age,
                sample=s,
                resources=self.tank(p, s, now),
                flight=self.track[p].view(),
                trace=[
                    {**{k: r.get(k) for k in TRACE}, "break_before": disconnected}
                    for r, disconnected in self.review_trace[p]
                    if now - stamp(r["received_at"]) <= 120
                ],
            )
        return dict(
            players=result,
            source=self.source,
            problem=self.problem or (None if self.reserve else "low_disk"),
        )

    def crash_time(self, player, incident):
        """Moment of a reported loss on the server's clock.

        The launcher stamps it with the PC clock, like the readings of the
        same session, so it takes the same correction.
        """
        ts = incident.at.timestamp()
        known, offset = self.clock.get(player, (None, 0))
        if incident.session_id and known == str(incident.session_id):
            ts += offset
        return ts

    def crash(self, player, incident):
        """Attach only the pilot's readings immediately preceding the confirmed loss."""
        eid = f"{player}.{incident.id}.crash"
        sid = str(incident.session_id) if incident.session_id else None
        ts = self.crash_time(player, incident)

        def match(d):
            return (d.get("quality") == "flight" and d.get("vessel_name") == incident.vessel_name
                    and d.get("body") == incident.body and (not sid or d.get("session_id") == sid)
                    and (not d.get("vessel_id") or d["vessel_id"] == str(incident.vessel_id))
                    and ts - 20 <= stamp(d["observed_at_utc"]) <= ts + 1)

        replay = [d for d in self.crash_tail[player] if match(d)]
        if not replay:
            saved = self.select(
                "SELECT data FROM observations WHERE player=? AND ts BETWEEN ? AND ?",
                (player, ts - 20, ts + 1),
            )
            nearby = self.select(
                """SELECT replay FROM events WHERE player=? AND ts BETWEEN ? AND ?
                AND json_extract(data,'$.type')!='crash' ORDER BY ts DESC LIMIT 10""",
                (player, ts - 20, ts + 15),
            )
            candidates = [json.loads(raw) for (raw,) in saved]
            for (raw,) in nearby:
                candidates.extend(json.loads(raw))
            unique = {(d["session_id"], d["sequence"]): d for d in candidates if match(d)}
            replay = sorted(unique.values(), key=lambda d: d["observed_at_utc"])[-45:]
        last = replay[-1] if replay else {}
        sid = sid or last.get("session_id") or str(incident.id)
        attempt = str(incident.attempt_id) if incident.attempt_id else last.get("attempt_id")
        analysis = dict(cause=incident.cause, impact_m_s=incident.impact_m_s,
                        tolerance_m_s=incident.tolerance_m_s, sample_count=len(replay))
        if last:
            analysis.update(speed_m_s=last.get("speed_m_s"), vspeed_m_s=last.get("vspeed_m_s"),
                            agl_m=last.get("agl_m"), stage=last.get("stage"),
                            sample_at=last["observed_at_utc"])
        event = dict(id=eid, schema_version=1, type="crash", player_id=player, session_id=sid,
                     vessel_id=str(incident.vessel_id), vessel_name=incident.vessel_name,
                     body=incident.body, real_timestamp=iso(ts), game_ut=last.get("game_ut"),
                     alt_m=last.get("alt_m"), source="ksp-log", dedup_key=eid,
                     severity="info", confidence="high", confirmed=True, analysis=analysis,
                     evidence_refs=[x["sequence"] for x in replay[-3:]])
        if last.get("craft") and last.get("attempt_id") == attempt:
            event["craft"] = last["craft"]
            event.update({field: last[field] for field in ("campaign_id", "game_mode") if last.get(field)})
        with self.db:
            if attempt:
                event["attempt_id"] = attempt
                if self.db.execute("SELECT 1 FROM reverted_attempts WHERE player=? AND attempt=?",
                                   (player, attempt)).fetchone():
                    event["reverted"] = True
            inserted = self.db.execute(
                """INSERT INTO events VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
                data=excluded.data,replay=excluded.replay
                WHERE json_array_length(excluded.replay)>json_array_length(events.replay)
                AND json_extract(excluded.data,'$.reverted') IS json_extract(events.data,'$.reverted')""",
                (eid, player, sid, ts, json.dumps(event), json.dumps(replay)),
            )
        if inserted.rowcount:
            self.write_press()
        return eid

    def revert(self, player, attempt):
        if not self.db:
            return False
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO reverted_attempts VALUES (?,?)", (player, attempt))
            self.db.execute(
                """UPDATE events SET data=json_set(data,'$.reverted',json('true'))
                   WHERE player=? AND json_extract(data,'$.attempt_id')=?""",
                (player, attempt),
            )
        self.update_achievements(time.time())
        return True

    def mission(self):
        return missions.current(self.db) if self.db else None

    def start_mission(self, kind, now, player="p1", campaign=None, request_id=None):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if request_id:
                previous = self.db.execute(
                    "SELECT * FROM missions WHERE owner=? AND request_id=?", (player, str(request_id))
                ).fetchone()
                if previous:
                    return missions.describe(self.db, previous)
            current = self.mission()
            if current and not current["complete"]:
                return current
            # Older collectors can confirm a solo objective but cannot prove a shared career.
            strict = True
            if kind == "kerbin-orbit" and not campaign:
                strict = self.db.execute(
                    "SELECT 1 FROM events WHERE json_extract(data,'$.campaign_id') IS NOT NULL LIMIT 1"
                ).fetchone() is not None
            self.db.execute(
                "INSERT INTO missions(started,kind,owner,campaign,strict,request_id) VALUES (?,?,?,?,?,?)",
                (now, kind, player, campaign, strict, str(request_id) if request_id else None),
            )
            return self.mission()

    def abandon_mission(self, now, player, expected_id):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute("SELECT * FROM missions ORDER BY id DESC LIMIT 1").fetchone()
            if not row or row["id"] != expected_id:
                return "stale"
            if not missions.may_abandon(row, player):
                return "forbidden"
            if row["abandoned"] is None and not missions.describe(self.db, row)["complete"]:
                self.db.execute("UPDATE missions SET abandoned=? WHERE id=?", (now, row["id"]))
            return "accepted"

    def history(self, page=0, player="", kind="", vessel="", scope="all"):
        filters = [
            ("player=?", player),
            ("json_extract(data,'$.type')=?", kind),
            ("instr(fold(json_extract(data,'$.vessel_name')),fold(?))>0", vessel),
        ]
        where = " AND ".join(sql for sql, value in filters if value) or "1"
        args = tuple(value for _, value in filters if value)
        shown = "1" if self.dockings else "json_extract(data,'$.type') NOT IN ('docking','undocking')"
        where += " AND " + shown
        reverted = "coalesce(json_extract(data,'$.reverted'),0)"
        reverted_count = 0
        if scope in ("career", "reverted"):
            count = self.select(
                f"""SELECT count(*) FROM (
                    SELECT player, json_extract(data,'$.attempt_id')
                    FROM events WHERE {where} AND {reverted}=1
                    GROUP BY player, json_extract(data,'$.attempt_id')
                )""", args,
            )
            reverted_count = count[0][0] if count else 0
            where += f" AND {reverted}={int(scope == 'reverted')}"
            if scope == "career":
                where += f" AND {missions.CAREER_OR_LEGACY}"
        events = [
            json.loads(r[0])
            for r in self.select(
                "SELECT data FROM events WHERE "
                + where
                + " ORDER BY ts DESC,id DESC LIMIT 51 OFFSET ?",
                (*args, page * 50),
            )
        ]
        has_more = len(events) > 50
        events = events[:50]
        sessions = [
            dict(r)
            for r in self.select("SELECT * FROM sessions ORDER BY last DESC LIMIT 100")
        ]
        vessels = [
            json.loads(r[0])
            for r in self.select("SELECT data FROM vessels ORDER BY ts DESC LIMIT 100")
        ]
        stats = [
            dict(r)
            for r in self.select("""WITH recent AS (SELECT player,sid FROM sessions ORDER BY last DESC LIMIT 100)
            SELECT e.player,e.sid,json_extract(e.data,'$.type') AS kind,count(*) AS n
            FROM recent JOIN events e USING(player,sid)
            WHERE coalesce(json_extract(e.data,'$.reverted'),0)=0 AND """ + shown.replace("data", "e.data") + """
            GROUP BY e.player,e.sid,kind""")
        ]
        for e in events:
            e["reactions"] = {
                r[0]: r[1]
                for r in self.select(
                    "SELECT emoji,count(*) FROM reactions WHERE eid=? GROUP BY emoji",
                    (e["id"],),
                )
            }
        totals = [
            dict(r)
            for r in self.select("""SELECT player,json_extract(data,'$.type') AS kind,
            count(*) AS n FROM events WHERE coalesce(json_extract(data,'$.reverted'),0)=0 AND """ + shown + """
            GROUP BY player,kind""")
        ]
        printed = {}
        kept = [e for e in events if not e.get("reverted")]
        if kept:
            marks = ",".join("?" * len(kept))
            for (data,) in self.select(
                f"""SELECT d.data FROM editions d WHERE event_id IN ({marks})
                    AND NOT EXISTS (
                        SELECT 1 FROM json_each(d.data,'$.context.facts.mission_evidence') witness
                        JOIN events e ON e.id=witness.value
                        WHERE coalesce(json_extract(e.data,'$.reverted'),0)=1
                    )""",
                tuple(e["id"] for e in kept),
            ):
                for a in json.loads(data)["articles"]:
                    printed.setdefault(a["event_id"], []).append(a)
        # The atlas: what happened on each body over the whole chronicle, with the first
        # time (SQLite takes the bare columns from the row with the smallest ts), and
        # where the most recent landings were.
        bodies = [
            dict(r)
            for r in self.select(f"""SELECT json_extract(data,'$.body') AS body,
            json_extract(data,'$.type') AS kind, count(*) AS n, min(ts) AS first_ts,
            player AS first_player, json_extract(data,'$.vessel_name') AS first_vessel
            FROM events WHERE json_extract(data,'$.body') IS NOT NULL AND {shown}
            AND {missions.KEPT} AND {missions.CAREER_OR_LEGACY} GROUP BY body,kind""")
        ]
        places = [
            dict(r)
            for r in self.select(f"""SELECT id, player AS player_id,
            json_extract(data,'$.type') AS type, json_extract(data,'$.body') AS body,
            json_extract(data,'$.vessel_name') AS vessel_name,
            json_extract(data,'$.real_timestamp') AS real_timestamp,
            json_extract(data,'$.lat_deg') AS lat_deg, json_extract(data,'$.lon_deg') AS lon_deg
            FROM events WHERE json_extract(data,'$.type') IN ('landing','splashdown')
            AND {missions.KEPT} AND {missions.CAREER_OR_LEGACY}
            AND json_extract(data,'$.lat_deg') IS NOT NULL
            AND json_extract(data,'$.lon_deg') IS NOT NULL
            ORDER BY ts DESC LIMIT 100""")
        ]
        last_crash = self.select(
            f"""SELECT data FROM events WHERE json_extract(data,'$.type')='crash'
            AND coalesce(json_extract(data,'$.reverted'),0)=0 AND {missions.CAREER_OR_LEGACY}
            ORDER BY ts DESC,id DESC LIMIT 1"""
        )
        return dict(
            events=events,
            last_crash=json.loads(last_crash[0][0]) if last_crash else None,
            reverted_count=reverted_count,
            has_more=has_more,
            sessions=sessions,
            vessels=vessels,
            records=stats,
            totals=totals,
            bodies=bodies,
            passport=missions.passport(self.db) if self.db else [],
            places=places,
            articles=[a for e in events for a in printed.get(e["id"], [])],
            summaries=self.summaries(),
        )

    def summaries(self, before=None, limit=20):
        """Evening summaries, newest first, older than edition number before."""
        rows = self.select(
            """SELECT d.data FROM editions d WHERE d.category='summary' AND d.issue<?
            AND coalesce(json_extract(d.data,'$.context.facts.reverted_events'),0) = (
                SELECT count(*) FROM events e
                WHERE e.ts > json_extract(d.data,'$.articles[0].facts.start')
                AND e.ts <= d.ts
                AND json_extract(e.data,'$.type') NOT IN ('staging','crash','docking','undocking','flyby')
                AND json_extract(e.data,'$.reverted') = 1
            )
            ORDER BY d.issue DESC LIMIT ?""",
            (before or 2**62, max(1, min(limit, 50))),
        )
        return [a for (data,) in rows for a in json.loads(data)["articles"]]
