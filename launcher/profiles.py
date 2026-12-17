"""Launcher settings and player profiles (stored encrypted by windows.save_profile).

Version 2 layout:
    v, language, launch_ksp, setup_done, game, active, profiles{id: profile},
    keys, identities            (the host's agency secrets, shared by host profiles)
A profile: name, mode (host | join | server), ip, names{p1,p2}, luna_url,
    guest (remembered host), last_join, server{url,user,view,ingest}, last_used.
"""

import time
import uuid
from urllib.parse import urlsplit

MODES = ("host", "join", "server")
GUEST_KEYS = ("ip", "cert", "user", "view", "ingest")
VERSION = 2


def new_profile(name, mode="host"):
    if mode not in MODES:
        raise ValueError(mode)
    return {
        "name": (name or "").strip()[:28] or "PATO",
        "mode": mode,
        "ip": "127.0.0.1",
        "names": {},
        "luna_url": "",
        "last_used": 0,
    }


def migrate(data):
    """Bring a stored dict to version 2. Version 1 is the flat launcher.dat."""
    if not data:
        return {"v": VERSION, "profiles": {}, "active": None, "setup_done": False}
    if data.get("v") == VERSION:
        data.setdefault("profiles", {})
        return data
    if data.get("v"):
        raise ValueError("Profil zapisała nowsza wersja PATO.")
    old = dict(data)
    store = {
        "v": VERSION,
        "game": old.get("game", ""),
        "profiles": {},
        "active": None,
        "setup_done": bool(old.get("game") and old.get("role")),
        "launch_ksp": True,
    }
    for key in ("keys", "identities"):
        if key in old:
            store[key] = old[key]
    names = old.get("names") or {}
    hosted = old.get("role") == "host" or names or old.get("luna_url") or "keys" in old
    joined = old.get("role") == "guest" or old.get("guest")
    # 1.x kept the host settings and the remembered host side by side: one
    # profile for each, so neither is lost, the last role active.
    if hosted:
        profile = new_profile(names.get("p1") or "PATO", "host")
        # 1.x saved the chosen host network in "ip" whatever the role.
        profile.update(names=names, luna_url=old.get("luna_url", ""), ip=old.get("ip", "127.0.0.1"))
        store["profiles"]["host"] = profile
    if joined:
        profile = new_profile(names.get("p2") or "PATO", "join")
        for key in ("guest", "last_join"):
            if key in old:
                profile[key] = old[key]
        store["profiles"]["join"] = profile
    if store["profiles"]:
        store["active"] = "join" if old.get("role") == "guest" and joined else next(iter(store["profiles"]))
    return store


def check(store):
    """Refuse a settings dict the screens could not show."""
    if not isinstance(store.get("profiles"), dict):
        raise ValueError("profiles")
    for profile in store["profiles"].values():
        if not isinstance(profile, dict) or not isinstance(profile.get("name"), str) \
                or profile.get("mode") not in MODES:
            raise ValueError("profile")
        guest = profile.get("guest")
        if guest is not None and not (
            isinstance(guest, dict) and all(isinstance(guest.get(k), str) for k in GUEST_KEYS)
        ):
            raise ValueError("guest")
    if store.get("active") is not None and store["active"] not in store["profiles"]:
        raise ValueError("active")


def active(store):
    return store.get("profiles", {}).get(store.get("active"))


def add(store, profile):
    pid = uuid.uuid4().hex[:8]
    store.setdefault("profiles", {})[pid] = profile
    store["active"] = pid
    return pid


def remove(store, pid):
    store["profiles"].pop(pid, None)
    if store.get("active") == pid:
        rest = sorted(store["profiles"].items(), key=lambda kv: -kv[1].get("last_used", 0))
        store["active"] = rest[0][0] if rest else None


def touch(store, pid):
    store["profiles"][pid]["last_used"] = int(time.time())
    store["active"] = pid


def ordered(store):
    return sorted(store.get("profiles", {}).items(), key=lambda kv: -kv[1].get("last_used", 0))


def server_config(server):
    """Collector and viewer config for a self-hosted PATO server."""
    url = check_server_url(server.get("url", ""))
    user = server.get("user")
    if user not in ("p1", "p2"):
        raise ValueError("server_player")
    view, ingest = (server.get("view") or "").strip(), (server.get("ingest") or "").strip()
    if not view or not ingest:
        raise ValueError("server_secrets")
    return {"url": url, "user": user, "view": view, "ingest": ingest}


def check_server_url(text):
    """https://host[:port] only: the collector refuses paths and credentials."""
    text = (text or "").strip().rstrip("/")
    parts = urlsplit(text)
    try:
        parts.port
    except ValueError:
        raise ValueError("server_url") from None
    if (
        parts.scheme != "https"
        or not parts.hostname
        or parts.username
        or parts.password
        or parts.path
        or parts.query
        or parts.fragment
    ):
        raise ValueError("server_url")
    return text
