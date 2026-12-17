"""Windows desktop launcher entry point. Workers never call into Tk.

--play            start the last session at once (the desktop shortcut)
--check-internet  opt-in Magic Wormhole acceptance test, no window
"""

import msvcrt
import sys
import tkinter as tk

import i18n
import theme
import windows


def main():
    root = tk.Tk()
    root.withdraw()
    lock = None
    try:
        theme.setup(root)
        folder = windows.data_dir()
        folder.mkdir(parents=True, exist_ok=True)
        lock = (folder / "launcher.lock").open("a+b")
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            i18n.set_language(None)
            theme.info(root, "PATO", i18n.t("already_open"))
            return
        from app import App

        App(root, folder)
        root.deiconify()
        theme.dark_title(root)
        root.mainloop()
    except Exception as exc:
        try:
            theme.info(root, "PATO", i18n.message(exc), "bad")
        except Exception:
            from tkinter import messagebox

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
