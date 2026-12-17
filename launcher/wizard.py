"""First-run setup: game, components, mods, profile, play mode, test and save.

Nothing is installed or saved until the player clicks for it. The draft lives
on the app, so switching the language keeps what was typed.
"""

import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

import i18n
import mods
import profiles
import session
import setup_checks
import theme
import windows
from i18n import t
from theme import C

STEPS = ("step_game", "step_components", "step_mods", "step_profile", "step_mode", "step_test")


def draft_from(app):
    store, profile = app.store, app.profile or {}
    game = store.get("game") or str(windows.steam_game() or "")
    names = dict(profile.get("names") or {})
    return {
        "step": 0,
        "pid": store.get("active") if profile else None,
        "game": game,
        "name": profile.get("name", ""),
        "language": store.get("language") or i18n.language(),
        "mode": profile.get("mode", "host"),
        "ip": profile.get("ip", "127.0.0.1"),
        "p1": names.get("p1", ""),
        "p2": names.get("p2", ""),
        "luna_url": profile.get("luna_url", ""),
        "server": dict(profile.get("server") or {"user": "p1"}),
        "shortcut": True,
        "install": True,
        "tested": None,
    }


class Wizard(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=C["bg"])
        self.app = app
        if getattr(app, "draft", None) is None:
            app.draft = draft_from(app)
        self.d = app.draft
        self.vars = {}
        wrap = tk.Frame(self, bg=C["bg"])
        wrap.pack(fill="both", expand=True, padx=26, pady=(18, 16))
        self.bar = theme.steps(wrap, len(STEPS), self.d["step"])
        self.bar.pack(fill="x", pady=(0, 10))
        self.kicker = theme.label(wrap, "", "kicker")
        self.kicker.pack(anchor="w")
        self.head = theme.label(wrap, "", "big")
        self.head.pack(anchor="w", pady=(2, 10))
        self.body = tk.Frame(wrap, bg=C["bg"])
        self.body.pack(fill="both", expand=True)
        foot = tk.Frame(wrap, bg=C["bg"])
        foot.pack(fill="x", pady=(10, 0))
        self.back = theme.Button(foot, t("back"), self.go_back, kind="ghost")
        self.back.pack(side="left")
        self.next = theme.Button(foot, t("next"), self.go_next, kind="primary")
        self.next.pack(side="right")
        self.skip = theme.Button(foot, t("skip"), self.go_skip, kind="ghost")
        self.render()

    # --- navigation ------------------------------------------------------
    def render(self):
        for child in self.body.winfo_children():
            child.destroy()
        step = self.d["step"]
        self.bar.destroy()
        self.bar = theme.steps(self.kicker.master, len(STEPS), step)
        self.bar.pack(fill="x", pady=(0, 10), before=self.kicker)
        self.kicker.configure(text=t("wiz_step", n=step + 1, total=len(STEPS), name=t(STEPS[step])).upper())
        self.back.set(step > 0)
        self.skip.pack_forget()
        self.next.set(True, t("wiz_save") if step == len(STEPS) - 1 else t("next"))
        getattr(self, "step_" + STEPS[step][5:])()

    def go_back(self):
        self.collect()
        self.d["step"] = max(0, self.d["step"] - 1)
        self.render()

    def go_skip(self):
        self.d["step"] += 1
        self.render()

    def go_next(self):
        self.collect()
        step = STEPS[self.d["step"]]
        check = getattr(self, "leave_" + step[5:], None)
        if check and not check():
            return
        if self.d["step"] == len(STEPS) - 1:
            return
        self.d["step"] += 1
        self.render()

    def collect(self):
        for key, var in self.vars.items():
            value = var.get()
            if key.startswith("server."):
                self.d["server"][key[7:]] = value.strip() if isinstance(value, str) else value
            else:
                self.d[key] = value.strip() if isinstance(value, str) else value

    def var(self, key, value, kind=tk.StringVar):
        v = kind(value=value)
        self.vars[key] = v
        return v

    def field(self, parent, caption, key, value, width=40, secret=False):
        theme.label(parent, caption, "faint").pack(anchor="w", pady=(6, 2))
        entry = ttk.Entry(parent, textvariable=self.var(key, value), width=width,
                          show="•" if secret else "")
        entry.pack(fill="x")
        return entry

    # --- 1 game ------------------------------------------------------------
    def step_game(self):
        self.vars = {}
        self.head.configure(text=t("wiz_game_head"))
        theme.label(self.body, t("wiz_game_hint"), "dim", wrap=700).pack(anchor="w")
        row = tk.Frame(self.body, bg=C["bg"])
        row.pack(fill="x", pady=(12, 8))
        var = self.var("game", self.d["game"])
        ttk.Entry(row, textvariable=var).pack(side="left", fill="x", expand=True)
        theme.Button(row, t("browse"), self.browse).pack(side="left", padx=(8, 0))
        self.found = tk.Frame(self.body, bg=C["bg"])
        self.found.pack(fill="x")
        var.trace_add("write", lambda *_: self.paint_found())
        self.paint_found()

    def browse(self):
        path = filedialog.askdirectory(parent=self.app.root, title="KSP_x64.exe + GameData")
        if path:
            self.vars["game"].set(str(Path(path)))

    def paint_found(self):
        for child in self.found.winfo_children():
            child.destroy()
        game = self.vars["game"].get().strip()
        if setup_checks.valid_game(game):
            version = setup_checks.ksp_version(game)
            state = setup_checks.ksp_state(version, self.app.manifest)
            level = {"ok": "ok", "untested": "warn", "unknown": "warn"}.get(state, "bad")
            theme.check_line(self.found, "ok", t("wiz_game_found", version=version or "?")).pack(anchor="w")
            key = "check_ksp_" + state
            theme.check_line(self.found, level, t(key, version=version or "?")).pack(anchor="w")
            self.next.set(True)
        else:
            if game:
                theme.check_line(self.found, "bad", t("wiz_game_invalid")).pack(anchor="w")
            self.next.set(False)

    def leave_game(self):
        if not setup_checks.valid_game(self.d["game"]):
            return False
        self.d["game"] = str(Path(self.d["game"]))
        return True

    # --- 2 components ------------------------------------------------------
    def telemachus(self):
        rows, _ = setup_checks.scan_mods(self.d["game"], self.app.manifest)
        return next(r for r in rows if r["id"] == "telemachus")

    def step_components(self):
        self.vars = {}
        self.head.configure(text=t("wiz_comp_head"))
        game = Path(self.d["game"])
        self.running = ksp_running(game)
        outer, box = theme.card(self.body)
        outer.pack(fill="x")
        for key, level, params in setup_checks.readiness(game, self.app.manifest, running=self.running):
            if key == "check_ksp_running":
                level = "warn"
            theme.check_line(box, level, t(key, **params)).pack(anchor="w", pady=1)
        row = self.telemachus()
        comp = next(c for c in self.app.manifest["components"] if c["id"] == "telemachus")
        outer, box = theme.card(self.body)
        outer.pack(fill="x", pady=(10, 0))
        if row["state"] == "ok":
            theme.check_line(box, "ok", t("wiz_comp_nothing")).pack(anchor="w")
            return
        theme.label(box, t("wiz_comp_todo"), "kicker").pack(anchor="w", pady=(0, 6))
        text = (t("wiz_comp_install", name=comp["name"], version=comp["version"], folder=comp["folder"])
                if row["state"] == "missing"
                else t("wiz_comp_replace", name=comp["name"], version=comp["version"]))
        ttk.Checkbutton(box, text=text, variable=self.var("install", self.d["install"], tk.BooleanVar)).pack(anchor="w")
        theme.label(box, "sha256 " + comp["archive_sha256"][:12] + "…", "mono", fg=C["faint"]).pack(anchor="w", padx=(22, 0))
        theme.label(box, t("wiz_comp_note"), "faint", wrap=680).pack(anchor="w", pady=(6, 0))
        if self.running:
            theme.check_line(box, "warn", t("wiz_comp_running")).pack(anchor="w", pady=(6, 0))
        self.next.set(True, t("install_next"))
        self.skip.pack(side="right", padx=(0, 8))

    def leave_components(self):
        row = self.telemachus()
        if row["state"] == "ok" or not self.d.get("install"):
            return True
        if ksp_running(Path(self.d["game"])):
            theme.info(self.app.root, "PATO", t("wiz_comp_running"), "warn")
            return False
        archive = mods.bundled_archive()
        if not archive.is_file():
            theme.info(self.app.root, "PATO", t("wiz_comp_no_archive", archive=archive.name), "bad")
            return False
        game = Path(self.d["game"])
        try:
            if row["state"] == "missing":
                port, saved = mods.install_mod(game, archive), None
            else:
                comp = next(c for c in self.app.manifest["components"] if c["id"] == "telemachus")
                if not theme.ask(self.app.root, "PATO", t("confirm_replace", folder=comp["folder"],
                                 version=comp["version"], backup=mods.backup_root(game))):
                    return False
                if ksp_running(game):
                    theme.info(self.app.root, "PATO", t("wiz_comp_running"), "warn")
                    return False
                port, saved = mods.replace_mod(game, archive)
        except Exception as exc:
            theme.info(self.app.root, "PATO", i18n.message(exc), "bad")
            return False
        text = t("done_install", name="Telemachus", version=mods.ARCHIVE[11:-4], port=port)
        if saved:
            text += "\n" + t("done_backup", path=saved)
        theme.info(self.app.root, "PATO", text, "ok")
        return True

    # --- 3 mods --------------------------------------------------------------
    def step_mods(self):
        self.vars = {}
        self.head.configure(text=t("wiz_mods_head"))
        mods_table(self.body, self.app, self.d["game"]).pack(fill="both", expand=True)
        theme.label(self.body, t("wiz_mods_note"), "faint", wrap=700).pack(anchor="w", pady=(6, 0))

    # --- 4 profile -----------------------------------------------------------
    def step_profile(self):
        self.vars = {}
        self.head.configure(text=t("wiz_profile_head"))
        form = tk.Frame(self.body, bg=C["bg"])
        form.pack(fill="x")
        entry = self.field(form, t("profile_name"), "name", self.d["name"], width=36)
        entry.focus_set()
        theme.label(form, t("language"), "faint").pack(anchor="w", pady=(12, 2))
        row = tk.Frame(form, bg=C["bg"])
        row.pack(anchor="w")
        lang = self.var("language", self.d["language"])
        for code, caption in (("pl", "Polski"), ("en", "English")):
            ttk.Radiobutton(row, text=caption, value=code, variable=lang, style="Bg.TRadiobutton",
                            command=self.switch_language).pack(side="left", padx=(0, 14))

    def switch_language(self):
        self.collect()
        if self.d["language"] != i18n.language():
            self.app.store["language"] = self.d["language"]
            i18n.set_language(self.d["language"])
            self.app.build()

    def leave_profile(self):
        if not self.d["name"]:
            self.d["name"] = "PATO"
        return True

    # --- 5 mode --------------------------------------------------------------
    def step_mode(self):
        self.vars = {}
        self.head.configure(text=t("wiz_mode_head"))
        cards = tk.Frame(self.body, bg=C["bg"])
        cards.pack(fill="x")
        mode = self.var("mode", self.d["mode"])
        self.cards = {}
        for i, key in enumerate(profiles.MODES):
            cards.columnconfigure(i, weight=1, uniform="m")
            outer = tk.Frame(cards, bg=C["panel"], highlightthickness=2, cursor="hand2",
                             highlightbackground=C["line2"], takefocus=1)
            outer.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 8, 0))
            inner = tk.Frame(outer, bg=C["panel"])
            inner.pack(fill="both", expand=True, padx=10, pady=8)
            theme.label(inner, t("mode_" + key), "head").pack(anchor="w")
            theme.label(inner, t("mode_" + key + "_desc"), "dim", wrap=190).pack(anchor="w")
            for widget in (outer, inner, *inner.winfo_children()):
                widget.bind("<Button-1>", lambda e, k=key: self.pick_mode(k))
            outer.bind("<Return>", lambda e, k=key: self.pick_mode(k))
            outer.bind("<space>", lambda e, k=key: self.pick_mode(k))
            self.cards[key] = outer
        self.form = tk.Frame(self.body, bg=C["bg"])
        self.form.pack(fill="both", expand=True, pady=(12, 0))
        self.pick_mode(mode.get())

    def pick_mode(self, key):
        self.collect()
        self.vars = {"mode": self.vars["mode"]}
        self.vars["mode"].set(key)
        self.d["mode"] = key
        for k, card in self.cards.items():
            card.configure(highlightbackground=C["brand"] if k == key else C["line2"])
        for child in self.form.winfo_children():
            child.destroy()
        outer, box = theme.card(self.form)
        outer.pack(fill="x")
        if key == "host":
            self.ips = session.local_ips(windows.adapter_ips())
            labels = [t("net_local"), *[t("net_lan", ip=ip) for ip in self.ips[1:]]]
            theme.label(box, t("host_network"), "faint").pack(anchor="w")
            self.net = ttk.Combobox(box, values=labels, state="readonly", width=34)
            self.net.current(self.ips.index(self.d["ip"]) if self.d["ip"] in self.ips else 0)
            self.net.pack(anchor="w")
            names = tk.Frame(box, bg=C["panel"])
            names.pack(fill="x", pady=(6, 0))
            for col, seat in enumerate(("p1", "p2")):
                names.columnconfigure(col, weight=1)
                cell = tk.Frame(names, bg=C["panel"])
                cell.grid(row=0, column=col, sticky="ew", padx=(0, 10))
                default = self.d["name"] if seat == "p1" else ""
                self.field(cell, t("seat_" + seat), seat, self.d[seat] or default, width=22)
            self.field(box, t("luna_url"), "luna_url", self.d["luna_url"])
        elif key == "join":
            theme.label(box, t("join_note"), "dim", wrap=680).pack(anchor="w")
        else:
            server = self.d["server"]
            self.field(box, t("server_url"), "server.url", server.get("url", ""))
            row = tk.Frame(box, bg=C["panel"])
            row.pack(fill="x")
            for col in range(3):
                row.columnconfigure(col, weight=1)
            cell = tk.Frame(row, bg=C["panel"])
            cell.grid(row=0, column=0, sticky="ew", padx=(0, 10))
            theme.label(cell, t("server_player"), "faint").pack(anchor="w", pady=(6, 2))
            ttk.Combobox(cell, values=("p1", "p2"), state="readonly", width=6,
                         textvariable=self.var("server.user", server.get("user", "p1"))).pack(anchor="w")
            cell = tk.Frame(row, bg=C["panel"])
            cell.grid(row=0, column=1, sticky="ew", padx=(0, 10))
            self.field(cell, t("server_view"), "server.view", server.get("view", ""), width=20, secret=True)
            cell = tk.Frame(row, bg=C["panel"])
            cell.grid(row=0, column=2, sticky="ew")
            self.field(cell, t("server_ingest"), "server.ingest", server.get("ingest", ""), width=20, secret=True)

    def leave_mode(self):
        if self.d["mode"] == "host":
            self.d["ip"] = self.ips[self.net.current()]
        if self.d["mode"] == "server":
            try:
                profiles.server_config(self.d["server"])
            except ValueError as exc:
                theme.info(self.app.root, "PATO", t("err_" + str(exc)), "bad")
                return False
        self.d["tested"] = None
        return True

    # --- 6 test and save -------------------------------------------------------
    def step_test(self):
        self.vars = {}
        self.head.configure(text=t("wiz_test_head"))
        outer, self.results = theme.card(self.body)
        outer.pack(fill="x")
        row = tk.Frame(self.body, bg=C["bg"])
        row.pack(fill="x", pady=(10, 0))
        self.test_btn = theme.Button(row, t("test_run"), self.run_test)
        self.test_btn.pack(side="left")
        ttk.Checkbutton(self.body, text=t("wiz_shortcut"), style="Bg.TCheckbutton",
                        variable=self.var("shortcut", self.d["shortcut"], tk.BooleanVar)).pack(anchor="w", pady=(10, 0))
        theme.label(self.body, t("wiz_saved_note"), "faint").pack(anchor="w", pady=(4, 0))
        self.paint_results()
        if self.d["tested"] is None and self.d["mode"] != "join":
            self.run_test()

    def paint_results(self):
        for child in self.results.winfo_children():
            child.destroy()
        endpoint = setup_checks.telemetry_endpoint(self.d["game"])
        if endpoint:
            theme.check_line(self.results, "ok" if endpoint[0] == "127.0.0.1" else "warn",
                             t("test_mod_ok", port=endpoint[1])).pack(anchor="w", pady=1)
        else:
            theme.check_line(self.results, "warn", t("test_mod_missing")).pack(anchor="w", pady=1)
        tested = self.d["tested"]
        if self.d["mode"] == "join":
            theme.check_line(self.results, "info", t("test_join_skip"), wrap=660).pack(anchor="w", pady=1)
        elif tested == "running":
            theme.check_line(self.results, "warn", t("test_running")).pack(anchor="w", pady=1)
        elif tested:
            ok, text = tested
            theme.check_line(self.results, "ok" if ok else "bad", text, wrap=660).pack(anchor="w", pady=1)
        theme.check_line(self.results, "info", t("test_telemetry_later")).pack(anchor="w", pady=1)

    def run_test(self):
        if self.d["mode"] == "join" or self.d["tested"] == "running":
            return
        self.d["tested"] = "running"
        self.paint_results()
        result = {}
        draft = dict(self.d)

        def work():
            try:
                result["value"] = (True, test_connection(self.app, draft))
            except Exception as exc:
                result["value"] = (False, t("test_fail", error=i18n.message(exc) or type(exc).__name__))

        threading.Thread(target=work, daemon=True).start()

        def wait():
            if "value" not in result:
                self.after(150, wait)
                return
            self.d["tested"] = result["value"]
            if self.winfo_exists():
                self.paint_results()

        self.after(150, wait)

    def leave_test(self):
        if self.d["tested"] == "running":
            return False
        save_draft(self.app, self.d)
        if self.d.get("shortcut"):
            try:
                windows.shortcut()
            except Exception:
                pass  # Only the extracted PATO.exe can make one; a dev run cannot.
        self.app.draft = None
        self.app.finish_wizard()
        return False


