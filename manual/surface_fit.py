"""Optional URDF surface tests. Supply the upstream meshes named below.
Additional dependencies are shapely and manifold3d.
"""

import csv, sys
from pathlib import Path
import numpy as np
import trimesh as tm
from handpack.kernel import mesh
from .mesh_axes import read
from .parts import ROOT, EARS, height
from .build import BY_ID
from .verify import load

TURN = [[0, 1, 0], [1, 0, 0], [0, 0, -1]]
CASES = [
    ("A01", "link_7.STL", [[1, 0, 0], [0, -1, 0], [0, 0, -1]], 0),
    ("T01", "flange.stl", TURN, 0),
    ("T01", "gripper_base.stl", TURN, -4.5),
    ("T02", "right_hand_palm_link.STL", [[0, 0, 1], [0, 1, 0], [-1, 0, 0]], 0),
    ("T03", "flange_B.STL", TURN, 0),
    ("T03", "wrist_B.STL", TURN, -0.5),
    ("T10", "franka_49.dae", TURN, 0.0007),
    ("T18", "brainco_1278.stl", TURN, -11.9501),
    ("T18", "brainco_1279.stl", TURN, -11.9501),
]


def shaft_distance(m, points, zmin, zmax):
    """Closest XY distance from the tool shafts to any triangle in the working span."""
    section = tm.intersections.slice_mesh_plane(m, [0, 0, 1], [0, 0, zmin])
    section = tm.intersections.slice_mesh_plane(section, [0, 0, -1], [0, 0, zmax])
    if not len(section.faces):
        return float("inf")
    triangles = section.triangles[:, :, :2].copy()
    edges = np.roll(triangles, -1, axis=1) - triangles
    norm = np.maximum((edges**2).sum(axis=2), 1.0e-18)
    best = float("inf")
    for pt in points:
        a = triangles - np.asarray(pt)
        param = np.clip(-(edges * a).sum(axis=2) / norm, 0, 1)
        dist = np.linalg.norm(a + edges * param[:, :, None], axis=2)
        cross = a[:, :, 0] * edges[:, :, 1] - a[:, :, 1] * edges[:, :, 0]
        if ((cross.min(axis=1) > 0) | (cross.max(axis=1) < 0)).any():
            return 0.0
        best = min(best, float(dist.min()))
    return best


def run(folder, case):
    k, name, basis, dz = case
    p = BY_ID[k]
    g = read(folder / name)
    g.vertices = g.vertices @ np.array(basis).T + np.array([0.0, 0.0, dz])
    arm = p["side"] == "arm"
    sign = 1 if arm else -1
    extra = p.get("spigot", [0, 0])[1]
    g.apply_translation([0, 0, sign * (height(p) + extra)])
    vals = []
    if g.is_volume:
        v, f = mesh(load(k))
        plate = tm.Trimesh(np.array(v).reshape(-1, 3), np.array(f).reshape(-1, 3))
        for h in [2, 0.1, 0.005, -0.05]:
            part = g.copy().apply_translation([0, 0, h * sign])
            vals.append(
                abs(tm.boolean.intersection([plate, part], engine="manifold").volume)
            )
    room = []
    if not arm:
        for lo, hi, r in [(-15, -10, 4.5), (-50, -14.8, 2)]:
            dist = shaft_distance(g, EARS, lo, hi)
            room.append(round(dist - r, 3) if np.isfinite(dist) else "")
    else:
        room = ["", ""]
    collision = round(max(vals[:3]), 5) if vals else ""
    return [
        k,
        name,
        "solid" if vals else "surface only",
        collision,
        round(vals[-1], 5) if vals else "",
        *room,
    ]


if __name__ == "__main__":
    rows = []
    for case in CASES:
        row = run(Path(sys.argv[1]), case)
        print(row, flush=True)
        rows.append(row)
    with (ROOT / "surface-checks.csv").open("w", encoding="utf8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "plate",
                "reference",
                "test",
                "max_intrusion_mm3",
                "overtravel_mm3",
                "common_head_margin_mm",
                "common_driver_margin_mm",
            ]
        )
        w.writerows(rows)
