"""One PATO session: host, join or self-hosted server. No Tk here.

The connection and start-up steps are the launcher 1.x ones, moved out of the
window class unchanged. Workers only put events on the queue; the window polls
it and calls `event()` on the UI thread.
"""

import subprocess
import threading
import time
import uuid
from pathlib import Path

import internet
import session
import windows
from collect import run as collect

# Connection states the Play screen shows.
IDLE, STARTING, WAITING, LIVE, FLIGHT, OFFLINE, ERROR = (
    "idle", "starting", "waiting", "live", "flight", "offline", "error",
)


def is_internet_code(code):
    code = (code or "").strip()
    return code.upper().startswith(internet.PREFIX) or code[0:1].isdigit()


def collector_state(line):
    """Map a collector status line to (state, detail)."""
    if line == "telemetria podlaczona":
        return LIVE, None
    if line == "oczekiwanie na lot":
        return FLIGHT, None
    if line.startswith("brak polaczenia"):
        code = line.rsplit(" ", 1)[-1]
        if code in ("401", "403", "409", "429"):
            return OFFLINE, "http_" + code
        return WAITING, None
    return WAITING, line


class Controller:
    def __init__(self, folder, store, save, events):
        self.folder, self.store, self.save, self.events = folder, store, save, events
        self.host = self.view = self.pairing = self.stop_file = self.net = None
        self.busy = False
        self.mode = None
        self.ip = None
        self.started_at = None

    # --- state -----------------------------------------------------------
    @property
    def running(self):
        return self.view is not None

    def keystore(self):
        """The host's secrets live at the top of the store, shared by host profiles."""
        return self.store

    # --- start -----------------------------------------------------------
    def prepare(self, game, ask):
        """UI thread: make sure Telemachus is set up. Returns (port, active) or None."""
        active = windows.running_game(game)
        port = windows.prepare_mod(game, ask, active)
        if port is None:
            return None
        return port, active

    def start(self, profile, game, port, active, *, code=None, launch_ksp=True):
        if self.busy or self.view:
            return False
        self.busy = True
        self.mode = profile["mode"]
        threading.Thread(
            target=self.connect,
            args=(profile, code, Path(game), port, active, launch_ksp),
            daemon=True,
        ).start()
        return True

    def connect(self, profile, code, game, port, active, launch_ksp):
        try:
            mode = profile["mode"]
            if mode == "host":
                ip = self.ip = profile.get("ip", "127.0.0.1")
                store = self.keystore()
                identity = session.credentials(store, ip)
                keys = store["keys"]
                cfg = session.player_config(identity, keys, "p1")

                def replace_guest():
                    keys.update(p2_view=session.token(), p2_ingest=session.token())
                    self.save()
                    return session.player_config(identity, keys, "p2")

                self.pairing = session.Pairing(
                    session.player_config(identity, keys, "p2"), replace_guest
                )
                hosted = {
                    "keys": keys,
                    "names": profile.get("names") or None,
                    "luna_url": profile.get("luna_url") or None,
                }
                self.host = session.host_service(hosted, identity, self.folder, self.pairing)
            elif mode == "server":
                from profiles import server_config

                cfg = server_config(profile.get("server") or {})
            else:
                through_net = bool(code) and is_internet_code(code)
                if through_net:
                    self.net = self.new_link()
                    ticket, port_local = self.net.join(code)
                    cfg = session.accept(ticket, tunnel_port=port_local)
                    profile["last_join"] = "internet"
                else:
                    if not code and not profile.get("guest"):
                        raise ValueError("Wklej cały kod PATO od gospodarza.")
                    cfg = session.accept(code.strip()) if code else profile["guest"]
                    profile["last_join"] = "lan"
                if code and not through_net:
                    profile["guest"] = cfg
                    self.save()
            session.check_connection(cfg)
            self.view = session.BrowserView(cfg)
            self.store["game"] = str(game)
            self.save()
            self.stop_file = self.folder / ("stop-" + str(uuid.uuid4()))
            if launch_ksp and not active:
                subprocess.Popen([str(game / windows.EXE)], cwd=game)
            threading.Thread(
                target=self.collect, args=(port, cfg, self.stop_file), daemon=True
            ).start()
            if mode != "host":
                threading.Thread(
                    target=self.watch, args=(cfg, self.stop_file), daemon=True
                ).start()
            self.started_at = time.monotonic()
            self.events.put(("started", mode))
        except Exception as exc:
            self.shutdown()
            self.events.put(("error", exc))

    def collect(self, port, cfg, stop):
        try:
            collect(
                f"http://127.0.0.1:{port}",
                session.address(cfg),
                cfg["ingest"],
                stop,
                transport=session.collector_transport(cfg),
                report=lambda s: self.events.put(("status", (stop, s))),
            )
        except Exception as exc:
            self.events.put(("status", (stop, "Błąd telemetrii: " + str(exc))))
        finally:
            stop.unlink(missing_ok=True)

    def watch(self, cfg, stop, every=10):
        """Guest and server sessions: notice when the other side stops answering."""
        healthy = True
        while True:
            for _ in range(every * 5):
                if stop.exists() or stop != self.stop_file:
                    return
                time.sleep(0.2)
            try:
                session.check_connection(cfg)
                ok = True
            except Exception:
                ok = False
            if ok != healthy:
                healthy = ok
                self.events.put(("health", (stop, ok)))

    # --- invitations -----------------------------------------------------
    def new_link(self):
        def report(action, value):
            self.events.put(("network", (link, action, value)))

        link = internet.Link(report)
        return link

    def can_invite_lan(self, profile):
        return bool(self.pairing) and self.ip not in (None, "127.0.0.1")

    def invite_lan(self):
        return self.pairing.issue() if self.pairing else None

    def invite_internet(self, ip):
        if not self.host or not self.pairing:
            return False
        if self.net:
            self.net.close()
        self.net = self.new_link()
        self.net.host(ip, session.PORT, self.pairing.issue)
        return True

    # --- events (UI thread) ---------------------------------------------
    def event(self, kind, value):
        """Digest one queued event. Returns (kind, payload) for the UI or None."""
        if kind == "network":
            link, action, message = value
            if link is not self.net:
                return None
            if action == "ended":
                self.net = None
                if self.view and not self.host:
                    self.stop()
                    return ("ended_guest", message)
            return ("network", (action, message))
        if kind == "started":
            self.busy = False
            return ("started", value)
        if kind == "error":
            self.busy = False
            return ("error", value)
        if kind == "status" and value[0] == self.stop_file:
            return ("collector", collector_state(value[1]))
        if kind == "health" and value[0] == self.stop_file:
            return ("health", value[1])
        return None

    # --- stop ------------------------------------------------------------
    def shutdown(self):
        if self.net:
            self.net.close()
            self.net = None
        if self.stop_file:
            self.stop_file.touch()
            self.stop_file = None
        if self.view:
            self.view.service.close()
            self.view = None
        if self.host:
            self.host.close()
            self.host = None
        self.pairing = None
        self.started_at = None
        self.ip = None

    def stop(self):
        self.shutdown()
        self.mode = None