def ksp_running(game):
    """True when KSP runs, or when that cannot be told: then GameData is left alone."""
    try:
        return windows.running_game(game)
    except Exception:
        return True


def test_connection(app, d):
    """Host: start the real HTTPS service briefly. Server: ask it. Runs off the UI thread."""
    if d["mode"] == "server":
        cfg = profiles.server_config(d["server"])
        players = probe(cfg)
        return t("test_server_ok", players=players)
    store = app.store
    identity = session.credentials(store, d["ip"])
    keys = store["keys"]
    pairing = session.Pairing(session.player_config(identity, keys, "p2"))
    hosted = {"keys": keys, "names": {"p1": d["p1"] or d["name"], "p2": d["p2"]}, "luna_url": None}
    service = session.host_service(hosted, identity, app.folder, pairing)
    try:
        players = probe(session.player_config(identity, keys, "p1"))
    finally:
        service.close()
    return t("test_host_ok", players=players)


def probe(cfg):
    session.check_connection(cfg)
    with session.httpx.Client(verify=session.client_trust(cfg), trust_env=False, timeout=10) as client:
        data = client.get(session.address(cfg) + "/api/v1/live", auth=(cfg["user"], cfg["view"])).json()
    players = data.get("players") or {}
    names = []
    for key, value in players.items():
        names.append(value.get("name", key) if isinstance(value, dict) else key)
    return ", ".join(str(n) for n in names) or "—"


