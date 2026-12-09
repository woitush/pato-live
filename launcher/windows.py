"""Windows installation discovery, local settings and optional telemetry mod setup."""

import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import winreg
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import win32crypt

MOD_SHA = "5a4a3809d2e95eda2407b1cc77ecde912a9f7ce7a8b710446b2c67a6a896890a"
CONFIG = Path("Plugins/PluginData/Telemachus/config.xml")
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


def free_mod_port(preferred=18785):
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", preferred))
        except OSError:
            sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def install_mod(game, archive):
    with archive.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    if digest != MOD_SHA:
        raise ValueError("Paczka Telemachusa ma inną sumę kontrolną.")
    parent = game / "GameData"
    with tempfile.TemporaryDirectory(dir=parent, prefix=".pato-") as tmp:
        with zipfile.ZipFile(archive) as z:
            z.extractall(tmp)
        mod = Path(tmp) / "GameData/Telemachus"
        port = free_mod_port()
        configure(mod / CONFIG, port)
        mod.rename(parent / "Telemachus")
    return port


def read_config(path):
    doc = ET.parse(path)
    address = doc.find("./*[@name='IPADDRESS']")
    port = doc.find("./*[@name='PORT']")
    if address is None or port is None or not 1 <= int(port.text or 0) <= 65535:
        raise ValueError("Nie można odczytać adresu i portu Telemachusa.")
    return doc, address, port


def configure(path, port):
    doc, host, port_element = read_config(path)
    host.text, port_element.text = "127.0.0.1", str(port)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        doc.write(f, encoding="utf-8", xml_declaration=True)
    Path(f.name).replace(path)


def prepare_mod(game, ask, active):
    mod = game / "GameData/Telemachus"
    if not mod.exists():
        if active:
            raise ValueError("Zamknij KSP na czas pierwszego dodania telemetrii.")
        if not ask("Dodać Telemachusa do GameData w wybranym folderze KSP?"):
            return None
        return install_mod(game, Path(sys.executable).parent / "Telemachus-1.12.0.zip")
    config = mod / CONFIG
    if not config.is_file() or not (mod / "Plugins/Telemachus.dll").is_file():
        raise ValueError(
            "Istniejąca instalacja Telemachusa jest niekompletna. Sprawdź ją w GameData."
        )
    _, host, value = read_config(config)
    port = int(value.text)
    new_port = port if active else free_mod_port(port)
    if host.text != "127.0.0.1" or port != new_port:
        if active:
            raise ValueError("Zamknij grę, aby ustawić lokalny adres telemetrii.")
        if not ask(
            f"Ustawić telemetrię gry na 127.0.0.1:{new_port}? PATO zachowa kopię konfiguracji moda."
        ):
            return None
        backup = config.with_suffix(".before-pato.xml")
        if not backup.exists():
            shutil.copy2(config, backup)
        configure(config, new_port)
    return new_port
