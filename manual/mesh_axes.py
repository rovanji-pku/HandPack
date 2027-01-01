"""Measure PCD and angular spacing of circular boundaries in unmodified source meshes.
Usage: python -m manual.mesh_axes directory_with_the_listed_files
"""

from pathlib import Path
import csv, sys
from xml.etree import ElementTree
import numpy as np
import trimesh
from .parts import ROOT
from .build import BY_ID

# Expected diameter of the visible boundary, which may be a counterbore.
CASES = [
    ("piper_49.stl", "A03", "PiPER", 2.5),
    ("piper_69.stl", "A03", "PiPER H", 3.05),
    ("piper_89.stl", "A03", "PiPER L", 3.05),
    ("piper_109.stl", "A03", "PiPER X", 3.05),
    ("piper_28.stl", "A04", "NERO", 3.05),
    ("franka_71.dae", "A05", "Panda", 6.54),
    ("franka_87.dae", "A05", "Production 3", 10.19),
    ("franka_103.dae", "A05", "Research 3", 10.19),
    ("franka_119.dae", "A06", "FR3 v2", 6.49),
    ("franka_135.dae", "A06", "FR3 v2.1", 6.49),
    ("rokae_8.stl", "A05", "CR12", 5.99),
    ("franka_49.dae", "T10", "Franka Hand", 6.62),
    ("brainco_1278.stl", "T18", "RevoTron wrist 1", 6.3),
    ("brainco_1279.stl", "T18", "RevoTron wrist 2", 6.3),
    ("piper_43.stl", "T01", "PiPER gripper converter", 3.4),
]


def read(f):
    if f.suffix.lower() != ".dae":
        g = trimesh.load(f, force="mesh")
    else:
        root = ElementTree.parse(f).getroot()
        for el in root.iter():
            el.tag = el.tag.split("}")[-1]
        surfaces = []
        for s in root.findall(".//mesh"):
            key = s.find("vertices/input").get("source")[1:]
            coords = s.find(f'source[@id="{key}"]/float_array')
            vertices = np.fromstring(coords.text, sep=" ").reshape(-1, 3)
            for triangles in s.findall("triangles") + s.findall("polylist"):
                inputs = triangles.findall("input")
                stride = 1 + max(int(v.get("offset", "0")) for v in inputs)
                column = int(
                    next(v for v in inputs if v.get("semantic") == "VERTEX").get(
                        "offset", "0"
                    )
                )
                idx = np.fromstring(
                    triangles.find("p").text, sep=" ", dtype=int
                ).reshape(-1, stride)[:, column]
                if len(idx) % 3 == 0:
                    surfaces.append(trimesh.Trimesh(vertices, idx.reshape(-1, 3)))
        g = trimesh.util.concatenate(surfaces)
    if max(g.extents) < 1:
        g.apply_scale(1000)
    g.merge_vertices(digits_vertex=5)
    return g


def circle(v):
    # Fit in the plane of the facet, even on wrist meshes with a tilted axis.
    a = np.column_stack((2 * v, np.ones(len(v))))
    uv = np.linalg.lstsq(a, (v * v).sum(1), rcond=None)[0][:2]
    radii = np.linalg.norm(v - uv, axis=1)
    return uv, radii.mean(), radii.std()


def evaluate(folder, case):
    name, k, model, d = case
    g = read(folder / name)
    pcd, n, _ = BY_ID[k]["pattern"]
    fits = []
    for fid in np.argsort(g.facets_area)[::-1][:90]:
        if g.facets_area[fid] < 40:
            break
        normal = g.facets_normal[fid]
        a = np.eye(3)[np.argmin(abs(normal))]
        u = np.cross(normal, a)
        u /= np.linalg.norm(u)
        axes = np.column_stack((u, np.cross(normal, u)))
        candidates = []
        for loop in trimesh.graph.connected_components(
            g.facets_boundary[fid], min_len=6
        ):
            v = g.vertices[loop] @ axes
            c, r, sd = circle(v)
            if sd > 0.065 or abs(2 * r - d) > 0.135:
                continue
            phi = np.sort(np.arctan2(*(v - c).T[::-1]))
            if np.diff(np.r_[phi, phi[0] + 2 * np.pi]).max() > 1.32:
                continue
            candidates.append([*c, 2 * r])
        if len(candidates) != n:
            continue
        centers = np.asarray(candidates)[:, :2]
        z = centers - centers.mean(axis=0)
        ang = np.sort(np.arctan2(z[:, 1], z[:, 0]))
        phase = np.mean(ang - np.arange(n) * 2 * np.pi / n)
        predicted = np.exp(1j * (phase + np.arange(n) * 2 * np.pi / n)) * pcd / 2
        err = abs(
            predicted
            - (z[:, 0] + 1j * z[:, 1])[np.argsort(np.arctan2(z[:, 1], z[:, 0]))]
        )
        fits.append(
            (
                max(err),
                np.linalg.norm(z, axis=1).mean() * 2,
                np.asarray(candidates)[:, 2].mean(),
            )
        )
    if not fits:
        raise ValueError("No complete circle set in " + name)
    err, measured, boundary = min(fits)
    assert err < 0.15, (name, err)
    return [
        model,
        name,
        k,
        n,
        pcd,
        round(measured, 4),
        round(boundary, 4),
        round(err, 4),
    ]


if __name__ == "__main__":
    rows = []
    for case in CASES:
        row = evaluate(Path(sys.argv[1]), case)
        print(row, flush=True)
        rows.append(row)
    with (ROOT / "mesh-axes.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "model",
                "reference",
                "plate",
                "holes",
                "nominal_pcd_mm",
                "measured_pcd_mm",
                "visible_boundary_diameter_mm",
                "max_center_error_mm",
            ]
        )
        w.writerows(rows)
