"""Launcher rules: manifest, mod scan, Telemachus setup, profiles, texts, sessions.

The first classes need only the standard library. The session classes need the
launcher build requirements (cryptography, pywin32, magic-wormhole) and Windows;
they are skipped elsewhere.
"""

import hashlib
import importlib.util
import json
import queue
import re
import socket
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / "launcher"
for path in (LAUNCHER, ROOT, ROOT / "collector"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import i18n  # noqa: E402
import mods  # noqa: E402
import profiles  # noqa: E402
import setup_checks  # noqa: E402

CONFIG_XML = """<?xml version="1.0" encoding="utf-8"?>
<config>
  <setting name="PORT">8085</setting>
  <setting name="IPADDRESS">0.0.0.0</setting>
</config>
"""


def fake_game(root, version="1.12.5"):
    game = Path(root) / "KSP"
    (game / "GameData/Squad").mkdir(parents=True)
    (game / "KSP_x64.exe").write_bytes(b"")
    if version:
        (game / "readme.txt").write_text(f"Kerbal Space Program\nVersion {version}.3190\n")
    return game


def fake_archive(path, dll=b"telemachus"):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("GameData/Telemachus/Plugins/Telemachus.dll", dll)
        z.writestr("GameData/Telemachus/Plugins/websocket-sharp.dll", b"ws")
        z.writestr("GameData/Telemachus/" + mods.CONFIG.as_posix(), CONFIG_XML)
    return path


def has(*names):
    return all(importlib.util.find_spec(n) for n in names)


class Manifest(unittest.TestCase):
    def test_pinned_archive_matches_the_installer(self):
        manifest = setup_checks.load_manifest()
        telemachus = next(c for c in manifest["components"] if c["id"] == "telemachus")
        self.assertEqual(telemachus["archive_sha256"], mods.MOD_SHA)
        self.assertEqual(telemachus["archive"], mods.ARCHIVE)
        self.assertEqual(telemachus["role"], "required")
        build = (LAUNCHER / "build.ps1").read_text("utf-8")
        self.assertIn(mods.MOD_SHA, build)

    def test_every_component_is_well_formed(self):
        manifest = setup_checks.load_manifest()
        for c in manifest["components"]:
            self.assertIn(c["role"], ("required", "optional"))
            self.assertTrue(c["folder"] and c["name"])
            if c.get("installable"):
                self.assertRegex(c["archive_sha256"], r"^[0-9a-f]{64}$")
                for digest in c["files_sha256"].values():
                    self.assertRegex(digest, r"^[0-9a-f]{64}$")

    def test_icons_match_the_release_image_list(self):
        from pato.media import LAUNCHER_IMAGES

        files = {"_internal/assets/" + p.name: p for p in (LAUNCHER / "assets").iterdir()}
        self.assertEqual(set(files), set(LAUNCHER_IMAGES))
        for name, path in files.items():
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), LAUNCHER_IMAGES[name], name)

    def test_icons_exist_in_every_size(self):
        for size in (16, 24, 32, 48, 64, 128, 256):
            data = (LAUNCHER / f"assets/pato-{size}.png").read_bytes()
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        ico = (LAUNCHER / "assets/pato.ico").read_bytes()
        self.assertEqual(ico[:4], b"\x00\x00\x01\x00")
        self.assertGreaterEqual(int.from_bytes(ico[4:6], "little"), 7)


