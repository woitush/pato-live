"""Telemachus setup in a KSP folder: install, configure, replace. No Windows APIs."""

import hashlib
import os
import shutil
import socket
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

MOD_SHA = "5a4a3809d2e95eda2407b1cc77ecde912a9f7ce7a8b710446b2c67a6a896890a"
CONFIG = Path("Plugins/PluginData/Telemachus/config.xml")
ARCHIVE = "Telemachus-1.12.0.zip"
DEFAULT_PORT = 18785


def bundled_archive():
    """The pinned Telemachus archive shipped next to PATO.exe.

    PATO_TELEMACHUS_ZIP points a source checkout at a local copy; the archive
    is still checked against MOD_SHA before use.
    """
    override = os.environ.get("PATO_TELEMACHUS_ZIP")
    return Path(override) if override else Path(sys.executable).parent / ARCHIVE


def sha256(path):
    with Path(path).open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def verify_archive(archive):
    if sha256(archive) != MOD_SHA:
        raise ValueError("Paczka Telemachusa ma inną sumę kontrolną.")


def free_mod_port(preferred=DEFAULT_PORT):
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", preferred))
        except OSError:
            sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def install_mod(game, archive, preferred=DEFAULT_PORT):
    verify_archive(archive)
    parent = game / "GameData"
    with tempfile.TemporaryDirectory(dir=parent, prefix=".pato-") as tmp:
        with zipfile.ZipFile(archive) as z:
            z.extractall(tmp)
        mod = Path(tmp) / "GameData/Telemachus"
        port = free_mod_port(preferred)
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


def prepare_mod(game, ask, active, archive=None):
    mod = game / "GameData/Telemachus"
    if not mod.exists():
        if active:
            raise ValueError("Zamknij KSP na czas pierwszego dodania telemetrii.")
        if not ask("Dodać Telemachusa do GameData w wybranym folderze KSP?"):
            return None
        return install_mod(game, archive or bundled_archive())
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


def backup_root(game):
    """Where replaced mod folders go: next to GameData, same volume, not loaded by KSP."""
    return Path(game) / "PATO-backups"


def replace_mod(game, archive):
    """Swap GameData/Telemachus for the pinned build, keeping the old folder.

    The old folder is renamed (one atomic step on the same volume) into
    PATO-backups beside GameData, so KSP does not load both. If the rename
    fails, for example because the game holds a DLL open, nothing has changed.
    Its port is kept while still free. If installing fails, the old folder is
    put back.
    """
    verify_archive(archive)
    mod = game / "GameData/Telemachus"
    preferred = DEFAULT_PORT
    saved = None
    if mod.exists():
        try:
            preferred = int(read_config(mod / CONFIG)[2].text)
        except (OSError, ValueError, ET.ParseError):
            pass
        backups = backup_root(game)
        backups.mkdir(exist_ok=True)
        saved = backups / time.strftime("Telemachus-%Y%m%d-%H%M%S")
        os.rename(mod, saved)
    try:
        port = install_mod(game, archive, preferred)
    except BaseException:
        if saved and not mod.exists():
            os.rename(saved, mod)
        raise
    return port, saved
