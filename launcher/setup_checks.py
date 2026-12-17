"""What is installed: KSP version, approved components, mods, readiness, diagnostics.

Read-only and free of Windows APIs, so the rules can be tested anywhere.
"""

import json
import os
import platform
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import mods

EXE = "KSP_x64.exe"


def resource(name):
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    return base / name


def load_manifest(path=None):
    data = json.loads(Path(path or resource("components.json")).read_text("utf-8"))
    if data.get("schema") != 1:
        raise ValueError("Nieznany format manifestu komponentów.")
    return data


def valid_game(folder):
    return bool(folder) and (Path(folder) / EXE).is_file() and (Path(folder) / "GameData").is_dir()


def ksp_version(game):
    """'1.12.5' from readme.txt or buildID64.txt, None when neither says."""
    game = Path(game)
    for name, pattern in (
        ("readme.txt", r"Version\s+(\d+\.\d+\.\d+)"),
        ("buildID64.txt", r"Branch:\s*release-(\d+\.\d+\.\d+)"),
        ("buildID.txt", r"Branch:\s*release-(\d+\.\d+\.\d+)"),
    ):
        try:
            text = (game / name).read_text("utf-8", errors="replace")[:20000]
        except OSError:
            continue
        found = re.search(pattern, text)
        if found:
            return found.group(1)
    return None


def ksp_state(version, manifest):
    if not version:
        return "unknown"
    if version == manifest["ksp"]["tested"]:
        return "ok"
    if version.startswith(manifest["ksp"]["supported"] + "."):
        return "untested"
    return "unsupported"


def version_file(folder):
    """MAJOR.MINOR.PATCH from a KSP-AVC .version file (often not strict JSON)."""
    for file in sorted(Path(folder).glob("*.version")):
        try:
            text = file.read_text("utf-8", errors="replace")[:20000]
        except OSError:
            continue
        block = re.search(r'"VERSION"\s*:\s*\{([^}]*)\}', text)
        if not block:
            continue
        parts = [
            re.search(rf'"{key}"\s*:\s*(\d+)', block.group(1))
            for key in ("MAJOR", "MINOR", "PATCH")
        ]
        if all(parts):
            return ".".join(p.group(1) for p in parts)
    return None


def telemetry_endpoint(game):
    """(host, port) from the Telemachus config, or None."""
    try:
        _, host, port = mods.read_config(Path(game) / "GameData/Telemachus" / mods.CONFIG)
        return host.text, int(port.text)
    except (OSError, ValueError, ET.ParseError):
        return None


def component_state(game, component):
    """One approved component: missing, incomplete, ok, unverified or present."""
    folder = Path(game) / "GameData" / component["folder"]
    row = {
        "id": component["id"],
        "name": component["name"],
        "role": component["role"],
        "folder": component["folder"],
        "approved": component.get("version") or component.get("tested"),
        "installable": component.get("installable", False),
        "version": None,
        "state": "missing",
    }
    if not folder.is_dir():
        return row
    row["version"] = version_file(folder)
    hashes = component.get("files_sha256")
    if not hashes:
        row["state"] = "present"
        return row
    if not all((folder / name).is_file() for name in hashes):
        row["state"] = "incomplete"
        return row
    try:
        matches = all(mods.sha256(folder / name) == digest for name, digest in hashes.items())
    except OSError:
        row["state"] = "incomplete"
        return row
    row["state"] = "ok" if matches else "unverified"
    if matches:
        row["version"] = component["version"]
    return row


def scan_mods(game, manifest):
    """Approved components, known unsupported mods and the count of all others."""
    data = Path(game) / "GameData"
    rows = [component_state(game, c) for c in manifest["components"]]
    known = {c["folder"].lower() for c in manifest["components"]}
    unsupported = {u["folder"].lower(): u for u in manifest.get("unsupported", [])}
    ignore = {name.lower() for name in manifest.get("ignore", [])}
    others = []
    try:
        folders = sorted(p for p in data.iterdir() if p.is_dir() and not p.name.startswith("."))
    except OSError:
        folders = []
    for path in folders:
        key = path.name.lower()
        if key in known or key in ignore:
            continue
        if key in unsupported:
            rows.append(
                {
                    "id": "unsupported:" + path.name,
                    "name": path.name,
                    "role": "unsupported",
                    "folder": path.name,
                    "approved": None,
                    "installable": False,
                    "version": version_file(path),
                    "state": "conflict",
                    "reason": unsupported[key].get("reason"),
                }
            )
        else:
            others.append(path.name)
    for row in rows:
        # A Telemachus build PATO did not approve still works, but is not supported.
        if row["role"] == "required" and row["state"] == "unverified":
            row["role"] = "unsupported"
    return rows, others


