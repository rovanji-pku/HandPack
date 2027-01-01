"""Small checks for the public C04 hardware and measured output."""

from pathlib import Path
import csv
import json
import unittest
import numpy as np
from handpack.simulate import Rig, Trial
from handpack.scene import physical
from handpack.geometry import K_HEIGHT, KEY_CLEAR, ARM_H, POD_H, END_H

P = Path(__file__).resolve().parents[1]


class Preview(unittest.TestCase):
    def test_exchange_matrix(self):
        with (P / "evidence/physics/permutations.csv").open() as stream:
            combinations = {
                (s["slot"], s["tool"])
                for s in csv.DictReader(stream)
                if s["success"] == "1"
            }
        self.assertEqual(combinations, {(x, y) for x in "123" for y in "ABC"})

    def test_each_carriage_has_its_own_springs(self):
        sim = Rig(("A", "B", "C"), Trial())
        self.assertEqual(
            len(set(sim.j["rack_" + ax + k] for ax in "xz" for k in "ABC")), 6
        )

    def test_fixed_axes(self):
        frames = json.loads((P / "evidence/poses/trace.json").read_text())["frames"]
        for row in frames[::9]:
            poses = physical(row)
            for i in range(3):
                for n, p in [
                    ("stemL", [-50, -30.3, 0, 1]),
                    ("motorR", [64, -30.3, 0, 1]),
                    ("lead", [0, 100, 1.15, 1]),
                ]:
                    self.assertLess(
                        np.linalg.norm((poses[n + str(i)] - poses["f" + str(i)]) @ p),
                        1.0e-7,
                    )

    def test_stack(self):
        self.assertEqual([18 + ARM_H + POD_H + x for x in END_H], [48, 48, 50])
        self.assertEqual((K_HEIGHT, KEY_CLEAR), (2.5, 0.02))
        self.assertTrue((P / "hardware/HandPack-C04.step").is_file())

    def test_small_offset_cycle(self):
        rig = Rig(("B",), Trial(0.6, -0.25, 0.32, -0.12, 0.6))
        rig.demo()
        self.assertGreater(rig.gaps()[2], 22)
        self.assertLess(abs(rig.angle()), 1.1)
        self.assertTrue(all(x[2] for x in rig.checks))
        self.assertGreater(max(abs(x[-1]) for x in rig.log), 0.1)
        self.assertLess(np.linalg.norm(rig.deck()), 0.05)


if __name__ == "__main__":
    unittest.main()
