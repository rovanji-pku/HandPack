"""Small, hardware-free checks for the preview."""
from pathlib import Path
import csv
import json
import unittest
from handpack.interfaces import TOOLS_E, Feedback, healthy, adc, may_unlock
from handpack.simulate import Rig, Trial

ROOT = Path(__file__).resolve().parents[1]


class Preview(unittest.TestCase):
    def test_adapter_topology(self):
        profiles = json.loads((ROOT / "hardware/profiles.json").read_text())
        self.assertEqual(len({p["id"] for p in profiles}), 13)
        for p in profiles[:4]:
            self.assertTrue((ROOT / "hardware/adapters" / (p["id"] + ".step")).is_file())

    def test_exchange_matrix(self):
        with (ROOT / "evidence/physics/permutations.csv").open() as f:
            passed = {(int(r["slot"]), r["tool"]) for r in csv.DictReader(f) if r["success"] == "1"}
        self.assertEqual(passed, {(s, t) for s in (1, 2, 3) for t in "ABC"})

    def test_mismatched_id(self):
        for k, profile in TOOLS_E.items():
            for j, candidate in TOOLS_E.items():
                x = Feedback(k, adc(candidate["code"]), profile["profile"], rated=True)
                self.assertEqual(healthy(x), k == j)
                self.assertFalse(may_unlock(x))

    def test_contact_cycle(self):
        rig = Rig(("A",), Trial(dx=2, tilt=1, yaw=2, mass=4))
        rig.demo()
        self.assertGreater(rig.gaps()[2], 22)
        self.assertLess(abs(rig.angle()), 1.1)
        self.assertTrue(all(item[2] for item in rig.checks))


if __name__ == "__main__":
    unittest.main()
