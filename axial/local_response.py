"""Local elastic response of one E66 ear to an axial 100 N seat load.
A rigid fixture restrains the common planar face of each sample.
"""

import csv, math
import numpy as np
from shapely.geometry import Point, Polygon
from .parts import ROOT, NUT_AF, NUT_PLANE, HEAD_PLANE, HEAD_R, xy
from direct.local_response import FORCE, solve

OUT = ROOT / "fit"


def fixture(pts, tri, arm):
    z = NUT_PLANE if arm else HEAD_PLANE
    if arm:
        r = NUT_AF / math.sqrt(3)
        patch = Polygon([xy(r, 30 + 60 * i) for i in range(6)]).intersection(
            Point(0, 0).buffer(r - 0.37, quad_segs=100)
        )
    else:
        patch = Point(0, 0).buffer(HEAD_R, quad_segs=100)
    weights = np.zeros(len(pts))
    faces = tri[np.max(abs(pts[tri, 2] - z), axis=1) < 1e-5]
    for ids in faces:
        verts = pts[ids, :2]
        m = Polygon(verts).intersection(patch)
        if m.area < 1e-9:
            continue
        v = np.linalg.solve(
            np.vstack((verts.T, np.ones(3))), [m.centroid.x, m.centroid.y, 1.0]
        )
        assert min(v) > -1e-6
        weights[ids] += v * m.area
    area = weights.sum()
    assert abs(area / (15.06 if arm else 14.14) - 1) < 0.06, area
    f = np.zeros_like(pts)
    f[:, 2] = weights / area * (-FORCE if arm else FORCE)
    assert np.isclose(abs(f[:, 2].sum()), FORCE)
    # Restrain the common face outside the circular socket, including
    # the flat portion toward the body. Keep the projecting pilot free.
    fixed = (np.abs(pts[:, 2]) < 1.0e-5) & (np.linalg.norm(pts[:, :2], axis=1) > 3.175)
    assert fixed.sum() > 24
    return fixed, f, area


def main():
    rows = []
    for name in ["E66_pilot", "E66_receiver"]:
        for h in [1.25, 0.90, 0.65, 0.50, 0.42]:
            line = solve(
                name, h, folder=OUT, fixture=fixture, arm=name.endswith("pilot")
            )
            print(line, flush=True)
            rows.append(line)
    with (OUT / "local_response.csv").open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