class Texts(unittest.TestCase):
    def test_both_languages_have_every_text_and_placeholder(self):
        for key, pair in i18n.S.items():
            self.assertEqual(len(pair), 2, key)
            self.assertTrue(all(pair), key)
            fields = [set(re.findall(r"{(\w+)}", text)) for text in pair]
            self.assertEqual(fields[0], fields[1], key)

    def test_every_key_the_code_uses_exists(self):
        used = set()
        for file in LAUNCHER.glob("*.py"):
            if file.name == "i18n.py":
                continue
            text = file.read_text("utf-8")
            used |= set(re.findall(r"""\bt\(\s*["']([a-z0-9_]+)["']\s*[,)]""", text))
        self.assertFalse(used - i18n.S.keys())
        built = {"step_game", "check_ksp_ok", "check_ksp_untested", "check_ksp_unknown",
                 "check_ksp_unsupported", "role_required", "role_optional", "role_unsupported",
                 "state_ok", "state_present", "state_missing", "state_incomplete",
                 "state_unverified", "state_conflict", "mode_host", "mode_join", "mode_server",
                 "mode_host_desc", "st_http_401", "st_http_409", "st_http_429",
                 "err_server_url", "err_server_player", "err_server_secrets",
                 "st_starting_host", "st_starting_join", "st_starting_server",
                 "st_unreachable_host", "st_unreachable_join", "st_unreachable_server",
                 "nav_play", "nav_manage", "nav_settings", "seat_p1", "seat_p2"}
        self.assertFalse(built - i18n.S.keys())

    def test_known_messages_translate(self):
        i18n.set_language("en")
        try:
            self.assertEqual(i18n.message("Kod wygasł lub został użyty. Poproś o nowy."),
                             "The code expired or was used. Ask for a new one.")
            self.assertIn("127.0.0.1:18790", i18n.message(
                "Ustawić telemetrię gry na 127.0.0.1:18790? PATO zachowa kopię konfiguracji moda."))
            self.assertEqual(i18n.message("anything else"), "anything else")
            self.assertEqual(i18n.t("start_session"), "▶  START SESSION")
        finally:
            i18n.set_language("pl")
        self.assertEqual(i18n.t("start_session"), "▶  START SESJI")


