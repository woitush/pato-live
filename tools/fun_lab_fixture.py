"""Serve PATO LIVE on an invented agency, for looking at the portal by eye.

    python tools/fun_lab_fixture.py --scenario long  [--port 8812]
    python tools/fun_lab_fixture.py --scenario fresh [--port 8813]

Scenarios:
  long   a fictional campaign of about a month, with crashes, that ended
         several days ago. Both pilots are offline: the "nobody is flying"
         and "back after days away" views.
  fresh  a brand-new agency with an empty chronicle.

Everything is fictional and lives in a temporary folder that is removed on
exit: the pilots, their flights and the papers. No real save, database or
secret is read. The secrets are random for each run and never printed: the
fixture signs every local request in as the first pilot itself, so the page
opens without a password. It listens on 127.0.0.1 only.
"""

import argparse
import base64
from datetime import datetime, timezone
from pathlib import Path
import secrets
import sys
import tempfile
import time
from uuid import uuid5, NAMESPACE_URL

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import uvicorn  # noqa: E402

from pato.app import make_app  # noqa: E402
from pato.crash import CrashReport  # noqa: E402
from press_stories import Campaign, DAY  # noqa: E402

NAMES = ("Mewa", "Bocian")  # the same invented pilots as the built-in demo


class CrashingCampaign(Campaign):
    """A campaign whose pilots also lose vessels now and then."""

    def flight(self, p, target=None, stay=False):
        if self.rng.random() < 0.18:
            name = self.rng.choice(["Plan B", "Kret", "Test 2", self.favourite[p]])
            self.record(p, "launch", name, "Kerbin", alt=90)
            self.t += self.rng.randint(20, 160)
            report = CrashReport(
                id=uuid5(NAMESPACE_URL, f"fun-lab/{p}/{self.t}"),
                vessel_id=uuid5(NAMESPACE_URL, f"fun-lab/{name}"),
                vessel_name=name,
                body="Kerbin",
                at=datetime.fromtimestamp(self.t, timezone.utc),
                cause=self.rng.choice(["terrain", "destroyed", "water"]),
                impact_m_s=round(self.rng.uniform(25, 140), 1),
            )
            self.s.crash(p, report)
            self.s.update_achievements(self.t)
            return None
        return super().flight(p, target, stay)


def build(path, scenario, seed):
    campaign = CrashingCampaign(path, seed, NAMES)
    try:
        play(campaign, scenario)
    finally:
        campaign.s.db.close()


def play(campaign, scenario):
    if scenario == "fresh":
        with campaign.s.db:
            campaign.s.db.execute("UPDATE progression SET value=? WHERE key='activated'", (repr(time.time() - 3600),))
        return
    evenings = 14
    # Start far enough back for the last evening to end about a week ago.
    campaign.t = time.time() - 40 * DAY
    with campaign.s.db:
        campaign.s.db.execute("UPDATE progression SET value=? WHERE key='activated'", (repr(campaign.t - 60),))
    campaign.play(evenings)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", choices=["long", "fresh"], default="long")
    ap.add_argument("--port", type=int, default=8812)
    ap.add_argument("--seed", type=int, default=5)
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "fun-lab.db"
        build(db, a.scenario, a.seed)
        keys = {k: secrets.token_urlsafe(32) for k in ("p1_view", "p2_view", "p1_ingest", "p2_ingest")}
        app = make_app(db_path=db, secrets=keys, stock=True, names=dict(zip(("p1", "p2"), NAMES)))
        print(f"Fictional agency ({a.scenario}) on http://127.0.0.1:{a.port}/")
        uvicorn.run(signed_in(app, keys["p1_view"]), host="127.0.0.1", port=a.port, access_log=False)


def signed_in(app, password):
    """Add the first pilot's viewer sign-in to every request of this local fixture."""
    header = (b"authorization", b"Basic " + base64.b64encode(b"p1:" + password.encode()))

    async def wrapped(scope, receive, send):
        if scope["type"] in ("http", "websocket"):
            scope = dict(scope, headers=[h for h in scope["headers"] if h[0] != b"authorization"] + [header])
        await app(scope, receive, send)

    return wrapped


if __name__ == "__main__":
    main()
