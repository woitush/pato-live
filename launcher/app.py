"""The launcher window: side rail, screens, session events. Workers never call Tk."""

import gc
import queue
import sys
import time
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog

import controller as ctl_mod
import i18n
import mods
import profiles
import session
import setup_checks
import theme
import windows
from i18n import t
from pato import __version__
from theme import C

WIDTH, HEIGHT = 820, 540


class App:
    def __init__(self, root, folder):
        self.root, self.folder = root, folder
        self.store = self.load_store()
        i18n.set_language(self.store.get("language"))
        self.manifest = setup_checks.load_manifest()
        self.events = queue.SimpleQueue()
        self.ctl = ctl_mod.Controller(folder, self.store, self.save, self.events)
        self.status = dict(state=ctl_mod.IDLE, key="st_idle", params={}, text=None)
        self.net_state = None
        self.screen = None
        self.screen_name = None
        self.logo = theme.photo(32)
        root.title("PATO LIVE")
        root.geometry(f"{WIDTH}x{HEIGHT}")
        root.minsize(WIDTH - 40, HEIGHT - 20)
        try:
            root.iconphoto(True, theme.photo(256), theme.photo(48), self.logo, theme.photo(16))
        except tk.TclError:
            pass
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.frame = None
        self.build()
        root.after(100, self.poll)
        if "--play" in sys.argv and self.store.get("setup_done"):
            root.after(400, lambda: self.screen.start_session(resume=True)
                       if self.screen_name == "play" else None)

    # --- storage ---------------------------------------------------------
    def load_store(self):
        raw = windows.load_profile(self.folder)
        store = profiles.migrate(raw)
        if raw and raw.get("v") != profiles.VERSION:
            # Keep the 1.x file once, then write the new format.
            old = self.folder / "launcher.dat"
            keep = self.folder / "launcher.v1.dat"
            if old.exists() and not keep.exists():
                keep.write_bytes(old.read_bytes())
            windows.save_profile(self.folder, store)
        return store

    def save(self):
        windows.save_profile(self.folder, self.store)

    @property
    def profile(self):
        return profiles.active(self.store)

    @property
    def game(self):
        return Path(self.store["game"]) if self.store.get("game") else None

    # --- layout ----------------------------------------------------------
    def build(self, screen=None):
        if self.frame:
            self.frame.destroy()
            self.screen = None
            gc.collect()
        self.frame = tk.Frame(self.root, bg=C["bg"])
        self.frame.pack(fill="both", expand=True)
        if not self.store.get("setup_done"):
            self.root.title(t("wiz_title"))
            self.rail = None
            self.content = self.frame
            self.show("wizard")
            return
        self.root.title("PATO LIVE")
        self.rail = tk.Frame(self.frame, bg=C["bg2"], width=178)
        self.rail.pack(side="left", fill="y")
        self.rail.pack_propagate(False)
        tk.Frame(self.frame, bg=C["line"], width=1).pack(side="left", fill="y")
        brand = tk.Frame(self.rail, bg=C["bg2"])
        brand.pack(fill="x", padx=12, pady=(14, 16))
        tk.Label(brand, image=self.logo, bg=C["bg2"]).pack(side="left", padx=(0, 8))
        names = tk.Frame(brand, bg=C["bg2"])
        names.pack(side="left")
        theme.label(names, "PATO LIVE", "head", bg=C["bg2"]).pack(anchor="w")
        theme.label(names, "Launcher", "faint", bg=C["bg2"]).pack(anchor="w")
        self.nav = {}
        for key, icon in (("play", "▶"), ("manage", "▣"), ("settings", "⚙")):
            row = tk.Frame(self.rail, bg=C["bg2"])
            row.pack(fill="x")
            edge = tk.Frame(row, width=3, bg=C["bg2"])
            edge.pack(side="left", fill="y")
            lab = tk.Label(row, text=f"{icon}   {t('nav_' + key)}", bg=C["bg2"], fg=C["dim"],
                           anchor="w", padx=12, pady=9, cursor="hand2", takefocus=1)
            lab.pack(side="left", fill="x", expand=True)
            for seq in ("<Button-1>", "<Return>", "<space>"):
                lab.bind(seq, lambda e, k=key: self.show(k))
            self.nav[key] = (row, edge, lab)
        tk.Frame(self.rail, bg=C["bg2"]).pack(fill="both", expand=True)
        theme.label(self.rail, t("version_label", version=__version__), "faint", bg=C["bg2"]).pack(
            anchor="w", padx=14)
        langs = tk.Frame(self.rail, bg=C["bg2"])
        langs.pack(fill="x", padx=14, pady=(4, 12))
        for i, code in enumerate(i18n.LANGS):
            if i:
                tk.Label(langs, text="·", bg=C["bg2"], fg=C["faint"]).pack(side="left", padx=3)
            on = code == i18n.language()
            lab = tk.Label(langs, text=code.upper(), bg=C["bg2"], cursor="hand2", takefocus=1,
                           fg=C["ink"] if on else C["faint"], font=theme.F["bold"] if on else theme.F["body"])
            lab.pack(side="left")
            for seq in ("<Button-1>", "<Return>"):
                lab.bind(seq, lambda e, c=code: self.set_language(c))
        self.content = tk.Frame(self.frame, bg=C["bg"])
        self.content.pack(side="left", fill="both", expand=True)
        self.show(screen or "play")

    def show(self, name, **options):
        import manage
        import play
        import settings
        import wizard

        if self.screen is not None:
            self.screen.destroy()
            # Collect the old screen's Tk variables here, not later in a worker thread.
            gc.collect()
        cls = {"play": play.Play, "manage": manage.Manage, "settings": settings.Settings,
               "wizard": wizard.Wizard}[name]
        self.screen_name = name
        self.screen = cls(self.content, self, **options)
        self.screen.pack(fill="both", expand=True)
        if self.rail:
            for key, (row, edge, lab) in self.nav.items():
                on = key == name
                row.configure(bg=C["panel"] if on else C["bg2"])
                lab.configure(bg=C["panel"] if on else C["bg2"], fg=C["ink"] if on else C["dim"])
                edge.configure(bg=C["brand"] if on else C["bg2"])
        theme.dark_title(self.root)

    def set_language(self, code):
        self.store["language"] = code
        self.save()
        i18n.set_language(code)
        self.build(self.screen_name if self.screen_name != "wizard" else None)

    def rerun_wizard(self):
        if self.ctl.running or self.ctl.busy:
            return
        self.store["setup_done"] = False
        self.build()

    def finish_wizard(self):
        self.store["setup_done"] = True
        self.save()
        self.build("play")

    # --- session ---------------------------------------------------------
    def choose_game(self):
        path = filedialog.askdirectory(parent=self.root, title="KSP_x64.exe + GameData")
        if path and setup_checks.valid_game(path):
            self.store["game"] = str(Path(path))
            self.save()
            return Path(path)
        if path:
            theme.info(self.root, "PATO", t("wiz_game_invalid"), "bad")
        return None

    def begin(self, pid, *, code=None, resume=False):
        """Start a session with profile pid. Returns False when nothing started."""
        if self.ctl.busy or self.ctl.running:
            return False
        profile = self.store["profiles"].get(pid)
        if not profile:
            return False
        game = self.game
        if not setup_checks.valid_game(game):
            game = self.choose_game()
            if not game:
                return False
        if profile["mode"] == "join" and code is None:
            saved = profile.get("guest") if profile.get("last_join") != "internet" else None
            if not (saved and (resume or theme.ask(self.root, t("join_title"), t("join_use_saved")))):
                code = theme.prompt(self.root, t("join_title"), t("join_prompt"))
                if not code:
                    return False
        if profile["mode"] == "host":
            ip = profile.get("ip", "127.0.0.1")
            if ip not in session.local_ips(windows.adapter_ips()):
                # As in 1.x: an address that is gone falls back to this computer only.
                if not theme.ask(self.root, "PATO", t("ip_gone", ip=ip)):
                    return False
                profile["ip"] = "127.0.0.1"
                self.save()
        if not (game / "GameData/Telemachus").exists() and not mods.bundled_archive().is_file():
            theme.info(self.root, "PATO", t("wiz_comp_no_archive", archive=mods.ARCHIVE), "bad")
            return False
        try:
            prepared = self.ctl.prepare(
                game, lambda msg: theme.ask(self.root, t("ask_title"), i18n.message(msg))
            )
        except Exception as exc:
            self.fail(exc)
            return False
        if prepared is None:
            return False
        port, active = prepared
        profiles.touch(self.store, pid)
        self.save()
        self.ctl.start(profile, game, port, active, code=code,
                       launch_ksp=self.store.get("launch_ksp", True))
        self.set_status(ctl_mod.STARTING, "st_starting_" + profile["mode"])
        return True

    def end(self):
        self.ctl.stop()
        self.net_state = None
        self.set_status(ctl_mod.IDLE, "st_stopped")

    def open_portal(self):
        if self.ctl.view:
            webbrowser.open(self.ctl.view.url())

    def invite_lan(self):
        code = self.ctl.invite_lan()
        if code:
            theme.show_code(self.root, t("invite_title"), t("invite_kicker_lan"), code,
                            t("invite_lan_details"))

    def invite_internet(self):
        if self.ctl.net and not theme.ask(self.root, "PATO", t("confirm_new_invite")):
            return
        if self.ctl.invite_internet(self.profile.get("ip", "127.0.0.1")):
            self.net_state = "starting"
            self.set_status(self.status["state"], "net_fetching")

    def fail(self, exc):
        """A start failed: say what happened and what to check."""
        network = isinstance(exc, (OSError, session.httpx.TransportError)) and not isinstance(
            exc, PermissionError
        )
        if network:
            mode = self.ctl.mode or (self.profile or {}).get("mode") or "join"
            self.set_status(ctl_mod.OFFLINE, "st_unreachable_" + mode, error=type(exc).__name__)
        else:
            self.set_status(ctl_mod.ERROR, "st_error", error=str(exc) or type(exc).__name__)

    def set_status(self, state, key, text=None, **params):
        self.status = dict(state=state, key=key, params=params, text=text)
        if self.screen is not None and hasattr(self.screen, "refresh_status"):
            self.screen.refresh_status()

    def status_text(self):
        s = self.status
        if s["text"] is not None:
            return i18n.message(s["text"])
        return t(s["key"], **{k: i18n.message(v) for k, v in s["params"].items()})

    def poll(self):
        try:
            self.drain()
        finally:
            self.root.after(150, self.poll)

    def drain(self):
        while not self.events.empty():
            kind, value = self.events.get()
            result = self.ctl.event(kind, value)
            if not result:
                continue
            what, payload = result
            if what == "started":
                self.set_status(ctl_mod.WAITING, "st_waiting")
                self.open_portal()
            elif what == "error":
                self.fail(payload)
            elif what == "collector":
                state, detail = payload
                key = {ctl_mod.LIVE: "st_live", ctl_mod.FLIGHT: "st_flight"}.get(state, "st_waiting")
                if state == ctl_mod.OFFLINE and detail:
                    key = "st_" + detail
                if detail and not detail.startswith("http_"):
                    self.set_status(state, None, text=detail)
                else:
                    self.set_status(state, key)
            elif what == "health":
                if payload:
                    self.set_status(ctl_mod.WAITING, "st_back")
                else:
                    mode = (self.profile or {}).get("mode")
                    self.set_status(ctl_mod.OFFLINE, "st_lost_server" if mode == "server" else "st_lost_join")
            elif what == "ended_guest":
                self.net_state = None
                self.set_status(ctl_mod.OFFLINE, None, text=payload)
            elif what == "network":
                action, message = payload
                if action == "code":
                    self.net_state = "code"
                    # Open after this poll: the dialog is modal and must not stall the queue.
                    self.root.after_idle(lambda m=message: theme.show_code(
                        self.root, t("invite_title"), t("invite_kicker_net"), m, t("invite_net_details")))
                elif action == "connected":
                    self.net_state = "connected"
                    self.set_status(self.status["state"], "net_connected")
                elif action == "ended":
                    self.net_state = None
                    self.set_status(self.status["state"], None, text=message)
                else:
                    self.set_status(self.status["state"], None, text=message)
            if self.screen is not None and hasattr(self.screen, "refresh"):
                self.screen.refresh()

    def close(self):
        if self.ctl.busy:
            if self.ctl.net:
                self.ctl.net.close()
            self.set_status(self.status["state"], "close_busy")
            return
        self.ctl.shutdown()
        self.root.destroy()


def elapsed(seconds):
    seconds = int(seconds)
    return f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


def when(stamp):
    if not stamp:
        return t("never")
    then = time.localtime(stamp)
    now = time.localtime()
    days = (time.mktime(now[:3] + (0, 0, 0, 0, 0, -1)) - time.mktime(then[:3] + (0, 0, 0, 0, 0, -1))) // 86400
    clock = time.strftime("%H:%M", then)
    if days <= 0:
        return t("when_today", time=clock)
    if days == 1:
        return t("when_yesterday", time=clock)
    return t("when_days", n=int(days))


def mode_text(profile):
    mode = profile["mode"]
    if mode == "host":
        ip = profile.get("ip", "127.0.0.1")
        return t("line_host_local") if ip == "127.0.0.1" else t("line_host_lan", ip=ip)
    if mode == "join":
        saved = profile.get("guest") if profile.get("last_join") != "internet" else None
        return t("line_join_saved", ip=saved["ip"]) if saved else t("line_join_code")
    return t("line_server", user=(profile.get("server") or {}).get("user", "?"))
