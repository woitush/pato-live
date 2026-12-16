"""Windows desktop launcher. Workers never call into Tk."""

import msvcrt
import queue
import subprocess
import sys
import threading
import tkinter as tk
import uuid
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

import session
import windows
import internet
from collect import run as collect
from pato import __version__


class Launcher:
    def __init__(self, root, folder):
        self.root, self.folder = root, folder
        self.profile = windows.load_profile(folder)
        self.host = self.view = self.pairing = self.stop_file = None
        self.busy = False
        self.net = None
        self.events = queue.SimpleQueue()
        root.title("PATO · Centrum lotów")
        root.minsize(530, 365)
        f = ttk.Frame(root, padding=18)
        f.pack(fill="both", expand=True)
        f.columnconfigure(0, weight=1)
        ttk.Label(f, text="PATO LIVE", font=("Segoe UI", 22, "bold")).grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(f, text=f"Kerbal Space Program 1 · Windows · {__version__}").grid(
            row=1, column=0, sticky="w"
        )
        ttk.Label(f, text="Folder gry").grid(row=2, column=0, sticky="w", pady=(14, 0))
        self.game = tk.StringVar(
            value=self.profile.get("game") or str(windows.steam_game() or "")
        )
        self.path_box = ttk.Entry(f, textvariable=self.game)
        self.path_box.grid(row=3, column=0, sticky="ew")
        self.pick = ttk.Button(f, text="Wskaż folder…", command=self.choose)
        self.pick.grid(row=3, column=1, padx=(6, 0))
        self.ips = session.local_ips(windows.adapter_ips())
        self.addresses = [
            "Tylko ten komputer",
            *["LAN / VPN  ·  " + ip for ip in self.ips[1:]],
        ]
        preferred = self.profile.get("ip", self.ips[0])
        self.network = ttk.Combobox(f, values=self.addresses, state="readonly")
        self.network.current(self.ips.index(preferred) if preferred in self.ips else 0)
        ttk.Label(f, text="Sieć gospodarza").grid(
            row=4, column=0, sticky="w", pady=(10, 0)
        )
        self.network.grid(row=5, column=0, sticky="ew")
        self.names = {}
        crew = ttk.LabelFrame(f, text="Nazwy graczy w Twojej agencji")
        crew.grid(row=9, column=0, columnspan=2, sticky="ew", pady=4)
        for seat, label in (("p1", "Gospodarz"), ("p2", "Gość")):
            var = tk.StringVar(value=self.profile.get("names", {}).get(seat, label))
            self.names[seat] = var
            ttk.Label(crew, text=label).pack(side="left", padx=4)
            ttk.Entry(crew, textvariable=var, width=16).pack(side="left")
        self.luna_url = tk.StringVar(value=self.profile.get("luna_url", ""))
        ttk.Label(f, text="Adres floty Luna (opcjonalny)").grid(row=10, column=0, sticky="w", pady=(8, 0))
        self.luna_entry = ttk.Entry(f, textvariable=self.luna_url)
        self.luna_entry.grid(row=11, column=0, columnspan=2, sticky="ew")
        actions = ttk.Frame(f)
        actions.grid(row=6, column=0, columnspan=2, sticky="w", pady=12)
        self.host_button = ttk.Button(
            actions, text="Uruchom u mnie", command=lambda: self.start("host")
        )
        self.join_button = ttk.Button(
            actions, text="Dołącz do znajomego", command=lambda: self.start("guest")
        )
        self.invite_button = ttk.Button(
            actions, text="Zaproś w LAN", command=self.invite
        )
        self.net_button = ttk.Button(
            actions, text="Zaproś przez internet", command=self.invite_internet
        )
        for btn in (
            self.host_button,
            self.join_button,
            self.invite_button,
            self.net_button,
        ):
            btn.pack(side="left", padx=(0, 6))
        more = ttk.Frame(f)
        more.grid(row=7, column=0, columnspan=2, sticky="w")
        self.portal_button = ttk.Button(more, text="Otwórz portal", command=self.portal)
        self.portal_button.pack(side="left")
        ttk.Button(more, text="Skrót na pulpicie", command=self.shortcut).pack(
            side="left", padx=6
        )
        self.stop_button = ttk.Button(more, text="Zatrzymaj PATO", command=self.stop)
        self.stop_button.pack(side="left")
        self.status = tk.StringVar(
            value="Uruchom swoją agencję albo wklej kod od gospodarza. Do zaproszeń internetowych wystarczy połączenie z internetem."
        )
        ttk.Label(f, textvariable=self.status, wraplength=485).grid(
            row=8, column=0, columnspan=2, sticky="w", pady=12
        )
        self.controls()
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(100, self.poll)
        if "--play" in sys.argv and self.profile.get("role"):
            root.after(350, lambda: self.start(self.profile["role"], resume=True))

    def controls(self):
        active = self.busy or self.view is not None
        for button in (self.host_button, self.join_button, self.path_box, self.pick):
            button.configure(state="disabled" if active else "normal")
        self.network.configure(state="disabled" if active else "readonly")
        self.luna_entry.configure(state="disabled" if active else "normal")
        self.invite_button.configure(
            state="normal"
            if self.pairing and self.profile.get("ip") != "127.0.0.1"
            else "disabled"
        )
        self.portal_button.configure(state="normal" if self.view else "disabled")
        self.net_button.configure(
            state="normal" if self.host and not self.busy else "disabled"
        )
        self.stop_button.configure(
            state="normal" if self.view and not self.busy else "disabled"
        )

    def choose(self):
        path = filedialog.askdirectory(title="Folder zawierający KSP_x64.exe")
        if path:
            self.game.set(path)

    def start(self, role, resume=False):
        if self.busy or self.view:
            return
        game = Path(self.game.get())
        if not windows.valid_game(game):
            self.choose()
            game = Path(self.game.get())
            if not windows.valid_game(game):
                self.status.set(
                    "Wskaż instalację KSP 1 z plikiem KSP_x64.exe i katalogiem GameData."
                )
                return
        code = None
        if role == "guest":
            saved = (
                self.profile.get("guest")
                if self.profile.get("last_join") != "internet"
                else None
            )
            use_saved = saved and (
                resume
                or messagebox.askyesno(
                    "PATO", "Połączyć się z zapamiętanym gospodarzem?"
                )
            )
            if not use_saved:
                code = simpledialog.askstring(
                    "Dołącz do znajomego",
                    "Wklej jednorazowy kod od gospodarza:",
                    parent=self.root,
                )
                if not code:
                    return
        try:
            active = windows.running_game(game)
            port = windows.prepare_mod(
                game,
                lambda msg: messagebox.askyesno(
                    "Telemetria KSP", msg, parent=self.root
                ),
                active,
            )
            if port is None:
                return
        except Exception as exc:
            self.error(exc)
            return
        ip = self.ips[self.network.current()]
        if role == "host":
            self.profile["luna_url"] = self.luna_url.get().strip()
            self.profile["names"] = {
                seat: (
                    var.get().strip()[:28] or ("Gospodarz" if seat == "p1" else "Gość")
                )
                for seat, var in self.names.items()
            }
        self.busy = True
        self.controls()
        self.status.set(
            "Uruchamianie PATO…" if role == "host" else "Łączenie z gospodarzem…"
        )
        threading.Thread(
            target=self.connect, args=(role, code, ip, game, port, active), daemon=True
        ).start()

    def connect(self, role, code, ip, game, port, active):
        try:
            if role == "host":
                identity = session.credentials(self.profile, ip)
                keys = self.profile["keys"]
                cfg = session.player_config(identity, keys, "p1")

                def replace_guest():
                    keys.update(p2_view=session.token(), p2_ingest=session.token())
                    windows.save_profile(self.folder, self.profile)
                    return session.player_config(identity, keys, "p2")

                self.pairing = session.Pairing(
                    session.player_config(identity, keys, "p2"), replace_guest
                )
                self.host = session.host_service(
                    self.profile, identity, self.folder, self.pairing
                )
            else:
                through_net = code and (
                    code.strip().upper().startswith(internet.PREFIX)
                    or code.strip()[0:1].isdigit()
                )
                if through_net:
                    self.net = self.new_link()
                    ticket, port_local = self.net.join(code)
                    cfg = session.accept(ticket, tunnel_port=port_local)
                    self.profile["last_join"] = "internet"
                else:
                    cfg = (
                        session.accept(code.strip()) if code else self.profile["guest"]
                    )
                    self.profile["last_join"] = "lan"
                if code and not through_net:
                    self.profile["guest"] = cfg
                    windows.save_profile(self.folder, self.profile)
            session.check_connection(cfg)
            self.view = session.BrowserView(cfg)
            self.profile.update(game=str(game), role=role, ip=ip)
            windows.save_profile(self.folder, self.profile)
            self.stop_file = self.folder / ("stop-" + str(uuid.uuid4()))
            if not active:
                subprocess.Popen([str(game / windows.EXE)], cwd=game)
            threading.Thread(
                target=self.collect, args=(port, cfg, self.stop_file), daemon=True
            ).start()
            self.events.put(("started", None))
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

    def poll(self):
        while not self.events.empty():
            kind, value = self.events.get()
            if kind == "network":
                link, action, message = value
                if link is not self.net:
                    continue
                if action == "code":
                    self.show_invite(
                        message,
                        "Kod internetowy skopiowany. Wyślij go znajomemu.",
                        "Jednorazowy · ważny 10 minut · działa bez wspólnego VPN.",
                    )
                elif action == "ended":
                    self.net = None
                    if self.view and not self.host:
                        self.stop()
                    self.status.set(message)
                    self.controls()
                else:
                    self.status.set(message)
            elif kind == "started":
                self.busy = False
                self.controls()
                self.status.set("PATO działa. Oczekiwanie na telemetrię z gry.")
                self.portal()
            elif kind == "error":
                self.busy = False
                self.controls()
                self.error(value)
            elif kind == "status" and value[0] == self.stop_file:
                msg = value[1]
                if msg.startswith("brak polaczenia"):
                    msg = "Brak telemetrii. Poczekaj na załadowanie gry i aktywny statek. PATO ponawia połączenie."
                self.status.set(msg)
        self.root.after(150, self.poll)

    def invite(self):
        if not self.pairing:
            return
        code = self.pairing.issue()
        self.show_invite(
            code,
            "Kod skopiowany. Wyślij go znajomemu w tej samej sieci LAN lub VPN.",
            "Jednorazowy · ważny 10 minut · zapamiętane połączenie działa później bez kodu.",
        )

    def new_link(self):
        def report(action, value):
            self.events.put(("network", (link, action, value)))

        link = internet.Link(report)
        return link

    def invite_internet(self):
        if not self.host or not self.pairing:
            return
        if self.net:
            if not messagebox.askyesno(
                "PATO",
                "Zakończyć poprzednie zaproszenie lub połączenie i utworzyć nowy kod?",
            ):
                return
            self.net.close()
        self.net = self.new_link()
        self.status.set("Pobieranie kodu Magic Wormhole…")
        self.net.host(self.profile["ip"], session.PORT, self.pairing.issue)

    def show_invite(self, code, description, details):
        self.root.clipboard_clear()
        self.root.clipboard_append(code)
        dialog = tk.Toplevel(self.root)
        dialog.title("Zaproś gracza")
        frame = ttk.Frame(dialog, padding=15)
        frame.pack()
        ttk.Label(
            frame,
            text=description,
        ).pack()
        var = tk.StringVar(value=code)
        ttk.Entry(
            frame, textvariable=var, state="readonly", width=53, justify="center"
        ).pack(pady=8)
        ttk.Label(
            frame,
            text=details,
        ).pack()
        ttk.Button(frame, text="Gotowe", command=dialog.destroy).pack(pady=6)

    def portal(self):
        if self.view:
            webbrowser.open(self.view.url())

    def shortcut(self):
        try:
            windows.shortcut()
            self.status.set(
                "Na pulpicie jest „Graj z PATO”. Po pierwszej sesji uruchomi zapamiętany tryb."
            )
        except Exception as exc:
            self.error(exc)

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

    def stop(self):
        self.shutdown()
        self.controls()
        self.status.set("PATO zatrzymane. Możesz dalej grać w KSP.")

    def close(self):
        if self.busy:
            if self.net:
                self.net.close()
            self.status.set(
                "Trwa uruchamianie. Zamknij okno po zakończeniu połączenia."
            )
            return
        self.shutdown()
        self.root.destroy()

    def error(self, exc):
        if isinstance(exc, (OSError, session.httpx.TransportError)) and not isinstance(
            exc, PermissionError
        ):
            hint = "Sprawdź, czy gospodarz działa, czy wybrano właściwą sieć LAN/VPN i czy port 18940 jest dostępny."
        else:
            hint = ""
        messagebox.showerror("PATO", f"{exc}\n{hint}", parent=self.root)


def main():
    root = tk.Tk()
    root.withdraw()
    lock = None
    try:
        folder = windows.data_dir()
        folder.mkdir(parents=True, exist_ok=True)
        lock = (folder / "launcher.lock").open("a+b")
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            messagebox.showinfo("PATO", "Launcher jest już otwarty.", parent=root)
            return
        Launcher(root, folder)
        root.deiconify()
        root.mainloop()
    except Exception as exc:
        messagebox.showerror("PATO", str(exc), parent=root)
    finally:
        if lock:
            lock.close()


if __name__ == "__main__":
    if sys.argv[1:] == ["--check-internet"]:
        from check_internet import run

        try:
            run()
        except Exception:
            if sys.stderr:
                import traceback

                traceback.print_exc(file=sys.stderr)
            sys.exit(1)
    else:
        main()
