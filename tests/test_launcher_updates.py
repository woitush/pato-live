
import base64
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from io import BytesIO

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient
from launcher.launcher_update import CHANNEL, DownloadCancelled, check_executable, download, verify_manifest
from pato.app import make_app


class LauncherUpdates(unittest.TestCase):
    def test_download_progress_and_cancellation(self):
        payload = b"a" * (300 * 1024)
        meta = {"sha256": hashlib.sha256(payload).hexdigest(), "size": len(payload)}
        progress = []
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            with patch("launcher.launcher_update.request", return_value=BytesIO(payload)):
                with self.assertRaises(DownloadCancelled):
                    download("", {}, meta, dest,
                             progress=lambda *pair: progress.append(pair), cancelled=lambda: bool(progress))
            self.assertEqual(progress, [(256 * 1024, len(payload))])
            self.assertEqual(list(dest.iterdir()), [])
            with patch("launcher.launcher_update.request", return_value=BytesIO(payload)):
                download("", {}, meta, dest, progress=lambda *pair: progress.append(pair))
            self.assertEqual(progress[-1], (len(payload), len(payload)))
            self.assertEqual((dest / "candidate.exe").read_bytes(), payload)

    def test_signed_manifest_and_executable_integrity(self):
        key = Ed25519PrivateKey.generate()
        payload = b"fixture EXE"
        doc = dict(channel=CHANNEL, build=2, version="test", notes="Signed",
                   size=len(payload), sha256=hashlib.sha256(payload).hexdigest())
        message = json.dumps(doc, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode("ascii")
        signed = {**doc, "signature": base64.b64encode(key.sign(message)).decode()}
        pub = key.public_key().public_bytes_raw()
        self.assertEqual(verify_manifest(json.dumps(signed).encode(), pub), doc)
        with self.assertRaises(InvalidSignature):
            verify_manifest(json.dumps({**signed, "build": 3}).encode(), pub)
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp) / "candidate.exe"
            binary.write_bytes(payload)
            check_executable(binary, doc)
            binary.write_bytes(payload[:-1])
            with self.assertRaises(ValueError):
                check_executable(binary, doc)

    def test_update_channel_requires_viewer_and_is_disabled_in_demo(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            updates = root / "launcher-updates"
            updates.mkdir()
            (updates / "manifest.json").write_text("{}")
            digest = "f" * 64
            (updates / (digest + ".exe")).write_bytes(b"fixture")
            keys = {f"PATO_{p.upper()}_{kind}": p + kind + "x" * 35
                    for p in ("p1", "p2") for kind in ("VIEW", "INGEST")}
            with TestClient(make_app(db_path=root / "pato.db", secrets={f"{p}_{k.lower()}": keys[f"PATO_{p.upper()}_{k}"] for p in ("p1", "p2") for k in ("VIEW", "INGEST")})) as client:
                self.assertEqual(client.get("/api/v1/launcher-update/manifest").status_code, 401)
                self.assertEqual(client.get("/api/v1/launcher-update/manifest", auth=("p1", keys["PATO_P1_VIEW"])).status_code, 200)
                route = "/api/v1/launcher-update/" + digest + ".exe"
                self.assertEqual(client.get(route).status_code, 401)
                self.assertEqual(client.get(route, auth=("p2", keys["PATO_P2_VIEW"])).content, b"fixture")
                self.assertEqual(client.get("/api/v1/launcher-update/garbage.exe", auth=("p2", keys["PATO_P2_VIEW"])).status_code, 404)
            with TestClient(make_app(demo_mode=True, db_path=root / "demo.db")) as client:
                self.assertEqual(client.get("/api/v1/launcher-update/manifest").status_code, 404)
