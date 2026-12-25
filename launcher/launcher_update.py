
"""Download and verify a signed update for a portable PATO launcher."""

import base64
import hashlib
import json
from pathlib import Path
import tempfile
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request
from urllib.parse import urlsplit

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

CHANNEL = "pato-private-windows-x64"
LIMIT = 100 * 1024 * 1024
ROUTE = "/api/v1/launcher-update"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def verify_manifest(raw, public_key):
    if len(raw) > 16_384:
        raise ValueError("Update metadata too large")
    doc = json.loads(raw)
    if set(doc) != {"channel", "build", "version", "notes", "size", "sha256", "signature"}:
        raise ValueError("Invalid update metadata")
    signature = base64.b64decode(doc.pop("signature"), validate=True)
    message = json.dumps(doc, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    Ed25519PublicKey.from_public_bytes(public_key).verify(signature, message)
    if (doc["channel"] != CHANNEL or type(doc["build"]) is not int or doc["build"] < 1
        or type(doc["size"]) is not int or not 1 <= doc["size"] <= LIMIT
        or not isinstance(doc["version"], str) or not 1 <= len(doc["version"]) <= 40
        or not isinstance(doc["notes"], str) or len(doc["notes"]) > 400
        or not isinstance(doc["sha256"], str)
        or len(doc["sha256"]) != 64 or any(c not in "0123456789abcdef" for c in doc["sha256"])):
        raise ValueError("Invalid update metadata")
    return doc


def request(base, profile, suffix):
    endpoint = urlsplit(base)
    if (endpoint.scheme != "https" or not endpoint.hostname or endpoint.username or endpoint.password
        or endpoint.path not in ("", "/") or endpoint.query or endpoint.fragment):
        raise ValueError("An HTTPS update host is required")
    auth = base64.b64encode(f"{profile['user']}:{profile['password']}".encode()).decode()
    url = base.rstrip("/") + ROUTE + suffix
    return build_opener(ProxyHandler({}), NoRedirect()).open(
        Request(url, headers={"Authorization": "Basic " + auth}), timeout=8
    )


def available(base, profile, public_key, current):
    with request(base, profile, "/manifest") as response:
        raw = response.read(16_385)
    meta = verify_manifest(raw, public_key)
    return (raw, meta) if meta["build"] > current else None


def check_executable(path, meta):
    with path.open("rb") as stream:
        if path.stat().st_size != meta["size"] or hashlib.file_digest(stream, "sha256").hexdigest() != meta["sha256"]:
            raise ValueError("Update checksum mismatch")


class DownloadCancelled(Exception):
    """The pilot cancelled a launcher download."""


def download(base, profile, meta, directory, *, progress=None, cancelled=None):
    with tempfile.NamedTemporaryFile(dir=directory, suffix=".download", delete=False) as stream:
        temp = Path(stream.name)
    try:
        with request(base, profile, "/" + meta["sha256"] + ".exe") as response, temp.open("wb") as stream:
            left = meta["size"]
            while left:
                if cancelled and cancelled():
                    raise DownloadCancelled()
                chunk = response.read(min(left, 256 * 1024))
                if not chunk:
                    raise ValueError("Incomplete update")
                stream.write(chunk)
                left -= len(chunk)
                if progress:
                    progress(meta["size"] - left, meta["size"])
            if response.read(1):
                raise ValueError("Update larger than expected")
        check_executable(temp, meta)
        if cancelled and cancelled():
            raise DownloadCancelled()
        temp.replace(directory / "candidate.exe")
    finally:
        temp.unlink(missing_ok=True)
