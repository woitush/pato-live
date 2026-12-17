"""Windows installation discovery, local settings and optional telemetry mod setup."""

import json
import os
import re
import subprocess
import sys
import threading
import winreg
from pathlib import Path

import win32crypt

# Telemachus setup lives in mods.py so it can be tested without Windows.
from mods import CONFIG, MOD_SHA, configure, install_mod, prepare_mod, read_config  # noqa: F401

EXE = "KSP_x64.exe"
_write_lock = threading.Lock()


def data_dir():
    return Path(os.environ["LOCALAPPDATA"]) / "PATO Live Community"


def load_profile(folder):
    file = folder / "launcher.dat"
    if not file.exists():
        return {}
    raw = win32crypt.CryptUnprotectData(file.read_bytes(), None, None, None, 1)[1]
    return json.loads(raw)


def save_profile(folder, profile):
    with _write_lock:
        blob = win32crypt.CryptProtectData(
            json.dumps(profile).encode(), "PATO", None, None, None, 1
        )
        temp = folder / "launcher.tmp"
        temp.write_bytes(blob)
        temp.replace(folder / "launcher.dat")


def valid_game(folder):
    return (folder / EXE).is_file() and (folder / "GameData").is_dir()


def steam_game():
    roots = [
        Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")) / "Steam"
    ]
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
            roots.insert(0, Path(winreg.QueryValueEx(key, "SteamPath")[0]))
    except OSError:
        pass
    for root in roots.copy():
        manifest = root / "steamapps/libraryfolders.vdf"
        if manifest.is_file():
            for value in re.findall(
                r'"path"\s+"([^"]+)"',
                manifest.read_text(encoding="utf-8-sig", errors="replace"),
            ):
                roots.append(Path(value.replace("\\\\", "\\")))
    for root in roots:
        game = root / "steamapps/common/Kerbal Space Program"
        if valid_game(game):
            return game
    return None


def ps(script, **values):
    return subprocess.check_output(
        [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            "$ErrorActionPreference='Stop';" + script,
        ],
        creationflags=subprocess.CREATE_NO_WINDOW,
        env={**os.environ, **values},
        timeout=15,
        stderr=subprocess.PIPE,
        text=True,
    ).strip()


def running_game(game):
    status = ps(
        """$games=@(Get-Process -Name KSP_x64 -ErrorAction SilentlyContinue)
    if (!$games.Count) { 'absent' } elseif ($games.Count -eq 1 -and $games[0].Path -eq $env:PATO_GAME_EXE) { 'active' } else { 'other' }
    exit 0""",
        PATO_GAME_EXE=str((game / EXE).resolve()),
    )
    if status == "other":
        raise ValueError(
            "Działa inna kopia KSP. Wybierz jej folder albo zamknij ją przed startem."
        )
    return status == "active"


def adapter_ips():
    import subprocess

    try:
        return ps(
            "Get-NetIPAddress -AddressFamily IPv4 -AddressState Preferred | Select-Object -ExpandProperty IPAddress"
        ).splitlines()
    except (OSError, subprocess.SubprocessError):
        return []


def shortcut():
    if not getattr(sys, "frozen", False):
        raise ValueError("Skrót tworzy się z rozpakowanej wersji PATO.exe.")
    ps(
        """$shell=New-Object -ComObject WScript.Shell
    $desktop=[Environment]::GetFolderPath('DesktopDirectory')
    $link=$shell.CreateShortcut((Join-Path $desktop 'Graj z PATO.lnk'))
    $link.TargetPath=$env:PATO_SHORTCUT_EXE
    $link.WorkingDirectory=[IO.Path]::GetDirectoryName($env:PATO_SHORTCUT_EXE)
    $link.Arguments='--play'
    $link.Save()""",
        PATO_SHORTCUT_EXE=sys.executable,
    )


def export_profile(folder, destination):
    """Copy the encrypted settings as they are: only this Windows account can read them."""
    data = (folder / "launcher.dat").read_bytes()
    temp = destination.with_name(destination.name + ".tmp")
    temp.write_bytes(data)
    temp.replace(destination)


def read_backup(path):
    """The settings inside a backup made by export_profile on this account."""
    if path.stat().st_size > 4_000_000:
        raise ValueError("backup too large")
    raw = win32crypt.CryptUnprotectData(path.read_bytes(), None, None, None, 1)[1]
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("not a PATO backup")
    return data
