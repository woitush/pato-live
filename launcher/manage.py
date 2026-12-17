"""Manage: components and mods, updates, repair, diagnostics.

Changes to GameData happen only on a click, never during a session or while
KSP runs, and only with the pinned archive whose SHA-256 matches.
"""

import os
import socket
import threading
import time
import tkinter as tk

import i18n
import mods
import session
import setup_checks
import theme
import windows
from i18n import t
from pato import __version__
from theme import C
from wizard import mods_table


class Manage(tk.Frame):
    def __init__(self, parent, app, tab="components"):
        super().__init__(parent, bg=C["bg"])
        self.app = app
        wrap = tk.Frame(self, bg=C["bg"])
        wrap.pack(fill="both", expand=True, padx=22, pady=(14, 16))
        self.tabs = theme.Tabs(wrap, [("components", t("tab_components")), ("updates", t("tab_updates")),
                                      ("repair", t("tab_repair")), ("diag", t("tab_diag"))],
                               self.open, tab)
        self.tabs.pack(fill="x")
        self.body = tk.Frame(wrap, bg=C["bg"])
        self.body.pack(fill="both", expand=True, pady=(12, 0))
        self.open(tab)

    def open(self, key):
        for child in self.body.winfo_children():
            child.destroy()
        getattr(self, "tab_" + key)()

    # --- guards ------------------------------------------------------------
    def locked(self):
        """True (and says why) when GameData must not change now."""
        game = self.app.game
        busy = self.app.ctl.running or self.app.ctl.busy
        try:
            busy = busy or windows.running_game(game)
        except Exception:
            busy = True  # Unknown means do not touch GameData.
        if busy:
            theme.info(self.app.root, "PATO", t("blocked_running"), "warn")
        return busy

    def install(self, component):
        """Install or replace one approved component after consent."""
        game = self.app.game
        if not setup_checks.valid_game(game) or self.locked():
            return
        archive = mods.bundled_archive()
        if not archive.is_file():
            theme.info(self.app.root, "PATO", t("wiz_comp_no_archive", archive=archive.name), "bad")
            return
        target = game / "GameData" / component["folder"]
        backups = mods.backup_root(game)
        if target.exists():
            question = t("confirm_replace", folder=component["folder"], version=component["version"],
                         backup=backups)
        else:
            question = t("confirm_install", name=component["name"], version=component["version"])
        if not theme.ask(self.app.root, "PATO", question) or self.locked():
            return
        try:
            if target.exists():
                port, saved = mods.replace_mod(game, archive)
            else:
                port, saved = mods.install_mod(game, archive), None
        except Exception as exc:
            theme.info(self.app.root, "PATO", i18n.message(exc), "bad")
            return
        text = t("done_install", name=component["name"], version=component["version"], port=port)
        if saved:
            text += "\n" + t("done_backup", path=saved)
        theme.info(self.app.root, "PATO", text, "ok")

    def approved(self, cid):
        return next(c for c in self.app.manifest["components"] if c["id"] == cid)

    # --- components ----------------------------------------------------------
    def tab_components(self):
        table = mods_table(self.body, self.app, self.app.game)
        table.pack(fill="both", expand=True)
        row = tk.Frame(self.body, bg=C["bg"])
        row.pack(fill="x", pady=(10, 0))
        action = theme.Button(row, t("install"), lambda: None)
        action.pack(side="left")
        theme.Button(row, t("rescan"), lambda: self.open("components"), kind="ghost").pack(side="left", padx=8)
        theme.label(self.body, t("upd_note"), "faint", wrap=600).pack(anchor="w", pady=(8, 0))

        def selected(_event=None):
            sel = table.tree.selection()
            row = next((r for r in table.rows if sel and r["id"] == sel[0]), None)
            if row and row.get("installable") and row["state"] != "ok":
                comp = self.approved(row["id"])
                caption = t("install") if row["state"] == "missing" else t("update")
                action.set(True, caption)
                action.command = lambda: (self.install(comp), self.open("components"))
            else:
                action.set(False)

        table.tree.bind("<<TreeviewSelect>>", selected)
        pending = next((r for r in table.rows if r.get("installable") and r["state"] != "ok"), None)
        if pending:
            table.tree.selection_set(pending["id"])
        selected()

    # --- updates -------------------------------------------------------------
    def tab_updates(self):
        game = self.app.game
        rows = []
        if setup_checks.valid_game(game):
            rows = [r for r in setup_checks.scan_mods(game, self.app.manifest)[0]
                    if r.get("installable") and r["state"] != "ok"]
        outer, box = theme.card(self.body)
        outer.pack(fill="x")
        if not rows:
            theme.check_line(box, "ok", t("upd_none")).pack(anchor="w")
        for row in rows:
            line = tk.Frame(box, bg=C["panel"])
            line.pack(fill="x", pady=2)
            theme.check_line(line, "warn", t("upd_available", name=row["name"],
                                              installed=row["version"] or t("state_missing"),
                                              approved=row["approved"])).pack(side="left")
            comp = self.approved(row["id"])
            theme.Button(line, t("update") if row["state"] != "missing" else t("install"),
                         lambda c=comp: (self.install(c), self.open("updates"))).pack(side="right")
        theme.label(self.body, t("upd_note"), "faint", wrap=600).pack(anchor="w", pady=(10, 0))

    # --- repair --------------------------------------------------------------
    def problems(self):
        game = self.app.game
        if not setup_checks.valid_game(game):
            return [("game", t("repair_game"))]
        found = []
        row = setup_checks.component_state(game, self.approved("telemachus"))
        if row["state"] in ("incomplete", "unverified", "missing"):
            found.append(("files", t("repair_files")))
        endpoint = setup_checks.telemetry_endpoint(game)
        if endpoint and endpoint[0] != "127.0.0.1":
            found.append(("port", t("repair_port", host=endpoint[0])))
        return found

    def tab_repair(self):
        theme.label(self.body, t("repair_desc"), "dim", wrap=600).pack(anchor="w")
        outer, self.found = theme.card(self.body)
        outer.pack(fill="x", pady=(10, 0))
        row = tk.Frame(self.body, bg=C["bg"])
        row.pack(fill="x", pady=(10, 0))
        theme.Button(row, t("repair_check"), self.paint_problems).pack(side="left")
        self.fix = theme.Button(row, t("repair_fix"), self.repair, kind="accent")
        self.fix.pack(side="left", padx=8)
        self.paint_problems()

    def paint_problems(self):
        for child in self.found.winfo_children():
            child.destroy()
        found = self.problems()
        if not found:
            theme.check_line(self.found, "ok", t("repair_ok")).pack(anchor="w")
        for _, text in found:
            theme.check_line(self.found, "bad", text, wrap=560).pack(anchor="w", pady=1)
        self.fix.set(any(kind in ("files", "port") for kind, _ in found))

    def repair(self):
        kinds = {kind for kind, _ in self.problems()}
        if "files" in kinds:
            self.install(self.approved("telemachus"))
        elif "port" in kinds and not self.locked():
            try:
                port = windows.prepare_mod(
                    self.app.game, lambda msg: theme.ask(self.app.root, t("ask_title"), i18n.message(msg)), False)
            except Exception as exc:
                theme.info(self.app.root, "PATO", i18n.message(exc), "bad")
            else:
                if port:
                    theme.info(self.app.root, "PATO", t("repair_port_fixed", port=port), "ok")
        self.paint_problems()

    # --- diagnostics ---------------------------------------------------------
    def tab_diag(self):
        self.text = tk.Text(self.body, height=13, bg=C["panel"], fg=C["dim"], font=theme.F["mono"],
                            relief="flat", highlightthickness=1, highlightbackground=C["line"],
                            padx=10, pady=8, wrap="word")
        self.text.pack(fill="both", expand=True)
        row = tk.Frame(self.body, bg=C["bg"])
        row.pack(fill="x", pady=(10, 0))
        self.run_btn = theme.Button(row, t("diag_run"), self.run_tests)
        self.run_btn.pack(side="left")
        theme.Button(row, t("diag_copy"), self.copy).pack(side="left", padx=8)
        theme.Button(row, t("diag_folder"), lambda: os.startfile(self.app.folder), kind="ghost").pack(side="left")
        self.note = theme.label(self.body, t("diag_note"), "faint", wrap=600)
        self.note.pack(anchor="w", pady=(6, 0))
        self.show_report(self.report())

    def report(self, extra=()):
        return setup_checks.diagnostics(self.app.game, self.app.manifest, self.app.store,
                                        version=__version__, extra=extra)

    def show_report(self, text):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", text)
        self.text.configure(state="disabled")

    def copy(self):
        self.app.root.clipboard_clear()
        self.app.root.clipboard_append(self.text.get("1.0", "end").strip())
        self.note.configure(text=t("diag_copied"), fg=C["ok"])

    def run_tests(self):
        self.run_btn.set(False)
        app, result = self.app, {}

        def work():
            result["lines"] = diagnose(app)

        threading.Thread(target=work, daemon=True).start()

        def wait():
            if "lines" not in result:
                self.after(150, wait)
                return
            if self.winfo_exists():
                self.show_report(self.report(result["lines"]))
                self.run_btn.set(True)

        self.after(150, wait)


