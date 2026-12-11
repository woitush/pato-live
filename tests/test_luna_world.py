import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from tools.luna_world_snapshot import snapshot


class LunaSnapshot(unittest.TestCase):
    def test_only_persisting_orbits_appear_in_inventory(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            stable = str(uuid4())
            for i, (kind, situation) in enumerate((
                ("Relay", "ORBITING"), ("Debris", "ORBITING"), ("Ship", "LANDED"), ("Probe", "FLYING"),
            )):
                ident = stable if i == 0 else str(uuid4())
                (folder / f"{i}.txt").write_text(f"""
pid = {ident}
name = Test {i}
type = {kind}
sit = {situation}
ORBIT
{{
    SMA = 750000
    ECC = 0.02
    INC = 10
    LAN = 1
    LPE = 2
    MNA = 3
    EPH = 10
    REF = 1
    IDENT = Squad/Kerbin
}}
""", encoding="utf-8")
            (folder / "transient.txt").write_text("ORBIT\n{", encoding="utf-8")
            actual = snapshot(folder)
            self.assertEqual(actual["skipped"], 1)
            self.assertEqual([x["id"] for x in actual["vessels"]], [stable])
            self.assertEqual(actual["vessels"][0]["body"], "Kerbin")
            self.assertEqual(actual["vessels"][0]["orbit"]["sma_m"], 750000)
