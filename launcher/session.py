"""Launcher HTTPS host, authenticated invitations and loopback-only browser view."""

import base64
import hashlib
import hmac
import ipaddress
import secrets
import socket
import ssl
import tempfile
import threading
import time
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.request import HTTPSHandler, ProxyHandler, build_opener

import certifi
import httpx
import uvicorn
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID
from fastapi import HTTPException, Request
from mod import NoRedirect
from starlette.applications import Starlette
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import PlainTextResponse, RedirectResponse, StreamingResponse
from starlette.routing import Route

from pato.app import make_app

PORT = 18940


def local_ips(adapters=()):
    ips = {"127.0.0.1"}
    try:
        addresses = [
            record[4][0]
            for record in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)
        ]
    except OSError:
        addresses = []
    for candidate in [*addresses, *adapters]:
        ip = ipaddress.IPv4Address(candidate)
        if allowed_ip(ip):
            ips.add(str(ip))
    return ["127.0.0.1", *sorted(ips - {"127.0.0.1"})]


def allowed_ip(ip):
    return any(
        ip in ipaddress.ip_network(block)
        for block in (
            "10.0.0.0/8",
            "172.16.0.0/12",
            "192.168.0.0/16",
            "100.64.0.0/10",
            "127.0.0.1/32",
        )
    )


def token():
    return secrets.token_urlsafe(32)


def identity(ip):
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "PATO Live")])
    now = datetime.now(UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=730))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(
            x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(ip))]),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )
    return dict(
        ip=ip,
        cert=cert.public_bytes(serialization.Encoding.PEM).decode(),
        key=key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ).decode(),
    )


def trust(cert):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.load_verify_locations(cadata=cert)
    return ctx


def credentials(profile, ip):
    if "keys" not in profile:
        profile["keys"] = {
            p + "_" + role: token() for p in ("p1", "p2") for role in ("ingest", "view")
        }
    known = profile.setdefault("identities", {})
    if ip not in known or x509.load_pem_x509_certificate(
        known[ip]["cert"].encode()
    ).not_valid_after_utc <= datetime.now(UTC):
        known[ip] = identity(ip)
    return known[ip]


def player_config(host, keys, player):
    return {
        "ip": host["ip"],
        "cert": host["cert"],
        "user": player,
        "view": keys[player + "_view"],
        "ingest": keys[player + "_ingest"],
    }


class Pairing:
    def __init__(self, guest, replace_guest=None):
        self.guest = guest
        self.replace_guest = replace_guest
        self.lock = threading.Lock()
        self.secret = None
        self.deadline = 0

    def issue(self):
        with self.lock:
            self.secret = secrets.token_bytes(6)
            self.deadline = time.monotonic() + 600
            der = ssl.PEM_cert_to_DER_cert(self.guest["cert"])
            payload = (
                ipaddress.IPv4Address(self.guest["ip"]).packed
                + hashlib.sha256(der).digest()[:10]
                + self.secret
            )
        encoded = base64.b32encode(payload).decode()
        return "PATO-" + "-".join(encoded[i : i + 4] for i in range(0, len(encoded), 4))

    async def redeem(self, request: Request):
        supplied = request.headers.get("authorization", "")
        with self.lock:
            if (
                self.secret is None
                or time.monotonic() >= self.deadline
                or not hmac.compare_digest(
                    supplied.encode(), ("Pair " + self.secret.hex()).encode()
                )
            ):
                raise HTTPException(403, "Kod wygasł lub został już użyty.")
            self.secret = None
            if self.replace_guest:
                self.guest = self.replace_guest()
            return {k: self.guest[k] for k in ("view", "ingest")}