class Detection(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.manifest = setup_checks.load_manifest()

    def tearDown(self):
        self.tmp.cleanup()

    def test_ksp_version_and_support(self):
        game = fake_game(self.tmp.name)
        self.assertTrue(setup_checks.valid_game(game))
        self.assertEqual(setup_checks.ksp_version(game), "1.12.5")
        self.assertEqual(setup_checks.ksp_state("1.12.5", self.manifest), "ok")
        self.assertEqual(setup_checks.ksp_state("1.12.3", self.manifest), "untested")
        self.assertEqual(setup_checks.ksp_state("1.11.2", self.manifest), "unsupported")
        self.assertEqual(setup_checks.ksp_state(None, self.manifest), "unknown")
        (game / "readme.txt").unlink()
        (game / "buildID64.txt").write_text("build id = 03190\nBranch: release-1.12.3\n")
        self.assertEqual(setup_checks.ksp_version(game), "1.12.3")
        self.assertFalse(setup_checks.valid_game(Path(self.tmp.name)))

    def test_avc_version_files_need_not_be_strict_json(self):
        folder = Path(self.tmp.name) / "Mod"
        folder.mkdir()
        (folder / "Mod.version").write_text('{"VERSION": {"MAJOR": 22, "MINOR": 3, "PATCH": 1,},}')
        self.assertEqual(setup_checks.version_file(folder), "22.3.1")

    def test_mod_scan_classifies_without_touching(self):
        game = fake_game(self.tmp.name)
        for name in ("SCANsat", "MechJeb2", "Kopernicus"):
            (game / "GameData" / name).mkdir()
        rows, others = setup_checks.scan_mods(game, self.manifest)
        by_id = {r["id"]: r for r in rows}
        self.assertEqual(by_id["telemachus"]["state"], "missing")
        self.assertEqual(by_id["scansat"]["state"], "present")
        self.assertEqual(by_id["luna"]["state"], "missing")
        self.assertEqual(others, ["Kopernicus", "MechJeb2"])  # Squad is stock
        # A Telemachus build that PATO did not approve is reported, not replaced.
        plugins = game / "GameData/Telemachus/Plugins"
        plugins.mkdir(parents=True)
        (plugins / "Telemachus.dll").write_bytes(b"other build")
        (plugins / "websocket-sharp.dll").write_bytes(b"ws")
        rows, _ = setup_checks.scan_mods(game, self.manifest)
        row = next(r for r in rows if r["id"] == "telemachus")
        self.assertEqual((row["state"], row["role"]), ("unverified", "unsupported"))
        self.assertEqual((plugins / "Telemachus.dll").read_bytes(), b"other build")
        (plugins / "websocket-sharp.dll").unlink()
        rows, _ = setup_checks.scan_mods(game, self.manifest)
        self.assertEqual(next(r for r in rows if r["id"] == "telemachus")["state"], "incomplete")

    def test_unsupported_list_from_the_manifest(self):
        game = fake_game(self.tmp.name)
        (game / "GameData/OldTelemetry").mkdir()
        manifest = dict(self.manifest, unsupported=[{"folder": "OldTelemetry", "reason": "x"}])
        rows, others = setup_checks.scan_mods(game, manifest)
        self.assertIn("conflict", [r["state"] for r in rows if r["name"] == "OldTelemetry"])
        self.assertNotIn("OldTelemetry", others)

    def test_readiness_and_diagnostics_carry_no_secrets(self):
        game = fake_game(self.tmp.name)
        keys = {c[0] for c in setup_checks.readiness(game, self.manifest)}
        self.assertFalse(keys - i18n.S.keys())
        self.assertIn("check_telemachus_missing", keys)
        self.assertEqual(setup_checks.readiness(Path(self.tmp.name), self.manifest)[0][0],
                         "check_game_missing")
        store = {
            "v": 2, "active": "a", "keys": {"p1_view": "SECRET-VIEW-TOKEN-123"},
            "profiles": {"a": {"name": "X", "mode": "server", "server": {
                "url": "https://private.example.net", "user": "p2",
                "view": "SECRET-PASSWORD-456", "ingest": "SECRET-INGEST-789"}}},
        }
        report = setup_checks.diagnostics(game, self.manifest, store, version="t")
        for secret in ("SECRET", "private.example.net"):
            self.assertNotIn(secret, report)
        self.assertIn("player p2", report)


class TelemachusSetup(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.game = fake_game(self.tmp.name)
        self.archive = fake_archive(Path(self.tmp.name) / "t.zip")
        digest = hashlib.sha256(self.archive.read_bytes()).hexdigest()
        self.sha = patch.object(mods, "MOD_SHA", digest)
        self.sha.start()

    def tearDown(self):
        self.sha.stop()
        self.tmp.cleanup()

    def test_wrong_archive_is_refused_before_anything_moves(self):
        bad = fake_archive(Path(self.tmp.name) / "bad.zip", dll=b"tampered")
        with self.assertRaises(ValueError):
            mods.install_mod(self.game, bad)
        self.assertFalse((self.game / "GameData/Telemachus").exists())
        mods.install_mod(self.game, self.archive)
        with self.assertRaises(ValueError):
            mods.replace_mod(self.game, bad)
        self.assertTrue((self.game / "GameData/Telemachus/Plugins/Telemachus.dll").exists())

    def test_install_sets_loopback_and_replace_keeps_a_backup(self):
        port = mods.install_mod(self.game, self.archive)
        config = self.game / "GameData/Telemachus" / mods.CONFIG
        _, host, value = mods.read_config(config)
        self.assertEqual((host.text, int(value.text)), ("127.0.0.1", port))
        (self.game / "GameData/Telemachus/extra.txt").write_text("player file")
        new_port, saved = mods.replace_mod(self.game, self.archive)
        self.assertEqual(saved.parent, self.game / "PATO-backups")
        self.assertEqual(new_port, port)  # the port the player had, while still free
        self.assertEqual((saved / "extra.txt").read_text(), "player file")
        self.assertFalse((self.game / "GameData/Telemachus/extra.txt").exists())
        self.assertFalse(str(saved).startswith(str(self.game / "GameData")))

    def test_failed_replace_puts_the_old_folder_back(self):
        mods.install_mod(self.game, self.archive)
        marker = self.game / "GameData/Telemachus/mine.txt"
        marker.write_text("keep")
        with patch.object(mods, "install_mod", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                mods.replace_mod(self.game, self.archive)
        self.assertEqual(marker.read_text(), "keep")

    def test_a_locked_folder_is_left_whole(self):
        """If the game holds a file open, the rename fails and nothing changes."""
        mods.install_mod(self.game, self.archive)
        before = sorted(p.name for p in (self.game / "GameData/Telemachus").rglob("*"))
        with patch.object(mods.os, "rename", side_effect=PermissionError("in use")):
            with self.assertRaises(PermissionError):
                mods.replace_mod(self.game, self.archive)
        self.assertEqual(sorted(p.name for p in (self.game / "GameData/Telemachus").rglob("*")), before)

    def test_prepare_asks_before_installing_and_respects_no(self):
        asked = []
        self.assertIsNone(mods.prepare_mod(self.game, lambda q: asked.append(q) or False, False,
                                           archive=self.archive))
        self.assertEqual(len(asked), 1)
        self.assertFalse((self.game / "GameData/Telemachus").exists())
        with self.assertRaises(ValueError):
            mods.prepare_mod(self.game, lambda q: True, True, archive=self.archive)
        port = mods.prepare_mod(self.game, lambda q: True, False, archive=self.archive)
        self.assertEqual(setup_checks.telemetry_endpoint(self.game), ("127.0.0.1", port))


class Profiles(unittest.TestCase):
    V1 = {
        "game": "D:/KSP", "role": "guest", "ip": "192.168.1.20",
        "names": {"p1": "Ola", "p2": "Kuba"}, "luna_url": "",
        "keys": {"p1_view": "a"}, "identities": {"127.0.0.1": {}},
        "guest": {"ip": "192.168.1.20", "cert": "C", "user": "p2", "view": "v", "ingest": "i"},
        "last_join": "lan",
    }

    def test_version_1_settings_move_into_one_profile(self):
        store = profiles.migrate(json.loads(json.dumps(self.V1)))
        self.assertEqual(store["v"], 2)
        self.assertTrue(store["setup_done"])
        self.assertEqual(store["game"], "D:/KSP")
        self.assertEqual(store["keys"], {"p1_view": "a"})
        profile = profiles.active(store)
        self.assertEqual((profile["mode"], profile["name"]), ("join", "Kuba"))
        self.assertEqual(profile["guest"]["ip"], "192.168.1.20")
        # The host side of the same file is kept as its own profile.
        host = store["profiles"]["host"]
        self.assertEqual((host["mode"], host["ip"], host["names"]["p1"]), ("host", "192.168.1.20", "Ola"))
        profiles.check(store)
        self.assertEqual(profiles.migrate(store), store)
        host_last = profiles.migrate(dict(json.loads(json.dumps(self.V1)), role="host"))
        self.assertEqual(profiles.active(host_last)["mode"], "host")
        self.assertIn("guest", host_last["profiles"]["join"])

    def test_restored_settings_are_checked(self):
        for bad in ({"v": 2, "profiles": []}, {"v": 2, "profiles": {"a": {"name": "x", "mode": "spy"}}},
                    {"v": 2, "profiles": {}, "active": "gone"},
                    {"v": 2, "profiles": {"a": {"name": "x", "mode": "join", "guest": {"cert": "c"}}}}):
            with self.assertRaises(ValueError):
                profiles.check(profiles.migrate(bad))

    def test_empty_and_unfinished_settings_open_the_wizard(self):
        self.assertFalse(profiles.migrate({})["setup_done"])
        store = profiles.migrate({"game": "D:/KSP"})
        self.assertFalse(store["setup_done"])
        self.assertIsNone(profiles.active(store))
        with self.assertRaises(ValueError):
            profiles.migrate({"v": 3})

    def test_profile_list_operations(self):
        store = profiles.migrate({})
        a = profiles.add(store, profiles.new_profile("A"))
        b = profiles.add(store, profiles.new_profile("B", "join"))
        profiles.touch(store, a)
        self.assertEqual([pid for pid, _ in profiles.ordered(store)][0], a)
        profiles.remove(store, a)
        self.assertEqual(store["active"], b)
        with self.assertRaises(ValueError):
            profiles.new_profile("C", "spectator")

    def test_self_hosted_server_address_rules(self):
        good = {"url": "https://pato.example:8443/", "user": "p1", "view": "v", "ingest": "i"}
        self.assertEqual(profiles.server_config(good)["url"], "https://pato.example:8443")
        for url in ("http://pato.example", "https://pato.example/pato", "https://u:p@pato.example",
                    "https://pato.example?x=1", "pato.example", "https://pato.example:99999"):
            with self.assertRaises(ValueError, msg=url):
                profiles.server_config(dict(good, url=url))
        with self.assertRaisesRegex(ValueError, "server_player"):
            profiles.server_config(dict(good, user="p3"))
        with self.assertRaisesRegex(ValueError, "server_secrets"):
            profiles.server_config(dict(good, ingest=" "))


@unittest.skipUnless(has("cryptography", "uvicorn", "fastapi", "httpx"), "launcher build requirements")
class ServerAddress(unittest.TestCase):
    def test_self_hosted_server_uses_public_trust(self):
        import ssl

        import session

        cfg = {"url": "https://pato.example", "user": "p1", "view": "v", "ingest": "i"}
        self.assertEqual(session.address(cfg), "https://pato.example")
        context = session.client_trust(cfg)
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)


@unittest.skipUnless(sys.platform == "win32" and has("cryptography", "win32crypt", "wormhole"),
                     "Windows launcher requirements")
class Sessions(unittest.TestCase):
    """Host and guest controllers on one PC over loopback, as two launchers would."""

    def setUp(self):
        import controller

        self.controller = controller
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.port = self.dead_port()

    def tearDown(self):
        for c in getattr(self, "made", []):
            c.shutdown()
        self.tmp.cleanup()

    @staticmethod
    def dead_port():
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            return s.getsockname()[1]

    def make(self, name):
        folder = self.root / name
        folder.mkdir()
        store = {"v": 2, "profiles": {}}
        events = queue.SimpleQueue()
        c = self.controller.Controller(folder, store, lambda: None, events)
        self.made = getattr(self, "made", []) + [c]
        return c, events

    def wait(self, c, events, kinds, timeout=30):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            try:
                kind, value = events.get(timeout=0.2)
            except queue.Empty:
                continue
            result = c.event(kind, value)
            if result and result[0] in kinds:
                return result
        self.fail(f"no {kinds} event")

    def start(self, c, events, profile, code=None):
        c.start(profile, self.root, self.port, True, code=code, launch_ksp=False)
        return self.wait(c, events, ("started", "error"))

    def test_host_join_and_failures(self):
        host, host_events = self.make("host")
        result = self.start(host, host_events, profiles.new_profile("Host", "host"))
        self.assertEqual(result, ("started", "host"))
        self.assertTrue(host.running)
        self.assertTrue(host.host.server.config.app.state.store.stock)
        self.assertEqual(self.wait(host, host_events, ("collector",))[1][0], self.controller.WAITING)

        guest, guest_events = self.make("guest")
        joiner = profiles.new_profile("Guest", "join")
        # A mistyped code fails without a session.
        kind, error = self.start(guest, guest_events, joiner, code="PATO-NOPE")
        self.assertEqual(kind, "error")
        self.assertFalse(guest.running)
        code = host.invite_lan()
        self.assertEqual(self.start(guest, guest_events, joiner, code=code), ("started", "join"))
        self.assertEqual(joiner["last_join"], "lan")
        self.assertEqual(joiner["guest"]["ip"], "127.0.0.1")
        guest.stop()
        # A used code is refused; the remembered host works without one.
        other, other_events = self.make("other")
        kind, error = self.start(other, other_events, profiles.new_profile("O", "join"), code=code)
        self.assertEqual(kind, "error")
        self.assertIn("Kod", str(error))
        self.assertEqual(self.start(guest, guest_events, joiner), ("started", "join"))

        # The host goes away: the guest's watch reports it within one period.
        host.stop()
        self.assertEqual(self.wait(guest, guest_events, ("health",), timeout=25), ("health", False))
        guest.stop()
        # Joining a host that is not running fails as a network error.
        kind, error = self.start(guest, guest_events, joiner)
        self.assertEqual(kind, "error")
        self.assertIsInstance(error, (OSError, __import__("httpx").TransportError))

    def test_self_hosted_server_failure_is_reported(self):
        c, events = self.make("server")
        profile = profiles.new_profile("S", "server")
        profile["server"] = {"url": f"https://127.0.0.1:{self.dead_port()}", "user": "p1",
                             "view": "v", "ingest": "i"}
        kind, error = self.start(c, events, profile)
        self.assertEqual(kind, "error")
        self.assertFalse(c.running)


class CollectorStates(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "win32" and has("win32crypt", "wormhole", "cryptography"),
                         "Windows launcher requirements")
    def test_status_lines(self):
        import controller as c

        self.assertEqual(c.collector_state("telemetria podlaczona"), (c.LIVE, None))
        self.assertEqual(c.collector_state("oczekiwanie na lot"), (c.FLIGHT, None))
        self.assertEqual(c.collector_state("brak polaczenia: URLError"), (c.WAITING, None))
        self.assertEqual(c.collector_state("brak polaczenia: HTTPError 401"), (c.OFFLINE, "http_401"))
        self.assertTrue(c.is_internet_code("PATO-NET-7-a-b-c"))
        self.assertTrue(c.is_internet_code("7-a-b-c"))
        self.assertFalse(c.is_internet_code("PATO-ABCD"))


if __name__ == "__main__":
    unittest.main()
