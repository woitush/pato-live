"""A single guest connection to the host's PATO HTTPS service over Magic Wormhole."""

import io
import os
import re
import threading
from concurrent.futures import Future
from contextlib import suppress

from twisted.internet import defer, endpoints, protocol, reactor
import certifi
from twisted.protocols.portforward import ProxyClient, ProxyClientFactory
from wormhole import ReconnectingPeer, create
from wormhole.cli.public_relay import MAILBOX_RELAY, TRANSIT_RELAY
from wormhole._dilation.subchannel import AlreadyClosedError

APP = "pato-live.github/internet-v1"
CHANNEL = "pato-https-v1"
PREFIX = "PATO-NET-"
_lock = threading.Lock()
_thread = None


def start_reactor():
    global _thread
    with _lock:
        if _thread is None:
            os.environ.setdefault("SSL_CERT_FILE", certifi.where())
            _thread = threading.Thread(
                target=reactor.run, kwargs={"installSignalHandlers": False}, daemon=True
            )
            _thread.start()


def parse_code(text):
    code = text.strip().lower().removeprefix(PREFIX.lower())
    if not re.fullmatch(r"[0-9]{1,14}(?:-[a-z]+){3}", code):
        raise ValueError("Wklej cały kod internetowy PATO-NET od gospodarza.")
    return code


class SlowReader:
    """Bound TCP backlog when the remote browser stops consuming a subchannel."""

    def __init__(self):
        self.pending = None

    def pauseProducing(self):
        self.pending = 0

    def resumeProducing(self):
        self.pending = None

    def stopProducing(self):
        pass


class BridgeClient(ProxyClient):
    def connectionLost(self, reason):
        if self.peer:
            peer, self.peer = self.peer, None
            peer.peer = None
            peer.close_transport()

    def connectionMade(self):
        if self.peer.closed:
            self.transport.loseConnection()
            return
        self.peer.setPeer(self)
        tcp, channel = (
            (self.peer.transport, self.transport)
            if self.peer.factory.local_tcp
            else (self.transport, self.peer.transport)
        )
        channel.registerProducer(tcp, True)
        tcp.registerProducer(self.peer.reader, True)

    def dataReceived(self, data):
        if self.peer:
            self.peer.forward(
                self.peer.transport, data, to_tcp=self.peer.factory.local_tcp
            )


class Bridge(protocol.Protocol):
    """Connect only to the endpoint chosen locally by this launcher."""

    def connectionMade(self):
        self.peer = None
        self.buffer = bytearray()
        self.closed = False
        self.reader = SlowReader()
        factory = ProxyClientFactory()
        factory.protocol = BridgeClient
        factory.setServer(self)
        self.factory.active.add(self)
        self.connection = self.factory.destination.connect(factory)
        self.connection.addErrback(
            lambda failure: self.transport.loseConnection() if not self.closed else None
        )

    def setPeer(self, peer):
        self.peer = peer
        if self.closed:
            peer.transport.loseConnection()
        elif self.buffer:
            self.forward(
                peer.transport, bytes(self.buffer), to_tcp=not self.factory.local_tcp
            )
            self.buffer.clear()

    def dataReceived(self, data):
        if self.peer:
            self.forward(self.peer.transport, data, to_tcp=not self.factory.local_tcp)
        elif len(self.buffer) + len(data) <= 256 * 1024:
            self.buffer.extend(data)
        else:
            self.transport.loseConnection()

    def forward(self, destination, data, to_tcp):
        if self.closed:
            return
        if to_tcp and self.reader.pending is not None:
            self.reader.pending += len(data)
            if self.reader.pending > 2 * 1024 * 1024:
                self.transport.loseConnection()
                return
        try:
            destination.write(data)
        except AlreadyClosedError:
            self.close_transport()

    def close_transport(self):
        if not self.closed:
            self.closed = True
            with suppress(AlreadyClosedError):
                self.transport.loseConnection()

    def connectionLost(self, reason):
        self.closed = True
        self.factory.active.discard(self)
        if self.peer:
            other, self.peer = self.peer, None
            other.peer = None
            with suppress(AlreadyClosedError):
                other.transport.loseConnection()
        elif getattr(self, "connection", None) and not self.connection.called:
            self.connection.cancel()


