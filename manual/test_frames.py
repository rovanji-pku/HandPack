"""Use a right-handed tripod to detect a reflected vendor datum."""

import unittest
import numpy as np
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
from OCP.BRep import BRep_Tool
from OCP.TopoDS import TopoDS
from handpack.kernel import P, turn
from .reference import CASES, align
from .wrist_fit import CASES as WRISTS, orient_wrist


def frame(fn, centre):
    def map_point(xyz):
        v = BRepBuilderAPI_MakeVertex(P(*xyz)).Vertex()
        return np.asarray(BRep_Tool.Pnt_s(TopoDS.Vertex_s(fn(v))).Coord())

    off = map_point(centre)
    return np.column_stack([map_point(np.asarray(centre) + d) - off for d in np.eye(3)])


class Placement(unittest.TestCase):
    def rigid(self, M):
        np.testing.assert_allclose(M.T @ M, np.eye(3), atol=1e-9)
        self.assertAlmostEqual(np.linalg.det(M), 1.0, places=9)

    def test_original_mounts(self):
        for name, _, origin, axis, angle, *_rest in CASES:
            with self.subTest(name=name):
                M = frame(lambda p: align(p, origin, axis, angle), origin)
                self.rigid(M)
                normal = np.eye(3)["XYZ".index(axis.lstrip("-")[0])] * (
                    -1 if axis.startswith("-") else 1
                )
                np.testing.assert_allclose(M @ normal, [0, 0, -1], atol=1e-9)

    def test_wrist_depth_frame(self):
        for c in WRISTS:
            with self.subTest(name=c[0]):
                M = frame(lambda p: orient_wrist(p, c), [0, 0, 0])
                self.rigid(M)
                np.testing.assert_allclose(M[:, 2], [0, 0, -1], atol=1e-9)