def accept(code, *, tunnel_port=None):
    parts = "".join(code.upper().split()).replace("-", "")
    if not parts.startswith("PATO") or len(parts) != 36:
        raise ValueError("Wklej cały kod PATO od gospodarza.")
    raw = base64.b32decode(parts[4:])
    ip = ipaddress.IPv4Address(raw[:4])
    if not allowed_ip(ip):
        raise ValueError("Kod musi wskazywać komputer w LAN lub VPN.")
    # Inspect the public certificate without sending credentials. Authenticate
    # its fingerprint from the invitation before making the actual HTTPS request.
    inspect = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    inspect.check_hostname = False
    inspect.verify_mode = ssl.CERT_NONE
    destination = ("127.0.0.1", tunnel_port) if tunnel_port else (str(ip), PORT)
    with socket.create_connection(destination, timeout=10) as sock:
        with inspect.wrap_socket(sock, server_hostname=str(ip)) as tls:
            der = tls.getpeercert(binary_form=True)
    if not hmac.compare_digest(hashlib.sha256(der).digest()[:10], raw[4:14]):
        raise ValueError("Ten serwer ma inny certyfikat niż zapisany w zaproszeniu.")
    cfg = {"ip": str(ip), "cert": ssl.DER_cert_to_PEM_cert(der), "user": "p2"}
    if tunnel_port:
        cfg["tunnel_port"] = tunnel_port
    with httpx.Client(verify=client_trust(cfg), trust_env=False, timeout=10) as client:
        result = client.post(
            address(cfg) + "/launcher/pair",
            headers={"Authorization": "Pair " + raw[14:].hex()},
        )
        if result.status_code == 403:
            raise ValueError("Kod wygasł lub został użyty. Poproś o nowy.")
        result.raise_for_status()
        keys = result.json()
    return {**cfg, "view": keys["view"], "ingest": keys["ingest"]}


def address(cfg):
    if "url" in cfg:
        # A self-hosted PATO server behind its own HTTPS proxy.
        return cfg["url"]
    if "tunnel_port" in cfg:
        return "https://127.0.0.1:" + str(cfg["tunnel_port"])
    return "https://" + cfg["ip"] + ":" + str(PORT)


def client_trust(cfg):
    if "url" in cfg:
        # Public certificate of a self-hosted server: the system store plus
        # the bundled Mozilla roots, with normal host name checks.
        context = ssl.create_default_context()
        context.load_verify_locations(certifi.where())
        return context
    context = trust(cfg["cert"])
    if "tunnel_port" in cfg:
        # TCP terminates locally; the verified ticket pins the remote host's
        # private certificate. System and public CA roots are not trusted here.
        context.check_hostname = False
    return context


def collector_transport(cfg):
    return build_opener(
        ProxyHandler({}), NoRedirect(), HTTPSHandler(context=client_trust(cfg))
    )


def check_connection(cfg):
    with httpx.Client(verify=client_trust(cfg), trust_env=False, timeout=10) as client:
        response = client.get(
            address(cfg) + "/api/v1/live", auth=(cfg["user"], cfg["view"])
        )
        response.raise_for_status()
        if "players" not in response.json():
            raise ValueError("Pod tym adresem nie odpowiada PATO.")


class Service:
    def __init__(self, app, ip, port, tls=None):
        self.socket = socket.socket()
        try:
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            self.socket.bind((ip, port))
            self.port = self.socket.getsockname()[1]
            with tempfile.TemporaryDirectory() as tmp:
                options = {}
                if tls:
                    for part in ("cert", "key"):
                        path = Path(tmp) / (part + ".pem")
                        path.write_text(tls[part], encoding="ascii")
                        options["ssl_" + part + "file"] = str(path)
                config = uvicorn.Config(
                    app,
                    access_log=False,
                    log_config=None,
                    proxy_headers=False,
                    ws="none",
                    http="h11",
                    loop="asyncio",
                    timeout_graceful_shutdown=2,
                    **options,
                )
                config.load()
            self.server = uvicorn.Server(config)
            self.thread = threading.Thread(
                target=self.server.run, kwargs={"sockets": [self.socket]}, daemon=True
            )
            self.thread.start()
            for _ in range(250):
                if self.server.started:
                    return
                if not self.thread.is_alive():
                    break
                time.sleep(0.02)
            self.server.should_exit = True
            raise RuntimeError("Usługa PATO nie uruchomiła się.")
        except BaseException:
            self.socket.close()
            raise

    def close(self):
        self.server.should_exit = True
        self.thread.join(4)
        self.socket.close()


