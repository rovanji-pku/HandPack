"""R66 and S68. Inspect the flat shoulder outside the M3 entry."""

from unittest import TestCase
from handpack.kernel import rot, box, xcyl, volume
from manual.parts import mirror_z
from manual.verify import load as classic, overlap
from .parts import BY_ID
from .verify import load as rounded


class ShoulderTest(TestCase):
    def test_seat_floor_and_access(self):
        for k, start, stop in [("T22", 21.0, 28.5), ("T31", 28.8, 30.2)]:
            p = BY_ID[k]
            self.assertEqual(p["clock"], 0)
            t = p["height"]
            spec = p["drive"]
            # Material just below the shoulder must continue beyond the
            # outside of the cup. The original oversize cutter scored it.
            strip = box(start, -0.12, t - 0.035, stop - start, 0.24, 0.032)
            # A full Ø5.5 head passes in from outside the plate.
            face = spec["seat"][0]
            head = xcyl(2.75, face, 55, 0, t + spec["z"])
            witness = xcyl(2.75, face - 0.1, face, 0, t + spec["z"])
            for system, read in [("R66", rounded), ("S68", classic)]:
                q = mirror_z(read(k))
                for angle in spec["angles"]:
                    with self.subTest(system=system, plate=k, angle=angle):
                        self.assertGreater(
                            overlap(q, rot(strip, angle)) / volume(strip), 0.999
                        )
                        self.assertLess(overlap(q, rot(head, angle)), 1.0e-4)
                        self.assertGreater(overlap(q, rot(witness, angle)), 0.5)
