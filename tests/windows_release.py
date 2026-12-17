import argparse
import os, subprocess, sys, time, tempfile, zipfile
from pathlib import Path
import win32gui, win32process, win32con

parser = argparse.ArgumentParser()
parser.add_argument("archive", type=Path)
parser.add_argument("--gui-only", action="store_true", help="Skip the public Magic Wormhole relay smoke test")
args = parser.parse_args()
archive = args.archive.resolve()
with tempfile.TemporaryDirectory(prefix="net-smoke-") as tmp:
    folder = Path(tmp)
    with zipfile.ZipFile(archive) as z:
        for name in (
            "_internal/autobahn/nvx/_utf8validator.c",
            "_internal/autobahn/nvx/_xormasker.c",
            "_internal/tzdata/zoneinfo/Europe/Warsaw",
            "PATO.exe",
            "_internal/assets/pato.ico",
            "_internal/assets/pato-32.png",
            "_internal/components.json",
            "PATO-VERSION.txt",
            "LICENSE",
            "NOTICE.md",
        ):
            assert name in z.namelist(), name
        expected = subprocess.check_output(
            [sys.executable, str(Path(__file__).resolve().parents[1] / "collector/collect.py"), "--version"],
            text=True,
        ).strip()
        assert z.read("PATO-VERSION.txt").decode("ascii").strip() == expected
        z.extractall(folder)
    env = {**os.environ, "LOCALAPPDATA": str(folder / "profile")}
    for k in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV", "SSL_CERT_FILE"):
        env.pop(k, None)
    env["PATH"] = (
        os.environ["SystemRoot"]
        + "\\System32;"
        + os.environ["SystemRoot"]
        + "\\System32\\WindowsPowerShell\\v1.0"
    )
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = win32con.SW_HIDE

    def spawn(args):
        return subprocess.Popen(
            [str(folder / "PATO.exe"), *args],
            cwd=folder,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            startupinfo=si,
        )

    p = spawn([])
    try:
        until = time.monotonic() + 22
        while time.monotonic() < until:
            wins = []
            win32gui.EnumWindows(
                lambda w, _: (
                    wins.append(w)
                    if win32process.GetWindowThreadProcessId(w)[1] == p.pid
                    else None
                ),
                None,
            )
            main = next(
                (
                    w
                    for w in wins
                    # A fresh profile opens the setup wizard, later runs open Play.
                    if win32gui.GetWindowText(w).startswith("PATO LIVE")
                ),
                None,
            )
            if main:
                break
            if p.poll() is not None:
                raise RuntimeError(p.stderr.read().decode(errors="replace"))
            time.sleep(0.15)
        else:
            raise RuntimeError("Launcher main window did not appear")
        win32gui.PostMessage(main, win32con.WM_CLOSE, 0, 0)
        p.wait(12)
        assert p.returncode == 0
        print("PASS normal GUI startup/close from extracted ZIP", flush=True)
    finally:
        if p.poll() is None:
            p.terminate()
            p.wait()
    if args.gui_only:
        sys.exit(0)
    p = spawn(["--check-internet"])
    try:
        out, err = p.communicate(timeout=150)
        if p.returncode or b"Unhandled" in err:
            print(err.decode(errors="replace")[-4500:])
            sys.exit(1)
        print(
            "PASS frozen EXE went through public relay: pairing, synthetic flight, SSE, disconnect",
            flush=True,
        )
    finally:
        if p.poll() is None:
            p.terminate()
            p.wait()
