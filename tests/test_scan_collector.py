"""Which SCANsat coverage files the collector may upload, and when it counts one as sent."""

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from urllib.error import HTTPError

from collector.scan_coverage import CLOCK_SLACK_S, ScanUploader

CAMPAIGN = "0123456789abcdef"
OTHER = "fedcba9876543210"


class Response:
    def __init__(self, status):
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class Transport:
    def __init__(self, status=204):
        self.status = status
        self.sent = []

    def open(self, request, timeout):
        self.sent.append(json.loads(request.data)["body"])
        if isinstance(self.status, Exception):
            raise self.status
        return Response(self.status)


class Uploads(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.plugin = Path(self.tmp.name) / "GameData/PatoFlightPhotos/PluginData"
        self.scans = self.plugin / "ScanCoverage"
        self.started = time.time()
        self.now = datetime.now(timezone.utc)

    def tearDown(self):
        self.tmp.cleanup()

    def identity(self, campaign=CAMPAIGN, age=0):
        self.plugin.mkdir(parents=True, exist_ok=True)
        snap = dict(observed_utc=(self.now - timedelta(seconds=age)).isoformat(), vessel_id="8d2f9a6e-1c3b-4e8a-9f00-2b7c5d1e4a90",
                    vessel_name="Skaner", body="Mun", campaign_id=campaign, game_mode="SCIENCE_SANDBOX")
        (self.plugin / "Identity.json").write_text(json.dumps(snap), encoding="utf-8")

    def coverage(self, body, folder=CAMPAIGN, age=0):
        directory = self.scans / folder if folder else self.scans
        directory.mkdir(parents=True, exist_ok=True)
        file = directory / f"{body}.json"
        file.write_text(json.dumps(dict(body=body, mask="AAAA")), encoding="utf-8")
        stamp = self.started - age
        os.utime(file, (stamp, stamp))
        return file

    def uploader(self, transport):
        return ScanUploader(self.tmp.name, "https://pato.example", "token", transport, started=self.started)

    def test_only_files_of_the_current_campaign_written_since_start(self):
        self.coverage("Mun")
        self.coverage("Minmus", age=CLOCK_SLACK_S - 1)  # within the clock tolerance
        self.coverage("Duna", age=3600)  # an earlier session
        self.coverage("Eve", folder=OTHER)  # another campaign
        self.coverage("Kerbin", folder=None)  # the flat layout of older add-ons
        self.identity()
        transport = Transport()
        self.uploader(transport).run_once(now=self.now)
        self.assertEqual(sorted(transport.sent), ["Minmus", "Mun"])

    def test_without_a_fresh_identity_nothing_goes_out(self):
        self.coverage("Mun")
        for edits in ({"age": 10}, {"campaign": "Moja kariera"}, None):
            if edits is not None:
                self.identity(**edits)
            transport = Transport()
            self.uploader(transport).run_once(now=self.now)
            self.assertEqual(transport.sent, [], edits)

    def test_the_campaign_seen_this_run_still_applies_after_the_flight(self):
        self.identity()
        transport = Transport()
        uploader = self.uploader(transport)
        uploader.notice(now=self.now)
        (self.plugin / "Identity.json").unlink()  # the flight scene has ended
        self.coverage("Mun")
        uploader.run_once(now=self.now)
        self.assertEqual(transport.sent, ["Mun"])

    def test_fresh_unknown_scope_stops_upload_until_a_new_campaign_is_seen(self):
        self.identity()
        transport = Transport()
        uploader = self.uploader(transport)
        uploader.notice(now=self.now)
        self.coverage("Mun")
        self.identity(campaign=None)
        uploader.run_once(now=self.now)
        self.assertEqual(transport.sent, [])
        self.coverage("Minmus", folder=OTHER)
        self.identity(campaign=OTHER)
        uploader.run_once(now=self.now)
        self.assertEqual(transport.sent, ["Minmus"])

    def test_any_success_counts_and_a_file_goes_once_per_change(self):
        self.identity()
        file = self.coverage("Mun")
        for status in (200, 201, 204):
            transport = Transport(status)
            uploader = self.uploader(transport)
            uploader.run_once(now=self.now)
            uploader.run_once(now=self.now)
            self.assertEqual(transport.sent, ["Mun"], status)
        stamp = self.started + 5
        os.utime(file, (stamp, stamp))
        uploader.run_once(now=self.now)
        self.assertEqual(transport.sent, ["Mun", "Mun"])

    def test_a_failure_is_retried_and_a_rejection_is_not(self):
        self.identity()
        self.coverage("Mun")
        transport = Transport(HTTPError("https://pato.example", 503, "busy", {}, None))
        uploader = self.uploader(transport)
        uploader.run_once(now=self.now)
        uploader.run_once(now=self.now)
        self.assertEqual(transport.sent, ["Mun", "Mun"])
        transport = Transport(HTTPError("https://pato.example", 422, "bad", {}, None))
        uploader = self.uploader(transport)
        uploader.run_once(now=self.now)
        uploader.run_once(now=self.now)
        self.assertEqual(transport.sent, ["Mun"])


if __name__ == "__main__":
    unittest.main()
