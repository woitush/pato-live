"""Settings: profiles, connection, backup, language and shortcut."""

import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

import i18n
import profiles
import session
import setup_checks
import theme
import windows
from app import mode_text, when
from i18n import t
from theme import C


class Settings(tk.Frame):
    def __init__(self, parent, app, tab="profiles"):
        super().__init__(parent, bg=C["bg"])
        self.app = app
        wrap = tk.Frame(self, bg=C["bg"])
        wrap.pack(fill="both", expand=True, padx=22, pady=(14, 16))
        self.tabs = theme.Tabs(wrap, [("profiles", t("tab_profiles")), ("connection", t("tab_connection")),
                                      ("backup", t("tab_backup")), ("language", t("tab_language"))],
                               self.open, tab)
        self.tabs.pack(fill="x")
        self.body = tk.Frame(wrap, bg=C["bg"])
        self.body.pack(fill="both", expand=True, pady=(12, 0))
        self.open(tab)

    def open(self, key):
        for child in self.body.winfo_children():
            child.destroy()
        self.tabs.select(key, notify=False)
        getattr(self, "tab_" + key)()

    @property
    def idle(self):
        return not (self.app.ctl.running or self.app.ctl.busy)

    # --- profiles ------------------------------------------------------------
    def tab_profiles(self):
        box, tree = theme.table(self.body, [("on", "", 30, False), ("name", t("col_profile"), 200, True),
                                            ("mode", t("col_mode"), 260, True), ("last", t("col_last"), 120, False)],
                                height=7)
        box.pack(fill="both", expand=True)
        active = self.app.store.get("active")
        for pid, profile in profiles.ordered(self.app.store):
            tree.insert("", "end", iid=pid, tags=("brand",) if pid == active else (),
                        values=("●" if pid == active else "○", profile["name"], mode_text(profile),
                                when(profile.get("last_used"))))
        if active in self.app.store["profiles"]:
            tree.selection_set(active)
        self.tree = tree
        row = tk.Frame(self.body, bg=C["bg"])
        row.pack(fill="x", pady=(10, 0))
        for text, command, kind in ((t("prof_use"), self.use, "accent"), (t("prof_new"), self.new, "normal"),
                                    (t("prof_rename"), self.rename, "normal"), (t("prof_delete"), self.delete, "ghost")):
            b = theme.Button(row, text, command, kind=kind)
            b.pack(side="left", padx=(0, 8))
            b.set(self.idle or command == self.rename)
        wiz = theme.Button(row, t("rerun_wizard"), self.app.rerun_wizard, kind="ghost")
        wiz.pack(side="right")
        wiz.set(self.idle)
        theme.label(self.body, t("prof_note"), "faint").pack(anchor="w", pady=(8, 0))

    def chosen(self):
        sel = self.tree.selection()
        return sel[0] if sel else None

    def use(self):
        pid = self.chosen()
        if pid and self.idle:
            self.app.store["active"] = pid
            self.app.save()
            self.app.show("play")

    def new(self):
        name = theme.prompt(self.app.root, t("prof_new"), t("prof_new_prompt"))
        if not name:
            return
        base = self.app.profile or {}
        profile = profiles.new_profile(name, base.get("mode", "host"))
        profiles.add(self.app.store, profile)
        self.app.save()
        self.open("connection")

    def rename(self):
        pid = self.chosen()
        if not pid:
            return
        profile = self.app.store["profiles"][pid]
        name = theme.prompt(self.app.root, t("prof_rename"), t("prof_rename_prompt"), profile["name"])
        if name and name.strip():
            profile["name"] = name.strip()[:28]
            self.app.save()
            self.open("profiles")

    def delete(self):
        pid = self.chosen()
        if not pid or not self.idle:
            return
        profile = self.app.store["profiles"][pid]
        if theme.ask(self.app.root, t("prof_delete"), t("prof_delete_confirm", name=profile["name"])):
            profiles.remove(self.app.store, pid)
            self.app.save()
            self.open("profiles")

    # --- connection ----------------------------------------------------------
    def tab_connection(self):
        profile = self.app.profile
        theme.label(self.body, t("game_folder"), "faint").pack(anchor="w")
        row = tk.Frame(self.body, bg=C["bg"])
        row.pack(fill="x")
        self.game = tk.StringVar(value=self.app.store.get("game", ""))
        ttk.Entry(row, textvariable=self.game).pack(side="left", fill="x", expand=True)
        theme.Button(row, t("browse"), self.browse).pack(side="left", padx=(8, 0))
        if not profile:
            theme.label(self.body, t("no_profile"), "dim").pack(anchor="w", pady=8)
            return
        theme.label(self.body, t("active_profile", name=profile["name"]), "kicker").pack(anchor="w", pady=(12, 4))
        modes = tk.Frame(self.body, bg=C["bg"])
        modes.pack(anchor="w")
        self.mode = tk.StringVar(value=profile["mode"])
        for key in profiles.MODES:
            ttk.Radiobutton(modes, text=t("mode_" + key), value=key, variable=self.mode, style="Bg.TRadiobutton",
                            command=self.paint_mode).pack(side="left", padx=(0, 14))
        outer, self.form = theme.card(self.body)
        outer.pack(fill="x", pady=(8, 0))
        row = tk.Frame(self.body, bg=C["bg"])
        row.pack(fill="x", pady=(10, 0))
        self.save_btn = theme.Button(row, t("save"), self.save_connection, kind="accent")
        self.save_btn.pack(side="left")
        self.test_btn = theme.Button(row, t("conn_test"), self.test_connection)
        self.test_btn.pack(side="left", padx=8)
        self.result = theme.label(row, "", "dim", wrap=420)
        self.result.pack(side="left", padx=6)
        if not self.idle:
            self.save_btn.set(False)
            self.test_btn.set(False)
            self.result.configure(text=t("conn_locked"))
        self.paint_mode()

    def browse(self):
        path = filedialog.askdirectory(parent=self.app.root, title="KSP_x64.exe + GameData")
        if path:
            self.game.set(str(Path(path)))

    def entry(self, parent, caption, value, secret=False, width=30):
        theme.label(parent, caption, "faint").pack(anchor="w", pady=(6, 2))
        var = tk.StringVar(value=value)
        ttk.Entry(parent, textvariable=var, width=width, show="•" if secret else "").pack(fill="x")
        return var

    def paint_mode(self):
        for child in self.form.winfo_children():
            child.destroy()
        profile, mode = self.app.profile, self.mode.get()
        self.fields = {}
        if mode == "host":
            self.ips = session.local_ips(windows.adapter_ips())
            theme.label(self.form, t("host_network"), "faint").pack(anchor="w")
            self.net = ttk.Combobox(self.form, state="readonly", width=34,
                                    values=[t("net_local"), *[t("net_lan", ip=ip) for ip in self.ips[1:]]])
            ip = profile.get("ip", "127.0.0.1")
            self.net.current(self.ips.index(ip) if ip in self.ips else 0)
            self.net.pack(anchor="w")
            names = profile.get("names") or {}
            row = tk.Frame(self.form, bg=C["panel"])
            row.pack(fill="x")
            for col, seat in enumerate(("p1", "p2")):
                row.columnconfigure(col, weight=1)
                cell = tk.Frame(row, bg=C["panel"])
                cell.grid(row=0, column=col, sticky="ew", padx=(0, 10))
                self.fields[seat] = self.entry(cell, t("seat_" + seat), names.get(seat, ""), width=20)
            self.fields["luna_url"] = self.entry(self.form, t("luna_url"), profile.get("luna_url", ""))
        elif mode == "join":
            saved = profile.get("guest") if profile.get("last_join") != "internet" else None
            theme.label(self.form, t("conn_join_saved", ip=saved["ip"]) if saved else t("conn_join_none"),
                        "dim").pack(anchor="w")
            theme.label(self.form, t("join_note"), "faint", wrap=560).pack(anchor="w", pady=(4, 6))
            forget = theme.Button(self.form, t("conn_forget"), self.forget, kind="ghost")
            forget.pack(anchor="w")
            forget.set(bool(profile.get("guest")) and self.idle)
        else:
            server = profile.get("server") or {}
            self.fields["url"] = self.entry(self.form, t("server_url"), server.get("url", ""))
            row = tk.Frame(self.form, bg=C["panel"])
            row.pack(fill="x")
            cell = tk.Frame(row, bg=C["panel"])
            cell.pack(side="left", padx=(0, 10))
            theme.label(cell, t("server_player"), "faint").pack(anchor="w", pady=(6, 2))
            self.fields["user"] = tk.StringVar(value=server.get("user", "p1"))
            ttk.Combobox(cell, values=("p1", "p2"), state="readonly", width=6,
                         textvariable=self.fields["user"]).pack(anchor="w")
            for key, caption in (("view", t("server_view")), ("ingest", t("server_ingest"))):
                cell = tk.Frame(row, bg=C["panel"])
                cell.pack(side="left", fill="x", expand=True, padx=(0, 10))
                self.fields[key] = self.entry(cell, caption, server.get(key, ""), secret=True, width=20)

    def forget(self):
        profile = self.app.profile
        profile.pop("guest", None)
        profile.pop("last_join", None)
        self.app.save()
        self.paint_mode()

    def apply(self):
        """Copy the form into the active profile. Returns an error text or None."""
        game = self.game.get().strip()
        if game and not setup_checks.valid_game(game):
            return t("wiz_game_invalid")
        profile, mode = self.app.profile, self.mode.get()
        if mode == "host":
            profile["ip"] = self.ips[self.net.current()]
            profile["names"] = {seat: self.fields[seat].get().strip()[:28] or t("seat_" + seat)
                                for seat in ("p1", "p2")}
            profile["luna_url"] = self.fields["luna_url"].get().strip()
        elif mode == "server":
            try:
                profile["server"] = profiles.server_config({k: v.get() for k, v in self.fields.items()})
            except ValueError as exc:
                return t("err_" + str(exc))
        profile["mode"] = mode
        if game:
            self.app.store["game"] = str(Path(game))
        self.app.save()
        return None

    def save_connection(self):
        if not self.idle:
            return
        error = self.apply()
        self.result.configure(text=error or t("saved"), fg=C["alert"] if error else C["ok"])

    def test_connection(self):
        if not self.idle:
            return
        error = self.apply()
        if error:
            self.result.configure(text=error, fg=C["alert"])
            return
        import wizard

        profile = self.app.profile
        draft = {"mode": profile["mode"], "ip": profile.get("ip", "127.0.0.1"),
                 "server": dict(profile.get("server") or {}), "name": profile["name"],
                 "p1": (profile.get("names") or {}).get("p1", ""), "p2": (profile.get("names") or {}).get("p2", "")}
        if draft["mode"] == "join":
            saved = profile.get("guest") if profile.get("last_join") != "internet" else None
            if not saved:
                self.result.configure(text=t("test_join_skip"), fg=C["dim"])
                return
        self.result.configure(text=t("test_running"), fg=C["dim"])
        self.test_btn.set(False)
        self.app.ctl.busy = True  # Start waits until the test frees port 18940.
        result = {}

        def work():
            try:
                if draft["mode"] == "join":
                    session.check_connection(saved)
                    result["v"] = (True, t("conn_ok"))
                else:
                    result["v"] = (True, wizard.test_connection(self.app, draft))
            except Exception as exc:
                result["v"] = (False, t("test_fail", error=i18n.message(exc) or type(exc).__name__))
            finally:
                # Freed here, not in a callback of this screen, which may be gone by now.
                self.app.ctl.busy = False

        threading.Thread(target=work, daemon=True).start()
        result_label, button = self.result, self.test_btn

        def wait():
            if "v" not in result:
                self.app.root.after(150, wait)
                return
            if result_label.winfo_exists():
                ok, text = result["v"]
                result_label.configure(text=text, fg=C["ok"] if ok else C["alert"])
                button.set(self.idle)
            if self.app.screen is not None and hasattr(self.app.screen, "refresh"):
                self.app.screen.refresh()

        self.app.root.after(150, wait)

    # --- backup --------------------------------------------------------------
    def tab_backup(self):
        theme.label(self.body, t("bk_desc"), "dim", wrap=600).pack(anchor="w")
        row = tk.Frame(self.body, bg=C["bg"])
        row.pack(fill="x", pady=(12, 0))
        theme.Button(row, t("bk_export"), self.export).pack(side="left")
        restore = theme.Button(row, t("bk_restore"), self.restore)
        restore.pack(side="left", padx=8)
        restore.set(self.idle)
        self.done = theme.label(self.body, "", "dim", wrap=600)
        self.done.pack(anchor="w", pady=(10, 0))
        theme.label(self.body, t("bk_auto"), "faint", wrap=600).pack(anchor="w", pady=(10, 0))

    def export(self):
        name = time.strftime("PATO-launcher-%Y%m%d.patobak")
        path = filedialog.asksaveasfilename(parent=self.app.root, initialfile=name, defaultextension=".patobak",
                                            filetypes=[("PATO backup", "*.patobak")])
        if not path:
            return
        self.app.save()
        windows.export_profile(self.app.folder, Path(path))
        self.done.configure(text=t("bk_saved", path=path), fg=C["ok"])

    def restore(self):
        if not self.idle:
            return
        path = filedialog.askopenfilename(parent=self.app.root, filetypes=[("PATO backup", "*.patobak"),
                                                                            ("*", "*")])
        if not path:
            return
        try:
            data = windows.read_backup(Path(path))
            store = profiles.migrate(data)
            profiles.check(store)
        except Exception:
            self.done.configure(text=t("bk_invalid"), fg=C["alert"])
            return
        if not theme.ask(self.app.root, t("bk_restore"), t("bk_confirm")):
            return
        current = self.app.folder / "launcher.dat"
        if current.exists():
            keep = time.strftime("launcher.before-restore-%Y%m%d-%H%M%S.dat")
            (self.app.folder / keep).write_bytes(current.read_bytes())
        self.app.store.clear()
        self.app.store.update(store)
        self.app.save()
        i18n.set_language(self.app.store.get("language"))
        self.app.build("settings")
        theme.info(self.app.root, "PATO", t("bk_restored"), "ok")

    # --- language --------------------------------------------------------------
    def tab_language(self):
        theme.label(self.body, t("language"), "faint").pack(anchor="w")
        row = tk.Frame(self.body, bg=C["bg"])
        row.pack(anchor="w", pady=(2, 12))
        current = self.app.store.get("language") or ""
        var = tk.StringVar(value=current)
        for code, caption in (("pl", "Polski"), ("en", "English"), ("", t("lang_auto"))):
            ttk.Radiobutton(row, text=caption, value=code, variable=var, style="Bg.TRadiobutton",
                            command=lambda: self.app.set_language(var.get() or None)).pack(side="left", padx=(0, 14))
        theme.label(self.body, t("shortcut"), "faint").pack(anchor="w")
        row = tk.Frame(self.body, bg=C["bg"])
        row.pack(fill="x", pady=(2, 0))
        note = theme.label(self.body, "", "dim", wrap=600)

        def make():
            try:
                windows.shortcut()
                note.configure(text=t("shortcut_done"), fg=C["ok"])
            except Exception as exc:
                note.configure(text=i18n.message(exc), fg=C["alert"])

        theme.Button(row, t("shortcut"), make).pack(side="left")
        note.pack(anchor="w", pady=(8, 0))

