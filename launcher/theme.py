"""Mission Control look for Tk: palette of pato/web/style.css, flat widgets, dialogs."""

import ctypes
import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from i18n import t
from setup_checks import resource

C = {
    "bg": "#0a1120",
    "bg2": "#0d1628",
    "panel": "#101b30",
    "panel2": "#14223d",
    "hover": "#1a2c4d",
    "line": "#1e2b45",
    "line2": "#2c3d5e",
    "ink": "#e7edf6",
    "dim": "#97a6bf",
    "faint": "#66758f",
    "brand": "#ffd84a",
    "brand_hover": "#ffe27a",
    "on_brand": "#0a1120",
    "ok": "#3ddc97",
    "warn": "#ffb020",
    "alert": "#ff6b4a",
    "p1": "#4da3ff",
}
LEVEL = {"ok": C["ok"], "warn": C["warn"], "bad": C["alert"], "info": C["faint"]}
F = {}


def setup(root):
    """Fonts, ttk styles and window chrome. Call once after tk.Tk()."""
    families = set(tkfont.families(root))
    head = "Bahnschrift" if "Bahnschrift" in families else "Segoe UI"
    body = "Segoe UI" if "Segoe UI" in families else "TkDefaultFont"
    mono = "Cascadia Mono" if "Cascadia Mono" in families else "Consolas"
    F.update(
        body=(body, 10),
        small=(body, 9),
        bold=(body, 10, "bold"),
        kicker=(head, 8, "bold"),
        head=(head, 12, "bold"),
        big=(head, 17, "bold"),
        brand=(head, 12, "bold"),
        start=(head, 14, "bold"),
        mono=(mono, 9),
        code=(mono, 13, "bold"),
    )
    root.configure(bg=C["bg"])
    root.option_add("*Font", F["body"])
    root.option_add("*TCombobox*Listbox.background", C["bg2"])
    root.option_add("*TCombobox*Listbox.foreground", C["ink"])
    root.option_add("*TCombobox*Listbox.selectBackground", C["panel2"])
    root.option_add("*TCombobox*Listbox.selectForeground", C["brand"])
    root.option_add("*TCombobox*Listbox.font", F["body"])
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure(".", background=C["bg"], foreground=C["ink"], font=F["body"],
                bordercolor=C["line2"], lightcolor=C["line2"], darkcolor=C["line2"],
                troughcolor=C["bg2"], focuscolor=C["brand"], selectbackground=C["panel2"],
                selectforeground=C["ink"], fieldbackground=C["bg2"], insertcolor=C["ink"])
    for name in ("TEntry", "TCombobox"):
        s.configure(name, fieldbackground=C["bg2"], foreground=C["ink"], padding=5,
                    arrowcolor=C["dim"], background=C["panel2"])
        s.map(name, fieldbackground=[("disabled", C["bg"]), ("readonly", C["bg2"])],
              foreground=[("disabled", C["faint"])],
              bordercolor=[("focus", C["brand"])], lightcolor=[("focus", C["brand"])])
    for name in ("TCheckbutton", "TRadiobutton"):
        s.configure(name, background=C["panel"], foreground=C["ink"], focuscolor=C["panel"],
                    indicatorbackground=C["bg2"], indicatorforeground=C["on_brand"],
                    upperbordercolor=C["line2"], lowerbordercolor=C["line2"], indicatormargin=(0, 0, 6, 0))
        s.map(name, indicatorbackground=[("selected", C["brand"]), ("active", C["panel2"])],
              upperbordercolor=[("selected", C["brand"])], lowerbordercolor=[("selected", C["brand"])],
              background=[("active", C["panel"])], foreground=[("disabled", C["faint"])])
        s.configure("Bg." + name, background=C["bg"], focuscolor=C["bg"])
        s.map("Bg." + name, background=[("active", C["bg"])])
    s.configure("Treeview", background=C["panel"], fieldbackground=C["panel"], foreground=C["ink"],
                rowheight=26, borderwidth=0, font=F["body"])
    s.map("Treeview", background=[("selected", C["panel2"])], foreground=[("selected", C["brand"])])
    s.configure("Treeview.Heading", background=C["bg2"], foreground=C["faint"], font=F["kicker"],
                relief="flat", borderwidth=0, padding=(6, 5))
    s.map("Treeview.Heading", background=[("active", C["bg2"])])
    s.configure("Vertical.TScrollbar", background=C["panel2"], arrowcolor=C["dim"],
                troughcolor=C["bg2"], bordercolor=C["bg2"])
    _window_chrome(root)