class BridgeFactory(protocol.Factory):
    protocol = Bridge

    def __init__(self, destination, *, local_tcp=False):
        self.destination = destination
        self.local_tcp = local_tcp
        self.active = set()


class Link:
    """All network state belongs to the reactor; UI notifications are queued by the caller."""

    def __init__(self, report, *, relay_only=False):
        self.report = report
        self.relay_only = relay_only
        self.ready = Future()
        self.worm = self.listener = self.factory = self.task = None
        self.closed = False

    def host(self, ip, port, issue):
        self._start((ip, port, issue), None)

    def join(self, code):
        self._start(None, parse_code(code))
        return self.ready.result(timeout=125)

    def _start(self, target, code):
        start_reactor()
        reactor.callFromThread(self._begin, target, code)

    def _begin(self, target, code):
        if self.closed:
            return
        self.task = self._setup(target, code)
        self.task.addErrback(self._failed)

    @defer.inlineCallbacks
    def _setup(self, target, code):
        w = self.worm = create(
            APP,
            MAILBOX_RELAY,
            reactor,
            dilation=True,
            stderr=io.StringIO(),
            versions={"role": "host" if target else "guest"},
        )
        if target:
            w.allocate_code(code_length=3)
            allocated = yield w.get_code().addTimeout(25, reactor)
            self.report("code", PREFIX + allocated)
        else:
            w.set_code(code)
        versions = yield w.get_versions().addTimeout(600 if target else 45, reactor)
        if versions.get("role") != ("guest" if target else "host"):
            raise ValueError("Po obu stronach wybrano ten sam tryb.")
        channel = w.dilate(
            transit_relay_location=TRANSIT_RELAY,
            no_listen=self.relay_only,
            expected_subprotocols=[CHANNEL] if target else [],
            on_status_update=self._status,
        )
        yield channel.when_dilated().addTimeout(45, reactor)
        if target:
            ip, port, issue = target
            self.factory = BridgeFactory(
                endpoints.TCP4ClientEndpoint(reactor, ip, port, timeout=5)
            )
            self.listener = yield channel.listener_for(CHANNEL).listen(self.factory)
            w.send_message(issue().encode("ascii"))
            self.ready.set_result(None)
        else:
            ticket = yield w.get_message().addTimeout(15, reactor)
            if len(ticket) > 100 or not ticket.startswith(b"PATO-"):
                raise ValueError("Gospodarz nie udostępnił sesji PATO.")
            self.factory = BridgeFactory(channel.connector_for(CHANNEL), local_tcp=True)
            self.listener = reactor.listenTCP(0, self.factory, interface="127.0.0.1")
            self.ready.set_result(
                (ticket.decode("ascii"), self.listener.getHost().port)
            )
        self.report("connected", "Połączenie internetowe PATO aktywne.")
        # One small authenticated control message explicitly ends the session.
        # All actual data, including SSE, uses Dilation, not the public mailbox.
        yield w.get_message()
        self._end("Drugi gracz zakończył sesję internetową.")

    def _status(self, status):
        if isinstance(status.peer_connection, ReconnectingPeer):
            self.report(
                "status", "Przerwa w połączeniu. PATO próbuje połączyć ponownie."
            )

    def _failed(self, failure):
        self.failure = failure
        if not self.closed:
            self._end(
                "Nie udało się utrzymać połączenia internetowego ("
                + failure.type.__name__
                + "). Wygeneruj nowy kod i sprawdź dostęp do internetu."
            )

    def _end(self, message):
        if self.closed:
            return
        self.closed = True
        if not self.ready.done():
            self.ready.set_exception(ValueError(message))
        if self.listener:
            self.listener.stopListening()
        if self.factory:
            for connection in list(self.factory.active):
                connection.close_transport()
        if self.worm:
            if self.ready.done() and not self.ready.exception():
                self.worm.send_message(b"bye")
            self.worm.close().addErrback(lambda _: None)
        self.report("ended", message)

    def close(self):
        reactor.callFromThread(self._end, "Połączenie internetowe zakończone.")