def host_service(profile, host, folder, pairing):
    app = make_app(
        secrets=profile["keys"],
        db_path=folder / "flights.sqlite",
        stock=True,
        names=profile.get("names"),
        luna_url=profile.get("luna_url"),
    )
    app.add_api_route(
        "/launcher/pair", pairing.redeem, methods=["POST"], include_in_schema=False
    )
    return Service(app, host["ip"], PORT, host)


class BrowserView:
    """Supply viewer credentials only to the pinned host, never to the browser."""

    def __init__(self, cfg):
        self.session = token()
        self.ticket = None

        @asynccontextmanager
        async def life(app):
            async with httpx.AsyncClient(
                base_url=address(cfg),
                verify=client_trust(cfg),
                trust_env=False,
                auth=(cfg["user"], cfg["view"]),
                timeout=httpx.Timeout(10, read=30),
            ) as client:
                self.client = client
                yield

        app = Starlette(
            routes=[Route("/{path:path}", self.handle, methods=["GET", "POST"])],
            lifespan=life,
        )
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1"])
        self.service = Service(app, "127.0.0.1", 0)

    def url(self):
        self.ticket = token()
        return f"http://127.0.0.1:{self.service.port}/open/{self.ticket}"

    async def handle(self, request):
        path = request.url.path
        if self.ticket and hmac.compare_digest(
            path.encode(), ("/open/" + self.ticket).encode()
        ):
            self.ticket = None
            response = RedirectResponse(
                "/",
                headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"},
            )
            response.set_cookie(
                "pato_" + str(self.service.port),
                self.session,
                httponly=True,
                samesite="strict",
            )
            return response
        cookie = request.cookies.get("pato_" + str(self.service.port), "")
        if not hmac.compare_digest(cookie.encode(), self.session.encode()):
            return PlainTextResponse("Otwórz portal przyciskiem w PATO.", 403)
        if path != "/" and not path.startswith(("/api/v1/", "/assets/")):
            return PlainTextResponse("", 404)
        headers = {}
        content = None
        if request.method == "POST":
            intent = {
                "/api/v1/mission": "mission",
            }.get(path)
            if path.startswith("/api/v1/events/") and path.endswith("/reaction"):
                intent = "react"
            if not (
                intent
                and request.headers.get("x-pato-intent") == intent
                and request.headers.get("origin")
                == f"http://127.0.0.1:{self.service.port}"
            ):
                return PlainTextResponse("", 403)
            content = await request.body()
            if len(content) > 4096:
                return PlainTextResponse("", 413)
            headers = {"Content-Type": "application/json", "X-Pato-Intent": intent}
        # Use a fixed origin for every request including unusual paths.
        endpoint = self.client.base_url.copy_with(
            path=path, query=request.scope["query_string"]
        )
        try:
            upstream = await self.client.send(
                self.client.build_request(
                    request.method, endpoint, content=content, headers=headers
                ),
                stream=True,
            )
        except httpx.HTTPError:
            return PlainTextResponse("Gospodarz jest niedostępny.", 503)
        safe_headers = {
            k: v
            for k, v in upstream.headers.items()
            if k
            in (
                "content-type",
                "cache-control",
                "x-content-type-options",
                "content-security-policy",
            )
        }

        async def stream():
            try:
                async for data in upstream.aiter_bytes():
                    yield data
            finally:
                await upstream.aclose()

        return StreamingResponse(
            stream(), status_code=upstream.status_code, headers=safe_headers
        )