def _window_chrome(root):
    """Taskbar identity, icon and a dark title bar on Windows 10/11."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("PATO.Live.Launcher")
    except (AttributeError, OSError):
        pass
    icon(root)


def icon(window):
    try:
        window.iconbitmap(default=str(resource("assets/pato.ico")))
    except tk.TclError:
        pass
    dark_title(window)


def dark_title(window):
    if sys.platform != "win32":
        return
    try:
        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id()) or window.winfo_id()
        value = ctypes.c_int(1)
        for attribute in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE, before and after 20H1
            if not ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)
            ):
                break
    except (AttributeError, OSError):
        pass


def photo(size):
    return tk.PhotoImage(file=str(resource(f"assets/pato-{size}.png")))


# --- widgets -------------------------------------------------------------
def label(parent, text="", kind="body", bg=None, fg=None, wrap=0, **kw):
    font = {"body": F["body"], "dim": F["body"], "faint": F["small"], "kicker": F["kicker"],
            "big": F["big"], "head": F["head"], "bold": F["bold"], "mono": F["mono"],
            "small": F["small"]}[kind]
    color = fg or {"dim": C["dim"], "faint": C["faint"], "kicker": C["faint"]}.get(kind, C["ink"])
    if kind == "kicker":
        text = text.upper()
    w = tk.Label(parent, text=text, font=font, fg=color, bg=bg or parent["bg"], anchor="w",
                 justify="left", wraplength=wrap, **kw)
    return w


class Button(tk.Label):
    """Flat button: kind normal, primary, ghost, link. Keyboard: Tab, Enter, Space."""

    STYLES = {
        "normal": (C["panel2"], C["ink"], C["hover"], C["line2"]),
        "primary": (C["brand"], C["on_brand"], C["brand_hover"], C["brand"]),
        "accent": (C["panel2"], C["ink"], C["hover"], C["brand"]),
        "ghost": (C["bg"], C["dim"], C["panel"], C["line2"]),
        "link": (None, C["brand"], None, None),
    }

    def __init__(self, parent, text, command=None, kind="normal", big=False, **kw):
        self.kind, self.command, self.enabled = kind, command, True
        bg, fg, _, border = self.STYLES[kind]
        bg = bg or parent["bg"]
        font = F["start"] if big else (F["bold"] if kind == "primary" else F["body"])
        pad = (18, 11) if big else ((0, 0) if kind == "link" else (12, 5))
        super().__init__(parent, text=text, bg=bg, fg=fg, font=font, padx=pad[0], pady=pad[1],
                         cursor="hand2", takefocus=1,
                         highlightthickness=0 if kind == "link" else 1,
                         highlightbackground=border or bg, highlightcolor=C["brand"], **kw)
        if kind == "link":
            self.configure(font=(F["body"][0], F["body"][1], "underline"))
        self.bind("<Enter>", lambda e: self._paint(hover=True))
        self.bind("<Leave>", lambda e: self._paint())
        self.bind("<Button-1>", self._click)
        self.bind("<Return>", self._click)
        self.bind("<space>", self._click)

    def _paint(self, hover=False):
        bg, fg, hov, border = self.STYLES[self.kind]
        bg = bg or self.master["bg"]
        if not self.enabled:
            self.configure(bg=bg, fg=C["faint"], cursor="arrow",
                           highlightbackground=C["line"] if border else bg)
            return
        self.configure(bg=(hov or bg) if hover else bg, fg=fg, cursor="hand2",
                       highlightbackground=border or bg)

    def _click(self, _event=None):
        if self.enabled and self.command:
            self.command()
        return "break"

    def set(self, enabled=True, text=None, kind=None):
        self.enabled = bool(enabled)
        if kind:
            self.kind = kind
        if text is not None:
            self.configure(text=text)
        self.configure(takefocus=1 if self.enabled else 0)
        self._paint()


def card(parent, pad=12, bg=None):
    outer = tk.Frame(parent, bg=bg or C["panel"], highlightthickness=1,
                     highlightbackground=C["line"], highlightcolor=C["line"])
    inner = tk.Frame(outer, bg=bg or C["panel"])
    inner.pack(fill="both", expand=True, padx=pad, pady=pad - 2)
    return outer, inner


def dot(parent, level="info", size=9):
    canvas = tk.Canvas(parent, width=size, height=size, bg=parent["bg"], highlightthickness=0)
    canvas.create_oval(1, 1, size - 1, size - 1, fill=LEVEL.get(level, level), outline="")
    return canvas


def check_line(parent, level, text, wrap=0, fg=None):
    row = tk.Frame(parent, bg=parent["bg"])
    dot(row, level).pack(side="left", padx=(0, 7), pady=(5, 0), anchor="n")
    label(row, text, fg=fg, wrap=wrap).pack(side="left", fill="x")
    return row


def steps(parent, total, current):
    canvas = tk.Canvas(parent, height=4, bg=parent["bg"], highlightthickness=0)

    def draw(_event=None):
        canvas.delete("all")
        width = canvas.winfo_width()
        gap = 4
        seg = (width - gap * (total - 1)) / total
        for i in range(total):
            x = i * (seg + gap)
            color = C["brand"] if i < current else C["line2"]
            canvas.create_rectangle(x, 0, x + seg, 4, fill=color, outline="")
            if i == current:
                canvas.create_rectangle(x, 0, x + seg / 2, 4, fill=C["brand"], outline="")

    canvas.bind("<Configure>", draw)
    return canvas


class Tabs(tk.Frame):
    """A flat tab bar with a yellow underline; calls on_select(key)."""

    def __init__(self, parent, items, on_select, current=None):
        super().__init__(parent, bg=parent["bg"])
        self.items, self.on_select, self.labels = items, on_select, {}
        bar = tk.Frame(self, bg=parent["bg"])
        bar.pack(fill="x")
        for key, text in items:
            cell = tk.Frame(bar, bg=parent["bg"])
            cell.pack(side="left")
            lab = tk.Label(cell, text=text, bg=parent["bg"], fg=C["dim"], padx=10, pady=6,
                           cursor="hand2", font=F["body"], takefocus=1)
            lab.pack()
            line = tk.Frame(cell, height=2, bg=parent["bg"])
            line.pack(fill="x")
            for seq in ("<Button-1>", "<Return>", "<space>"):
                lab.bind(seq, lambda e, k=key: self.select(k))
            self.labels[key] = (lab, line)
        tk.Frame(self, height=1, bg=C["line"]).pack(fill="x")
        self.current = None
        self.select(current or items[0][0], notify=False)

    def select(self, key, notify=True):
        self.current = key
        for k, (lab, line) in self.labels.items():
            lab.configure(fg=C["ink"] if k == key else C["dim"])
            line.configure(bg=C["brand"] if k == key else self["bg"])
        if notify:
            self.on_select(key)


def table(parent, columns, height=6):
    """A dark Treeview. columns: [(key, title, width, stretch)]."""
    frame = tk.Frame(parent, bg=C["panel"], highlightthickness=1, highlightbackground=C["line"])
    tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings", height=height,
                        selectmode="browse")
    for key, title, width, stretch in columns:
        tree.heading(key, text=title.upper(), anchor="w")
        tree.column(key, width=width, stretch=stretch, anchor="w")
    for tag, color in (("ok", C["ok"]), ("warn", C["warn"]), ("bad", C["alert"]),
                       ("faint", C["faint"]), ("brand", C["brand"])):
        tree.tag_configure(tag, foreground=color)
    tree.pack(fill="both", expand=True)
    return frame, tree


class StatusBar(tk.Frame):
    """Bottom line: colored edge, pill and a message with optional links."""

    def __init__(self, parent):
        super().__init__(parent, bg=C["bg2"], highlightthickness=1, highlightbackground=C["line"])
        self.edge = tk.Frame(self, width=3, bg=C["faint"])
        self.edge.pack(side="left", fill="y")
        self.pill = tk.Label(self, font=F["kicker"], bg=C["bg2"], fg=C["faint"], padx=8, pady=2,
                             highlightthickness=1, highlightbackground=C["line2"])
        self.pill.pack(side="left", padx=(10, 8), pady=8)
        self.links = tk.Frame(self, bg=C["bg2"])
        self.links.pack(side="right", padx=10)
        self.text = label(self, "", bg=C["bg2"], wrap=400)
        self.text.pack(side="left", fill="x", expand=True, pady=6)
        self.text.bind("<Configure>", lambda e: self.text.configure(wraplength=max(e.width - 6, 120)))

    def show(self, level, pill, text, links=()):
        color = LEVEL.get(level, C["faint"]) if level != "live" else C["brand"]
        self.edge.configure(bg=color)
        self.pill.configure(text="●  " + pill, fg=color, highlightbackground=color)
        self.text.configure(text=text)
        for child in self.links.winfo_children():
            child.destroy()
        for caption, command in links:
            Button(self.links, caption, command, kind="link").pack(side="left", padx=(8, 0))


# --- dialogs -------------------------------------------------------------
class Dialog(tk.Toplevel):
    def __init__(self, parent, title, width=440):
        super().__init__(parent)
        self.withdraw()
        self.title(title)
        self.configure(bg=C["bg"])
        self.resizable(False, False)
        if parent.winfo_toplevel().winfo_viewable():
            self.transient(parent.winfo_toplevel())
        self.result = None
        self.body = tk.Frame(self, bg=C["bg"], width=width)
        self.body.pack(fill="both", expand=True, padx=18, pady=16)
        self.buttons = tk.Frame(self, bg=C["bg"])
        self.buttons.pack(fill="x", padx=18, pady=(0, 14))
        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self.bind("<Escape>", lambda e: self.cancel())

    def run(self, focus=None):
        icon(self)
        self.update_idletasks()
        top = self.master.winfo_toplevel()
        if top.winfo_viewable():
            x = top.winfo_rootx() + (top.winfo_width() - self.winfo_reqwidth()) // 2
            y = top.winfo_rooty() + (top.winfo_height() - self.winfo_reqheight()) // 3
        else:
            x = (self.winfo_screenwidth() - self.winfo_reqwidth()) // 2
            y = (self.winfo_screenheight() - self.winfo_reqheight()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.deiconify()
        self.grab_set()
        (focus or self).focus_set()
        self.wait_window()
        return self.result

    def button(self, text, value, kind="normal"):
        b = Button(self.buttons, text, lambda: self.close(value), kind=kind)
        b.pack(side="right", padx=(8, 0))
        return b

    def close(self, value):
        self.result = value
        self.destroy()

    def cancel(self):
        self.close(None)


def ask(parent, title, text):
    d = Dialog(parent, title)
    label(d.body, text, wrap=400).pack(anchor="w")
    yes = d.button(t("yes"), True, "primary")
    d.button(t("no"), False)
    d.bind("<Return>", lambda e: d.close(True))
    return bool(d.run(yes))


def info(parent, title, text, level="info"):
    d = Dialog(parent, title)
    row = tk.Frame(d.body, bg=C["bg"])
    row.pack(fill="x")
    dot(row, level, 11).pack(side="left", anchor="n", pady=4, padx=(0, 9))
    label(row, text, wrap=380).pack(side="left", fill="x")
    ok = d.button(t("done"), True, "primary")
    d.bind("<Return>", lambda e: d.close(True))
    d.run(ok)


def prompt(parent, title, text, value="", secret=False):
    d = Dialog(parent, title)
    label(d.body, text, wrap=400).pack(anchor="w", pady=(0, 6))
    var = tk.StringVar(value=value)
    entry = ttk.Entry(d.body, textvariable=var, width=52, show="•" if secret else "")
    entry.pack(fill="x")
    d.button(t("done"), "ok", "primary").command = lambda: d.close(var.get())
    d.button(t("cancel"), None)
    d.bind("<Return>", lambda e: d.close(var.get()))
    return d.run(entry)


def show_code(parent, title, kicker, code, details):
    parent.clipboard_clear()
    parent.clipboard_append(code)
    d = Dialog(parent, title)
    label(d.body, kicker, "kicker").pack(anchor="w")
    box = tk.Entry(d.body, font=F["code"], fg=C["brand"], bg=C["bg2"], relief="flat",
                   readonlybackground=C["bg2"], justify="center", width=36,
                   highlightthickness=1, highlightbackground=C["line2"])
    box.insert(0, code)
    box.configure(state="readonly")
    box.pack(fill="x", pady=10, ipady=8)
    label(d.body, details, "dim", wrap=420).pack(anchor="w")
    d.button(t("done"), True, "primary")

    def again():
        parent.clipboard_clear()
        parent.clipboard_append(code)

    Button(d.buttons, t("copy_again"), again).pack(side="right")
    d.run()
