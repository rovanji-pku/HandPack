"""Local linear comparison of the two R66 print gauges under a 100 N seat load.
The test pieces are considered isotropic aluminium with a fixed back face.
No global joint load, fastener preload or print qualification is implied.
"""

import csv, json, math, sys
from pathlib import Path
import numpy as np
from scipy.sparse.linalg import splu
from shapely.geometry import Polygon, Point, box
from .parts import ROOT, NUT_R, Z_AXIS, SLOPE, ANGLES, NUT_AF, HEAD, GRIP
from handpack.statics import meshfile, stiff, elastic, stress

FOLDER = ROOT / "fit"
E = 71700.0
NU = 0.33
FORCE = 100.0


def loads(pts, tris, arm):
    # Integrate each boundary triangle over just the actual bearing patch.
    a = math.radians(ANGLES[0])
    tilt = math.radians(SLOPE)
    rad = np.array([math.cos(a), math.sin(a), 0.0])
    z = np.array([0.0, 0.0, 1.0])
    axis = rad * math.cos(tilt) - z * math.sin(tilt)
    v = np.array([-math.sin(a), math.cos(a), 0.0])
    w = rad * math.sin(tilt) + z * math.cos(tilt)
    origin = rad * NUT_R + z * Z_AXIS
    local = (pts - origin) @ np.column_stack([axis, v, w])
    faces = tris[np.max(abs(local[tris, 0] - (0 if arm else GRIP)), axis=1) < 0.0001]
    assert len(faces) > 4
    weight = np.zeros(len(pts))
    b = NUT_AF / 2
    patch = box(-b, -b, b, b) if arm else Point(0, 0).buffer(HEAD, quad_segs=120)
    for ids in faces:
        points = local[ids, 1:]
        segment = Polygon(points).intersection(patch)
        if segment.area < 1.0e-9:
            continue
        shape = np.linalg.solve(
            np.vstack((points.T, np.ones(3))),
            np.array([segment.centroid.x, segment.centroid.y, 1.0]),
        )
        assert min(shape) > -1.0e-6
        weight[ids] += shape * segment.area
    area = weight.sum()
    assert abs(area / (20.739 if arm else 16.006) - 1) < 0.06, area
    weight /= area
    f = weight[:, None] * (FORCE if arm else -FORCE) * axis[None, :]
    assert abs(np.linalg.norm(f.sum(axis=0)) - FORCE) < 1.0e-6
    # Support the full flat back as in a rigid coupon fixture.
    fixed = np.abs(pts[:, 2] - (11 if arm else -10)) < 1.0e-5
    assert fixed.sum() > 15
    return fixed, f, area


def solve(name, h, *, folder=FOLDER, fixture=loads, arm=None):
    if arm is None:
        arm = name.endswith("key")
    pts, tri, tets = meshfile(folder / (name + ".step"), h)
    fixed, f, area = fixture(pts, tri, arm)
    print(name, h, len(pts), "nodes", len(tets), "elements", flush=True)
    D = elastic(E, NU)
    K, V = stiff(pts, tets, D)
    free = np.repeat(~fixed, 3)
    u = np.zeros_like(pts)
    A = K[free, :][:, free]
    rhs = f[~fixed].ravel()
    try:
        from pypardiso import spsolve
    except (ImportError, OSError):
        lu = splu(A, permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.001)
        du = lu.solve(rhs)
    else:
        matrix = A.tocsr()
        matrix.sort_indices()
        du = spsolve(matrix, rhs)
    u[~fixed] = du.reshape(-1, 3)
    r = (K @ u.ravel() - f.ravel()).reshape(-1, 3)
    error = np.linalg.norm(r[fixed].sum(axis=0) + f.sum(axis=0))
    moment_error = np.linalg.norm(
        np.cross(pts[fixed], r[fixed]).sum(axis=0) + np.cross(pts, f).sum(axis=0)
    )
    assert error < 0.001 and moment_error < 0.005
    assert np.linalg.norm(r[~fixed]) < 1.0e-5
    vm = stress(pts, tets, D, u)
    idx = np.argsort(vm)
    q = vm[idx[np.searchsorted(V[idx].cumsum(), 0.995 * V.sum())]]
    disp = float(np.sum(f * u) / FORCE)
    assert disp > 0
    return dict(
        sample=name,
        h_mm=h,
        nodes=len(pts),
        tetrahedra=len(tets),
        load_N=FORCE,
        seat_mm2=round(area, 4),
        work_conjugate_travel_um=round(disp * 1000, 4),
        max_travel_um=round(float(np.linalg.norm(u, axis=1).max()) * 1000, 4),
        vm_volume_p995_MPa=round(float(q), 3),
        mesh_peak_MPa=round(float(np.max(vm)), 3),
        force_error_N=f"{error:.3e}",
        moment_error_Nmm=f"{moment_error:.3e}",
    )


def main():
    rows = []
    for name in ("R66_long_key", "R66_long_pocket"):
        for h in [1.25, 0.90, 0.65, 0.50, 0.42]:
            row = solve(name, h)
            print(row, flush=True)
            rows.append(row)
    with (FOLDER / "local_response.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