def diagnose(app):
    """Live checks for the report. No secrets in the lines."""
    lines = []
    game = app.game
    try:
        running = windows.running_game(game) if setup_checks.valid_game(game) else False
        lines.append("KSP running: " + ("yes" if running else "no"))
    except Exception as exc:
        lines.append("KSP running: " + i18n.message(exc))
    if app.ctl.running:
        lines.append(f"Session: running ({app.ctl.mode}) · status {app.status['state']}")
    else:
        profile = app.profile or {}
        ip = profile.get("ip", "127.0.0.1") if profile.get("mode") == "host" else "127.0.0.1"
        with socket.socket() as sock:
            try:
                sock.bind((ip, session.PORT))
                lines.append(f"Port {session.PORT}: free")
            except OSError:
                lines.append(f"Port {session.PORT}: in use")
    endpoint = setup_checks.telemetry_endpoint(game) if setup_checks.valid_game(game) else None
    if endpoint and not app.ctl.running:
        with socket.socket() as sock:
            sock.settimeout(0.5)
            answer = sock.connect_ex(("127.0.0.1", endpoint[1]))
        lines.append(f"Telemachus port {endpoint[1]}: " + ("answers" if answer == 0 else "closed (KSP not in flight)"))
    cfg = None
    profile = app.profile or {}
    if profile.get("mode") == "server":
        try:
            from profiles import server_config

            cfg = server_config(profile.get("server") or {})
        except ValueError as exc:
            lines.append("Server profile: " + str(exc))
    elif profile.get("mode") == "join" and profile.get("guest") and profile.get("last_join") != "internet":
        cfg = profile["guest"]
    if cfg and not app.ctl.running:
        started = time.monotonic()
        try:
            session.check_connection(cfg)
            lines.append(f"Connection test: OK ({round((time.monotonic() - started) * 1000)} ms)")
        except Exception as exc:
            lines.append(f"Connection test: {type(exc).__name__}")
    elif not cfg:
        lines.append("Connection test: skipped (" + (profile.get("mode") or "no profile") + ")")
    return lines
