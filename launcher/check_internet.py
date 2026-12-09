"""Opt-in acceptance test: public rendezvous and transit, synthetic data only."""

import queue
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import httpx
import internet
import session


def run():
    events = queue.Queue()
    host = internet.Link(
        lambda event, value: events.put((event, value)), relay_only=True
    )
    guest = internet.Link(lambda *_: None, relay_only=True)
    with tempfile.TemporaryDirectory() as tmp:
        profile = {}
        identity = session.credentials(profile, "127.0.0.1")
        pairing = session.Pairing(
            session.player_config(identity, profile["keys"], "p2")
        )
        service = session.host_service(profile, identity, Path(tmp), pairing)
        try:
            host.host(identity["ip"], session.PORT, pairing.issue)
            event, value = events.get(timeout=40)
            if event != "code":
                if getattr(host, "failure", None):
                    host.failure.raiseException()
                raise RuntimeError(value)
            ticket, port = guest.join(value)
            cfg = session.accept(ticket, tunnel_port=port)
            session.check_connection(cfg)
            with httpx.Client(
                base_url=session.address(cfg),
                verify=session.client_trust(cfg),
                trust_env=False,
                timeout=15,
            ) as client:
                sample = dict(
                    schema_version=1,
                    session_id=str(uuid.uuid4()),
                    sequence=1,
                    observed_at_utc=datetime.now(timezone.utc).isoformat(),
                    quality="flight",
                    body="Kerbin",
                    vessel_name="PATO test",
                    alt_m=1234,
                )
                client.post(
                    "/api/v1/ingest",
                    json=sample,
                    headers={"Authorization": "Bearer " + cfg["ingest"]},
                ).raise_for_status()
                with client.stream(
                    "GET", "/api/v1/stream", auth=("p2", cfg["view"])
                ) as response:
                    response.raise_for_status()
                    assert any(
                        "PATO test" in line
                        for line in response.iter_lines()
                        if line.startswith("data:")
                    )
                try:
                    session.accept(ticket, tunnel_port=port)
                except ValueError:
                    pass
                else:
                    raise AssertionError("Enrollment ticket could be reused")
            guest.close()
            until = time.monotonic() + 15
            while time.monotonic() < until:
                if events.get(timeout=15)[0] == "ended":
                    break
            else:
                raise RuntimeError("Host did not observe disconnect")
        finally:
            guest.close()
            host.close()
            service.close()


if __name__ == "__main__":
    run()
    print(
        "PASS: public relay, guest enrollment, ingest, SSE, replay rejection, disconnect"
    )