def save_draft(app, d):
    store = app.store
    pid = d.get("pid") if d.get("pid") in store.get("profiles", {}) else None
    profile = store["profiles"][pid] if pid else profiles.new_profile(d["name"], d["mode"])
    profile.update(name=(d["name"] or "PATO")[:28], mode=d["mode"])
    if d["mode"] == "host":
        profile.update(
            ip=d["ip"],
            names={"p1": (d["p1"] or d["name"] or t("seat_p1"))[:28], "p2": (d["p2"] or t("seat_p2"))[:28]},
            luna_url=d["luna_url"],
        )
    elif d["mode"] == "server":
        profile["server"] = profiles.server_config(d["server"])
    if pid:
        store["active"] = pid
    else:
        profiles.add(store, profile)
    store.update(game=d["game"], language=d["language"])


def mods_table(parent, app, game):
    """Components, unsupported mods and other mods, as in the wizard and Manage."""
    frame = tk.Frame(parent, bg=C["bg"])
    box, tree = theme.table(frame, [("mod", t("col_mod"), 240, True), ("version", t("col_version"), 80, False),
                                    ("approved", t("col_approved"), 90, False), ("role", t("col_role"), 110, False),
                                    ("state", t("col_state"), 220, True)], height=7)
    box.pack(fill="both", expand=True)
    frame.tree = tree
    frame.rows = []
    if not setup_checks.valid_game(game):
        return frame
    rows, others = setup_checks.scan_mods(game, app.manifest)
    frame.rows = rows
    for row in rows:
        tag = {"ok": "ok", "present": "ok", "missing": "faint", "incomplete": "bad",
               "unverified": "warn", "conflict": "bad"}[row["state"]]
        tree.insert("", "end", iid=row["id"], tags=(tag,), values=(
            row["name"], row["version"] or "—", row["approved"] or "—",
            t("role_" + row["role"]), t("state_" + row["state"])))
    if others:
        tree.insert("", "end", iid="others", tags=("faint",),
                    values=(t("mods_others", count=len(others)), "", "", "", ""))
    return frame