def readiness(game, manifest, *, running=False):
    """Checks for the Play screen: list of (key, level, params). level: ok/warn/bad."""
    checks = []
    if not valid_game(game):
        return [("check_game_missing", "bad", {})]
    version = ksp_version(game)
    state = ksp_state(version, manifest)
    level = {"ok": "ok", "untested": "warn", "unknown": "warn"}.get(state, "bad")
    checks.append(("check_ksp_" + state, level, {"version": version or "?"}))
    rows, _ = scan_mods(game, manifest)
    for row in rows:
        if row["id"] == "telemachus" or (row["role"] == "unsupported" and row["folder"] == "Telemachus"):
            key = {
                "ok": ("check_telemachus_ok", "ok"),
                "missing": ("check_telemachus_missing", "warn"),
                "incomplete": ("check_telemachus_incomplete", "bad"),
                "unverified": ("check_telemachus_unverified", "warn"),
            }[row["state"]]
            checks.append((key[0], key[1], {"version": row["version"] or "?"}))
        elif row["role"] == "unsupported":
            checks.append(("check_unsupported", "warn", {"name": row["name"]}))
        elif row["id"] == "pato-addon":
            checks.append(
                ("check_addon_" + ("ok" if row["state"] != "missing" else "missing"),
                 "ok" if row["state"] != "missing" else "info", {})
            )
    endpoint = telemetry_endpoint(game)
    if endpoint:
        host, port = endpoint
        checks.append(
            ("check_port", "ok" if host == "127.0.0.1" else "warn", {"host": host, "port": port})
        )
    checks.append(("check_ksp_running" if running else "check_ksp_closed", "info", {}))
    return checks


def redact(text):
    """Hide the Windows user name in paths before a report leaves the PC."""
    for var in ("USERPROFILE", "HOME", "LOCALAPPDATA", "APPDATA"):
        value = os.environ.get(var)
        if value and len(value) > 3:
            text = text.replace(value, "%" + var + "%")
    user = os.environ.get("USERNAME") or os.environ.get("USER")
    if user and len(user) > 2:
        text = re.sub(re.escape(user), "<user>", text, flags=re.IGNORECASE)
    return text


def diagnostics(game, manifest, store, *, version, running=None, extra=()):
    """A plain-text report without secrets: no tokens, keys, codes or passwords."""
    lines = [
        f"PATO launcher {version}",
        f"System: {platform.platform()} · Python {platform.python_version()}",
    ]
    if game and valid_game(game):
        ksp = ksp_version(game)
        lines.append(f"KSP: {ksp or '?'} ({ksp_state(ksp, manifest)}) · folder: {game}")
        if running is not None:
            lines.append("KSP running: " + ("yes" if running else "no"))
        rows, others = scan_mods(game, manifest)
        for row in rows:
            lines.append(
                f"  {row['name']}: {row['state']} · {row['version'] or '-'} · role {row['role']}"
            )
        lines.append(f"  other GameData folders: {len(others)}")
        endpoint = telemetry_endpoint(game)
        lines.append("Telemachus endpoint: " + (f"{endpoint[0]}:{endpoint[1]}" if endpoint else "-"))
    else:
        lines.append("KSP: folder not set or invalid")
    profile = store.get("profiles", {}).get(store.get("active"), {})
    lines.append(
        f"Profile: mode {profile.get('mode', '-')} · profiles {len(store.get('profiles', {}))}"
        f" · language {store.get('language', '-')}"
    )
    if profile.get("mode") == "server":
        server = profile.get("server") or {}
        # The address of a private server is not printed, only its shape.
        url = server.get("url", "")
        shape = url.split("://", 1)[0] + "://…" if url else "-"
        lines.append(f"Server: {shape} · player {server.get('user', '-')}")
    elif profile.get("mode") == "host":
        lines.append(f"Host network: {profile.get('ip', '-')}")
    lines.extend(extra)
    return redact("\n".join(lines))
