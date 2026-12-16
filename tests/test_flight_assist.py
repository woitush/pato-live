from datetime import datetime, timezone
import unittest
from uuid import uuid4

from pydantic import ValidationError

from collector.flight_plan import sound
from pato.flight_plan import FlightPlan


class FlightAssistTests(unittest.TestCase):
    def setUp(self):
        self.payload = {
            "version": 1,
            "observed_utc": datetime.now(timezone.utc).isoformat(),
            "ut": 1000,
            "active": {
                "id": str(uuid4()), "name": "Fixture", "body": "Mun",
                "situation": "SUB_ORBITAL", "altitude_m": 500, "active": True,
            },
            "events": [],
        }

    def test_existing_add_on_and_new_braking_snapshot(self):
        self.assertIsNone(FlightPlan.model_validate(self.payload).braking)
        braking = {
            "height_m": 500, "descent_m_s": 18, "upward_thrust_kn": -1,
            "mass_t": 8, "gravity_m_s2": 1.63, "mode": "vacuum_full",
        }
        plan = dict(self.payload, braking=braking)
        self.assertEqual(FlightPlan.model_validate(plan).braking.upward_thrust_kn, -1)
        braking["mass_t"] = 0
        with self.assertRaises(ValidationError):
            FlightPlan.model_validate(plan)

    def test_node_forecast_requires_a_future_node_and_a_complete_approach(self):
        node = dict(ut=1010, delta_v_m_s=12, outcome="free_return", return_pe_m=32000)
        data = dict(self.payload, maneuver=node)
        self.assertEqual(FlightPlan.model_validate(data).maneuver.return_pe_m, 32000)
        node["ut"] = 990
        with self.assertRaises(ValidationError):
            FlightPlan.model_validate(data)
        node.update(ut=1010, closest_ut=1050, separation_m=220, relative_speed_m_s=20)
        with self.assertRaises(ValidationError):
            FlightPlan.model_validate(data)
        craft = self.payload["active"]
        data.update(lander=craft, orbiter=dict(craft, id=str(uuid4()), name="Companion", active=False))
        self.assertEqual(FlightPlan.model_validate(data).maneuver.separation_m, 220)
        node["relative_speed_m_s"] = None
        with self.assertRaises(ValidationError):
            FlightPlan.model_validate(data)

    def test_collector_drops_bad_new_sections_independently(self):
        plan = dict(self.payload, braking={"gravity_m_s2": float("nan")},
                    maneuver={"ut": 1010, "return_pe_m": None, "outcome": None})
        self.assertEqual(sound(plan), ["braking"])
        self.assertIsNone(plan["braking"])
        self.assertEqual(plan["maneuver"]["ut"], 1010)

    def test_trace_keeps_a_gap_and_clears_on_vessel_change(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from pato.store import Store

        session = str(uuid4())
        readings = [
            {"quality": "flight", "session_id": session, "vessel_name": name, "body": "Mun",
             "game_ut": 100 + n, "stage": 2 - n}
            for n, name in enumerate(("Fixture", "Fixture", "Replacement"))
        ]
        with TemporaryDirectory() as work:
            store = Store(Path(work) / "fixture.db")
            try:
                first, second, replacement = readings
                store.trace_sample("p1", None, first, False)
                store.trace_sample("p1", first, second, False)
                self.assertEqual(list(store.review_trace["p1"]), [(first, True), (second, True)])
                store.trace_sample("p1", second, replacement, False)
                self.assertEqual(list(store.review_trace["p1"]), [(replacement, True)])
            finally:
                store.close()
