"""Play: the everyday screen. One big button repeats the last session."""

import time
import tkinter as tk
from tkinter import ttk

import controller as ctl
import profiles
import setup_checks
import theme
from app import elapsed, mode_text, when
from i18n import t
from theme import C

PILLS = {
    ctl.IDLE: ("info", "pill_idle"),
    ctl.STARTING: ("warn", "pill_starting"),
    ctl.WAITING: ("warn", "pill_waiting"),
    ctl.FLIGHT: ("ok", "pill_flight"),
    ctl.LIVE: ("live", "pill_live"),
    ctl.OFFLINE: ("bad", "pill_offline"),
    ctl.ERROR: ("bad", "pill_error"),
}


class Play(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=C["bg"])
        self.app = app
        body = tk.Frame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=22, pady=(16, 16))
        self.kicker = theme.label(body, "", "kicker")
        self.kicker.pack(anchor="w", pady=(0, 8))
        top = tk.Frame(body, bg=C["bg"])
        top.pack(fill="x")
        top.columnconfigure(0, weight=5)
        top.columnconfigure(1, weight=4)
        outer, hero = theme.card(top, pad=14)
        outer.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self.name = theme.label(hero, "", "big")
        self.name.pack(anchor="w")
        self.line = theme.label(hero, "", "dim")
        self.line.pack(anchor="w", pady=(0, 10))
        self.start = theme.Button(hero, t("start_session"), self.toggle, kind="primary", big=True)
        self.start.pack(fill="x")
        self.launch = tk.BooleanVar(value=app.store.get("launch_ksp", True))
        self.launch_box = ttk.Checkbutton(hero, text=t("launch_ksp"), variable=self.launch,
                                          command=self.remember_launch)
        self.launch_box.pack(anchor="w", pady=(8, 0))
        self.keeps = theme.label(hero, t("ksp_keeps"), "faint")
        side = tk.Frame(top, bg=C["bg"])
        side.grid(row=0, column=1, sticky="nsew")
        self.host_btn = theme.Button(side, t("host_session"), self.host)
        self.join_btn = theme.Button(side, t("join_friend"), self.join)
        self.portal_btn = theme.Button(side, t("open_portal"), app.open_portal, kind="accent")
        self.net_btn = theme.Button(side, t("invite_net"), app.invite_internet)
        self.lan_btn = theme.Button(side, t("invite_lan"), app.invite_lan)
        for b in (self.host_btn, self.join_btn, self.portal_btn, self.net_btn, self.lan_btn):
            b.pack(fill="x", pady=(0, 7))
        outer, self.ready = theme.card(body, pad=12)
        outer.pack(fill="x", pady=(14, 0))
        tk.Frame(body, bg=C["bg"]).pack(fill="both", expand=True)
        self.bar = theme.StatusBar(body)
        self.bar.pack(fill="x", side="bottom")
        self.checks = None
        self.refresh(rescan=True)
        self.tick()

    # --- profile picks ---------------------------------------------------
    def pick(self, mode):
        """The most recent profile with this mode; one is made from the active name."""
        for pid, profile in profiles.ordered(self.app.store):
            if profile["mode"] == mode:
                return pid
        base = self.app.profile or {}
        profile = profiles.new_profile(base.get("name", "PATO"), mode)
        if mode == "host" and base.get("names"):
            profile["names"] = dict(base["names"])
        current = self.app.store.get("active")
        pid = profiles.add(self.app.store, profile)
        self.app.store["active"] = current
        self.app.save()
        return pid

    def toggle(self):
        if self.app.ctl.running:
            self.app.end()
        else:
            self.start_session()
        self.refresh()

    def start_session(self, resume=False):
        pid = self.app.store.get("active")
        if pid:
            self.app.begin(pid, resume=resume)
        self.refresh()

    def host(self):
        self.app.begin(self.pick("host"))
        self.refresh()

    def join(self):
        # begin() offers the remembered host first, then asks for a code.
        self.app.begin(self.pick("join"))
        self.refresh()

    def remember_launch(self):
        self.app.store["launch_ksp"] = bool(self.launch.get())
        self.app.save()

    # --- painting --------------------------------------------------------
    def refresh(self, rescan=False):
        app, c = self.app, self.app.ctl
        profile = app.profile
        running, busy = c.running, c.busy
        if profile is None:
            self.name.configure(text=t("no_profile"))
            self.line.configure(text="")
        else:
            self.name.configure(text=profile["name"])
            self.line.configure(text=mode_text(profile))
        if running:
            self.kicker.configure(text=t("play_running", elapsed=elapsed(time.monotonic() - (c.started_at or time.monotonic()))).upper())
        elif profile and profile.get("last_used"):
            self.kicker.configure(text=t("play_last", when=when(profile["last_used"])).upper())
        else:
            self.kicker.configure(text=t("play_first").upper())
        self.start.set(enabled=not busy and profile is not None,
                       text=t("stop_session") if running else t("start_session"),
                       kind="accent" if running else "primary")
        if running:
            self.launch_box.pack_forget()
            self.keeps.pack(anchor="w", pady=(8, 0))
        else:
            self.keeps.pack_forget()
            self.launch_box.pack(anchor="w", pady=(8, 0))
        idle = not running and not busy
        self.host_btn.set(idle)
        self.join_btn.set(idle)
        self.portal_btn.set(running)
        self.net_btn.set(running and c.host is not None and not busy)
        self.lan_btn.set(bool(profile) and c.can_invite_lan(profile))
        if rescan or running != getattr(self, "_was_running", None):
            self._was_running = running
            self.paint_ready(running)
        self.refresh_status()

    def paint_ready(self, running):
        for child in self.ready.winfo_children():
            child.destroy()
        row = tk.Frame(self.ready, bg=C["panel"])
        if running:
            theme.label(self.ready, t("connection"), "kicker").pack(anchor="w", pady=(0, 6))
            row.pack(fill="x")
            items = [("ok", t("conn_service"))]
            state = self.app.status["state"]
            level = {ctl.LIVE: "ok", ctl.FLIGHT: "ok", ctl.OFFLINE: "bad"}.get(state, "warn")
            items.append((level, t("conn_telemetry")))
            if self.app.net_state:
                items.append(("ok" if self.app.net_state == "connected" else "warn", t("conn_internet")))
        else:
            theme.label(self.ready, t("readiness"), "kicker").pack(anchor="w", pady=(0, 6))
            row.pack(fill="x")
            checks = setup_checks.readiness(self.app.game, self.app.manifest)
            items = [(level, t(key, **params)) for key, level, params in checks
                     if key not in ("check_ksp_closed", "check_ksp_running")]
        for i, (level, text) in enumerate(items):
            cell = tk.Frame(row, bg=C["panel"])
            cell.grid(row=i // 3, column=i % 3, sticky="w", padx=(0, 18), pady=2)
            theme.check_line(cell, level, text).pack(anchor="w")

    def refresh_status(self):
        s = self.app.status
        level, pill = PILLS.get(s["state"], ("info", "pill_idle"))
        links = []
        if s["state"] in (ctl.OFFLINE, ctl.ERROR) and not self.app.ctl.running:
            links.append((t("retry"), self.start_session))
        if s["state"] in (ctl.OFFLINE, ctl.ERROR):
            links.append((t("tab_diag"), lambda: self.app.show("manage", tab="diag")))
        self.bar.show(level, t(pill), self.app.status_text(), links)
        if self.app.ctl.running:
            self.paint_ready(True)

    def tick(self):
        if not self.winfo_exists():
            return
        if self.app.ctl.running:
            self.kicker.configure(text=t("play_running", elapsed=elapsed(
                time.monotonic() - (self.app.ctl.started_at or time.monotonic()))).upper())
        self.after(1000, self.tick)

